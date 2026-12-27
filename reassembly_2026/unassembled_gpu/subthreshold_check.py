"""What does a 'subthreshold' U pair align with? (2026-12-04)

calls.parquet records no block or identity for subthreshold pairs, so take a random 200,000 of one sample's
subthreshold pairs and look up their stored mapping rows (<S>.dataset.mappings.parquet keeps every candidate of
>= 50 columns plus each mate's best, however short). Reports the longest stored alignment per pair.
Usage: subthreshold_check.py SAMPLE  -> results/subthreshold_<SAMPLE>.json   (~10 s, < 1 GB)
"""
import json, os, sys
import numpy as np, pandas as pd, pyarrow.parquet as pq

RUNS = os.path.expanduser("~/Documents/unassembled_nt_lca/salterns/runs")
S = sys.argv[1]
R = json.load(open(f"{RUNS}/{S}/{S}.dataset.calls.meta.json"))["reasons"]
c = pq.read_table(f"{RUNS}/{S}/{S}.dataset.calls.parquet", columns=["read_ordinal", "reason"]).to_pandas()
sub = c[c.reason == R.index("subthreshold")].read_ordinal.values
samp = set(np.random.default_rng(1).choice(sub, min(200_000, len(sub)), replace=False).tolist())
pf = pq.ParquetFile(f"{RUNS}/{S}/{S}.dataset.mappings.parquet")
m = pd.concat(t[t.read_ordinal.isin(samp)] for t in (pf.read_row_group(i, columns=["read_ordinal", "columns", "matches"])
                                                     .to_pandas() for i in range(pf.num_row_groups)))
m["ident"] = m.matches / m["columns"]
g = m.sort_values(["read_ordinal", "columns"], ascending=[True, False]).groupby("read_ordinal").head(1)
res = {"sample": S, "subthreshold_pairs": int(len(sub)), "sampled": len(samp), "with_stored_row": int(len(g)),
       "longest_columns_q10_q50_q90": [float(x) for x in g["columns"].quantile([.1, .5, .9])],
       "share_longest_ge50": round(float((g["columns"] >= 50).mean()), 3),
       "share_longest_ge100": round(float((g["columns"] >= 100).mean()), 3),
       "seed_k": 19}
print(json.dumps(res, indent=1))
json.dump(res, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "results", f"subthreshold_{S}.json"), "w"), indent=1)
