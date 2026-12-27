#!/usr/bin/env python
"""Merge test, phase 2: does adding a quality-failing cluster genome's contigs to a taxonomically matching passing MAG
improve the MAG? CheckM2 (--allmodels) + GUNC on MAG + cluster contigs, each against the MAG alone re-run in the same
batch (control), judged by the pipeline's own QC gate (prod_gate_2026-12-04 mag_pipeline.qc.gate; DESIGN 5.2) plus
dQ > 0 (Q = completeness - 5 x contamination) for "improves".

Candidates come from merge_ceiling.py (out/<run>/clusters_bucketed.tsv):
  species level: built clusters in bucket same_ref_pass (species tier, built on the MAG's own reference);
  genus level:   the largest built genus_unresolved_pass1 cluster(s) per MAG (species not resolved: a what-if).
Contigs come from the run's pool/cluster_bins/<key>.fa (the cluster genome's member contigs, decision 8) and the MAG
from final/bins/<mag>.fa. Read-only on the run; output in out/<run>/merge_qc/.

  ~/Documents/py_venv/bin/python merge_qc.py --run-dir RUN [--threads 4] [--genus-per-mag 2] [--no-gunc]
"""
import argparse, json, os, shutil, subprocess, sys, tempfile

import pandas as pd

SNAP = os.path.expanduser("~/Documents/prFBA/mag_pipeline/runs/code_snapshots/prod_gate_2026-12-04/prFBA")
sys.path.insert(0, SNAP)
from mag_pipeline import qc as QC  # noqa: E402


def read_fa(path):
    recs, name, seq = {}, None, []
    with open(path) as fh:
        for line in fh:
            if line.startswith(">"):
                if name:
                    recs[name] = "".join(seq)
                name, seq = line[1:].split()[0], []
            else:
                seq.append(line.strip())
    if name:
        recs[name] = "".join(seq)
    return recs


def orig(name):
    return name.split("|", 1)[1] if "|" in name else name


