#!/usr/bin/env python
"""Nitrogen and proton ledgers of the curated Methanolobus model on TMA, and the ammonium it would add to the sediment.

Model: ../models/methanogen/R1_A_D1__concoct.bin.007__curated.json (curate_methanogen.py).
Two runs, as curate_methanogen.py's validation:
  growth: TMA-only medium (build_model.METHYL_MEDIUM without the other methyl substrates), bio1 fixed at 1e-3 h-1,
          TMA uptake minimised, then pFBA; fluxes reported per g biomass formed (flux / 1e-3). FVA at that optimum
          marks which fluxes are fixed and which are a routing choice of the solver.
  zero growth: TMA uptake fixed at 1, bio1 = 0, ATP maintenance (ATPM_c0) maximised, then pFBA; per mol TMA.
Ledgers: every reaction that makes or uses cytosolic NH4+ (ModelSEED cpd00013, 'NH3', charge +1); every reaction
that moves H+ into or out of the extracellular compartment; the same for Na+.
Transport variants: the model moves TMA in as the cation (rxn09318, 'diffusion', no gene) and NH4+ out as the cation
(Amt, rxn05466). Lipid membranes pass the neutral amines, not the cations, so each transport is re-run as the neutral
molecule crossing: the cation enters (or leaves) and one H+ crosses the other way (TMAH+ in, H+ out; NH4+ out, H+ in).
Both runs are repeated for TMA neutral, NH3 neutral and both, with the CH4 yield, the pump fluxes and the H+ exchange.
The model has no membrane potential, so a cation crossing costs nothing in it; read the one-sided variants with that.
Sediment: bulk NH4-N (data/Cliff_Sample_Metadata_BGC_NMR.csv, mg N per kg) over 0-15 cm with the 0.7 g cm-3 bulk
density of specific_rates.py, against the NH4+ that methanogens would release if all of a core's measured CH4 came
from TMA, at the model's NH4+/CH4 export ratio during growth.
Run: ~/Documents/py_venv/bin/python methanogen_n_proton_ledger.py -> methanogen_n_proton_ledger.json
"""
import json
import sys
from pathlib import Path

import cobra
import pandas as pd
from cobra.flux_analysis import flux_variability_analysis, pfba
from scipy import stats

HERE = Path(__file__).resolve().parent
M = HERE.parent
S = HERE.parents[2]
sys.path.insert(0, str(M / "pipeline"))
import build_model as bm  # noqa: E402

MODEL = M / "models/methanogen/R1_A_D1__concoct.bin.007__curated.json"
SUBS = {"EX_cpd00116_e0", "EX_cpd00187_e0", "EX_cpd00425_e0", "EX_cpd00441_e0"}
TMA_ONLY = {k: v for k, v in bm.METHYL_MEDIUM.items() if k not in SUBS - {"EX_cpd00441_e0"}}
MU = 1e-3
KEY = {"MCUR_FPO_c0": "Fpo (F420H2 -> methanophenazine)", "MCUR_HDRDE_c0": "HdrDE (heterodisulfide reductase)",
       "rxn08173_c0": "A1AO ATP synthase", "rxn05209_c0": "Na+/H+ antiporter", "rxa45615_c0": "Rnf/MmcA",
       "rxn03020_c0": "Mtr (reverse)", "EX_cpd00067_e0": "H+ exchange", "EX_cpd00013_e0": "NH4+ exchange",
       "rxn05466_c0": "Amt NH4+ transport", "rxn00182_c0": "glutamate dehydrogenase (NAD)",
       "rxn00184_c0": "glutamate dehydrogenase (NADP)", "rxn00187_c0": "glutamine synthetase",
       "rxn00085_c0": "GOGAT", "rxn24608_c0": "MtmB (MMA demethylation)"}

cobra.Configuration().solver = "gurobi"
m = cobra.io.load_json_model(str(MODEL))
for x, nm in (("cpd00441_c0", "TMA"), ("cpd00013_c0", "NH4+")):
    assert m.metabolites.get_by_id(x).charge == 1, nm                  # both cations in the model


