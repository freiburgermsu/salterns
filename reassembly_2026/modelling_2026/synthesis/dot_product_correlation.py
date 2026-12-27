#!/usr/bin/env python
"""Measured CH4 against the dot product of read abundance and per-gram CH4 yield, over the hypothesized pathways.

For each core, predicted CH4 index  D = sum_i a_i * k_i  where
  a_i = read-based abundance of the pathway's marker gene (copies per genome equivalent, GE; read survey v2,
        per_sample_KO.tsv), i.e. the fraction of genomes that carry the function;
  k_i = per-gram CH4 yield of that pathway's models (mmol CH4 per g biomass formed):
        mcrA  methanogens (methanogen-lineage mcrA reads; ANME-related excluded): curated Methanolobus on methylamines,
              k = 126.47 (models/methanogen/curation_k.json). Hydrogenotrophs and acetoclasts have no model and get the
              same k, as in pathway_summary.py;
        phnJ  MPn consumers (C-P lyase): median over the 38 MPn models at MPn:Pi 0.07 / 0.33 / MPn as the only P source
              (simulations/per_gram_yields.tsv);
        grdI  betaine reducers: median TMA per g over the 18 betaine models (k_TMA_unbounded_min) x 2.25 CH4 per TMA,
              as specific_rates.py 'Betaine, 2.25 CH4 per TMA'. This CH4 is made by the methanogens from the TMA, so it
              overlaps the mcrA term: 'terminal' leaves it out, 'with betaine' adds it.
  Choline/carnitine (cutC, cntA) have no model and no k, so they are not in D.
Two bases:
  relative: a_i merged over D1/D2 weighted by soil DNA (as correlational/final585), D in mmol CH4 per g x fraction;
  areal:    B_i = sum_d a_i(d) x DNA(d) x layer cm x 0.7 g cm-3 / 0.1 (g biomass m-2, as specific_rates.py);
            D = sum_i k_i B_i is the CH4 made per m2 at one common specific growth rate (mu cancels in a correlation).
Measured CH4: core mean of CH4_umol_m2_d (data/Cliff_Sample_Metadata_BGC_NMR.csv); 12 cores (4 sites) and the six
unrestored cores (R1, R2). Spearman and Pearson with permutation p (exact for n = 6; 200,000 permutations for n = 12).
Note: for a single pathway, a_i k_i has the same correlation as a_i alone (k is a constant); only the sums are new:
mcrA + phnJ ('terminal'), mcrA + grdI (D_mcrA_grdI, added 2026-12-04) and mcrA + phnJ + grdI ('with betaine').
Null: every target KO of the 138-KO read panel, correlated the same way (relative basis), against the dot product.
Sensitivity: plain and 5:10 layer-weighted D1/D2 means instead of the DNA weights (two DNA values are 0.16 ug/g).
Run: ~/Documents/py_venv/bin/python dot_product_correlation.py -> dot_product_correlation.tsv / .json
"""
import itertools
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

HERE = Path(__file__).resolve().parent
M = HERE.parent
S = HERE.parents[2]
RMK = S / "reassembly_2026" / json.load(open(S / "reassembly_2026/read_survey_current.json"))["results"]
SITES = ["R1", "R2", "R2A", "SF2"]
CORES = [f"{s}_{c}" for s in SITES for c in "ABC"]
UNRESTORED = [c for c in CORES if c.split("_")[0] in ("R1", "R2")]
LAYER = {"D1": 5, "D2": 10}

meta = pd.read_csv(S / "data/Cliff_Sample_Metadata_BGC_NMR.csv").set_index("Sample")
dna = pd.read_csv(S / "data/SaltPondsDNA.csv").set_index("Sample")["DNA conc (µg/g soil)"]
ch4 = pd.Series({c: meta.loc[[f"{c}_D1", f"{c}_D2"], "CH4_umol_m2_d"].mean() for c in CORES})

ko = pd.read_csv(RMK / "per_sample_KO.tsv", sep="\t")
SAMPLES = [f"{c}_{d}" for c in CORES for d in LAYER]
ko = ko[ko["sample"].isin(SAMPLES)]
cp = ko.pivot(index="sample", columns="label", values="copies_per_GE").reindex(SAMPLES)
cp_meth = ko.pivot(index="sample", columns="label", values="copies_per_GE_methanogen_lineage").reindex(SAMPLES)
assert cp[["phnJ", "grdI", "mcrA"]].notna().all().all() and cp_meth["mcrA"].notna().all()

