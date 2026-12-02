#!/usr/bin/env python
"""Kaiju pilot, step 3: what Kaiju (refseq_ref) says about the unassembled reads, and how often it is right.

Per sample (1 M subsampled read pairs, steps 01-02):
  - each pair is placed by its own-sample Bowtie2 alignment: unassembled (neither mate aligned to a contig >= 1 kb),
    kept MAG (contig in a MAG of the final set), other bin (contig in a DAS Tool bin that was not kept), unbinned contig;
  - classification rate by rank (any, phylum .. species) per placement;
  - accuracy: pairs on kept-MAG contigs, Kaiju's NCBI name vs the MAG's GTDB R232 name at each rank (GTDB suffixes
    such as _A stripped; GTDB placeholder names such as UBA8670 counted separately, as Kaiju cannot name them);
  - what the unassembled pairs are: domain split, top genera, methanogen genera, and the share of genus-level calls in
    genera that have no MAG in the final 1,455-MAG set (any sample);
  - agreement with the read survey's single-copy-marker genus profile (read_markers_v2, GTDB names).
Writes ../results/*.tsv and ../results/summary.json. Run: ~/Documents/py_venv/bin/python 03_analyze.py R2_C_D1 R2A_B_D1
"""
import glob
import gzip
import json
import os
import re
import sys
from collections import Counter, defaultdict

import pandas as pd
from scipy.stats import spearmanr

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "results")
RO = os.path.expanduser("~/Documents/salterns_rollout_local/rollout")
SAL = os.path.expanduser("~/Documents/salterns")
W = "/mnt/hot/kaiju/pilot"
RANKS = ["domain", "phylum", "class", "order", "family", "genus", "species"]   # NCBI 2025: superkingdom -> domain
GTDB_RANKS = ["Domain", "Phylum", "Class", "Order", "Family", "Genus", "Species"]
# anaerobic methanotrophs are not methanogens (as in the read survey)
ANME = re.compile(r"^(Methanoperedens|Methanophagales|Methanocomedens|Methanomarinus|Methanogasteraceae)")
PLACEHOLDER = re.compile(r"^([A-Z]{2,}[0-9]|[A-Z]+-[0-9]|[A-Z][a-z]*[0-9]{2,})")   # UBA8670, JAAXYZ01, SG8-11, Bin123


def strip_gtdb(name):
    return re.sub(r"_[A-Z]+$", "", name) if isinstance(name, str) else name


def contig_bins(sample):
    kept, other = {}, {}
    for fa in glob.glob(f"{RO}/mags_kept/{sample}__*.fa"):
        mag = os.path.basename(fa)[:-3]
        for line in open(fa):
            if line.startswith(">"):
                kept[line[1:].split()[0]] = mag
    c2b = f"{RO}/{sample}/dastool/out/{sample}_DASTool_contig2bin.tsv"
    for line in open(c2b):
        c, b = line.rstrip("\n").split("\t")[:2]
        other[c] = b
    return kept, other


def placements(sample, kept, other):
    """pair name -> (placement, contig)."""
    mates = defaultdict(list)
    with gzip.open(f"{W}/{sample}/aln.tsv.gz", "rt") as f:
        for line in f:
            q, flag, ref = line.rstrip("\n").split("\t")
            mates[q].append((int(flag), ref))
    out = {}
    for q, ms in mates.items():
        refs = [r for fl, r in ms if not fl & 4]
        if not refs:
            out[q] = ("unassembled", None)
            continue
        c = refs[0]
        out[q] = ("kept_MAG" if c in kept else "other_bin" if c in other else "unbinned_contig", c)
    return out


_PARENT = {}


def is_virus(taxid):
    """True if the taxon descends from Viruses (10239); viruses have no 'domain' rank in the NCBI tree."""
    if not _PARENT:
        for line in open("/mnt/hot/kaiju/db/refseq_ref/nodes.dmp"):
            a, _, b = line.split("\t", 3)[:3]
            _PARENT[int(a)] = int(b)
    t, seen = taxid, 0
    while t in _PARENT and t != 1 and seen < 100:
        if t == 10239:
            return True
        t, seen = _PARENT[t], seen + 1
    return False


