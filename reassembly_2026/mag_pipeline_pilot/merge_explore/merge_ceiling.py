#!/usr/bin/env python
"""Merge ceiling: how much of step 8's clustered read pairs (and pool contigs) could the quality-passing MAGs absorb
if quality-failing cluster genomes were merged into, or their abundance credited to, taxonomically matching MAGs.

Andrew asked (2026-12-06, ~10:40 AM CST): would merging below-threshold cluster genomes into a taxonomically identical
quality-passing MAG improve MAG quality (their contigs/reads joining the MAG), or should their abundance simply be added
to that MAG, or, where several passing MAGs share the cluster's clade, be spread across them; the goal being to capture
as much of the unassembled/unbinned sequence as possible in the passing MAGs.

This is phase 1 (no CheckM2): a bucket table that bounds every option, from the run's own tables, read-only.

Taxonomy
* Cluster: the GTDB r226 lineages of its references (built clusters: built_refs; too-small clusters: top_gids), via
  prFBA reference_maps/gtdb_r226_acc_to_bvbrc.tsv.gz; the label is the deepest rank where all mapped references
  agree, CAPPED at the cluster's own tier (a genus-tier cluster is never matched at species level).
* MAG: GTDB-Tk (r232; rollout_final/gtdbtk) and the GTDB r226 lineage of the MAG's own reference(s) (plan.json
  per_mag own_refs). A rank matches if either source's name matches (r232 vs r226 renames); concordance is reported.
* MAG references: plan.json groups (the step-6 reference groups; own_decoy references excluded).
* Passing MAGs = the pool's MAG entries (final KEEP: CheckM2 >= 50 / < 10, GUNC pass). Failing = the run's other MAGs.

Buckets (one per cluster, first that applies)
  pooled                      the cluster genome itself passed (decision 8)
  same_ref_pass               species tier, built on a passing MAG's own reference
  same_species_pass           species tier, same GTDB species as a passing MAG (other reference)
  species_fail_only           species tier, same reference or species as a failing MAG only
  genus_unresolved_pass1/N    species unresolved (genus tier or references disagree), genus of 1 / >= 2 passing MAGs
  genus_other_species_pass    species resolved and different from every passing MAG, same genus as one or more
  family_pass1/N              family of 1 / >= 2 passing MAGs, genus not
  no_pass_in_family           family known, no passing MAG in it
  unknown                     no reference maps to GTDB, or not resolved to family

Counts are step 8's subsample (clusters/work/pool.json: n_read_pairs of n_pool_before_cap); scaled = x pool/subsample.

  ~/Documents/py_venv/bin/python merge_ceiling.py --run-dir RUN [--out DIR]
"""
import argparse, collections, gzip, json, os, sys

import numpy as np
import pandas as pd

PRFBA = os.path.expanduser("~/Documents/prFBA")
GTDB_MAP = f"{PRFBA}/reference_maps/gtdb_r226_acc_to_bvbrc.tsv.gz"
GTDB_TAX = [f"{PRFBA}/skani_db/gtdb_r226/bac120_taxonomy_r226.tsv.gz", f"{PRFBA}/skani_db/gtdb_r226/ar53_taxonomy_r226.tsv.gz"]
GTDBTK = [os.path.expanduser(f"~/Documents/salterns/reassembly_2026/rollout_final/gtdbtk/gtdbtk.{d}.summary.tsv")
          for d in ("bac120", "ar53")]
RANKS = ["domain", "phylum", "class", "order", "family", "genus", "species"]
TIER_CAP = {"species": 6, "genus": 5, "family": 4}   # deepest rank index a cluster of this tier may be matched at
BUCKETS = ["pooled", "same_ref_pass", "same_species_pass", "species_fail_only", "genus_unresolved_pass1",
           "genus_unresolved_passN", "genus_other_species_pass", "family_pass1", "family_passN", "no_pass_in_family",
           "unknown"]