Y = pd.read_csv(M / "simulations/per_gram_yields.tsv", sep="\t")
YM, YB = Y[Y.guild == "mepn_consumer"], Y[Y.guild == "betaine_reducer"]
K = {"mcrA": json.load(open(M / "models/methanogen/curation_k.json"))["methylamines"],
     "phnJ_0.07": float(YM["k_CH4_r0.07"].median()), "phnJ_0.33": float(YM["k_CH4_r0.33"].median()),
     "phnJ_onlyP": float(YM["k_CH4_MePn_only_P"].median()),
     "grdI": 2.25 * float(YB["k_TMA_unbounded_min"].median())}
assert len(YM) == 38 and len(YB) == 18, (len(YM), len(YB))

A = pd.DataFrame({"mcrA": cp_meth["mcrA"], "phnJ": cp["phnJ"], "grdI": cp["grdI"],
                  "cutC_cntA": cp["cutC"] + cp["cntA"]})                 # fraction of genomes (copies per GE)


def merge_rel(df):                                                       # DNA-weighted D1/D2 merge
    return pd.DataFrame({c: (df.loc[f"{c}_D1"] * dna[f"{c}_D1"] + df.loc[f"{c}_D2"] * dna[f"{c}_D2"])
                         / (dna[f"{c}_D1"] + dna[f"{c}_D2"]) for c in CORES}).T


def merge_areal(df):                                                     # g biomass m-2
    return pd.DataFrame({c: sum(df.loc[f"{c}_{d}"] * dna[f"{c}_{d}"] * cm * 0.7 * 1e4 / 0.1 / 1e6
                                for d, cm in LAYER.items()) for c in CORES}).T


SCEN = ["0.07", "0.33", "onlyP"]


def dots(a):
    out = pd.DataFrame(index=a.index)
    out["term_mcrA"] = a["mcrA"] * K["mcrA"]
    out["term_grdI"] = a["grdI"] * K["grdI"]
    out["D_mcrA_grdI"] = out["term_mcrA"] + out["term_grdI"]         # methanogens + betaine, no phnJ term
    for s in SCEN:
        out[f"term_phnJ_{s}"] = a["phnJ"] * K[f"phnJ_{s}"]
        out[f"D_terminal_{s}"] = out["term_mcrA"] + out[f"term_phnJ_{s}"]
        out[f"D_with_betaine_{s}"] = out[f"D_terminal_{s}"] + out["term_grdI"]
    return out


_PERMS = {}


def perms(n, n_perm=200_000, seed=0):                                   # one fixed permutation matrix per n
    if n not in _PERMS:
        _PERMS[n] = (np.array(list(itertools.permutations(range(n)))) if n <= 8 else
                     np.argsort(np.random.default_rng(seed).random((n_perm, n)), axis=1))
    return _PERMS[n]


def perm_p(x, y):
    """Pearson r of x and y and two-sided permutation p (vectorised over the permutations of y)."""
    xs = (x - x.mean()) / x.std()
    ys = (y - y.mean()) / y.std()
    obs = float((xs * ys).mean())
    null = (ys[perms(len(y))] * xs).mean(axis=1)
    return obs, float((np.abs(null) >= abs(obs) - 1e-12).mean())


def sp(x, y):
    return stats.spearmanr(x, y).statistic


def corr(series, cores):
    x, y = series[cores].to_numpy(float), ch4[cores].to_numpy(float)
    rho, p_rho = perm_p(stats.rankdata(x), stats.rankdata(y))           # Spearman = Pearson on ranks
    r, p_r = perm_p(x, y)
    assert abs(rho - sp(x, y)) < 1e-9
    return {"n": len(cores), "spearman_rho": rho, "p_spearman": p_rho, "pearson_r": r, "p_pearson": p_r}


rel, areal = merge_rel(A), merge_areal(A)
D = {"relative": dots(rel), "areal": dots(areal)}

