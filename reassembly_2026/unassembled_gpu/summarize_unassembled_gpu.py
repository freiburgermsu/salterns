"""Summarise the GPU unassembled-read campaign for the 39 salterns samples (2026-12-04).

Input: the prFBA campaign's per-sample results on FM,
  ~/Documents/unassembled_nt_lca/salterns/runs/<S>/
    <S>.unassembled.json  pairs, unassembled pairs (no mate covered >= 90 % at >= 90 % identity by a contig >= 1 kb)
    <S>.final.parquet     one row per unassembled pair: final_tier (0 own, 1 dataset, -1 unplaced),
                          taxid (node in that tier's taxonomy), depth (7 species leaf, 6 genus, 5 family, 1 higher)
    <S>.<tier>.nodes.tsv  taxid -> rank, name, lineage of that tier's taxonomy
Tiers: own = the sample's own MAGs; dataset = all 1,455 salterns MAGs, folded into the 585 species
representatives of final585. Leaf = best hit >= 95 % identity; family = 80-95 %; ties -> LCA.

Only final.parquet is counted. The per-tier tables (<S>.<tier>.nodes.tsv reads_clade, pct_*) overlap between tiers
and use different denominators, so they are used only to name taxids, joined by lineage string.

Outputs (results/):
  tiers_by_sample.tsv     per sample: pairs, unassembled share, own/dataset leaf/clade, unplaced; host; the dataset
                          tier's no_hit / subthreshold counts (its unplaced pairs, = U within 0.01 %)
  taxa_by_sample.tsv      per sample x tier x node: lineage, rank of the call, pairs
  families_by_sample.tsv  per sample x family (calls at family depth or deeper): pairs, share of unassembled
  guilds_by_sample.tsv    per sample x guild (final585 flags): unassembled pairs with a leaf call on the guild's species,
                          the guild's CoverM pairs (reads / 2) for scale; plus lineage rows (scope column): Methanosarcinaceae
                          family/genus calls, any Methanosarcinales call, any Halobacteria call
  summary.json
"""
import glob
import json
import os

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

RUNS = os.path.expanduser("~/Documents/unassembled_nt_lca/salterns/runs")
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT = os.path.join(HERE, "results")
GUILDS = os.path.join(REPO, "correlational/final585/guilds_final585.csv")
COVERM = os.path.join(REPO, "reassembly_2026/abundance_final/final585_read_count.tsv")
GUILD_COLS = ["methanogen", "methylamine_user", "mepn_consumer", "betaine_reducer", "tma_candidate_one_sided"]
RANKS = {"d": "domain", "p": "phylum", "c": "class", "o": "order", "f": "family", "g": "genus"}
DEPTH_NAME = {7: "leaf", 6: "genus", 5: "family", 1: "higher", 0: "none"}
TIERS = ["own", "dataset"]
UNRESTORED = [f"{s}_{c}_{d}" for s in ("R1", "R2") for c in "ABC" for d in ("D1", "D2")]


def site_of(s):
    if s.startswith("R2_restored"):
        return "R2_restored", ("H2O" if s.endswith("H2O") else "sediment")
    site = s.split("_")[0]
    return site, ("H2O" if s.endswith("H2O") else "sediment")


def parse_lineage(lin, rank, name):
    d = {v: "" for v in RANKS.values()}
    d["leaf_rep"] = ""
    for tok in (lin or "").split(";"):
        if len(tok) > 3 and tok[1:3] == "__" and tok[0] in RANKS:
            d[RANKS[tok[0]]] = tok[3:]
    if rank == "species":
        d["leaf_rep"] = name
    return d


def load_nodes(s, tier):
    n = pd.read_csv(f"{RUNS}/{s}/{s}.{tier}.nodes.tsv", sep="\t", dtype={"lineage": str})
    n["lineage"] = n["lineage"].fillna("")
    return {int(r.taxid): (r.rank, r.name, r.lineage) for r in n.itertuples()}


