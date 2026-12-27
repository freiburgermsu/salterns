"""What prFBA mag_pipeline steps 1-6 (contig audit and recruitment) did to the bins of its pilot sample.

Pilot: R2A_B_H2O (an R2A water), its 28 DAS Tool bins of the 2026 rollout; 11 of them are KEEP MAGs of the
salterns 1,455-MAG set. Reads the pilot run's own tables (read-only) and writes results/pilot_audit_impact.json.

* Steps 1-5 (refine): final/refine_summary.tsv (CheckM2 under the iteration-0 model on both sides),
  final/removed_contigs.tsv, final/unapplied_removals.tsv.
* Step 6 (recruit + recruit-qc gate): recruit/summary.json, recruit/qc/before_after.tsv.
* Salterns membership: the GPU campaign's dataset-tier genome table (the 1,455 MAGs).
* Bins that become KEEP only in the pilot are compared with all 1,455 salterns MAGs by skani dist
  (results/rescued_vs_salterns.skani.tsv) to see whether they are new species to the set.

Run: ~/Documents/py_venv/bin/python reassembly_2026/mag_pipeline_pilot/pilot_audit_impact.py
"""
import csv
import json
import os
import subprocess
from statistics import median

RUN = os.path.expanduser("~/Documents/prFBA/mag_pipeline/runs/R2A_B_H2O.v2")
GENOMES = os.path.expanduser("~/Documents/unassembled_nt_lca/salterns/db_dataset/genomes.tsv")
SKANI = os.path.expanduser("~/Documents/prFBA/bin/skani")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")


def tsv(path):
    return list(csv.DictReader(open(path), delimiter="\t"))


def short(mag):
    return mag.split("__", 1)[1]