res = {"k_mmol_CH4_per_g": K, "correlations": {}, "term_share_of_D": {}}
for basis, d in D.items():
    for col in d.columns:
        for lab, cores in (("12_cores", CORES), ("6_unrestored", UNRESTORED)):
            res["correlations"][f"{basis}|{col}|{lab}"] = corr(d[col], cores)
    for s in SCEN:                                                       # share of each term in D (unrestored cores)
        u = d.loc[UNRESTORED]
        res["term_share_of_D"][f"{basis}|with_betaine_{s}"] = {
            t: [float((u[f"term_{t}"] / u[f"D_with_betaine_{s}"]).min()),
                float((u[f"term_{t}"] / u[f"D_with_betaine_{s}"]).max())]
            for t in ("mcrA", "grdI", f"phnJ_{s}")}
        res["term_share_of_D"][f"{basis}|terminal_{s}"] = {
            t: [float((u[f"term_{t}"] / u[f"D_terminal_{s}"]).min()),
                float((u[f"term_{t}"] / u[f"D_terminal_{s}"]).max())] for t in ("mcrA", f"phnJ_{s}")}
# abundance of choline/carnitine genes (no k) and the single genes, for reference
for g_ in ("cutC_cntA",):
    for lab, cores in (("12_cores", CORES), ("6_unrestored", UNRESTORED)):
        res["correlations"][f"relative|abundance_{g_}|{lab}"] = corr(rel[g_], cores)

# null: every target KO of the panel, relative basis, Spearman with CH4
tgt = ko[ko.role == "target"].pivot(index="sample", columns="label", values="copies_per_GE").reindex(SAMPLES)
tgt = tgt.loc[:, tgt.notna().all() & (tgt.sum() > 0)]
tr = merge_rel(tgt)
null = {lab: pd.Series({k_: sp(tr[k_][cores], ch4[cores]) for k_ in tr.columns
                        if tr[k_][cores].nunique() > 1})                  # skip KOs constant in the subset
        for lab, cores in (("12_cores", CORES), ("6_unrestored", UNRESTORED))}
for lab, cores in (("12_cores", CORES), ("6_unrestored", UNRESTORED)):
    res[f"KO_null_{lab}"] = {"n_KOs": int(len(null[lab])),
                             "top5": {k_: round(float(v), 3) for k_, v in null[lab].nlargest(5).items()}}
    for dcol in ("D_terminal_0.07", "D_with_betaine_0.07"):
        rho_d = res["correlations"][f"relative|{dcol}|{lab}"]["spearman_rho"]
        res[f"KO_null_{lab}"][f"frac_KOs_rho_ge_{dcol}"] = float((null[lab] >= rho_d - 1e-12).mean())
res["benchmarks_spearman"] = {f"{v}|{lab}": corr(pd.Series({c: meta.loc[[f"{c}_D1", f"{c}_D2"], v].mean()
                                                               for c in CORES}), cores)["spearman_rho"]
                              for v in ("SO4_S", "Salinity", "NH4") for lab, cores in
                              (("12_cores", CORES), ("6_unrestored", UNRESTORED))}

# sensitivity to the D1/D2 merge: soil DNA weights include the unconfirmed 0.16 ug/g of R2_B_D1 and R2_C_D2
res["depth_merge_sensitivity_spearman"] = {}
for mlab, (w1, w2) in {"plain_mean": (1, 1), "layer_5_10": (5, 10)}.items():
    dd = dots(pd.DataFrame({c: (A.loc[f"{c}_D1"] * w1 + A.loc[f"{c}_D2"] * w2) / (w1 + w2) for c in CORES}).T)
    for col in ("D_terminal_0.07", "D_with_betaine_0.07"):
        for lab, cores in (("12_cores", CORES), ("6_unrestored", UNRESTORED)):
            c_ = corr(dd[col], cores)
            res["depth_merge_sensitivity_spearman"][f"{mlab}|{col}|{lab}"] = [c_["spearman_rho"], c_["p_spearman"]]

tab = pd.concat({"rel": D["relative"], "areal": D["areal"]}, axis=1)
tab.columns = [f"{a}_{b}" for a, b in tab.columns]
tab.insert(0, "CH4_umol_m2_d", ch4)
for g_ in A.columns:
    tab[f"rel_copies_per_100GE_{g_}"] = rel[g_] * 100
tab.index.name = "core"
tab.to_csv(HERE / "dot_product_correlation.tsv", sep="\t", float_format="%.5g")
json.dump(res, open(HERE / "dot_product_correlation.json", "w"), indent=1)

pd.set_option("display.width", 200)
C = pd.DataFrame(res["correlations"]).T
C.index = pd.MultiIndex.from_tuples([tuple(i.split("|")) for i in C.index])
print("k:", {k_: round(v, 4) for k_, v in K.items()})
print(C.round(3).to_string())
print(json.dumps({k_: v for k_, v in res.items() if k_ not in ("correlations",)}, indent=1))