def ledgers(f):
    nh4 = m.metabolites.cpd00013_c0
    n = {r.id: f[r.id] * r.metabolites[nh4] for r in nh4.reactions if abs(f[r.id]) > 1e-9}
    he = m.metabolites.cpd00067_e0
    h = {r.id: f[r.id] * r.metabolites[he] for r in he.reactions if abs(f[r.id]) > 1e-9}
    nae = m.metabolites.cpd00971_e0
    na = {r.id: f[r.id] * r.metabolites[nae] for r in nae.reactions if abs(f[r.id]) > 1e-9}
    ex = {r.id: f[r.id] for r in m.exchanges if abs(f[r.id]) > 1e-9}
    return n, h, na, ex


def growth_run(fva_ids=None):
    """TMA uptake minimised at bio1 = MU, then pFBA; fluxes per g biomass formed (call inside `with m:`)."""
    bm.set_medium(m, TMA_ONLY)
    m.reactions.bio1.bounds = (MU, MU)
    m.objective = {m.reactions.EX_cpd00441_e0: 3}
    m.objective_direction = "max"
    o = m.optimize().objective_value
    m.add_cons_vars(m.problem.Constraint(m.objective.expression, lb=o - 1e-7 * abs(o)))
    f = pfba(m).fluxes / MU
    fv = None
    if fva_ids:
        m.objective = "bio1"                   # as curate_methanogen.kvalue: the uptake optimum is now a constraint
        fv = flux_variability_analysis(m, fva_ids, fraction_of_optimum=0, processes=1) / MU
    return f, fv


def zero_run():
    """TMA uptake fixed at 1, no growth, ATP maintenance maximised, then pFBA; per mol TMA (call inside `with m:`)."""
    bm.set_medium(m, TMA_ONLY)
    m.reactions.EX_cpd00441_e0.bounds = (-1, -1)
    m.reactions.bio1.bounds = (0, 0)
    m.objective = "ATPM_c0"
    a = m.optimize().objective_value
    m.reactions.ATPM_c0.lower_bound = a * (1 - 1e-9)
    return a, pfba(m).fluxes


with m:                                                                   # growth (k simulation)
    fg, fva = growth_run([r for r in KEY if r in m.reactions])
n_g, h_g, na_g, ex_g = ledgers(fg)

with m:                                                                   # zero growth, ATP maximised
    atp0, f0 = zero_run()
n_0, h_0, na_0, ex_0 = ledgers(f0)


def neutral(rxn_id, ext_id):
    """The neutral base crosses instead of the cation: the cation's transport carries one H+ the other way."""
    r = m.reactions.get_by_id(rxn_id)
    s_e = r.metabolites[m.metabolites.get_by_id(ext_id)]
    r.add_metabolites({m.metabolites.cpd00067_c0: s_e, m.metabolites.cpd00067_e0: -s_e})   # undone on leaving `with`


VARIANTS = {"cations (as modelled)": (), "TMA in as neutral amine": (("rxn09318_c0", "cpd00441_e0"),),
            "NH3 out by diffusion": (("rxn05466_c0", "cpd00013_e0"),),
            "both neutral": (("rxn09318_c0", "cpd00441_e0"), ("rxn05466_c0", "cpd00013_e0"))}
variants = {}
for vname, mods in VARIANTS.items():
    with m:                                    # ledgers inside: they read the modified transport stoichiometry
        for rid, ext in mods:
            neutral(rid, ext)
        fv_g, _ = growth_run()
        _, hv, _, exv = ledgers(fv_g)
    with m:
        for rid, ext in mods:
            neutral(rid, ext)
        a_v, fv_0 = zero_run()
        _, hz, _, exz = ledgers(fv_0)
    variants[vname] = {
        "growth_per_g": {"CH4": round(exv["EX_cpd01024_e0"], 3), "TMA": round(-exv["EX_cpd00441_e0"], 3),
                         "NH4_excreted": round(exv.get("EX_cpd00013_e0", 0), 3),
                         "H_exchange": round(exv.get("EX_cpd00067_e0", 0), 3),
                         "Fpo_H": round(hv.get("MCUR_FPO_c0", 0), 3), "HdrDE_H": round(hv.get("MCUR_HDRDE_c0", 0), 3),
                         "ATP_synthase": round(float(fv_g["rxn08173_c0"]), 3),
                         "antiporter_H": round(hv.get("rxn05209_c0", 0), 3),
                         "H_via_transporters": round(sum(v for r, v in hv.items() if r in ("rxn09318_c0", "rxn05466_c0")), 3)},
        "zero_growth_per_TMA": {"ATP": round(a_v, 4), "H_exchange": round(exz.get("EX_cpd00067_e0", 0), 4),
                                "antiporter_H": round(hz.get("rxn05209_c0", 0), 4),
                                "H_via_transporters": round(sum(v for r, v in hz.items()
                                                                if r in ("rxn09318_c0", "rxn05466_c0")), 4)}}
