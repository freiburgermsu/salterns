#!/usr/bin/env python
"""Gibbs energy of methanogenesis from trimethylamine (and DMA, MMA, methanol), from the ModelSEED database.

Source: the ModelSEEDDatabase clone at ~/Documents/ModelSEEDDatabase, read at the published `dev` branch with
`git show` (the working tree is a feature branch whose top-level `deltag` scalars are being retired). For every
compound the database keeps per-source formation energies under `thermodynamics` (kcal/mol):
  - 'eQuilibrator' (Noor et al. 2013; Alberty convention), 'dGPredictor' (Wang et al. 2021, retrained; Alberty),
  - 'Group contribution' (Jankowski et al. 2008; ModelSEED convention A, H+ = -9.5 kcal/mol),
and the historical top-level `deltag` ('canonical' here). Standard transformed energies: 1 M dissolved species,
pH 7, 25 C (eQuilibrator: ionic strength 0.25 M, pMg 3). Sources are never mixed within a reaction.
Each overall reaction is the full net reaction, every reactant and product included, and the script asserts that it is
balanced in every element and in charge using the database's own formula and charge for each species (the
protonated amines and NH4+ as the database writes them). The balance matters beyond bookkeeping: the group-contribution
energies (convention A) sit 9.7-10.2 kcal/mol per H atom below the eQuilibrator values for these compounds (9.55 of
it is the pH-7 transform, RT ln 10^7), so one unbalanced H would move that source by about 40 kJ; the uniform part of
the offset cancels only in a reaction balanced in H and charge with no free H+. What is left is a real difference of
method, recorded in `group_contribution_vs_eQuilibrator` (for TMA it comes mostly from the TMA species itself).
  TMA       4 (CH3)3NH+ + 6 H2O -> 9 CH4 + 3 CO2 + 4 NH4+
  DMA       2 (CH3)2NH2+ + 2 H2O -> 3 CH4 + CO2 + 2 NH4+
  MMA       4 CH3NH3+ + 2 H2O -> 3 CH4 + CO2 + 4 NH4+
  methanol  4 CH3OH -> 3 CH4 + CO2 + 2 H2O
ATP: the curated Methanolobus model's catabolic ATP per substrate (zero growth, ATP maximised;
../models/reports/methanogen/*curated.validation.json), giving the free energy available per ATP made.
Pathway steps: the database's own reaction energies for the steps in the model (methyltransferases carry no estimate:
their methyl-corrinoid proteins have no structure).
Speciation: the fraction of TMA and ammonium that is protonated at the measured pH of each site
(data/Cliff_Sample_Metadata_BGC_NMR.csv: 'pH_YSI', water, field YSI probe as the Methods state; 'pH', taken to be the
sediment pH because it sits among the lab's sediment measurements, which the sheet does not say outright), with the
standard 25 C pKa values 9.80 for (CH3)3NH+ and 9.25 for NH4+ (handbook values, not re-checked here; the cores were
22-27 C, ignored).
In-situ form: at these pH values the CO2 made is mostly bicarbonate, so the same reaction is also evaluated as
4 (CH3)3NH+ + 9 H2O -> 9 CH4 + 3 HCO3- + 4 NH4+ + 3 H+ (balance asserted the same way). It has free H+, which each source
values differently (canonical 0, eQuilibrator +1.35, group contribution -9.5 kcal/mol; dGPredictor none).
Run: ~/Documents/py_venv/bin/python tma_thermodynamics.py -> tma_thermodynamics.json
"""
import json
import re
import subprocess
from collections import Counter

import pandas as pd
from pathlib import Path

HERE = Path(__file__).resolve().parent
M = HERE.parent
S = HERE.parents[2]
PKA = {"TMA": 9.80, "NH4": 9.25}                                          # 25 C, CRC Handbook
DB = Path.home() / "Documents/ModelSEEDDatabase"
REF = "dev"
KJ = 4.184
SENT = 1e6                                                                 # 10000000 = no estimate

RXN_OVERALL = {
    "TMA": ({"cpd00441": -4, "cpd00001": -6, "cpd01024": 9, "cpd00011": 3, "cpd00013": 4}, 4, 9),
    "DMA": ({"cpd00425": -2, "cpd00001": -2, "cpd01024": 3, "cpd00011": 1, "cpd00013": 2}, 2, 3),
    "MMA": ({"cpd00187": -4, "cpd00001": -2, "cpd01024": 3, "cpd00011": 1, "cpd00013": 4}, 4, 3),
    "methanol": ({"cpd00116": -4, "cpd01024": 3, "cpd00011": 1, "cpd00001": 2}, 4, 3),
}
STEPS = {"rxn24612": "MttB/MttC: TMA -> DMA + methyl-MttC", "rxn24613": "MtbA: methyl-MttC + CoM -> CH3-S-CoM",
         "rxn24610": "MtbB/MtbC: DMA -> MMA + methyl-MtbC", "rxn24608": "MtmB/MtmC: MMA -> NH4+ + methyl-MtmC",
         "rxn03127": "Mcr: CH3-S-CoM + CoB-SH -> CH4 + CoM-S-S-CoB",
         "rxn03020": "Mtr: CH3-H4MPT + CoM <-> CH3-S-CoM + H4MPT (run in reverse)",
         "rxn00062": "ATP + H2O -> ADP + Pi", "rxn00085": "GOGAT: 2 Glu + NADP+ <-> Gln + 2-OG + NADPH"}