def short(m):
    return m.split("__", 1)[1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--out")
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--genus-per-mag", type=int, default=1)
    ap.add_argument("--genus-min-bp", type=int, default=50000)
    ap.add_argument("--no-gunc", action="store_true")
    ap.add_argument("--plan-only", action="store_true")
    a = ap.parse_args()
    rd = os.path.abspath(a.run_dir)
    base = a.out or os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", os.path.basename(rd))
    out = os.path.join(base, "merge_qc")
    inp = os.path.join(out, "input")
    os.makedirs(inp, exist_ok=True)
    cl = pd.read_csv(os.path.join(base, "clusters_bucketed.tsv"), sep="\t", dtype={"targets": str})
    qct = pd.read_csv(f"{rd}/pool/cluster_qc.tsv", sep="\t").set_index("cluster")
    pool = json.load(open(f"{rd}/pool/manifest.json"))

    built = cl[(cl.status == "built") & (cl.n_contigs > 0)]
    sets = []   # (genome name, target MAG, [cluster ids], level)
    sp = built[built.bucket == "same_ref_pass"]
    for m, g in sp.groupby("targets"):
        ids = sorted(g.cluster)
        for c in ids:
            sets.append((m, [c], "species"))
        if len(ids) > 1:
            sets.append((m, ids, "species"))
    gu = built[(built.bucket == "genus_unresolved_pass1") & (built.contig_bp >= a.genus_min_bp)]
    for m, g in gu.groupby("targets"):
        for c in g.sort_values("read_pairs", ascending=False).cluster.head(a.genus_per_mag):
            sets.append((m, [int(c)], "genus"))
    # species + genus together where a MAG has both
    for m in sorted(set(sp.targets) & set(gu.targets)):
        ids = sorted(sp[sp.targets == m].cluster) + \
            [int(c) for c in gu[gu.targets == m].sort_values("read_pairs", ascending=False).cluster.head(a.genus_per_mag)]
        sets.append((m, ids, "species+genus"))

    mags = sorted({s[0] for s in sets})
    plan = []
    cache = {}
    for m in mags:
        fa = read_fa(f"{rd}/final/bins/{m}.fa")
        cache[m] = fa
        name = f"{short(m)}__ctrl"
        plan.append(dict(genome=name, mag=m, clusters="", level="control", n_add=0, bp_add=0))
        with open(os.path.join(inp, name + ".fa"), "w") as fh:
            for k, s in fa.items():
                fh.write(f">{k}\n{s}\n")
    for m, ids, level in sets:
        fa = cache[m]
        have = {orig(k) for k in fa}
        add = {}
        for c in ids:
            key = qct.at[c, "genome_key"]
            cf = read_fa(f"{rd}/pool/cluster_bins/{key}.fa")
            assert len(cf) == int(qct.at[c, "n_contigs"]), (key, len(cf))
            add.update(cf)
        overlap = {orig(k) for k in add} & have
        assert not overlap, (m, ids, list(overlap)[:3])
        name = f"{short(m)}__plus_" + "_".join(f"c{c:04d}" for c in ids)
        plan.append(dict(genome=name, mag=m, clusters=";".join(map(str, ids)), level=level, n_add=len(add),
                         bp_add=sum(len(s) for s in add.values())))
        with open(os.path.join(inp, name + ".fa"), "w") as fh:
            for k, s in list(fa.items()) + list(add.items()):
                fh.write(f">{k}\n{s}\n")
    plan = pd.DataFrame(plan)
    plan["bp_mag"] = plan.mag.map({m: sum(len(s) for s in cache[m].values()) for m in mags})
    plan.to_csv(os.path.join(out, "plan.tsv"), sep="\t", index=False)
    print(plan.to_string())
    if a.plan_only:
        return

    # the snapshot's runners (QC.run_checkm2 / run_gunc) refuse to write outside prFBA (common.check_writable), so the
    # same command lines (qc.py, prod_gate_2026-12-04) are run here directly; parsing and the gate are the snapshot's own
    C = QC.C
    rep = os.path.join(out, "checkm2", "out", "quality_report.tsv")
    if not os.path.isfile(rep):
        os.makedirs(os.path.join(out, "checkm2"), exist_ok=True)
        tmp = tempfile.mkdtemp(prefix="mq_", dir="/tmp")
        env = dict(os.environ, TMPDIR=tmp, OMP_NUM_THREADS=str(a.threads), CUDA_VISIBLE_DEVICES="-1",
                   PATH=f"{C.CHECKM2_ENV}/bin:{os.environ['PATH']}")
        try:
            with open(os.path.join(out, "checkm2", "checkm2.log"), "w") as lg:
                subprocess.run(["checkm2", "predict", "--input", inp, "-x", "fa", "--output-directory",
                                os.path.join(out, "checkm2", "out"), "--threads", str(a.threads), "--database_path",
                                C.CHECKM2_DB, "--tmpdir", tmp, "--allmodels", "--force"],
                               stdout=lg, stderr=subprocess.STDOUT, env=env, check=True)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    c2 = QC.parse_checkm2(rep)
    gu_res = {}
    if not a.no_gunc:
        gdir = os.path.join(out, "gunc")
        if not QC._gunc_table(gdir):
            tmp = os.path.join(gdir, "tmp")
            os.makedirs(tmp, exist_ok=True)
            env = dict(os.environ, PATH=f"{C.GUNC_ENV}/bin:{os.environ['PATH']}")
            try:
                with open(os.path.join(gdir, "gunc.log"), "w") as lg:
                    subprocess.run(["gunc", "run", "--input_dir", inp, "--file_suffix", ".fa", "--db_file", C.GUNC_DB,
                                    "--threads", str(a.threads), "--out_dir", gdir, "--temp_dir", tmp,
                                    "--contig_taxonomy_output", "--detailed_output"],
                                   stdout=lg, stderr=subprocess.STDOUT, env=env, check=True)
            finally:
                shutil.rmtree(tmp, ignore_errors=True)
        gu_res = QC.parse_gunc(gdir)

    rows = []
    for r in plan.itertuples():
        c = c2[r.genome]
        g = gu_res.get(r.genome, {})
        rows.append(dict(genome=r.genome, mag=r.mag, level=r.level, clusters=r.clusters, n_add=r.n_add,
                         bp_add=r.bp_add, bp_mag=r.bp_mag, checkm2_model=c["model"],
                         checkm2_completeness=c["completeness"], checkm2_contamination=c["contamination"],
                         checkm2_general_completeness=c["general_completeness"],
                         checkm2_specific_completeness=c["specific_completeness"],
                         gunc_pass=g.get("pass"), gunc_css=g.get("css"), gunc_level=g.get("level")))
    res = pd.DataFrame(rows)
    ctrl = res[res.level == "control"].set_index("mag")
    out_rows = []
    for r in res.to_dict(orient="records"):
        p = ctrl.loc[r["mag"]].to_dict()
        if r["level"] != "control":
            ok, det = QC.gate(p, r)
            r.update(gate_accepted=ok, d_completeness=det.get("d_completeness"),
                     d_contamination=det.get("d_contamination"), d_q=det.get("d_q"), gate_reason=det.get("reason"),
                     improves=bool(ok and (det.get("d_q") or 0) > 0))
        comp, cont = r["checkm2_completeness"], r["checkm2_contamination"]
        r["keep"] = bool(comp >= 50 and cont < 10 and r["gunc_pass"] is not False)
        r["hq"] = bool(comp >= 90 and cont < 5 and r["gunc_pass"] is not False)
        r["pool_completeness"] = pool[r["mag"]]["checkm2_completeness"]
        r["pool_contamination"] = pool[r["mag"]]["checkm2_contamination"]
        r["cluster_alone"] = "; ".join(
            f"c{int(c):04d} {qct.at[int(c), 'checkm2_completeness']}/{qct.at[int(c), 'checkm2_contamination']}"
            for c in str(r["clusters"]).split(";") if c) if r["clusters"] else ""
        out_rows.append(r)
    res = pd.DataFrame(out_rows)
    res.to_csv(os.path.join(out, "merge_qc.tsv"), sep="\t", index=False)
    pd.set_option("display.width", 250)
    print(res[["genome", "level", "n_add", "bp_add", "checkm2_completeness", "checkm2_contamination", "gunc_pass",
               "d_completeness", "d_contamination", "d_q", "gate_accepted", "improves", "keep", "hq",
               "cluster_alone"]].to_string())


if __name__ == "__main__":
    main()
