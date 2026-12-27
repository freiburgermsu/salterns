"""Read-level check that unassembled Methanolobus leaf pairs are reads CoverM already counts (R2_A_D1, 2026-12-04).

Mapping (FM, ~2 min, 8 threads, 0.3 GB):
  minimap2-2.28 -x sr -c --secondary=no -t 8 work/rollout_mags_kept/R1_A_D1__concoct.bin.007.fa \
      ~/Documents/salterns_rollout_local/rollout/reads/R2_A_D1/map_1.fq.gz .../map_2.fq.gz > R2_A_D1.methanolobus_rep.paf
  (the final585 Methanolobus representative alone, so not competitive like CoverM's 585-genome index; same
  thresholds: identity = matches / block >= 0.95, aligned >= 0.75 of the read). Kept as results/*.paf.gz.
Join: pairs (read names) passing either mate vs final.parquet read_ids with a leaf call on any of the 4 Methanolobus MAGs.
Usage: methanolobus_readjoin.py results/R2_A_D1.methanolobus_rep.paf.gz R2_A_D1
"""
import json, os, sys
import pandas as pd, pyarrow.parquet as pq

RUNS = os.path.expanduser("~/Documents/unassembled_nt_lca/salterns/runs")
ML = ["R1_A_D1__concoct.bin.007", "R1_A_D2__concoct.bin.112", "R1_sediment__concoct.bin.101",
      "R2_sediment__concoct.bin.079"]
paf, S = sys.argv[1], sys.argv[2]
p = pd.read_csv(paf, sep="\t", header=None, usecols=range(12))
p.columns = ["q", "qlen", "qs", "qe", "st", "t", "tlen", "ts", "te", "match", "blen", "mapq"]
M = set(p[(p.match / p.blen >= 0.95) & ((p.qe - p.qs) / p.qlen >= 0.75)].q)
f = pq.read_table(f"{RUNS}/{S}/{S}.final.parquet", columns=["read_id", "final_tier", "best_gid", "depth"]).to_pandas()
L = set()
for ti, t in enumerate(["own", "dataset"]):
    g = json.load(open(f"{RUNS}/{S}/{S}.{t}.calls.meta.json"))["genomes"]
    L |= set(f[(f.final_tier == ti) & (f.depth == 7) & f.best_gid.isin([g.index(x) for x in ML if x in g])].read_id)
U = set(f.read_id)
res = {"sample": S, "pairs_on_rep_95_75": len(M), "gpu_leaf_pairs": len(L), "leaf_in_rep_set": len(L & M),
       "leaf_in_rep_share": len(L & M) / len(L), "rep_pairs_unassembled": len(M & U),
       "rep_pairs_unassembled_share": len(M & U) / len(M), "rep_unassembled_not_leaf": len((M & U) - L)}
print(json.dumps(res, indent=1))
json.dump(res, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "results", f"methanolobus_readjoin_{S}.json"), "w"), indent=1)
