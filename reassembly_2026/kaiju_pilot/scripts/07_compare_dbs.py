#!/usr/bin/env python
"""Kaiju pilot, step 7: compare the indexes on the same 1 M read pairs per sample.

Indexes: refseq_ref (NCBI, step 02, local), nr 2024-08-25 (NCBI, poplar), mags (the final MAGs minus the two pilot
samples' own MAGs, GTDB R232 names, poplar), mags_strict (also without the R2 and R2A site co-assemblies, which
were assembled partly from these samples' reads), and mags+refseq_ref / mags+nr = the mags call where the MAG index
classifies the pair, else the NCBI index's call.
Per sample and index:
  - unassembled pairs: share classified, share named at genus, and (mags) the rank reached;
  - accuracy on the pairs of each sample's own kept MAGs (which are NOT in the mags index): phylum (NCBI names
    harmonized as in 04_per_mag.py) and genus. For the GTDB-named mags index every genus is comparable, placeholders
    included; for NCBI indexes only MAG genera with published names count (as in step 3).
Writes ../results/db_comparison.tsv and prints it. Run: 07_compare_dbs.py R2_C_D1 R2A_B_D1
"""
import gzip
import os
import sys
from collections import defaultdict

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
A = __import__("03_analyze")
B = __import__("04_per_mag")
W = "/mnt/hot/kaiju/pilot"
FILES = {"refseq_ref": "kaiju.names.out.gz", "nr": "kaiju_nr.names.out.gz", "mags": "kaiju_mags.names.out.gz",
         "mags_strict": "kaiju_mags_strict.names.out.gz"}


def read_names(path):
    out = {}
    with gzip.open(path, "rt") as f:
        for line in f:
            p = line.rstrip("\n").split("\t")
            if p[0] == "U":
                out[p[1]] = None
                continue
            names = [x.strip() for x in p[-1].split(";")][:7] if len(p) >= 8 else []
            names += [""] * (7 - len(names))
            out[p[1]] = [None if (x in ("", "NA") or x.startswith("NA")) else x for x in names]
    return out


def deepest(names):
    if names is None:
        return "unclassified"
    named = [i for i, x in enumerate(names) if x]
    return A.RANKS[max(named)] if named else "root only"


def main(samples):
    mags = pd.read_csv(f"{A.SAL}/zenodo/_shared/MAGs_final_1455.tsv", sep="\t").set_index("MAG")
    rows, rank_rows = [], []
    for s in samples:
        kept, other = A.contig_bins(s)
        pl = A.placements(s, kept, other)
        K = {db: read_names(f"{W}/{s}/{fn}") for db, fn in FILES.items() if os.path.exists(f"{W}/{s}/{fn}")}
        src = {}
        for mi in ("mags", "mags_strict"):              # MAG index first, an NCBI index as the fallback
            for fb in ("refseq_ref", "nr"):
                if mi in K and fb in K:
                    K[f"{mi}+{fb}"] = {q: (K[mi][q] if K[mi][q] is not None else K[fb][q]) for q in pl}
                    src[f"{mi}+{fb}"] = {q: ("mags" if K[mi][q] is not None else fb) for q in pl}
        un = [q for q, (c, _) in pl.items() if c == "unassembled"]
        km = [q for q, (c, _) in pl.items() if c == "kept_MAG"]
        for db, kj in K.items():
            assert set(kj) == set(pl), (s, db)
            gtdb = db in ("mags", "mags_strict")
            row = dict(sample=s, index=db, unassembled_pairs=len(un),
                       unassembled_classified=sum(kj[q] is not None for q in un) / len(un),
                       unassembled_named_genus=sum(kj[q] is not None and kj[q][5] is not None for q in un) / len(un),
                       ownMAG_pairs=len(km),
                       ownMAG_classified=sum(kj[q] is not None for q in km) / len(km))
            ph_ok = ph_n = g_ok = g_n = 0
            for q in km:
                r = mags.loc[kept[pl[q][1]]]
                x = kj[q]
                if x is None:
                    continue
                is_gtdb = gtdb or (db in src and src[db][q] == "mags")
                if x[1]:
                    gp = A.strip_gtdb(r.Phylum)
                    ok = (x[1] == r.Phylum) if is_gtdb else (x[1] in (B.SYN.get(gp, {gp}) | {gp}))
                    ph_ok += ok
                    ph_n += 1
                g = r.Genus
                if x[5] and isinstance(g, str):
                    if is_gtdb:
                        g_ok += x[5] == g
                        g_n += 1
                    elif not A.PLACEHOLDER.match(A.strip_gtdb(g)):
                        g_ok += x[5] == A.strip_gtdb(g)
                        g_n += 1
            row.update(ownMAG_phylum_named=ph_n / len(km), ownMAG_phylum_precision=ph_ok / ph_n if ph_n else None,
                       ownMAG_genus_comparable=g_n, ownMAG_genus_precision=g_ok / g_n if g_n else None,
                       ownMAG_genus_correct_of_all_pairs=g_ok / len(km))
            rows.append(row)
            if db.startswith("mags"):
                cnt = defaultdict(int)
                for q in un:
                    cnt[deepest(kj[q])] += 1
                for rk, c in cnt.items():
                    rank_rows.append(dict(sample=s, index=db, deepest_rank=rk, unassembled_pairs=c,
                                          share=c / len(un)))
    df = pd.DataFrame(rows)
    df.to_csv(f"{A.OUT}/db_comparison.tsv", sep="\t", index=False, float_format="%.4f")
    pd.DataFrame(rank_rows).sort_values(["sample", "index", "share"], ascending=[True, True, False]).to_csv(
        f"{A.OUT}/unassembled_rank_reached_mags.tsv", sep="\t", index=False, float_format="%.4f")
    with pd.option_context("display.width", 250, "display.max_columns", 30):
        print(df.round(3).to_string(index=False))


if __name__ == "__main__":
    main(sys.argv[1:])