SOURCES = ("eQuilibrator", "Group contribution", "dGPredictor")


def git(*a):
    return subprocess.run(["git", "-C", str(DB), *a], capture_output=True, text=True, check=True).stdout


def records(kind, ids):
    out = {}
    for f in git("ls-tree", "--name-only", REF, "Biochemistry/").split():
        if f.split("/")[-1].startswith(kind + "_") and f.endswith(".json"):
            d = json.loads(git("show", f"{REF}:{f}"))
            for r in (d if isinstance(d, list) else d.values()):
                if isinstance(r, dict) and r.get("id") in ids:
                    out[r["id"]] = r
    assert set(ids) <= set(out), set(ids) - set(out)
    return out


RXN_INSITU = {"cpd00441": -4, "cpd00001": -9, "cpd01024": 9, "cpd00242": 3, "cpd00013": 4, "cpd00067": 3}
cpds = sorted({c for st, _, _ in RXN_OVERALL.values() for c in st} | set(RXN_INSITU))
C = records("compound", cpds)
R = records("reaction", list(STEPS))


def atoms(c):
    """Element counts of a compound from the database formula, e.g. C3H10N -> {C: 3, H: 10, N: 1}."""
    f = C[c]["formula"]
    assert re.fullmatch(r"([A-Z][a-z]?\d*)+", f), f
    n = Counter()
    for el, k in re.findall(r"([A-Z][a-z]?)(\d*)", f):
        n[el] += int(k or 1)
    return n


def balance(st):
    """Element and charge totals of each side; the reaction must balance in all of them."""
    side = {"reactants": Counter(), "products": Counter()}
    for c, n in st.items():
        tot = side["products" if n > 0 else "reactants"]
        for el, k in atoms(c).items():
            tot[el] += abs(n) * k
        tot["charge"] += abs(n) * int(C[c]["charge"])
    keys = sorted(set(side["reactants"]) | set(side["products"]), key=lambda k: (k == "charge", k))
    out = {s_: {k: side[s_][k] for k in keys} for s_ in side}
    out["balanced"] = all(side["reactants"][k] == side["products"][k] for k in keys)
    return out


def equation(st):
    def sp(c):
        z = int(C[c]["charge"])
        return C[c]["formula"] + {0: "", 1: "+", -1: "-"}.get(z, f"{z:+d}")
    lhs = " + ".join(f"{-n} {sp(c)}" for c, n in st.items() if n < 0)
    rhs = " + ".join(f"{n} {sp(c)}" for c, n in st.items() if n > 0)
    return f"{lhs} -> {rhs}"


def dg_formation(c, src):
    v = C[c]["deltag"] if src == "canonical" else C[c]["thermodynamics"].get(src, [None])[0]
    return None if v is None or abs(v) >= SENT else float(v)


val = json.load(open(next((M / "models/reports/methanogen").glob("*__curated.validation.json"))))
cat = val["validation_curated"]["catabolic_per_mol_substrate"]
ATP = {"TMA": cat["TMA"]["methanogenic"]["ATP"], "DMA": cat["DMA"]["methanogenic"]["ATP"],
       "MMA": cat["MMA"]["methanogenic"]["ATP"], "methanol": None}       # the model cannot use methanol

overall = {}
for sub, (st, n_sub, n_ch4) in RXN_OVERALL.items():
    bal = balance(st)
    assert bal["balanced"], (sub, bal)                                    # every element and the charge
    overall[sub] = {"stoichiometry": st, "equation": equation(st), "balance": bal, "n_substrate": n_sub,
                    "n_CH4": n_ch4}
    for src in ("canonical",) + SOURCES:
        f = {c: dg_formation(c, src) for c in st}
        if any(v is None for v in f.values()):
            overall[sub][src] = None
            continue
        g = sum(n * f[c] for c, n in st.items()) * KJ                     # kJ per reaction as written
        e = {"kJ_per_reaction": round(g, 1), "kJ_per_substrate": round(g / n_sub, 1),
             "kJ_per_CH4": round(g / n_ch4, 1)}
        if ATP[sub]:
            e["kJ_per_ATP"] = round(-g / n_sub / ATP[sub], 1)
        overall[sub][src] = e