assert abs(variants["cations (as modelled)"]["zero_growth_per_TMA"]["ATP"] - atp0) < 1e-6

name = {r.id: r.name for r in m.reactions}
gpr = {r: m.reactions.get_by_id(r).gene_reaction_rule for r in ("rxn00182_c0", "rxn00184_c0", "rxn00187_c0",
                                                                "rxn00085_c0", "rxn05466_c0") if r in m.reactions}
charge_out = sum(v * (list(m.reactions.get_by_id(r).metabolites)[0].charge or 0) for r, v in ex_g.items())

# ---- sediment: NH4-N pool vs methanogen NH4+ release ------------------------------------------------------------------
meta = pd.read_csv(S / "data/Cliff_Sample_Metadata_BGC_NMR.csv").set_index("Sample")
LAYER = {"D1": 5, "D2": 10}
CORES = [f"{s}_{c}" for s in ("R1", "R2", "R2A", "SF2") for c in "ABC"]
UN = CORES[:6]
nh4_per_ch4 = ex_g["EX_cpd00013_e0"] / ex_g["EX_cpd01024_e0"]
pool = {c: sum(meta.loc[f"{c}_{d}", "NH4"] * 0.7 * cm * 1e4 / 1e3 / 14.007 for d, cm in LAYER.items()) for c in UN}
ch4 = {c: float(meta.loc[[f"{c}_D1", f"{c}_D2"], "CH4_umol_m2_d"].mean()) for c in CORES}
nh4 = {c: float(meta.loc[[f"{c}_D1", f"{c}_D2"], "NH4"].mean()) for c in CORES}
release = {c: ch4[c] * nh4_per_ch4 / 1000 for c in UN}                  # mmol NH4+ m-2 d-1
years = {c: pool[c] / release[c] / 365.25 for c in UN}


def rho(cores):
    r = stats.spearmanr([nh4[c] for c in cores], [ch4[c] for c in cores])
    return [float(r.statistic), float(r.pvalue)]


def rnd(d, nd=4):
    return {k: round(float(v), nd) for k, v in d.items()}


out = {
    "model": str(MODEL.relative_to(S)),
    "growth_per_g_biomass": {
        "exchanges": rnd(ex_g), "nh4_ledger": rnd(n_g), "h_to_outside": rnd(h_g), "na_to_outside": rnd(na_g),
        "tma_N_in": round(-ex_g["EX_cpd00441_e0"], 3), "nh4_excreted": round(ex_g["EX_cpd00013_e0"], 3),
        "N_to_biomass": round(-ex_g["EX_cpd00441_e0"] - ex_g["EX_cpd00013_e0"], 3),
        "h_exported_net": round(ex_g["EX_cpd00067_e0"], 3), "net_charge_of_exchanges": round(charge_out, 3),
        "nh4_per_ch4_exported": round(nh4_per_ch4, 4),
        "fva": {r: [round(float(fva.loc[r, "minimum"]), 3), round(float(fva.loc[r, "maximum"]), 3)] for r in fva.index},
    },
    "zero_growth_per_TMA": {"ATP": round(atp0, 4), "exchanges": rnd(ex_0), "h_to_outside": rnd(h_0),
                            "na_to_outside": rnd(na_0), "nh4_ledger": rnd(n_0)},
    "transport_variants": variants,
    "names": {r: name[r] for r in set(n_g) | set(h_g) | set(na_g) | set(KEY) if r in name},
    "labels": KEY, "gpr": gpr,
    "sediment": {"pool_mmolN_m2_0_15cm": rnd(pool, 1), "release_mmol_m2_d_if_all_CH4_from_TMA": rnd(release, 3),
                 "pool_over_release_years": rnd(years, 1), "bulk_density_g_cm3": 0.7,
                 "nh4_mgN_kg_core_mean": rnd(nh4, 1), "spearman_nh4_vs_ch4": {"12_cores": rho(CORES), "6_unrestored": rho(UN)}},
}
json.dump(out, open(HERE / "methanogen_n_proton_ledger.json", "w"), indent=1)
print(json.dumps({k: out[k] for k in ("growth_per_g_biomass", "zero_growth_per_TMA", "transport_variants",
                                       "sediment")}, indent=1))