def kaiju(sample):
    """pair name -> list of 7 names (None where Kaiju gives no name at that rank); unclassified -> None.
    Viral reads get 'Viruses' as their domain."""
    out = {}
    with gzip.open(f"{W}/{sample}/kaiju.names.out.gz", "rt") as f:
        for line in f:
            p = line.rstrip("\n").split("\t")
            if p[0] == "U":
                out[p[1]] = None
                continue
            names = [x.strip() for x in p[-1].split(";")][:7] if len(p) >= 8 else []
            names += [""] * (7 - len(names))
            names = [None if (x in ("", "NA") or x.startswith("NA")) else x for x in names]
            if names[0] is None and is_virus(int(p[2])):
                names[0] = "Viruses"
            out[p[1]] = names
    return out


def main(samples):
    os.makedirs(OUT, exist_ok=True)
    mags = pd.read_csv(f"{SAL}/zenodo/_shared/MAGs_final_1455.tsv", sep="\t")
    mag_genera = set(strip_gtdb(g) for g in mags.Genus.dropna())
    rate_rows, acc_rows, top_rows, meth_rows, conf_rows = [], [], [], [], []
    summary = {}
    prof = pd.read_csv(f"{SAL}/reassembly_2026/read_markers_v2/results/marker_genus_profile.tsv", sep="\t")
    for s in samples:
        kept, other = contig_bins(s)
        pl = placements(s, kept, other)
        kj = kaiju(s)
        assert set(pl) == set(kj), (s, len(pl), len(kj), len(set(pl) ^ set(kj)))
        mrow = mags.set_index("MAG")
        mag_lin = {m: [mrow.loc[m, r] if m in mrow.index else None for r in GTDB_RANKS] for m in set(kept.values())}
        by_cat = defaultdict(list)
        for q, (cat, c) in pl.items():
            by_cat[cat].append(q)
        by_cat["all"] = list(pl)
        # classification rate by rank
        for cat, qs in by_cat.items():
            n = len(qs)
            row = dict(sample=s, placement=cat, pairs=n, share_of_pairs=n / len(pl),
                       classified=sum(kj[q] is not None for q in qs) / n)
            for i, r in enumerate(RANKS[1:], 1):
                row[f"named_{r}"] = sum(kj[q] is not None and kj[q][i] is not None for q in qs) / n
            rate_rows.append(row)
        # accuracy on kept-MAG pairs
        for i, r in enumerate(RANKS[1:], 1):
            agree = disagree = unres = unclass = placeholder = 0
            for q in by_cat["kept_MAG"]:
                truth = mag_lin[kept[pl[q][1]]][i]
                if truth is None or (isinstance(truth, float)):
                    continue
                t = strip_gtdb(truth)
                if r in ("genus", "family", "order", "class") and PLACEHOLDER.match(t):
                    placeholder += 1
                    continue
                if kj[q] is None:
                    unclass += 1
                elif kj[q][i] is None:
                    unres += 1
                elif r == "species":
                    agree += kj[q][i] == truth
                    disagree += kj[q][i] != truth
                else:
                    ok = kj[q][i] == t
                    agree += ok
                    disagree += not ok
                    if r == "phylum":
                        conf_rows.append((s, truth, kj[q][i]))
            tot = agree + disagree
            acc_rows.append(dict(sample=s, rank=r, pairs_with_named_truth=agree + disagree + unres + unclass,
                                 truth_is_gtdb_placeholder=placeholder, kaiju_unclassified=unclass,
                                 kaiju_not_resolved_at_rank=unres, kaiju_named=tot, agree=agree, disagree=disagree,
                                 precision=agree / tot if tot else None))
        # what are the unassembled pairs
        un = by_cat["unassembled"]
        dom = Counter((kj[q][0] if kj[q] else "unclassified") for q in un)
        gen = Counter(kj[q][5] for q in un if kj[q] and kj[q][5])
        n_un = len(un)
        n_gen = sum(gen.values())
        for g, c in gen.most_common(30):
            top_rows.append(dict(sample=s, genus=g, unassembled_pairs=c, share_of_unassembled=c / n_un,
                                 share_of_genus_calls=c / n_gen, genus_has_MAG_in_final_set=g in mag_genera))
        meth = Counter(g for q in un for g in [kj[q][5] if kj[q] else None]
                       if g and g.startswith("Methano") and not ANME.match(g))
        meth_all = Counter(g for q in pl for g in [kj[q][5] if kj[q] else None]
                           if g and g.startswith("Methano") and not ANME.match(g))
        for g in sorted(set(meth_all), key=lambda x: -meth_all[x]):
            meth_rows.append(dict(sample=s, genus=g, pairs_all=meth_all[g], pairs_unassembled=meth.get(g, 0),
                                  genus_has_MAG_in_final_set=g in mag_genera))
        no_mag = sum(c for g, c in gen.items() if g not in mag_genera)
        # read-survey marker profile (GTDB names) vs Kaiju genus shares over all pairs
        gen_all = Counter(kj[q][5] for q in pl if kj[q] and kj[q][5])
        tot_all = sum(gen_all.values())
        ps = prof[(prof["sample"] == s) & (prof.genus_harmonized != "unassigned")]
        ps = ps.assign(g=ps.genus_harmonized.map(strip_gtdb)).groupby("g").share_of_marker_reads.sum()
        common = [g for g in ps.index if g in gen_all]
        top_marker = ps.sort_values(ascending=False).head(30).index
        rho = spearmanr([ps[g] for g in common], [gen_all[g] / tot_all for g in common]) if len(common) > 4 else None
        summary[s] = dict(
            pairs=len(pl), unassembled_share=n_un / len(pl),
            unassembled_classified=sum(kj[q] is not None for q in un) / n_un,
            unassembled_named_genus=n_gen / n_un,
            unassembled_domains={k: v / n_un for k, v in dom.most_common()},
            unassembled_genus_calls_in_genera_without_MAG=no_mag / n_gen if n_gen else None,
            methanogen_pairs_unassembled=sum(meth.values()), methanogen_pairs_all=sum(meth_all.values()),
            marker_profile_top30_genera_found_by_kaiju=int(sum(g in gen_all for g in top_marker)),
            marker_vs_kaiju_genus_spearman=(None if rho is None else dict(rho=float(rho.statistic),
                                                                           p=float(rho.pvalue), n=len(common))),
            contigs_in_kept_MAGs=len(kept))
        print(s, json.dumps(summary[s], indent=1))
    pd.DataFrame(rate_rows).to_csv(f"{OUT}/classification_rate.tsv", sep="\t", index=False, float_format="%.4f")
    pd.DataFrame(acc_rows).to_csv(f"{OUT}/accuracy_vs_MAG_GTDB.tsv", sep="\t", index=False, float_format="%.4f")
    pd.DataFrame(top_rows).to_csv(f"{OUT}/unassembled_top_genera.tsv", sep="\t", index=False, float_format="%.5f")
    pd.DataFrame(meth_rows).to_csv(f"{OUT}/methanogen_genera.tsv", sep="\t", index=False)
    cf = pd.DataFrame(conf_rows, columns=["sample", "gtdb_phylum", "kaiju_phylum"])
    cf.groupby(["sample", "gtdb_phylum", "kaiju_phylum"]).size().rename("pairs").reset_index() \
        .sort_values(["sample", "pairs"], ascending=[True, False]).to_csv(f"{OUT}/phylum_names_gtdb_vs_ncbi.tsv",
                                                                           sep="\t", index=False)
    json.dump(summary, open(f"{OUT}/summary.json", "w"), indent=1)


if __name__ == "__main__":
    main(sys.argv[1:])
