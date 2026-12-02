#!/usr/bin/env python
"""Kaiju pilot, step 4: per kept MAG, how Kaiju classifies the read pairs on its contigs, and phylum precision after
harmonizing GTDB and NCBI phylum names (NCBI renames and splits listed in SYN). Writes ../results/per_MAG.tsv and
../results/phylum_precision_harmonized.tsv. Run after 03_analyze.py: 04_per_mag.py R2_C_D1 R2A_B_D1"""
import os
import sys
from collections import Counter

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
A = __import__("03_analyze")

SYN = {"Desulfobacterota": {"Thermodesulfobacteriota"},
       "Bacteroidota": {"Bacteroidota", "Balneolota", "Rhodothermota"},
       "Halobacteriota": {"Methanobacteriota", "Euryarchaeota"},
       "Methanobacteriota": {"Methanobacteriota", "Euryarchaeota"},
       "Thermoplasmatota": {"Thermoplasmatota", "Candidatus Thermoplasmatota"},
       "Krumholzibacteriota": {"Candidatus Krumholzibacteriota"},
       "Patescibacteriota": {"Candidatus Patescibacteriota"},
       "Nanoarchaeota": {"Nanobdellota", "Candidatus Nanohaloarchaeota"}}


def main(samples):
    mags = pd.read_csv(f"{A.SAL}/zenodo/_shared/MAGs_final_1455.tsv", sep="\t").set_index("MAG")
    rows, prow = [], []
    for s in samples:
        kept, other = A.contig_bins(s)
        pl = A.placements(s, kept, other)
        kj = A.kaiju(s)
        by_mag = {}
        for q, (cat, c) in pl.items():
            if cat == "kept_MAG":
                by_mag.setdefault(kept[c], []).append(q)
        agree = named = 0
        for m, qs in by_mag.items():
            r = mags.loc[m]
            gph = A.strip_gtdb(r.Phylum)
            ok_ph = SYN.get(gph, {gph}) | {gph}
            cls = [kj[q] for q in qs if kj[q]]
            ph = [x[1] for x in cls if x[1]]
            gen = Counter(x[5] for x in cls if x[5])
            g = A.strip_gtdb(r.Genus)
            placeholder = not isinstance(g, str) or bool(A.PLACEHOLDER.match(g))
            agree += sum(p in ok_ph for p in ph)
            named += len(ph)
            rows.append(dict(sample=s, MAG=m, label=r["Species label"], gtdb_phylum=r.Phylum, gtdb_family=r.Family,
                             gtdb_genus=r.Genus, genus_is_placeholder=placeholder, pairs=len(qs),
                             kaiju_classified=len(cls) / len(qs),
                             phylum_correct_harmonized=(sum(p in ok_ph for p in ph) / len(ph)) if ph else None,
                             genus_correct=(None if placeholder or not gen else gen.get(g, 0) / sum(gen.values())),
                             top_kaiju_genera="; ".join(f"{k} {v / sum(gen.values()):.0%}" for k, v in gen.most_common(3)),
                             completeness=r["CheckM2 completeness (%)"]))
        prow.append(dict(sample=s, kaiju_named_phylum=named, agree_harmonized=agree, precision=agree / named))
    out = os.path.join(A.OUT)
    pd.DataFrame(rows).sort_values(["sample", "pairs"], ascending=[True, False]).to_csv(
        f"{out}/per_MAG.tsv", sep="\t", index=False, float_format="%.3f")
    pd.DataFrame(prow).to_csv(f"{out}/phylum_precision_harmonized.tsv", sep="\t", index=False, float_format="%.4f")
    print(pd.DataFrame(prow))


if __name__ == "__main__":
    main(sys.argv[1:])