def parse_lineage(s):
    parts = [p.split("__", 1)[1] if "__" in p else "" for p in str(s).split(";")]
    parts = (parts + [""] * 7)[:7]
    return tuple(p if p else None for p in parts)


def load_gtdb():
    tax = {}
    for f in GTDB_TAX:
        with gzip.open(f, "rt") as fh:
            for line in fh:
                acc, lin = line.rstrip("\n").split("\t")
                tax[acc[3:]] = parse_lineage(lin)          # strip RS_/GB_
    m = pd.read_csv(GTDB_MAP, sep="\t", usecols=["gtdb_accession", "bvbrc_genome_id", "match_type"], dtype=str)
    m = m.dropna(subset=["bvbrc_genome_id"])
    m["exact"] = (m.match_type == "exact").astype(int)
    m = m.sort_values("exact", ascending=False)
    bv = {}
    conflicts = 0
    for gid, grp in m.groupby("bvbrc_genome_id", sort=False):
        lins = {tax.get(a) for a in grp.gtdb_accession if a in tax}
        lins.discard(None)
        if not lins:
            continue
        if len(lins) > 1:
            conflicts += 1
            lins = {lca(list(lins))}
        bv[gid] = lins.pop()
    return bv, conflicts


def lca(lins):
    out = []
    for i in range(7):
        names = {l[i] for l in lins}
        if len(names) == 1 and None not in names:
            out.append(names.pop())
        else:
            break
    return tuple(out + [None] * (7 - len(out)))