def main():
    os.makedirs(OUT, exist_ok=True)
    rs = {r["mag"]: r for r in tsv(f"{RUN}/final/refine_summary.tsv")}
    ba = {r["mag"]: r for r in tsv(f"{RUN}/recruit/qc/before_after.tsv")}
    removed = tsv(f"{RUN}/final/removed_contigs.tsv")
    unapplied = tsv(f"{RUN}/final/unapplied_removals.tsv")
    salterns = {r["genome"] for r in tsv(GENOMES) if r["kind"] == "mag"}
    assert len(salterns) == 1455, len(salterns)
    sample = json.load(open(f"{RUN}/run.json"))["sample"]

    # ---- steps 1-5: contig audit (refine)
    changed = [m for m, r in rs.items() if int(r["n_removed"]) > 0]
    assert sum(int(rs[m]["n_removed"]) for m in rs) == len(removed)
    f = lambda r, k: float(r[k])  # noqa: E731
    d_comp = [f(rs[m], "checkm2_completeness_final") - f(rs[m], "checkm2_completeness_0") for m in changed]
    d_cont = [f(rs[m], "checkm2_contamination_final") - f(rs[m], "checkm2_contamination_0") for m in changed]
    d_q = [dc - 5 * dk for dc, dk in zip(d_comp, d_cont)]
    refine = {
        "bins": len(rs), "bins_changed": len(changed),
        "contigs_removed": len(removed), "bp_removed": sum(int(x["length"]) for x in removed),
        "rules": sorted({x["rule"] for x in removed}), "decisions": sorted({x["decision"] for x in removed}),
        "flagged_kept": len(unapplied),
        "median_d_completeness": round(median(d_comp), 2), "median_d_contamination": round(median(d_cont), 2),
        "median_d_q": round(median(d_q), 2),
        "n_completeness_drop_gt2": sum(d < -2 for d in d_comp),
        "worst_completeness": min(((round(f(rs[m], "checkm2_completeness_0"), 1),
                                    round(f(rs[m], "checkm2_completeness_final"), 1), short(m)) for m in changed),
                                  key=lambda t: t[1] - t[0]),
        "keep": [sum(int(r["keep_0"]) for r in rs.values()), sum(int(r["keep_final"]) for r in rs.values())],
        "hq": [sum(int(r["hq_0"]) for r in rs.values()), sum(int(r["hq_final"]) for r in rs.values())],
    }

    # ---- step 6: recruitment of unbinned contigs, then the recruit-qc gate
    offered = [m for m, r in ba.items() if int(r["n_recruited"]) > 0]
    acc = [m for m in offered if ba[m]["gate_pass"] == "1"]
    rev = [m for m in offered if ba[m]["gate_pass"] != "1"]
    s = lambda ms, k: sum(int(ba[m][k]) for m in ms)  # noqa: E731

    def after(m, k):                                   # the version that stands after the gate
        r = ba.get(m)
        if r and r["gate_pass"] == "1":
            return float(r[f"{k}_after"])
        return float(rs[m][f"checkm2_{k}_final"])

    def flag_after(m, k):
        r = ba.get(m)
        if r and r["gate_pass"] == "1":
            return int(r[f"{k}_after"])
        return int(rs[m][f"{k}_final"])

    recruit = {
        "bins_offered": len(offered), "contigs_offered": s(offered, "n_recruited"),
        "bp_offered": s(offered, "bp_recruited"),
        "bins_accepted": len(acc), "contigs_accepted": s(acc, "n_recruited"), "bp_accepted": s(acc, "bp_recruited"),
        "bins_reverted": len(rev), "contigs_reverted": s(rev, "n_recruited"), "bp_reverted": s(rev, "bp_recruited"),
        "reverted_d_contamination": sorted(round(float(ba[m]["d_contamination"]), 2) for m in rev),
        "keep": [refine["keep"][1], sum(flag_after(m, "keep") for m in rs)],
        "hq": [refine["hq"][1], sum(flag_after(m, "hq") for m in rs)],
    }

    # ---- per bin, original -> after refine -> after the recruit gate (CheckM2 model as each step reports it)
    per = []
    for m, r in rs.items():
        b = ba.get(m)
        per.append({
            "bin": short(m), "in_salterns": m in salterns, "status": r["status"],
            "bp_0": int(r["bp_0"]), "contigs_removed": int(r["n_removed"]), "bp_removed": int(r["bp_removed"]),
            "completeness": [round(f(r, "checkm2_completeness_0"), 2), round(f(r, "checkm2_completeness_final"), 2),
                             round(after(m, "completeness"), 2)],
            "contamination": [round(f(r, "checkm2_contamination_0"), 2), round(f(r, "checkm2_contamination_final"), 2),
                              round(after(m, "contamination"), 2)],
            "recruited": int(b["n_recruited"]) if b else 0, "recruited_bp": int(b["bp_recruited"]) if b else 0,
            "recruit_gate": (b["gate_reason"] or None) if b else "not a target",
            "keep": [int(r["keep_0"]), int(r["keep_final"]), flag_after(m, "keep")],
            "hq": [int(r["hq_0"]), int(r["hq_final"]), flag_after(m, "hq")],
        })
    sal = [p for p in per if p["in_salterns"]]
    assert all(p["keep"][0] for p in sal) and len(sal) == refine["keep"][0], "salterns MAGs = the KEEP bins at start"

    def moved(p):                                     # more than CheckM2's ~2-point error on either axis
        return abs(p["completeness"][2] - p["completeness"][0]) > 2 or abs(p["contamination"][2] - p["contamination"][0]) > 2

    rescued = [p for p in per if not p["in_salterns"] and p["keep"][2]]
    still_dirty = sorted(((p["bin"], p["contamination"][2]) for p in per if p["contamination"][2] >= 10),
                         key=lambda t: -t[1])

    # ---- are the rescued bins new species to the salterns set? (skani dist against all 1,455 MAGs)
    sk = f"{OUT}/rescued_vs_salterns.skani.tsv"
    paths = [f"{RUN}/recruit/bins_gated/{sample}__{p['bin']}.fa" for p in rescued]
    refs = [r["path"] for r in tsv(GENOMES) if r["kind"] == "mag"]
    with open(f"{OUT}/salterns_1455_paths.txt", "w") as fh:
        fh.write("\n".join(refs) + "\n")
    with open(f"{OUT}/rescued_paths.txt", "w") as fh:
        fh.write("\n".join(paths) + "\n")
    subprocess.run(["nice", SKANI, "dist", "-t", "8", "--ql", f"{OUT}/rescued_paths.txt",
                    "--rl", f"{OUT}/salterns_1455_paths.txt", "-o", sk], check=True, stderr=subprocess.DEVNULL)
    best = {}
    for r in tsv(sk):
        q = os.path.basename(r["Query_file"])[: -len(".fa")].split("__", 1)[1]
        if q not in best or float(r["ANI"]) > float(best[q]["ANI"]):
            best[q] = r
    for p in rescued:
        r = best.get(p["bin"])
        p["nearest_salterns"] = None if r is None else {
            "mag": os.path.basename(r["Ref_file"])[: -len(".fa")], "ani": float(r["ANI"]),
            "af_query": float(r["Align_fraction_query"]), "af_ref": float(r["Align_fraction_ref"])}
        p["new_species"] = r is None or float(r["ANI"]) < 95.0

    # why contigs were removed (DESIGN.md competitive rule): no alignment to the bin's own reference but one to
    # another genome / aligned to its own but matched better by another / bin with no own reference
    refine["reasons"] = {"no_own_alignment": sum(x["reason"].startswith("no own alignment") for x in removed),
                         "beats_own": sum(" beats own by " in x["reason"] for x in removed),
                         "no_own_reference": sum(x["reason"].startswith("no own reference") for x in removed)}
    assert sum(refine["reasons"].values()) == len(removed)
    sal_acc = [p for p in sal if p["recruited"] and p["recruit_gate"] == "accepted"]
    res = {"sample": sample, "run": RUN, "refine": refine, "recruit": recruit,
           "salterns": {"n": len(sal), "n_set": len(salterns), "moved_gt2": [p["bin"] for p in sal if moved(p)],
                        "contigs_removed": sum(p["contigs_removed"] for p in sal),
                        "bp_removed": sum(p["bp_removed"] for p in sal),
                        "bins_pruned": sum(p["contigs_removed"] > 0 for p in sal),
                        "contigs_recruited": sum(p["recruited"] for p in sal_acc),
                        "bp_recruited": sum(p["recruited_bp"] for p in sal_acc),
                        "max_contamination_0": max(p["contamination"][0] for p in sal),
                        "hq_gained": [p["bin"] for p in sal if p["hq"][2] > p["hq"][0]],
                        "recruits_accepted": [p["bin"] for p in sal if p["recruited"] and p["recruit_gate"] == "accepted"],
                        "recruits_reverted": [p["bin"] for p in sal if p["recruited"] and p["recruit_gate"] not in (None, "accepted")]},
           "rescued": [{k: p[k] for k in ("bin", "completeness", "contamination", "keep", "hq", "nearest_salterns",
                                          "new_species")} for p in rescued],
           "still_contaminated_ge10": still_dirty, "per_bin": per}
    json.dump(res, open(f"{OUT}/pilot_audit_impact.json", "w"), indent=1)
    print(json.dumps({k: res[k] for k in ("refine", "recruit", "salterns", "rescued", "still_contaminated_ge10")},
                     indent=1))


if __name__ == "__main__":
    main()