# the in-situ form: CO2 as bicarbonate, three free H+ (each source's own H+ value; none for dGPredictor)
bal = balance(RXN_INSITU)
assert bal["balanced"], bal
insitu = {"stoichiometry": RXN_INSITU, "equation": equation(RXN_INSITU), "balance": bal,
          "H+_formation_kcal": {src: dg_formation("cpd00067", src) for src in ("canonical",) + SOURCES}}
for src in ("canonical",) + SOURCES:
    f = {c: dg_formation(c, src) for c in RXN_INSITU}
    insitu[src] = (None if any(v is None for v in f.values()) else
                   round(sum(n * f[c] for c, n in RXN_INSITU.items()) * KJ, 1))

# protonated fraction at the measured pH of each site
meta = pd.read_csv(S / "data/Cliff_Sample_Metadata_BGC_NMR.csv").set_index("Sample")
spec = {}
for site in ("R1", "R2", "SF2", "R2A"):
    rows = meta[meta.index.str.match(rf"^{site}_[ABC]_D[12]$")]
    spec[site] = {}
    for col, lab in (("pH", "sediment_pH"), ("pH_YSI", "water_pH")):
        ph = rows[col].astype(float)
        spec[site][lab] = [round(ph.min(), 2), round(ph.max(), 2)]
        for sp, pka in PKA.items():                                       # % in the protonated (cation) form
            spec[site][f"{sp}_protonated_pct_{lab}"] = [round(100 / (1 + 10 ** (v - pka)), 2)
                                                         for v in (ph.max(), ph.min())]
# neutral TMA sits RT ln10 (pKa - 7) above the cation at pH 7: the standard-state shift if written as the neutral base
neutral_shift = round(8.314462618e-3 * 298.15 * 2.302585093 * (PKA["TMA"] - 7), 1)

# group contribution against eQuilibrator: per-H offset of each species, and how much of the TMA reaction's gap is
# the TMA species' departure from the uniform offset of the other species
gc = {c: (C[c]["thermodynamics"]["Group contribution"][0] - C[c]["thermodynamics"]["eQuilibrator"][0]) for c in cpds}
per_h = {c: round(gc[c] / atoms(c)["H"], 3) for c in cpds if atoms(c)["H"]}
st_tma = RXN_OVERALL["TMA"][0]
others = sorted(per_h[c] for c in st_tma if c != "cpd00441" and c in per_h)
uniform = others[len(others) // 2]                                         # median of H2O, CH4, NH4+
gap = sum(n * gc[c] for c, n in st_tma.items()) * KJ
from_tma = st_tma["cpd00441"] * (gc["cpd00441"] - uniform * atoms("cpd00441")["H"]) * KJ
gc_vs_eq = {"kcal_per_H": per_h, "uniform_kcal_per_H_used": uniform, "TMA_reaction_gap_kJ": round(gap, 1),
            "TMA_reaction_gap_from_TMA_species_kJ": round(from_tma, 1)}

steps = {}
for rid, lab in STEPS.items():
    th = R[rid].get("thermodynamics", {})
    steps[rid] = {"label": lab, "definition": R[rid].get("definition"),
                  **{src: (None if src not in th or abs(th[src][0]) >= SENT else
                           [round(th[src][0] * KJ, 1), round(th[src][1] * KJ, 1), th[src][2]]) for src in SOURCES},
                  "canonical_kJ": (None if R[rid].get("deltag") is None or abs(R[rid]["deltag"]) >= SENT
                                   else round(R[rid]["deltag"] * KJ, 1)), "reversibility": R[rid].get("reversibility"),
                  "database_status": R[rid].get("status")}

out = {"database": str(DB), "ref": REF, "commit": git("rev-parse", "--short", REF).strip(),
       "commit_date": git("log", "-1", "--format=%ad", "--date=short", REF).strip(),
       "conditions": "standard transformed: 1 M dissolved species, pH 7, 25 C (eQuilibrator: I 0.25 M, pMg 3)",
       "units": "kJ/mol (database kcal/mol x 4.184)",
       "compounds_kcal": {c: {"name": C[c]["name"], "formula": C[c]["formula"], "charge": C[c]["charge"],
                              "canonical": C[c]["deltag"], **{s: C[c]["thermodynamics"].get(s) for s in SOURCES}}
                          for c in cpds},
       "model_ATP_per_substrate": ATP, "overall": overall, "insitu_bicarbonate_TMA": insitu,
       "speciation": {"pKa_25C": PKA, "by_site": spec, "neutral_TMA_standard_shift_kJ_per_TMA_at_pH7": neutral_shift},
       "group_contribution_vs_eQuilibrator": gc_vs_eq,
       "steps": steps}
json.dump(out, open(HERE / "tma_thermodynamics.json", "w"), indent=1)
print(json.dumps({k: out[k] for k in ("commit", "commit_date", "overall", "steps")}, indent=1))
