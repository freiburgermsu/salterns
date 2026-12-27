"""Where on the Methanolobus genomes do a sample's Methanolobus leaf pairs land? (positional artefact test, 2026-12-04)

For each unassembled pair with a leaf call on a Methanolobus MAG (final.parquet), take the stored mapping row of its best
mate on that genome (<S>.<tier>.mappings.parquet: score == best_AS, highest columns), and report the spread over contigs
and 10 kb windows against the spread expected if the same number of pairs fell uniformly on the genome
(expected windows hit = W * (1 - exp(-n / W))). Pile-up on a few windows = conserved-locus artefact (e.g. rRNA operon).
Usage: methanolobus_positions.py SAMPLE [SAMPLE ...]   -> results/methanolobus_positions.tsv (appends per call)
The SF2/R2A pile-ups all sit on one (AAT)n microsatellite carried by two of the four MAGs (REPEAT_LOCI).
"""
import json, os, sys
import numpy as np, pandas as pd, pyarrow.parquet as pq

RUNS = os.path.expanduser("~/Documents/unassembled_nt_lca/salterns/runs")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results", "methanolobus_positions.tsv")
MLOBUS = ["R1_A_D1__concoct.bin.007", "R1_A_D2__concoct.bin.112", "R1_sediment__concoct.bin.101",
          "R2_sediment__concoct.bin.079"]
WIN = 10_000
# (AAT)n simple-sequence repeat (~120 bp, GC 0.23-0.25) found 2026-12-04: every SF2/R2A pile-up lands here
REPEAT_LOCI = {("R1_sediment__concoct.bin.101", "k127_836825"): (4600, 5100),
               ("R1_A_D2__concoct.bin.112", "NODE_879_length_35252_cov_2.746021"): (30000, 30500)}
GENOMES = pd.read_csv(os.path.expanduser("~/Documents/unassembled_nt_lca/salterns/db_dataset/genomes.tsv"),
                      sep="\t").set_index("genome")


def fasta_lengths(path):
    lens, name = {}, None
    for line in open(path):
        if line.startswith(">"):
            name = line[1:].split()[0]
            lens[name] = 0
        else:
            lens[name] += len(line.strip())
    return lens


rows = []
for s in sys.argv[1:]:
    f = pq.read_table(f"{RUNS}/{s}/{s}.final.parquet",
                      columns=["original_ordinal", "final_tier", "best_gid", "best_AS", "depth"]).to_pandas()
    for ti, tier in enumerate(["own", "dataset"]):
        meta = json.load(open(f"{RUNS}/{s}/{s}.{tier}.mappings.meta.json"))
        genomes = json.load(open(f"{RUNS}/{s}/{s}.{tier}.calls.meta.json"))["genomes"]
        gids = {genomes.index(g): g for g in MLOBUS if g in genomes}
        leaf = f[(f.final_tier == ti) & (f.depth == 7) & f.best_gid.isin(list(gids))]
        if leaf.empty:
            continue
        # mappings.parquet's read_ordinal is the tier's own input index; calls.parquet translates it
        calls = pq.read_table(f"{RUNS}/{s}/{s}.{tier}.calls.parquet",
                              columns=["read_ordinal", "original_ordinal", "read_len"]).to_pandas()
        leaf = leaf.merge(calls, on="original_ordinal")
        m = pq.read_table(f"{RUNS}/{s}/{s}.{tier}.mappings.parquet", filters=[("gid", "in", list(gids))],
                          columns=["read_ordinal", "gid", "contig_id", "ref_end", "score", "columns"]).to_pandas()
        m = m.merge(leaf[["read_ordinal", "best_gid", "best_AS", "read_len"]], left_on=["read_ordinal", "gid", "score"],
                    right_on=["read_ordinal", "best_gid", "best_AS"])
        m = m.sort_values("columns", ascending=False).drop_duplicates("read_ordinal")
        contigs = meta["contigs"]
        for gid, g in gids.items():
            mg = m[m.gid == gid]
            n = len(leaf[leaf.best_gid == gid])
            if n == 0:
                continue
            # genome length and windows from the contig table (entries for this genome)
            lens = fasta_lengths(GENOMES.loc[g, "path"])
            cl = {ci: lens[c.split("::", 1)[1]] for ci, c in enumerate(contigs) if c.split("::", 1)[0] == g}
            assert sum(cl.values()) == GENOMES.loc[g, "length"], g
            W = sum(max(1, -(-L // WIN)) for L in cl.values()) if cl else np.nan
            win = set(zip(mg.contig_id, mg.ref_end // WIN))
            rep = 0
            for (rg, rc), (a, b) in REPEAT_LOCI.items():
                if rg == g:
                    ids = [ci for ci, c in enumerate(contigs) if c == f"{g}::{rc}"]
                    rep += int((mg.contig_id.isin(ids) & mg.ref_end.between(a, b)).sum())
            top = mg.contig_id.value_counts()
            exp_w = W * (1 - np.exp(-len(mg) / W)) if W == W else np.nan
            rows.append({"sample": s, "tier": tier, "genome": g, "leaf_pairs": n, "located": len(mg), "at_AATn_repeat": rep,
                         "genome_windows_10kb": W, "windows_hit": len(win), "windows_expected_uniform": exp_w,
                         "top_contig_share": top.iloc[0] / len(mg) if len(mg) else np.nan,
                         "top2_contigs_share": top.iloc[:2].sum() / len(mg) if len(mg) else np.nan,
                         "median_AS": float(mg.score.median()) if len(mg) else np.nan,
                         "median_columns": float(mg["columns"].median()) if len(mg) else np.nan,
                         "median_read_len": float(mg["read_len"].median()) if len(mg) else np.nan})
df = pd.DataFrame(rows)
print(df.round(3).to_string(index=False))
df.to_csv(OUT, sep="\t", index=False, mode="a", header=not os.path.exists(OUT), float_format="%.4g")