def main():
    os.makedirs(OUT, exist_ok=True)
    guilds = pd.read_csv(GUILDS).set_index("mag")
    coverm = pd.read_csv(COVERM, sep="\t").set_index("Genome")
    samples = sorted(os.path.basename(d.rstrip("/")) for d in glob.glob(f"{RUNS}/*/"))
    tier_rows, taxa_rows = [], []
    for s in samples:
        u = json.load(open(f"{RUNS}/{s}/{s}.unassembled.json"))
        man = json.load(open(f"{RUNS}/{s}/{s}.manifest.json"))
        t = pq.read_table(f"{RUNS}/{s}/{s}.final.parquet", columns=["final_tier", "taxid", "depth"]).to_pandas()
        assert len(t) == u["unassembled_pairs"] == sum(man["final"].values()), s
        g = t.groupby(["final_tier", "taxid", "depth"], observed=True).size().reset_index(name="pairs")
        site, habitat = site_of(s)
        row = {"sample": s, "site": site, "habitat": habitat, "pairs": u["pairs"],
               "unassembled_pairs": u["unassembled_pairs"], "unassembled_share": u["unassembled_share"]}
        for k, v in man["final"].items():
            row[k] = v
        # machine that ran it (from the read path it recorded) and why the dataset tier left pairs unplaced
        rp = u["reads"]
        row["host"] = "TF" if rp.startswith("/home/andrew/") else "poplar" if rp.startswith("/scratch") else "FM"
        br = json.load(open(f"{RUNS}/{s}/{s}.dataset.summary.json"))["by_reason"]
        row["dataset_no_hit"], row["dataset_subthreshold"] = br.get("no_hit", 0), br.get("subthreshold", 0)
        # consistency with the campaign's own tally
        for ti, tn in enumerate(TIERS):
            sub = g[g.final_tier == ti]
            assert sub.loc[sub.depth == 7, "pairs"].sum() == man["final"].get(f"{tn}:leaf", 0), (s, tn)
        tier_rows.append(row)
        for ti, tn in enumerate(TIERS):
            nodes = load_nodes(s, tn)
            for r in g[g.final_tier == ti].itertuples():
                rank, name, lin = nodes[int(r.taxid)]
                d = parse_lineage(lin, rank, name)
                taxa_rows.append({"sample": s, "site": site, "habitat": habitat, "tier": tn,
                                  "call": DEPTH_NAME.get(int(r.depth), str(r.depth)), "rank": rank,
                                  "name": name, **d, "pairs": int(r.pairs)})
    tiers = pd.DataFrame(tier_rows)
    for k in ["own:leaf", "own:clade", "dataset:leaf", "dataset:clade", "U"]:
        tiers[k] = tiers[k].fillna(0).astype(int)
        tiers[k.replace(":", "_") + "_of_unassembled"] = tiers[k] / tiers["unassembled_pairs"]
        tiers[k.replace(":", "_") + "_of_total"] = tiers[k] / tiers["pairs"]
    tiers["placed_of_unassembled"] = 1 - tiers["U_of_unassembled"]
    tiers["leaf_of_unassembled"] = tiers["own_leaf_of_unassembled"] + tiers["dataset_leaf_of_unassembled"]
    tiers.to_csv(f"{OUT}/tiers_by_sample.tsv", sep="\t", index=False, float_format="%.5g")

    taxa = pd.DataFrame(taxa_rows)
    taxa.to_csv(f"{OUT}/taxa_by_sample.tsv", sep="\t", index=False)
    unas = tiers.set_index("sample")["unassembled_pairs"]
    tot = tiers.set_index("sample")["pairs"]

    fam = (taxa[taxa.family != ""].groupby(["sample", "domain", "phylum", "class", "order", "family"])["pairs"]
           .sum().reset_index())
    fam["share_of_unassembled"] = fam["pairs"] / fam["sample"].map(unas)
    fam["share_of_total"] = fam["pairs"] / fam["sample"].map(tot)
    fam.sort_values(["sample", "pairs"], ascending=[True, False]).to_csv(
        f"{OUT}/families_by_sample.tsv", sep="\t", index=False, float_format="%.5g")

    # guilds: leaf calls on a guild species (either tier; the leaf node is the final585 species representative)
    leaf = taxa[taxa.call == "leaf"].copy()
    assert leaf.leaf_rep.isin(guilds.index).all()
    grows = []
    for s in samples:
        ls = leaf[leaf["sample"] == s].groupby("leaf_rep")["pairs"].sum()
        ts = taxa[taxa["sample"] == s]
        for gcol in GUILD_COLS:
            members = guilds.index[guilds[gcol].astype(bool)]
            un_leaf = int(ls.reindex(members).fillna(0).sum())
            cm_reads = int(coverm.reindex(members)[s].fillna(0).sum()) if s in coverm.columns else np.nan
            grows.append({"sample": s, "guild": gcol, "scope": "leaf calls on the guild species", "n_species": len(members),
                          "unassembled_pairs": un_leaf,
                          "per_million_unassembled": 1e6 * un_leaf / unas[s],
                          "per_million_total": 1e6 * un_leaf / tot[s],
                          "coverm_pairs": cm_reads / 2,
                          "coverm_per_million_total": 1e6 * (cm_reads / 2) / tot[s]})
        # methanogen-relevant clade calls: Methanosarcinaceae / Methanolobus nodes above the leaf
        msc = ts[(ts.family == "Methanosarcinaceae")]
        grows.append({"sample": s, "guild": "Methanosarcinaceae_family_or_genus_call", "scope": "family/genus calls (80-95 % identity)",
                      "n_species": np.nan,
                      "unassembled_pairs": int(msc[msc.call != "leaf"]["pairs"].sum()),
                      "per_million_unassembled": 1e6 * msc[msc.call != "leaf"]["pairs"].sum() / unas[s],
                      "per_million_total": 1e6 * msc[msc.call != "leaf"]["pairs"].sum() / tot[s],
                      "coverm_pairs": np.nan, "coverm_per_million_total": np.nan})
        arch = ts[ts.domain == "Archaea"]
        for lab, sub in [("Methanosarcinales_any_call", arch[arch.order == "Methanosarcinales"]),
                         ("Halobacteria_any_call", arch[arch["class"] == "Halobacteria"])]:
            grows.append({"sample": s, "guild": lab, "scope": "any call in the lineage", "n_species": np.nan,
                          "unassembled_pairs": int(sub["pairs"].sum()),
                          "per_million_unassembled": 1e6 * sub["pairs"].sum() / unas[s],
                          "per_million_total": 1e6 * sub["pairs"].sum() / tot[s],
                          "coverm_pairs": np.nan, "coverm_per_million_total": np.nan})
    gdf = pd.DataFrame(grows)
    gdf["unassembled_over_coverm"] = gdf["unassembled_pairs"] / gdf["coverm_pairs"]
    gdf.to_csv(f"{OUT}/guilds_by_sample.tsv", sep="\t", index=False, float_format="%.5g")

    # summary
    def rng(x):
        return [float(np.min(x)), float(np.median(x)), float(np.max(x))]
    summ = {"n_samples": len(samples), "runs_dir": RUNS,
            "dataset_tier": "1,455 salterns MAGs -> 585 species leaves (final585); identical genome list in all 39",
            "by_group": {}}
    for lab, sel in [("unrestored_cores_12", tiers["sample"].isin(UNRESTORED)),
                     ("sediments_all", tiers.habitat == "sediment"), ("waters", tiers.habitat == "H2O")]:
        tt = tiers[sel]
        summ["by_group"][lab] = {
            "n": int(sel.sum()),
            "unassembled_share_min_med_max": rng(tt.unassembled_share),
            "placed_of_unassembled_min_med_max": rng(tt.placed_of_unassembled),
            "leaf_of_unassembled_min_med_max": rng(tt.leaf_of_unassembled),
            "U_of_total_min_med_max": rng(tt.U_of_total),
        }
    ur = gdf[gdf["sample"].isin(UNRESTORED)]
    summ["unrestored_guilds_pooled"] = {
        g: {"unassembled_pairs": int(sub.unassembled_pairs.sum()),
            "coverm_pairs": float(sub.coverm_pairs.sum()) if sub.coverm_pairs.notna().any() else None}
        for g, sub in ur.groupby("guild")}
    json.dump(summ, open(f"{OUT}/summary.json", "w"), indent=1)
    print(json.dumps(summ, indent=1))


if __name__ == "__main__":
    main()