def depth_of(lin):
    return max([i for i, n in enumerate(lin) if n] or [-1])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--out")
    ap.add_argument("--read-len-pair", type=int, default=300, help="bp per pair, for depth -> pairs (2 x 150)")
    a = ap.parse_args()
    rd = os.path.abspath(a.run_dir)
    out = a.out or os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", os.path.basename(rd))
    os.makedirs(out, exist_ok=True)
    run = json.load(open(f"{rd}/run.json"))
    sample = run.get("sample") or run["inputs"]["sample"]

    bv, n_conflict = load_gtdb()
    plan = json.load(open(f"{rd}/recruit/plan.json"))
    pool = json.load(open(f"{rd}/pool/manifest.json"))
    pooljs = json.load(open(f"{rd}/clusters/work/pool.json"))
    n_sub, n_pool = int(pooljs["n_read_pairs"]), int(pooljs["reads"]["n_pool_before_cap"])
    scale = n_pool / n_sub

    # ---- MAGs: passing (pool) vs failing, with both taxonomy sources
    passing = [k for k, v in pool.items() if k != "_meta" and v.get("source") == "mag"]
    pooled_clusters = [k for k, v in pool.items() if k != "_meta" and v.get("source") == "cluster_genome"]
    all_mags = list(plan["per_mag"])
    failing = [m for m in all_mags if m not in passing]
    gtk = {}
    for f in GTDBTK:
        if os.path.isfile(f):
            t = pd.read_csv(f, sep="\t", usecols=["user_genome", "classification"])
            for g, c in zip(t.user_genome, t.classification):
                if str(c).startswith("d__"):
                    gtk[g] = parse_lineage(c)
    # a MAG's references = the step-6 reference groups (plan.json groups: gid -> MAG), as the pipeline's
    # on_mag_reference uses; own references classed own_decoy (identity conflict) are not the MAG's taxon evidence
    grp = collections.defaultdict(list)
    for gid, m in plan["groups"].items():
        grp[m].append(gid)
    mags = {}
    for m in all_mags:
        refs = sorted(grp.get(m, []))
        ref_lins = [bv[r] for r in refs if r in bv]
        mags[m] = dict(passing=m in passing, refs=refs, gtdbtk=gtk.get(m), ref_lin=lca(ref_lins) if ref_lins else None,
                       n_refs_unmapped=sum(r not in bv for r in refs))
    def names(m, i):
        s = set()
        for src in ("gtdbtk", "ref_lin"):
            l = mags[m][src]
            if l and l[i]:
                s.add(l[i])
        return s
    concord = []
    for m, d in mags.items():
        g1 = d["gtdbtk"][5] if d["gtdbtk"] else None
        g2 = d["ref_lin"][5] if d["ref_lin"] else None
        s1 = d["gtdbtk"][6] if d["gtdbtk"] else None
        s2 = d["ref_lin"][6] if d["ref_lin"] else None
        concord.append(dict(mag=m, passing=d["passing"], refs=";".join(d["refs"]), n_refs_unmapped=d["n_refs_unmapped"],
                            gtdbtk_r232_family=d["gtdbtk"][4] if d["gtdbtk"] else None,
                            gtdbtk_r232_genus=g1, gtdbtk_r232_species=s1,
                            ref_r226_family=d["ref_lin"][4] if d["ref_lin"] else None, ref_r226_genus=g2,
                            ref_r226_species=s2,
                            genus_agree=(None if not (g1 and g2) else g1 == g2),
                            species_agree=(None if not (s1 and s2) else s1 == s2)))
    concord = pd.DataFrame(concord)
    concord.to_csv(f"{out}/mag_taxonomy.tsv", sep="\t", index=False)
    pass_refs = {r: m for m in passing for r in mags[m]["refs"]}
    fail_refs = {r: m for m in failing for r in mags[m]["refs"]}

    # ---- clusters
    ct = pd.read_csv(f"{rd}/clusters/clusters.tsv", sep="\t", dtype={"top_gids": str})
    qc = pd.read_csv(f"{rd}/pool/cluster_qc.tsv", sep="\t", dtype={"built_refs": str, "on_mag_reference": str})
    qc = qc.set_index("cluster")
    fc = pd.read_parquet(f"{rd}/clusters/fragment_clusters.parquet")
    fc = fc[fc.status == "clustered"].copy()
    fc["cluster"] = fc.cluster.astype(int)
    rp = fc[fc.kind == "read_pair"].groupby("cluster").size()
    cg = fc[fc.kind == "contig"].groupby("cluster").agg(n_contigs=("length", "size"), contig_bp=("length", "sum"))

    rows = []
    for r in ct.itertuples():
        c = int(r.cluster)
        built = r.status == "built"
        if built and c in qc.index and isinstance(qc.at[c, "built_refs"], str):
            refs = qc.at[c, "built_refs"].replace(",", ";").split(";")
        else:
            refs = str(r.top_gids).split(";") if isinstance(r.top_gids, str) else []
        refs = [x for x in refs if x]
        lins = [bv[x] for x in refs if x in bv]
        lin = lca(lins) if lins else tuple([None] * 7)
        cap = TIER_CAP.get(r.tier, 3)
        lin = tuple(n if i <= cap else None for i, n in enumerate(lin))
        dep = depth_of(lin)
        outcome = qc.at[c, "outcome"] if (built and c in qc.index) else "TOO_SMALL"
        sp_res = dep >= 6
        rp_ = set(refs) & set(pass_refs)
        rf_ = set(refs) & set(fail_refs)
        sp_pass = [m for m in passing if sp_res and lin[6] in names(m, 6)]
        sp_fail = [m for m in failing if sp_res and lin[6] in names(m, 6)]
        gen_pass = [m for m in passing if dep >= 5 and lin[5] in names(m, 5)]
        fam_pass = [m for m in passing if dep >= 4 and lin[4] in names(m, 4)]
        target = []
        if outcome.startswith("POOLED"):
            b = "pooled"
        elif r.tier == "species" and rp_:
            b, target = "same_ref_pass", sorted({pass_refs[x] for x in rp_})
        elif sp_pass:
            b, target = "same_species_pass", sp_pass
        elif r.tier == "species" and (rf_ or sp_fail):
            b, target = "species_fail_only", sorted({fail_refs[x] for x in rf_} | set(sp_fail))
        elif gen_pass and not sp_res:
            b, target = ("genus_unresolved_pass1" if len(gen_pass) == 1 else "genus_unresolved_passN"), gen_pass
        elif gen_pass:
            b, target = "genus_other_species_pass", gen_pass
        elif fam_pass:
            b, target = ("family_pass1" if len(fam_pass) == 1 else "family_passN"), fam_pass
        elif dep >= 4:
            b = "no_pass_in_family"
        else:
            b = "unknown"
        rows.append(dict(cluster=c, status=r.status, tier=r.tier, outcome=outcome, bucket=b,
                         targets=";".join(target), n_targets=len(target),
                         refs=";".join(refs), n_refs=len(refs), n_refs_mapped=len(lins),
                         shares_ref_with_pass=";".join(sorted({pass_refs[x] for x in rp_})),
                         shares_ref_with_fail=";".join(sorted({fail_refs[x] for x in rf_})),
                         **{f"c_{RANKS[i]}": lin[i] for i in range(4, 7)}, label_rank=RANKS[dep] if dep >= 0 else None,
                         read_pairs=int(rp.get(c, 0)),
                         n_contigs=int(cg.n_contigs.get(c, 0)), contig_bp=int(cg.contig_bp.get(c, 0))))
    cl = pd.DataFrame(rows)
    cl.to_csv(f"{out}/clusters_bucketed.tsv", sep="\t", index=False)

    # checks: every clustered pair is in exactly one cluster row; the 72 on-MAG-reference built clusters
    tot_pairs = int(cl.read_pairs.sum())
    assert tot_pairs == int((fc.kind == "read_pair").sum()), (tot_pairs, int((fc.kind == "read_pair").sum()))
    assert int(cl.n_contigs.sum()) == int((fc.kind == "contig").sum())
    on_ref = int(cl[(cl.status == "built") & ((cl.shares_ref_with_pass != "") | (cl.shares_ref_with_fail != ""))].shape[0])
    qc_on_ref = int(qc.on_mag_reference.notna().sum())
    onr = cl[(cl.status == "built") & ((cl.shares_ref_with_pass != "") | (cl.shares_ref_with_fail != ""))]
    on_ref_by_bucket = onr.groupby(["bucket", "tier"]).agg(clusters=("cluster", "size"),
                                                           pairs=("read_pairs", "sum")).reset_index().to_dict(orient="records")

    # ---- bucket table
    bt = (cl.groupby("bucket").agg(clusters=("cluster", "size"), read_pairs=("read_pairs", "sum"),
                                   contigs=("n_contigs", "sum"), contig_bp=("contig_bp", "sum"))
          .reindex(BUCKETS).fillna(0).astype(int))
    bt["pairs_pct_of_clustered"] = 100 * bt.read_pairs / tot_pairs
    bt["pairs_scaled"] = (bt.read_pairs * scale).round().astype(int)
    by_out = cl.pivot_table(index="bucket", columns="outcome", values="read_pairs", aggfunc="sum", fill_value=0) \
        .reindex(BUCKETS).fillna(0).astype(int)
    by_tier = cl.pivot_table(index="bucket", columns="tier", values="cluster", aggfunc="size", fill_value=0) \
        .reindex(BUCKETS).fillna(0).astype(int)
    bt.join(by_out, rsuffix="_o").to_csv(f"{out}/buckets.tsv", sep="\t")

    # ---- step-6 fate of the clustered pairs per bucket (which threshold kept them out of the MAGs)
    ra = pd.read_parquet(f"{rd}/recruit/read_assignments.parquet", columns=["read_ordinal", "mag", "identity", "status"])
    rpf = fc[fc.kind == "read_pair"][["fragment", "cluster"]].copy()
    rpf["read_ordinal"] = rpf.fragment.str.rsplit("|", n=1).str[1].astype(np.int64)
    rpf = rpf.merge(ra, on="read_ordinal", how="left").merge(cl[["cluster", "bucket", "targets"]], on="cluster")
    assert len(rpf) == tot_pairs
    rpf["status"] = rpf.status.fillna("NOT_IN_TABLE")
    s6 = rpf.pivot_table(index="bucket", columns="status", values="read_ordinal", aggfunc="size", fill_value=0) \
        .reindex(BUCKETS).fillna(0).astype(int)
    s6.to_csv(f"{out}/bucket_step6_status.tsv", sep="\t")
    # pairs whose step-6 best MAG IS the bucket's target (step 6 saw them as that MAG, below its identity cut)
    def own_best(row):
        return isinstance(row.mag, str) and row.mag in str(row.targets).split(";")
    tgt = rpf[rpf.bucket.isin(["same_ref_pass", "same_species_pass"])].copy()
    tgt["best_is_target"] = [own_best(x) for x in tgt.itertuples()]
    ident = tgt[tgt.best_is_target].identity.describe(percentiles=[.05, .25, .5, .75, .95]).round(4).to_dict()

    # ---- per passing MAG: current pairs (binned, from depth; + recruited) and what each option would add
    dep = pd.read_csv(run["inputs"]["depth_table"], sep="\t", usecols=["contigName", "contigLen", f"{sample}.bam"])
    dep["pairs_est"] = dep[f"{sample}.bam"] * dep.contigLen / a.read_len_pair
    dep = dep.set_index("contigName").pairs_est
    mem = pd.read_csv(f"{rd}/final/membership.tsv", sep="\t")
    mem["pairs_est"] = mem.original_contig.map(dep)
    binned_est = mem.groupby("mag").pairs_est.sum()
    rf = json.load(open(os.path.expanduser(f"{PRFBA}/mag_pipeline/analysis/read_flow/read_flow.json")))
    same_run = os.path.abspath(rf.get("run_dir", "")) == rd
    totals = rf["totals"] if same_run else None
    s = json.load(open(f"{rd}/recruit/summary.json"))
    recruited = s["reads"]["recruited_by_mag"]
    # depth calibration: all binned contigs of the run vs read_flow's binned pairs
    all_binned_est = float(dep.reindex(pd.read_csv(run["inputs"]["contig2bin"], sep="\t", header=None)[0]).sum())

    # depth -> pairs underestimates (edges, identity filter of jgi_summarize): calibrate on all DAS Tool bins
    calib = (totals["binned"] / all_binned_est) if (totals and all_binned_est) else 1.0
    binned_est = binned_est * calib
    proj = []
    cur = {m: float(binned_est.get(m, 0)) + recruited.get(m, 0) for m in passing}
    for m in passing:
        add_sp = 0.0
        for x in cl[cl.bucket.isin(["same_ref_pass", "same_species_pass"])].itertuples():
            t = x.targets.split(";")
            if m in t:
                add_sp += x.read_pairs / len(t)
        add_g_even = add_g_prop = 0.0
        for x in cl[cl.bucket.isin(["genus_unresolved_pass1", "genus_unresolved_passN"])].itertuples():
            t = x.targets.split(";")
            if m in t:
                add_g_even += x.read_pairs / len(t)
                w = sum(cur[y] for y in t)
                add_g_prop += x.read_pairs * (cur[m] / w if w else 1 / len(t))
        proj.append(dict(mag=m, hq=pool[m]["hq"], compl=pool[m]["checkm2_completeness"],
                         contam=pool[m]["checkm2_contamination"], has_reference=bool(mags[m]["refs"]),
                         binned_pairs_est=round(float(binned_est.get(m, 0))), recruited_pairs=recruited.get(m, 0),
                         add_species_scaled=round(add_sp * scale), add_genus_even_scaled=round(add_g_even * scale),
                         add_genus_prop_scaled=round(add_g_prop * scale)))
    proj = pd.DataFrame(proj)
    proj["current"] = proj.binned_pairs_est + proj.recruited_pairs
    for k in ("add_species_scaled", "add_genus_even_scaled", "add_genus_prop_scaled"):
        proj[k.replace("add_", "gain_pct_").replace("_scaled", "")] = (100 * proj[k] / proj.current).round(1)
    proj.to_csv(f"{out}/mag_projection.tsv", sep="\t", index=False)

    # ---- contig candidates for the quality test (phase 2): contigs of same_ref/same_species clusters, per target MAG
    ca = pd.read_csv(f"{rd}/recruit/contig_assignments.tsv", sep="\t")
    cc = fc[fc.kind == "contig"][["fragment", "cluster", "length"]].merge(
        cl[["cluster", "bucket", "targets", "tier", "outcome"]], on="cluster")
    cc = cc[cc.bucket.isin(["same_ref_pass", "same_species_pass"])].merge(
        ca[["contig", "mag", "identity", "aln_frac", "status", "reason"]], left_on="fragment", right_on="contig", how="left")
    cc.drop(columns=["contig"]).to_csv(f"{out}/contig_candidates.tsv", sep="\t", index=False)
    cand = cc.groupby("targets").agg(contigs=("fragment", "size"), bp=("length", "sum"),
                                     clusters=("cluster", "nunique")).reset_index()
    cand_status = cc.pivot_table(index="targets", columns="status", values="fragment", aggfunc="size", fill_value=0)

    res = dict(
        run_dir=rd, sample=sample, refine_rule=json.load(open(f"{rd}/refine_state.json")).get("rule")
        if os.path.isfile(f"{rd}/refine_state.json") else None,
        subsample_pairs=n_sub, pool_pairs=n_pool, scale=round(scale, 4),
        total_pairs=(totals or {}).get("pairs"), pairs_in_mags=((totals or {}).get("binned", 0) +
                                                                 sum(recruited.values())) if totals else None,
        clustered_pairs=tot_pairs, clustered_pairs_scaled=round(tot_pairs * scale),
        passing_mags=passing, pooled_clusters=pooled_clusters, failing_mags=len(failing),
        gtdb_map=dict(bvbrc_ids=len(bv), multi_lineage_ids=n_conflict),
        cluster_refs=dict(n=int(cl.n_refs.sum()), mapped=int(cl.n_refs_mapped.sum()),
                          clusters_no_mapped_ref=int((cl.n_refs_mapped == 0).sum())),
        on_mag_reference_built=dict(this_script=on_ref, cluster_qc=qc_on_ref),
        buckets=bt.reset_index().to_dict(orient="records"), bucket_tiers=by_tier.reset_index().to_dict(orient="records"),
        bucket_outcome_pairs=by_out.reset_index().to_dict(orient="records"),
        identity_of_target_best_pairs=ident,
        n_target_pairs=int(len(tgt)), n_target_pairs_best_is_target=int(tgt.best_is_target.sum()),
        depth_calibration=dict(binned_pairs_est_all_bins=round(all_binned_est),
                               read_flow_binned=(totals or {}).get("binned"), factor=round(calib, 4)),
        on_mag_reference_by_bucket=on_ref_by_bucket,
        contig_candidates=cand.to_dict(orient="records"),
        contig_candidate_status=cand_status.reset_index().to_dict(orient="records"),
    )
    json.dump(res, open(f"{out}/ceiling.json", "w"), indent=1, default=str)

    pd.set_option("display.width", 250)
    print(f"{sample}: {tot_pairs:,} clustered pairs of a {n_sub:,} subsample of {n_pool:,} (x{scale:.3f})")
    print(f"GTDB map: {len(bv):,} BV-BRC ids; cluster refs mapped {res['cluster_refs']}")
    print(f"on-MAG-reference built clusters: script {on_ref}, cluster_qc {qc_on_ref}")
    print(pd.DataFrame(on_ref_by_bucket).to_string())
    print(bt.to_string())
    print(by_out.to_string())
    print(by_tier.to_string())
    print(s6.to_string())
    print("pairs in same_ref/same_species buckets:", len(tgt), "best MAG at step 6 = target:", int(tgt.best_is_target.sum()),
          "identity:", ident)
    print(concord.to_string())
    print(proj.to_string())
    print(cand.to_string()); print(cand_status.to_string())
    print("depth calibration:", res["depth_calibration"])


if __name__ == "__main__":
    main()
