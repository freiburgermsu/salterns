#!/usr/bin/env python
"""Kaiju pilot, step 5a: a Kaiju taxonomy (nodes.dmp, names.dmp) from the GTDB R232 lineages of the final 1,455 MAGs,
and the MAG -> taxon id table used to label their proteins (step 05b on poplar).

Taxon ids are synthetic: 1 = root, then one id per GTDB name per rank (domain .. species), keyed by the full lineage
so equal names under different parents stay apart. Ranks are written as domain/phylum/class/order/family/genus/species.
A MAG without a name at some rank (e.g. no genus) is attached to its deepest named rank.
--exclude-samples drops the MAGs of those samples or co-assemblies (the pilot's accuracy test: a sample's reads must be
recognised through MAGs of other samples; the strict test also drops the site co-assemblies, e.g. R2_sediment, which
were assembled partly from the sample's own reads).
Writes <out>/nodes.dmp, names.dmp, mag_taxid.tsv. Run:
  05_mag_taxonomy.py <out_dir> --exclude-samples R2_C_D1,R2A_B_D1
  05_mag_taxonomy.py <out_dir> --exclude-samples R2_C_D1,R2A_B_D1,R2_sediment,R2A_sediment   (strict)
"""
import argparse
import os

import pandas as pd

SAL = os.path.expanduser("~/Documents/salterns")
RANKS = ["Domain", "Phylum", "Class", "Order", "Family", "Genus", "Species"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--exclude-samples", default="")
    a = ap.parse_args()
    excl = set(x for x in a.exclude_samples.split(",") if x)
    m = pd.read_csv(f"{SAL}/zenodo/_shared/MAGs_final_1455.tsv", sep="\t")
    keep = m[~m["Sample / co-assembly"].isin(excl)]          # a sample (e.g. R2_C_D1) or a co-assembly (R2_sediment)
    print(f"{len(m)} MAGs, {len(m) - len(keep)} excluded ({', '.join(sorted(excl))}), {len(keep)} kept")
    ids, nodes, names = {(): 1}, [(1, 1, "no rank")], [(1, "root")]
    mag_tax = []
    for _, r in keep.iterrows():
        path, parent = (), 1
        for rk in RANKS:
            v = r[rk]
            if not isinstance(v, str) or not v.strip():
                break
            path = path + (v,)
            if path not in ids:
                ids[path] = len(ids) + 1
                nodes.append((ids[path], parent, rk.lower()))
                names.append((ids[path], v))
            parent = ids[path]
        mag_tax.append((r.MAG, parent, r.Source, ";".join(path)))
    os.makedirs(a.out, exist_ok=True)
    with open(f"{a.out}/nodes.dmp", "w") as f:
        for t, p, rk in nodes:
            f.write(f"{t}\t|\t{p}\t|\t{rk}\t|\n")
    with open(f"{a.out}/names.dmp", "w") as f:
        for t, n in names:
            f.write(f"{t}\t|\t{n}\t|\t\t|\tscientific name\t|\n")
    pd.DataFrame(mag_tax, columns=["MAG", "taxid", "source", "lineage"]).to_csv(
        f"{a.out}/mag_taxid.tsv", sep="\t", index=False)
    print(f"{len(nodes)} taxa; {len(mag_tax)} MAGs labelled")


if __name__ == "__main__":
    main()
