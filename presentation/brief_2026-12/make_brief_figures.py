#!/usr/bin/env python
"""make_brief_figures.py -- the charts and numbers of the December 2026 status deck of the salterns methane study.

Same look as the EmilyKin and codiffusion_bioreactor brief decks (prFBA palette, Carlito charts on the
deck's paper colour). Every number the deck prints is computed here from the repository's result files and
written to figure_data.json, which make_brief_pptx.py reads; re-running both scripts after an upstream
result changes updates the text and the charts together. Three manuscript figures (1, 7 and 10) are copied
in unchanged from the scripts that make them (FIGURES.md).

  ~/Documents/py_venv/bin/python presentation/brief_2026-12/make_brief_figures.py   (from the repository root)
  -> presentation/brief_2026-12/F_*.png, figure_data.json

Categorical colours (teal, orange, navy, grey) were checked for colour-blind separation: every pair keeps
an OKLab distance of at least 14 under protan, deutan and tritan simulation, and at least 17 for normal vision.
"""
import csv
import glob
import json
import os
import shutil
from statistics import median

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
os.chdir(ROOT)
RA = "reassembly_2026"
MOD = f"{RA}/modelling_2026"
RS = json.load(open(f"{RA}/read_survey_current.json"))
RSV = f"{RA}/{RS['results']}"                      # read survey v2 results

for _f in glob.glob("/usr/share/fonts/truetype/crosextra/Carlito-*.ttf"):
    font_manager.fontManager.addfont(_f)

TEAL, ORANGE, NAVY, GREY = "#028090", "#E8871A", "#2E3F8F", "#9AA6AB"
DEEP, DARK, SLATE, GRID, PAPER = "#05343D", "#10292E", "#5B7179", "#DCE6E6", "#FAFCFC"
SEQ = ["#05343D", "#028090", "#7FBFC7", "#D3E6E8"]   # one-hue ramp: in a MAG ... unassembled
plt.rcParams.update({
    "font.family": "Carlito", "font.size": 22, "axes.labelsize": 22, "xtick.labelsize": 20, "ytick.labelsize": 20,
    "legend.fontsize": 19, "axes.edgecolor": SLATE, "axes.labelcolor": DARK, "xtick.color": DARK, "ytick.color": DARK,
    "text.color": DARK, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRID,
    "grid.linewidth": 1.0, "axes.axisbelow": True, "figure.dpi": 120, "savefig.dpi": 120, "savefig.facecolor": PAPER,
    "figure.facecolor": PAPER, "axes.facecolor": PAPER, "hatch.color": "#FFFFFF", "hatch.linewidth": 1.6,
})
UNRESTORED = ["R1_A", "R1_B", "R1_C", "R2_A", "R2_B", "R2_C"]
FD = {}


def save(fig, name):
    fig.savefig(os.path.join(HERE, name), bbox_inches="tight", pad_inches=0.15)
    plt.close(fig)
    print("wrote", name)


def tsv(path):
    return list(csv.DictReader(open(path), delimiter="\t"))


def rng(vals, scale=1.0, nd=0):
    vals = [v * scale for v in vals]
    return [round(min(vals), nd), round(max(vals), nd)]


# ----------------------------------------------------------------------------------------- the sites
def fig_sites():
    rows = list(csv.DictReader(open("data/Cliff_Sample_Metadata_BGC_NMR.csv")))
    cores = {}
    for r in rows:
        site, core = r["Site"].strip(), r["Core"].strip()
        key = f"{site}_{core}"
        cores.setdefault(key, {"site": site, "core": core, "rest": r["Restoration"].strip(), "ch4": [],
                               "sal": []})
        cores[key]["ch4"].append(float(r["CH4_umol_m2_d"]))
        cores[key]["sal"].append(float(r["Salinity"]))
    order = [k for s in ("R1", "R2", "SF2", "R2A") for k in sorted(cores) if cores[k]["site"] == s]
    ch4 = {k: sum(cores[k]["ch4"]) / len(cores[k]["ch4"]) for k in order}
    rest = {k: cores[k]["rest"] for k in order}
    colours = {"Unrestored": ORANGE, "Restored": TEAL, "Reference": NAVY}
    fig, ax = plt.subplots(figsize=(15, 6.6))
    x = list(range(len(order)))
    ax.bar(x, [ch4[k] for k in order], color=[colours[rest[k]] for k in order], width=0.7)
    for i, k in enumerate(order):
        v = ch4[k]
        ax.text(i, max(v, 0) + 25, f"{v:,.0f}", ha="center", va="bottom", fontsize=17 if v > 100 else 15,
                color=DARK if v > 100 else SLATE)
    ax.axhline(0, color=SLATE, lw=1.2)
    ax.set_xticks(x, [k.replace("_", " ") for k in order], rotation=0)
    ax.set_ylabel("measured CH₄ flux (µmol m⁻² d⁻¹)")
    ax.grid(axis="x", visible=False)
    ax.legend(handles=[Patch(color=colours[c], label=lab) for c, lab in
                       (("Unrestored", "unrestored salterns (R1, R2)"), ("Restored", "restored saltern (SF2)"),
                        ("Reference", "reference marsh (R2A)"))],
              loc="upper right", frameon=False)
    save(fig, "F_sites.png")
    un = [ch4[k] for k in order if rest[k] == "Unrestored"]
    other = [ch4[k] for k in order if rest[k] != "Unrestored"]
    sal_un = [s for k in order if rest[k] == "Unrestored" for s in cores[k]["sal"]]
    sal_ot = [s for k in order if rest[k] != "Unrestored" for s in cores[k]["sal"]]
    FD["sites"] = {"n_cores": len(order), "n_sediment_samples": len(rows), "ch4_unrestored": rng(un),
                   "ch4_other": rng(other), "salinity_unrestored": rng(sal_un), "salinity_other": rng(sal_ot),
                   "ch4_by_core": {k: round(ch4[k], 1) for k in order}}


# ----------------------------------------------------------------------------------------- the MAG sets
def fig_magsets():
    num = json.load(open(f"{RA}/manuscript_numbers_2026-11-19.json"))
    t = num["totals"]
    summ = json.load(open(f"{RA}/comparison_rollout/summary.json"))
    sets = [("Original\n2020", t["orig2020_kept"], t["orig2020_hq"], num["pooled_orig2020_med_n50"] / 1000, GREY),
            ("First pass\n2026", t["kbase2026_kept"], t["kbase2026_hq"], num["pooled_kbase2026_med_n50"] / 1000, NAVY),
            ("Second pass\n2026", t["new_kept"], t["new_hq"], num["pooled_new_med_n50"] / 1000, TEAL)]
    fig, (a, b) = plt.subplots(1, 2, figsize=(15, 6.6), gridspec_kw={"width_ratios": [1.35, 1], "wspace": 0.32})
    x = range(len(sets))
    for i, (lab, kept, hq, n50, c) in enumerate(sets):
        a.bar(i, hq, color=c, width=0.62)
        a.bar(i, kept - hq, bottom=hq, color=c, alpha=0.45, width=0.62, hatch="//")
        a.text(i, kept + 15, f"{kept:,}", ha="center", va="bottom", fontsize=19)
        a.text(i, hq / 2, f"{hq}\nHQ", ha="center", va="center", fontsize=17, color="white")
        b.bar(i, n50, color=c, width=0.62)
        b.text(i, n50 + 0.4, f"{n50:.1f}", ha="center", va="bottom", fontsize=19)
    for ax in (a, b):
        ax.set_xticks(list(x), [s[0] for s in sets], fontsize=18)
        ax.grid(axis="x", visible=False)
    a.set_ylabel("per-sample MAGs kept")
    a.set_title("a  MAGs passing one QC rule", loc="left", fontsize=21)
    a.legend(handles=[Patch(color=SLATE, label="high quality (≥ 90 % / < 5 %)"),
                      Patch(facecolor=SLATE, alpha=0.45, hatch="//", label="medium quality")],
              loc="upper left", frameon=False, fontsize=16)
    a.set_ylim(0, 1080)
    b.set_ylabel("median MAG N50 (kb)")
    b.set_title("b  Contiguity", loc="left", fontsize=21)
    b.set_ylim(0, 21.5)
    save(fig, "F_magsets.png")
    f = summ["final"]
    FD["magsets"] = {
        "orig_total": t["orig2020_mags"], "orig_kept": t["orig2020_kept"], "orig_hq": t["orig2020_hq"],
        "first_kept": t["kbase2026_kept"], "first_hq": t["kbase2026_hq"], "first_mags_all": summ["n_mags"]["first_pass"],
        "first_species": summ["n_species"]["first_pass"],
        "second_kept": t["new_kept"], "second_hq": t["new_hq"],
        "n50_orig": round(num["pooled_orig2020_med_n50"] / 1000, 1), "n50_first": round(num["pooled_kbase2026_med_n50"] / 1000, 1),
        "n50_second": round(num["pooled_new_med_n50"] / 1000, 1),
        "coasm_bins": summ["coassembly"]["bins"], "coasm_kept": summ["coassembly"]["kept"], "coasm_hq": summ["coassembly"]["kept_hq"],
        "final_mags": f["mags"], "final_species": f["species"], "final_hq_reps": f["hq_representatives"],
        "final_archaeal_species": f["archaeal_species"], "orig_species": summ["n_species"]["original"],
        "orig_archaeal_species": summ["archaeal_species"]["original"], "orig_dereplicated": summ["n_mags"]["original"],
        "originals_recovered": f["originals_recovered_setwide"], "species_rollout_only": f["species_rollout_only"],
        "species_coasm_only": f["species_coassembly_only"], "species_both": f["species_both"],
    }


# ----------------------------------------------------------------------------------------- guilds
def fig_guilds():
    g = json.load(open(f"{RA}/comparison_rollout/final_guilds_summary.json"))
    rows = [("MPn consumers (phnJ)", g["rast_mepn"]["rast_species"], g["guilds"]["mepn_consumer"]["species"]),
            ("Betaine reducers (grdH, grdI)", g["rast_betaine"]["rast_species"], g["guilds"]["betaine_reducer"]["species"]),
            ("Methanogens (mcrA)", None, g["guilds"]["methanogen"]["species"]),
            ("TMA producers (cutC+D or cntA+B)", None, g["guilds"]["tma_producer"]["species"])]
    fig, ax = plt.subplots(figsize=(15, 6.0))
    y = list(range(len(rows)))[::-1]
    h = 0.36
    for yi, (lab, old, new) in zip(y, rows):
        if old is None:
            ax.text(0.4, yi + h / 2, "no 2020 guild", va="center", fontsize=16, color=SLATE)
        else:
            ax.barh(yi + h / 2, old, height=h, color=GREY)
            ax.text(old + 0.4, yi + h / 2, str(old), va="center", fontsize=18)
        ax.barh(yi - h / 2, new, height=h, color=TEAL)
        ax.text(new + 0.4, yi - h / 2, str(new), va="center", fontsize=18)
    ax.set_yticks(y, [r[0] for r in rows])
    ax.set_xlabel("species carrying the guild marker")
    ax.grid(axis="y", visible=False)
    ax.set_xlim(0, 44)
    ax.legend(handles=[Patch(color=GREY, label="2020: RAST on the 310 original MAGs"),
                       Patch(color=TEAL, label="2026: KOfam on the 585 final species")],
              loc="lower right", frameon=False)
    save(fig, "F_guilds.png")
    FD["guilds"] = {
        "mepn_species": g["guilds"]["mepn_consumer"]["species"], "mepn_mags": g["guilds"]["mepn_consumer"]["mags"],
        "mepn_rhodobacteraceae": g["mepn_species_rhodobacteraceae"], "mepn_haloarchaea": g["mepn_species_haloarchaea"],
        "betaine_species": g["guilds"]["betaine_reducer"]["species"], "betaine_mags": g["guilds"]["betaine_reducer"]["mags"],
        "betaine_bacillota": g["betaine_species_by_phylum"]["Bacillota"],
        "methanogen_species": g["guilds"]["methanogen"]["species"], "methanogen_mags": g["guilds"]["methanogen"]["mags"],
        "tma_complete": g["guilds"]["tma_producer"]["species"], "cutC_only_mags": g["tma_cutC_without_cutD_mags"],
        "cntA_only_mags": g["tma_cntA_without_cntB_mags"], "grdH_before": g["grdH_genes_prodigal_only"],
        "grdH_after": g["grdH_genes_after_rescue"], "mttB_without_mcrA": g["mttB_family_without_mcrA_mags"],
        "rast_mepn_species": g["rast_mepn"]["rast_species"], "rast_mepn_recovered": g["rast_mepn"]["recovered_with_call"],
        "mepn_new_species": g["rast_mepn"]["further_final_species_without_original"],
        "rast_betaine_species": g["rast_betaine"]["rast_species"], "albimonas_mepn": g["albimonas"]["mepn_mags"],
        "albimonas_mags": g["albimonas"]["mags"],
    }


# ----------------------------------------------------------------------------------------- read survey
GUILD_ROWS = [("methanogen", "Methanogens (mcrA)"), ("mepn_consumer", "MPn consumers (phnJ)"),
              ("betaine_reducer", "Betaine reducers (grdI)"), ("tma_candidate_one_sided", "TMA genes (cutC, cntA)")]


def fig_reads():
    summ = {r["guild"]: r for r in tsv(f"{RSV}/key_unrestored_cores_summary.tsv")}
    per = tsv(f"{RSV}/key_unrestored_cores.tsv")             # per sample; pooled below, weighted by reads
    fig, (a, b) = plt.subplots(1, 2, figsize=(15, 6.4), gridspec_kw={"width_ratios": [1, 1.15], "wspace": 0.08},
                               sharey=True)
    y = list(range(len(GUILD_ROWS)))[::-1]
    out = {}
    for yi, (g, lab) in zip(y, GUILD_ROWS):
        r = summ[g]
        med, lo, hi = (float(r[f"fold_read_vs_MAG_{k}"]) for k in ("median", "min", "max"))
        a.plot([lo, hi], [yi, yi], color=TEAL, lw=3, solid_capstyle="round")
        a.plot([med], [yi], "o", ms=13, color=TEAL, mec=PAPER, mew=2)
        a.text(hi * 1.12, yi, f"{med:.1f}×", va="center", fontsize=18)
        rows = [x for x in per if x["guild"] == g and x["proxy_reads"] not in ("", "nan")]
        n = sum(float(x["proxy_reads"]) for x in rows)
        fr = [sum(float(x["proxy_reads"]) * float(x[f"proxy_reads_frac_{k}"]) for x in rows) / n
              for k in ("kept_mag", "other_bin", "unbinned", "unassembled")]
        left = 0
        for f, c in zip(fr, SEQ):
            b.barh(yi, f * 100, left=left, color=c, height=0.56, edgecolor=PAPER, linewidth=2)
            if f > 0.09:
                b.text(left + f * 50, yi, f"{100 * f:.0f}", ha="center", va="center", fontsize=17,
                       color="white" if c in SEQ[:2] else DARK)
            left += f * 100
        out[g] = {"fold_median": round(med, 4), "fold_range": [round(lo, 2), round(hi, 2)], "pooled_reads": int(n),
                  "frac_in_mag": round(fr[0], 3), "frac_unassembled": round(fr[3], 3)}
    a.set_xscale("log")
    a.axvline(1, color=SLATE, lw=1.2, ls="--")
    a.set_xlim(0.7, 40)
    a.set_xticks([1, 2, 5, 10, 20], ["1", "2", "5", "10", "20"])
    a.set_yticks(y, [lab for _, lab in GUILD_ROWS])
    a.set_xlabel("guild abundance, reads ÷ MAGs")
    a.set_title("a  Reads hold more of each guild", loc="left", fontsize=21)
    a.grid(axis="y", visible=False)
    b.set_xlim(0, 100)
    b.set_xlabel("% of the guild's marker reads")
    b.set_title("b  Where the marker reads lie (pooled)", loc="left", fontsize=21)
    b.grid(axis="y", visible=False)
    b.legend(handles=[Patch(color=c, label=l) for c, l in zip(SEQ, ("in a kept MAG", "other bin", "unbinned contig",
                                                                       "unassembled"))],
             loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=4, frameon=False, fontsize=16, handlelength=1.2,
             columnspacing=1.0)
    save(fig, "F_reads.png")
    FD["reads"] = out
    # the unassembled share of all marker reads by site (single-copy genes), the assembly limit
    FD["read_survey"] = {"version": RS["version"]}


def fig_mcra():
    rows = tsv(f"{MOD}/synthesis/mcrA_genus_placement.tsv")
    for r in rows:
        for k in ("reads", "kept_mag", "other_bin", "unbinned", "unassembled"):
            r[k] = int(r[k])
    total = sum(r["reads"] for r in rows)
    top = rows[:4]
    rest = rows[4:]
    other = {"genus": f"{len(rest)} other genera", "group": "mostly methylotrophic",
             **{k: sum(r[k] for r in rest) for k in ("reads", "kept_mag", "other_bin", "unbinned", "unassembled")}}
    show = top + [other]
    fig, ax = plt.subplots(figsize=(15, 6.0))
    y = list(range(len(show)))[::-1]
    for yi, r in zip(y, show):
        left = 0
        for k, c in zip(("kept_mag", "other_bin", "unbinned", "unassembled"), SEQ):
            ax.barh(yi, r[k], left=left, color=c, height=0.6, edgecolor=PAPER, linewidth=2)
            left += r[k]
        ax.text(left + 6, yi, f"{100 * r['reads'] / total:.1f} %  ({r['reads']} reads)", va="center", fontsize=18)
    labels = [f"{r['genus']}\n{r['group']}" for r in show]
    ax.set_yticks(y, labels, fontsize=18)
    for t, r in zip(ax.get_yticklabels(), show):
        if r is not other:
            t.set_fontstyle("normal")
    ax.set_xlabel(f"mcrA reads in the 12 unrestored-core samples (n = {total})")
    ax.set_xlim(0, 640)
    ax.grid(axis="y", visible=False)
    ax.legend(handles=[Patch(color=c, label=l) for c, l in zip(SEQ, ("in a kept MAG", "other bin",
                                                                       "unbinned contig", "unassembled"))],
              loc="lower right", frameon=False, fontsize=17)
    save(fig, "F_mcrA.png")
    by_group = {}
    for r in rows:
        by_group[r["group"]] = by_group.get(r["group"], 0) + r["reads"]
    non_lobus = [r for r in rows if r["genus"] != "Methanolobus"]
    FD["mcrA"] = {
        "reads": total, "genus_share": {r["genus"]: round(r["reads"] / total, 3) for r in top},
        "group_share": {k: round(v / total, 3) for k, v in by_group.items()},
        "methanolobus_in_mag": round(rows[0]["kept_mag"] / rows[0]["reads"], 3),
        "non_methanolobus_unassembled": round(sum(r["unassembled"] for r in non_lobus) / sum(r["reads"] for r in non_lobus), 3),
        "n_genera": len(rows),
    }


# ----------------------------------------------------------------------------------------- correlations
def fig_corr():
    new = list(csv.DictReader(open("correlational/final585/guild_methane_correlations_final585.csv")))
    old = list(csv.DictReader(open("correlational/r232/guild_methane_correlations_r232.csv")))

    def pick(rows, guild, basis):
        for r in rows:
            if r["guild"] == guild and r["basis"] == basis and r["cores"] == "12 cores":
                return float(r["spearman_rho"]), float(r["null_frac_ge_rho"])
    entries = [("MPn consumers (phnJ)\n310 original MAGs", old, "mepn_consumer"),
               ("MPn consumers", new, "mepn_consumer"), ("Betaine reducers", new, "betaine_reducer"),
               ("Methanolobus", new, "methanogen"), ("TMA-gene species", new, "tma_candidate_one_sided"),
               ("All archaea", new, "archaea")]
    fig, ax = plt.subplots(figsize=(15, 6.8))
    y = list(range(len(entries)))[::-1]
    h = 0.36
    out = {}
    for yi, (lab, rows, g) in zip(y, entries):
        for off, basis, c in ((h / 2, "raw", NAVY), (-h / 2, "DNA-normalised", TEAL)):
            rho, null = pick(rows, g, basis)
            ax.barh(yi + off, 100 * null, height=h, color=c)
            ax.text(100 * null + 0.8, yi + off, f"{100 * null:.1f} %   (ρ = {rho:.2f})", va="center", fontsize=16)
            out[f"{'old_' if rows is old else ''}{g}_{'dna' if basis != 'raw' else 'raw'}"] = [round(rho, 3), round(null, 4)]
    ax.axvline(5, color=ORANGE, lw=2, ls="--")
    ax.text(5.6, y[0] + 0.62, "5 %: specific to the guild", color=DARK, fontsize=16, va="center")
    ax.axhline(y[0] - 0.5, color=SLATE, lw=1)
    ax.set_yticks(y, [e[0] for e in entries], fontsize=18)
    ax.set_xlabel("random species sets of the same size that correlate with CH₄ as well (% of 4,000)")
    ax.set_xlim(0, 75)
    ax.grid(axis="y", visible=False)
    ax.legend(handles=[Patch(color=NAVY, label="areal abundance"), Patch(color=TEAL, label="abundance ÷ soil DNA")],
              loc="lower right", frameon=False)
    save(fig, "F_corr.png")
    s = json.load(open("correlational/final585/summary_final585.json"))
    nn = json.load(open("correlational/final585/network_sensitivity_final585/summary.json"))
    FD["corr"] = {**out, "per_species_q05": s["per_species_q05_raw"], "n_species": s["n_species"],
                  "network_nodes": s["network_nodes"], "network_edges": s["network_edges"], "fdr_pass": s["fdr_pass"],
                  "louvain_Q": s["louvain_Q"], "modules": s["louvain_modules"],
                  "null_n": nn["null"]["n"], "null_edges": [nn["null"]["edges_min"], nn["null"]["edges_max"]],
                  "obs_edges_all": nn["observed"]["glasso_edges"], "null_frac_Q_ge": nn["null"]["frac_Q_ge_obs"]}
    six = [r for r in new if r["guild"] == "mepn_consumer" and r["cores"] == "6 unrestored" and r["basis"] != "raw"][0]
    FD["corr"]["mepn_dna_six"] = [round(float(six["spearman_rho"]), 2), round(float(six["p"]), 3),
                                  round(float(six["null_frac_ge_rho"]), 3)]


def fig_ceiling():
    rows = tsv(f"{MOD}/community_eval/input_signal_check.tsv")
    for r in rows:
        r["rho"], r["p"] = float(r["spearman_rho"]), float(r["exact_p"])
    rows.sort(key=lambda r: -abs(r["rho"]))
    top = rows[:12]
    community = ("abundance", "biomass", "rel.", "MePn", "methanogen", "betaine-reducer", "archaea", "species")
    fig, ax = plt.subplots(figsize=(13, 7.4))
    y = list(range(len(top)))[::-1]
    for yi, r in zip(y, top):
        is_comm = any(w in r["input"] for w in community)
        ax.barh(yi, r["rho"], color=TEAL if is_comm else NAVY, height=0.62)
        ax.text(r["rho"] + (0.03 if r["rho"] >= 0 else -0.03), yi, f"p = {r['p']:.2f}", va="center",
                ha="left" if r["rho"] >= 0 else "right", fontsize=17)
    for v in (-0.886, 0.886):
        ax.axvline(v, color=ORANGE, lw=2, ls="--")
    ax.text(0.86, y[0] + 0.85, "p < 0.05 needs |ρ| ≥ 0.89 (n = 6)", ha="right", va="center", fontsize=18, color=DARK)
    ax.axvline(0, color=SLATE, lw=1.2)
    nice = {"Betaine": "glycine betaine (porewater)", "SO4_S": "sulfate", "NO3": "nitrate",
            "soil DNA (mean of depths)": "soil DNA", "mepn_consumer rel. abundance": "MPn-consumer rel. abundance",
            "all binned species biomass (areal)": "all MAG biomass (areal)", "Salinity": "salinity",
            "Methanol": "methanol", "Lactate": "lactate", "Trehalose": "trehalose"}
    names = [nice.get(r["input"], r["input"].replace("_", " ")) for r in top]
    ax.set_yticks(y, names, fontsize=18)
    ax.set_xlim(-1.08, 1.08)
    ax.set_ylim(-0.7, y[0] + 1.3)
    ax.set_xlabel("Spearman ρ with measured CH₄, six unrestored cores")
    ax.grid(axis="y", visible=False)
    ax.legend(handles=[Patch(color=NAVY, label="measured in the cores"), Patch(color=TEAL, label="from the metagenomes")],
              loc="lower right", frameon=False, fontsize=18)
    save(fig, "F_ceiling.png")
    FD["ceiling"] = {"n_inputs": len(rows), "n_p05": sum(r["p"] < 0.05 for r in rows),
                     "best": [rows[0]["input"], round(rows[0]["rho"], 2), round(rows[0]["p"], 3)],
                     "n_shown": len(top), "rest_max_abs_rho": round(max(abs(r["rho"]) for r in rows[12:]), 2)}


# ----------------------------------------------------------------------------------------- the old fit
def fig_oldfit():
    nb = json.load(open("clauded_insights/modelling_numbers_r232.json"))["MePn"]["0.07"]
    cb = json.load(open("clauded_insights/modelling_consistent_basis_r232.json"))["areal"]
    new = json.load(open(f"{MOD}/simulations/figure7_final_stats.json"))["MePn_0.07_38"]
    steps = [("Draft text\nboth axes ÷ DNA", nb["notebook_fits_json"]),
             ("Submitted Fig. 7\nmeasured ÷ DNA", nb["DNA_normalised_as_submitted"]),
             ("'Areal'\ninput still ÷ DNA", nb["raw_areal"]),
             ("Consistent\nbasis", cb["MePn_0.07_20"]),
             ("3 artefact models\nrepaired", cb["MePn_0.07_20_repaired"]),
             ("2026 models\n38 species", new)]
    fig, ax = plt.subplots(figsize=(15, 6.6))
    x = list(range(len(steps)))
    r2 = [s[1]["pearson_r2"] for s in steps]
    rho = [s[1]["spearman_rho"] for s in steps]
    ax.bar(x, r2, color=[GREY] * 3 + [TEAL] * 3, width=0.6)
    for i, v in enumerate(r2):
        ax.text(i, v + 0.03, f"R² {v:.2f}", ha="center", va="bottom", fontsize=17)
    ax.plot(x, rho, "D", ms=13, color=ORANGE, mec=PAPER, mew=2, zorder=5)
    for i, v in enumerate(rho):
        below = abs(v - r2[i]) < 0.15 and v < 0.4               # keep clear of the R² label above a short bar
        ax.text(i + 0.13, v - (0.09 if below else 0), f"ρ {v:+.2f}", ha="left", va="center", fontsize=16, color=DARK)
    ax.axhline(0, color=SLATE, lw=1.2)
    ax.set_xticks(x, [s[0] for s in steps], fontsize=16)
    ax.set_ylim(-0.42, 1.12)
    ax.set_ylabel("modelled vs measured CH₄, six cores")
    ax.grid(axis="x", visible=False)
    ax.legend(handles=[Patch(color=GREY, label="R², fits carrying 1/DNA"), Patch(color=TEAL, label="R², consistent fits"),
                       plt.Line2D([], [], marker="D", ls="", ms=11, color=ORANGE, label="Spearman ρ")],
              loc="upper right", frameon=False, fontsize=17)
    save(fig, "F_oldfit.png")
    FD["oldfit"] = {"steps": [[s[0].replace("\n", " "), round(s[1]["pearson_r2"], 3), round(s[1]["spearman_rho"], 2)]
                              for s in steps],
                    "mag_over_measured_before": round(cb["MePn_0.07_20"]["model_over_measured_total"], 2),
                    "mag_over_measured_repaired": round(cb["MePn_0.07_20_repaired"]["model_over_measured_total"], 2),
                    "new_over_measured_007": round(new["model_over_measured_total"], 2),
                    "betaine_old_text_r2": round(json.load(open("clauded_insights/modelling_numbers_r232.json"))
                                                 ["betaine"]["orig15"]["notebook_fits_json"]["pearson_r2"], 3)}


# ----------------------------------------------------------------------------------------- yields and rates
def numbers_models():
    sr = json.load(open(f"{MOD}/simulations/specific_rates.json"))
    y = sr["yields_mmol_CH4_per_g"]
    dt = sr["doubling_time_h_range"]
    rk = sr["ranking_spearman_exact"]
    rows = tsv(f"{MOD}/simulations/per_gram_yields.tsv")
    bet = [v * 0.06 for v in y["Betaine TMA per g (range)"]]          # 0.06 CH4 per TMA excreted, as Figure 7
    FD["models"] = {
        "k_mpn_007": round(y["MePn ratio 0.07 (median)"], 3), "k_mpn_033": round(y["MePn ratio 0.33 (median)"], 3),
        "k_mpn_onlyP": round(y["MePn only P source (median)"], 2), "k_methanogen": round(y["Methanogen methylamines"], 1),
        "fold_methanogen_vs_mpn": round(y["Methanogen methylamines"] / y["MePn ratio 0.07 (median)"], -2),
        "k_betaine_ch4": rng(bet, nd=1),
        "dt_mpn_007_min": rng([dt["MePn, ratio 0.07"]["min"], dt["MePn, ratio 0.07"]["max"]], 60),
        "dt_mpn_onlyP_h": [round(dt["MePn, only P source"]["min"], 1), round(dt["MePn, only P source"]["max"], 1)],
        "dt_meth_h": [round(dt["Methanogen, methylamines"]["min"], 1), round(dt["Methanogen, methylamines"]["max"], 0)],
        "dt_meth_reads_h": [round(dt["Methanogen, methylamines (read-based abundance)"]["min"], 1),
                            round(dt["Methanogen, methylamines (read-based abundance)"]["max"], 0)],
        "rank_range_mag": rng([v[0] for k, v in rk.items() if "read-based" not in k], nd=2),
        "rank_meth_reads": [round(rk["Methanogen, methylamines (read-based abundance)"][0], 2),
                            round(rk["Methanogen, methylamines (read-based abundance)"][1], 2)],
        "n_mepn_models": sum(r["guild"] == "mepn_consumer" for r in rows),
        "n_betaine_models": sum(r["guild"] == "betaine_reducer" for r in rows),
    }


# ----------------------------------------------------------------------------------------- attribution
SCEN = [("mpn_0.07 x1", "MPn:Pi 0.07\n(draft's best fit)"), ("mpn_0.33 x1", "MPn:Pi 0.33"),
        ("mpn_onlyP x1", "MPn the only\nP source"), ("mpn_0.07 x10", "0.07, MPn\nconsumers 10× faster"),
        ("mpn_onlyP x10", "only P source,\n10× faster")]
PATHS = [("MPn", "MPn degradation", ORANGE), ("methylotrophic", "methylotrophic methanogens", TEAL),
         ("hydrogenotrophic", "hydrogenotrophic", NAVY), ("acetoclastic", "acetoclastic", GREY)]


def fig_attribution():
    rows = tsv(f"{MOD}/synthesis/attribution.tsv")
    fig, ax = plt.subplots(figsize=(15, 6.6))
    y = list(range(len(SCEN)))[::-1]
    out = {}
    for yi, (key, lab) in zip(y, SCEN):
        rs = [r for r in rows if r["scenario"] == key]
        med = {p: median(float(r[p]) for r in rs) for p, _, _ in PATHS}
        tot = sum(med.values())
        left = 0
        for p, _, c in PATHS:
            w = 100 * med[p] / tot
            ax.barh(yi, w, left=left, color=c, height=0.62, edgecolor=PAPER, linewidth=2)
            if w > 7:
                ax.text(left + w / 2, yi, f"{w:.0f}", ha="center", va="center", color="white", fontsize=18)
            left += w
        mpn = [float(r["MPn"]) for r in rs]
        meth = [float(r["methylotrophic"]) for r in rs]
        ax.text(101.5, yi, f"MPn {100 * min(mpn):.0f}–{100 * max(mpn):.0f} %", va="center", fontsize=17)
        out[key] = {p: rng([float(r[p]) for r in rs], 100) for p, _, _ in PATHS}
    ax.set_yticks(y, [s[1] for s in SCEN], fontsize=17)
    ax.set_xlim(0, 100)
    ax.set_xlabel("share of the measured CH₄ (%, median of the six unrestored cores; equal growth rates)")
    ax.grid(axis="y", visible=False)
    ax.legend(handles=[Patch(color=c, label=l) for _, l, c in PATHS], loc="upper center", bbox_to_anchor=(0.5, -0.16),
              ncol=4, frameon=False, fontsize=17)
    save(fig, "F_attribution.png")
    FD["attribution"] = out
    turn = {r["pathway"]: r for r in tsv(f"{MOD}/synthesis/pathway_turnover.tsv")}

    def pool(p):
        return rng([float(turn[p][f"pool_turnover_d_{c}"]) for c in UNRESTORED], nd=1)
    FD["turnover_d"] = {"methylamines": pool("methylamines"), "betaine": pool("betaine"), "acetate": pool("acetoclastic"),
                        "methanol": pool("methanol")}


def fig_magreads():
    rows = [r for r in tsv(f"{MOD}/synthesis/attribution_mag_vs_reads.tsv") if r["scenario"] == "mpn_0.07 x1"]
    fig, ax = plt.subplots(figsize=(15, 6.6))
    x = list(range(len(rows)))
    segs = [("Methanolobus_MAG", "Methanolobus.1 MAG", TEAL, None), ("MPn_MAGs", "MPn-consumer MAGs", ORANGE, None),
            ("methanogens_reads_only", "methanogens seen only in reads", TEAL, "//"),
            ("MPn_reads_only", "MPn consumers seen only in reads", ORANGE, "//")]
    for i, r in enumerate(rows):
        bottom = 0
        for k, _, c, hatch in segs:
            v = 100 * float(r[k])
            ax.bar(i, v, bottom=bottom, color=c, alpha=0.5 if hatch else 1, hatch=hatch, width=0.62,
                   edgecolor=PAPER, linewidth=2)
            bottom += v
        mag = 100 * float(r["all_MAGs"])
        ax.text(i, mag / 2, f"{mag:.0f} %", ha="center", va="center", color="white", fontsize=19)
    ax.set_xticks(x, [f"{r['core'].replace('_', ' ')}\n{float(r['CH4_umol_m2_d']):,.0f}" for r in rows])
    ax.set_xlabel("core, with its measured CH₄ (µmol m⁻² d⁻¹)", fontsize=19)
    ax.set_ylim(0, 102)
    ax.set_ylabel("share of the core's measured CH₄ (%)")
    ax.grid(axis="x", visible=False)
    ax.legend(handles=[Patch(facecolor=c, alpha=0.5 if h else 1, hatch=h, label=l) for _, l, c, h in segs],
              loc="upper center", bbox_to_anchor=(0.5, -0.24), ncol=2, frameon=False, fontsize=17)
    save(fig, "F_magreads.png")
    allr = tsv(f"{MOD}/synthesis/attribution_mag_vs_reads.tsv")
    w = [float(r["CH4_umol_m2_d"]) for r in rows]
    tot = sum(w)

    def fw(rs, k):
        return round(sum(float(r[k]) * float(r["CH4_umol_m2_d"]) for r in rs) / sum(float(r["CH4_umol_m2_d"]) for r in rs), 3)
    FD["magreads"] = {"all_mags": fw(rows, "all_MAGs"), "lobus_mag": fw(rows, "Methanolobus_MAG"),
                      "mpn_mags": fw(rows, "MPn_MAGs"), "reads_only": fw(rows, "all_reads_only"),
                      "per_core_mag": rng([float(r["all_MAGs"]) for r in rows], 100),
                      "by_scenario": {s: fw([r for r in allr if r["scenario"] == s], "all_MAGs")
                                      for s in ("mpn_0.07 x1", "mpn_0.33 x1", "mpn_onlyP x1")}}
    assert abs(tot - sum(w)) < 1e-9


# ----------------------------------------------------------------------------------------- gene panel
def numbers_panel():
    m = json.load(open(f"{RA}/community_ko/results/figure1_modules_meta.json"))
    g = json.load(open(f"{RA}/community_ko/results/figure1_meta.json"))
    FD["panel"] = {"modules": m["n_modules"], "modules_q05": m["n_q05"], "module_genes": m["n_genes"],
                   "highest": m["highest_q05"], "gene_meta": {k: v for k, v in g.items() if not isinstance(v, (list, dict))}}


# ----------------------------------------------------------------------------------------- guild abundance per core
CORES12 = [f"{s}_{c}" for s in ("R1", "R2", "SF2", "R2A") for c in "ABC"]
ABUND_ROWS = [("methanogen", "Methanogens", "mcrA reads · MAGs: Methanolobus.1", TEAL),
              ("mepn_consumer", "MPn consumers", "phnJ reads · MAGs: 39 phnJ species", ORANGE),
              ("betaine_reducer", "Betaine reducers", "grdI reads · MAGs: 18 grdH/grdI species", NAVY)]
FLOOR = 1e-4                                         # % of genomes; lower values are drawn on the floor


def fig_guild_abundance():
    rows = tsv(f"{RSV}/per_guild_read_vs_MAG.tsv")
    val = {}
    for g, *_ in ABUND_ROWS:
        for core in CORES12:
            rs = [r for r in rows if r["guild"] == g and r["sample"] in (f"{core}_D1", f"{core}_D2")]
            assert len(rs) == 2, (g, core)
            val[(g, core, "mag")] = 100 * sum(float(r["mag_genomes_per_GE"]) for r in rs) / 2
            val[(g, core, "reads")] = 100 * sum(float(r["read_based_copies_per_GE"] or 0) for r in rs) / 2
            val[(g, core, "share")] = 100 * sum(float(r["mag_read_fraction"]) for r in rs) / 2
    fig, axes = plt.subplots(3, 1, figsize=(15, 9.4), sharex=True, sharey=True, gridspec_kw={"hspace": 0.32})
    x = list(range(len(CORES12)))
    for ax, (g, name, sub, c) in zip(axes, ABUND_ROWS):
        ax.axvspan(5.5, 11.5, color="#E9EFEF", zorder=0)
        for i, core in enumerate(CORES12):
            m, r = val[(g, core, "mag")], val[(g, core, "reads")]
            mp, rp = max(m, FLOOR), max(r, FLOOR)
            ax.plot([i, i], [mp, rp], color=c, lw=2, alpha=0.6, zorder=2)
            ax.plot([i], [rp], "v" if r < FLOOR else "o", ms=12, mfc=PAPER, mec=c, mew=2.4, zorder=3)
            ax.plot([i + (0.12 if m < FLOOR and r < FLOOR else 0)], [mp], "v" if m < FLOOR else "o", ms=12, color=c,
                    mec=PAPER, mew=1.5, zorder=4)
        ax.set_yscale("log")
        ax.set_ylim(FLOOR * 0.7, 40)
        ax.set_yticks([1e-3, 1e-2, 1e-1, 1, 10], ["0.001", "0.01", "0.1", "1", "10"])
        ax.set_title(name, loc="left", fontsize=21, fontweight="bold", color=DARK)
        ax.set_title(sub, loc="right", fontsize=17, color=SLATE)
        ax.grid(axis="x", visible=False)
        for b in (2.5, 5.5, 8.5):
            ax.axvline(b, color=GRID, lw=1.5, zorder=1)
    axes[1].set_ylabel("% of genomes (genome equivalents)")
    axes[-1].set_xticks(x, [k.replace("_", " ") for k in CORES12])
    for xc, lab in ((2.5, "unrestored (R1, R2)"), (7, "restored (SF2)"), (10, "reference (R2A)")):
        axes[0].text(xc, 14, lab, ha="center", va="center", fontsize=17, color=SLATE)
    from matplotlib.lines import Line2D
    axes[-1].legend(handles=[Line2D([], [], marker="o", ls="", ms=12, color=SLATE, label="MAGs (CoverM)"),
                             Line2D([], [], marker="o", ls="", ms=12, mfc=PAPER, mec=SLATE, mew=2.4,
                                    label="all reads (marker gene)"),
                             Line2D([], [], marker="v", ls="", ms=12, mfc=PAPER, mec=SLATE, mew=2.4,
                                    label="below 0.0001 % (on the floor)")],
                    loc="upper center", bbox_to_anchor=(0.5, -0.32), ncol=3, frameon=False, fontsize=18)
    save(fig, "F_abundance.png")
    un, ot = CORES12[:6], CORES12[6:]
    out = {}
    for g, *_ in ABUND_ROWS:
        out[g] = {f"{basis}_{grp}": [round(min(val[(g, k, basis)] for k in cs), 4), round(max(val[(g, k, basis)] for k in cs), 4)]
                  for basis in ("mag", "reads", "share") for grp, cs in (("un", un), ("other", ot))}
        out[g]["reads_median_un"] = round(median(val[(g, k, "reads")] for k in un), 4)
        out[g]["by_core"] = {k: [round(val[(g, k, "mag")], 5), round(val[(g, k, "reads")], 5)] for k in CORES12}
    out["ref_mepn_reads"] = [round(min(val[("mepn_consumer", k, "reads")] for k in CORES12[9:]), 2),
                             round(max(val[("mepn_consumer", k, "reads")] for k in CORES12[9:]), 2)]
    out["ref_mepn_mag_max"] = round(max(val[("mepn_consumer", k, "mag")] for k in CORES12[9:]), 2)
    FD["abundance"] = out


# ----------------------------------------------------------------------------------------- the KO screen
KO_CLASSES = [("Methylamines and TMAO", ("TMA", "TMAO", "TMA/DMA", "DMA", "MMA", "methylamines")),
              ("Choline, carnitine, betaine and its demethylation",
               ("choline", "carnitine", "glycine betaine", "betaine aldehyde", "dimethylglycine", "sarcosine", "glycine",
                "serine")),
              ("Methanol and one-carbon", ("methanol", "formaldehyde", "formate", "C1 (H4F)")),
              ("Methylated sulfur", ("DMS/methanethiol", "DMS", "DMSO", "methanethiol", "DMSO2", "methanesulfonate",
                                     "DMSP", "MMPA")),
              ("Phosphonates (C–P lyase)", ("MPn", "phosphonates")),
              ("Methanogenesis", ("methane", "methyl-H4MPT", "CO2/H2", "acetate", "acetyl-CoA"))]


def compact(genes):
    """mgsA, mgsB, mgsC -> mgsABC; four or more consecutive letters -> a range (mtrA–H)."""
    out, seen = [], []
    for gname in genes:
        gname = gname.replace(" (monomeric)", "").replace(" (K15024)", "")
        if gname not in seen:
            seen.append(gname)
    groups = {}
    order = []
    for gname in seen:
        if len(gname) == 4 and gname[:3].islower() and gname[3].isupper():
            key = gname[:3]
            if key not in groups:
                groups[key] = []
                order.append(("grp", key))
            groups[key].append(gname[3])
        else:
            order.append(("one", gname))
    for kind, v in order:
        if kind == "one":
            out.append(v)
            continue
        letters = sorted(set(groups[v]))
        runs, cur = [], [letters[0]]
        for ch in letters[1:]:
            if ord(ch) == ord(cur[-1]) + 1:
                cur.append(ch)
            else:
                runs.append(cur)
                cur = [ch]
        runs.append(cur)
        long_runs = [r for r in runs if len(r) >= 4]
        rest = "".join(ch for r in runs if len(r) < 4 for ch in r)
        out.extend(f"{v}{r[0]}–{r[-1]}" for r in long_runs)
        if rest:
            out.append(v + rest)
    return ", ".join(out)


def numbers_kopanel():
    panel = tsv(f"{RA}/community_ko/ko_panel_methylated.tsv")
    screen = tsv(f"{RA}/{RS['results'].rsplit('/', 1)[0]}/meta/ko_panel_v2.tsv")
    stats = {r["ko"]: r for r in tsv(f"{RA}/community_ko/results/panel_stats_read.tsv")}
    groups = {g for _, gs in KO_CLASSES for g in gs}
    assert groups == {r["group"] for r in panel}, "a panel group is missing from KO_CLASSES"
    classes = []
    for name, gs in KO_CLASSES:
        rs = [r for r in panel if r["group"] in gs]
        kos = [r["ko"] for r in rs]
        classes.append({"name": name, "n": len(rs), "genes": compact([r["gene"] for r in rs]),
                        "kept": sum(r["status"] in ("S1", "S1-relabel") for r in rs),
                        "replaced": sum(r["status"] == "S1-replaced" for r in rs),
                        "added": sum(r["status"] in ("new", "FigS4") for r in rs),
                        "detected": sum(1 for k in kos if k in stats and int(stats[k]["n_samples_detected"] or 0) > 0),
                        "differ": sum(1 for k in kos if k in stats and stats[k]["q"] not in ("", "nan")
                                      and float(stats[k]["q"]) < 0.05)})
    role = {}
    for r in screen:
        role[r["role"]] = role.get(r["role"], 0) + 1
    FD["kopanel"] = {
        "n": len(panel), "classes": classes,
        "kept": sum(r["status"] in ("S1", "S1-relabel") for r in panel),
        "relabel": sum(r["status"] == "S1-relabel" for r in panel),
        "replaced": sum(r["status"] == "S1-replaced" for r in panel),
        "added": sum(r["status"] == "new" for r in panel), "figS4": sum(r["status"] == "FigS4" for r in panel),
        "generic": sum(r["specificity"] == "generic" for r in panel),
        "old_n": len(tsv(f"{RA}/community_ko/table_s1_original_39.tsv")),
        "screen_total": len(screen), "screen_targets": role.get("target", 0),
        "screen_decoys": role.get("decoy", 0) + role.get("decoy_reported", 0), "screen_markers": role.get("marker", 0),
        "extra_targets": sorted(r["gene"] for r in screen if r["role"] == "target"
                                and r["ko"] not in {x["ko"] for x in panel}),
    }


# ----------------------------------------------------------------------------------------- read lengths
SITE_GROUPS = [("R1", "R1", ORANGE), ("R2", "R2", ORANGE), ("R2 restored", "R2_restored", TEAL), ("SF2", "SF2", TEAL),
               ("R2A", "R2A", NAVY)]


def site_of(sample):
    for lab, pre, _ in SITE_GROUPS[::-1]:
        if sample.startswith(pre + "_"):
            return lab
    raise ValueError(sample)


def fig_read_lengths():
    """Length of every QC read the survey searched (read_length_hist.sh on poplar -> read_lengths/)."""
    files = sorted(glob.glob(os.path.join(HERE, "read_lengths", "*_[12].tsv")))
    if len(files) != 78:
        print(f"read_lengths: {len(files)} of 78 files, skipped")
        return
    pooled, per = {}, {}
    for f in files:
        sample, mate = os.path.basename(f)[:-4].rsplit("_", 1)
        h = {int(a): int(b) for a, b in (ln.split("\t") for ln in open(f) if ln.strip())}
        per[(sample, mate)] = h
        for k, v in h.items():
            pooled[k] = pooled.get(k, 0) + v
    total = sum(pooled.values())
    ge = {r["sample"]: int(r["total_qc_reads"]) for r in tsv(f"{RSV}/genome_equivalents.tsv")}
    for smp in ge:                                  # each sample's two mates sum to its QC read total
        assert per[(smp, "1")] and sum(per[(smp, "1")].values()) + sum(per[(smp, "2")].values()) == ge[smp], smp
    assert total == sum(ge.values())
    full = max(pooled)
    lens = sorted(pooled)
    mean = sum(k * v for k, v in pooled.items()) / total
    cum, med = 0, None
    for k in lens:
        cum += pooled[k]
        if med is None and cum >= total / 2:
            med = k
    fig, (a, b) = plt.subplots(1, 2, figsize=(15, 6.6), gridspec_kw={"width_ratios": [1.5, 1], "wspace": 0.28})
    a.bar(lens, [100 * pooled[k] / total for k in lens], width=0.85, color=[TEAL if k == full else SLATE for k in lens])
    a.set_yscale("log")
    a.set_xlim(min(lens) - 2, full + 3)
    a.set_xlabel("read length after QC (nt)")
    a.set_ylabel("% of all reads")
    a.set_yticks([0.001, 0.01, 0.1, 1, 10, 100], ["0.001", "0.01", "0.1", "1", "10", "100"])
    a.set_title(f"a  All {total / 1e9:.2f} billion reads", loc="left", fontsize=21)
    a.text(full - 1.5, 100 * pooled[full] / total * 1.35, f"{full} nt: {100 * pooled[full] / total:.1f} %", ha="right",
           va="bottom", fontsize=18, color=DARK)
    a.text(min(lens) + 1, 30, f"mean {mean:.1f} nt · median {med} nt", fontsize=18, color=DARK, va="center")
    a.grid(axis="x", visible=False)
    samples = sorted({s for s, _ in per}, key=lambda s: ([g[0] for g in SITE_GROUPS].index(site_of(s)), s))
    xs, x = {}, 0
    for lab, _, _ in SITE_GROUPS:
        grp = [s for s in samples if site_of(s) == lab]
        for i, smp in enumerate(grp):
            xs[smp] = x + (i - (len(grp) - 1) / 2) * 0.07
        x += 1
    colour = {g[0]: g[2] for g in SITE_GROUPS}
    shares = {}
    for smp in samples:
        for mate, filled in (("1", True), ("2", False)):
            h = per[(smp, mate)]
            v = 100 * h.get(full, 0) / sum(h.values())
            shares[(smp, mate)] = v
            c = colour[site_of(smp)]
            b.plot([xs[smp]], [v], "o", ms=10, color=c if filled else PAPER, mec=c, mew=2, alpha=0.9)
    b.set_xticks(range(len(SITE_GROUPS)), [g[0].replace(" ", "\n") for g in SITE_GROUPS], fontsize=18)
    b.set_ylabel(f"% of reads at full length ({full} nt)")
    b.set_title("b  Per sample and mate", loc="left", fontsize=21)
    b.grid(axis="x", visible=False)
    from matplotlib.lines import Line2D
    b.legend(handles=[Line2D([], [], marker="o", ls="", ms=10, color=SLATE, label="mate 1"),
                      Line2D([], [], marker="o", ls="", ms=10, mfc=PAPER, mec=SLATE, mew=2, label="mate 2")],
             loc="lower left", frameon=False, fontsize=17)
    save(fig, "F_readlen.png")
    m1 = [v for (s_, m), v in shares.items() if m == "1"]
    m2 = [v for (s_, m), v in shares.items() if m == "2"]
    FD["readlen"] = {"total": total, "min": min(lens), "full": full, "full_share": round(pooled[full] / total, 4),
                     "mean": round(mean, 2), "median": med,
                     "lt100": round(sum(v for k, v in pooled.items() if k < 100) / total, 4),
                     "ge140": round(sum(v for k, v in pooled.items() if k >= 140) / total, 4),
                     "full_mate1": [round(min(m1), 1), round(max(m1), 1)], "full_mate2": [round(min(m2), 1), round(max(m2), 1)],
                     "sample_mean": rng([sum(k * v for k, v in per[(smp, m)].items()) / sum(per[(smp, m)].values())
                                         for smp in samples for m in "12"], nd=1)}


# ----------------------------------------------------------------------------------------- concentrations (porewater NMR)
NMR = {"betaine": "Betaine", "tma": "Trimethylamine", "dma": "Dimethylamine", "mma": "Methylamine", "methanol": "Methanol",
       "acetate": "Acetate", "dmg": "N,N-Dimethylglycine", "formate": "Formate", "olsen_p": "Olsen_P", "nh4": "NH4",
       "ch4": "CH4_umol_m2_d"}


def sig(v):
    """Two significant figures, with thousands separators; 0 -> 'nd' (below detection)."""
    from decimal import ROUND_HALF_UP, Decimal
    from math import floor, log10
    if v == 0:
        return "nd"
    e = int(floor(log10(abs(v)))) - 1                     # keep two significant figures, rounding half up
    x = float(Decimal(str(v)).scaleb(-e).quantize(Decimal(1), rounding=ROUND_HALF_UP).scaleb(e))
    d = max(0, -e)
    return f"{x:,.{d}f}".replace("-", "−")


def numbers_concentrations():
    rows = list(csv.DictReader(open("data/Cliff_Sample_Metadata_BGC_NMR.csv")))
    out = {}
    for key, col in NMR.items():
        rec = {}
        for site in ("Unrestored", "Restored", "Reference"):
            vals = [float(r[col]) for r in rows if r["Restoration"].strip() == site and r[col] not in ("", "NA", "nan")]
            if vals:
                rec[site] = {"min": min(vals), "max": max(vals), "median": median(vals), "n": len(vals),
                             "text": (sig(vals[0]) if len(vals) == 1 else
                                      f"{sig(min(vals))} to {sig(max(vals))}" if min(vals) < 0 else
                                      f"{sig(min(vals))}–{sig(max(vals))}")}
        out[key] = rec
    FD["conc"] = out


# ----------------------------------------------------------------------------------------- the three pathways
WF = json.load(open(os.path.join(HERE, "workflow_pathways_media_constraints.json")))


def _ids(path_key):
    """Every rxn/cpd id the verified workflow record names for a pathway (to assert the diagram against it)."""
    p = WF[path_key]
    txt = json.dumps(p)
    import re
    return set(re.findall(r"(?:rxn|rxs|rxa)\d{5}|cpd\d{5}|MCUR_[A-Z]+", txt))


def fig_pathways():
    from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
    C = FD["conc"]

    def pw(key, unit="µM"):
        return f"porewater {C[key]['Unrestored']['text']} {unit}"
    fig = plt.figure(figsize=(15.6, 6.9))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 156)
    ax.set_ylim(0, 69)
    ax.axis("off")
    NH, GAP = 7.0, 3.3
    used = {"path_methyl": set(), "path_mpn": set(), "path_betaine": set()}

    def note_ids(pk, *ids):
        used[pk].update(i for i in ids if i)

    def node(x, y_top, w, name, cid, conc, kind="int", pk=None):
        """kind: 'meas' (measured here), 'int' (intracellular), 'none' (not measured), 'flux'."""
        face = {"meas": "#E4F1F2", "int": "#FFFFFF", "none": "#FFFFFF", "flux": "#E4F1F2"}[kind]
        edge = {"meas": TEAL, "int": GREY, "none": GREY, "flux": TEAL}[kind]
        ax.add_patch(FancyBboxPatch((x, y_top - NH), w, NH, boxstyle="round,pad=0,rounding_size=0.9", fc=face, ec=edge,
                                    lw=1.8, zorder=2))
        ax.text(x + 0.9, y_top - 1.7, name, fontsize=13.5, fontweight="bold", color=DARK, va="center", zorder=3)
        ax.text(x + 0.9, y_top - 3.85, cid, fontsize=11.5, color=SLATE, va="center", zorder=3)
        ax.text(x + 0.9, y_top - 5.85, conc, fontsize=11.5, va="center", zorder=3,
                color=TEAL if kind in ("meas", "flux") else SLATE, style="normal" if kind in ("meas", "flux") else "italic",
                fontweight="bold" if kind in ("meas", "flux") else "normal")
        if pk:
            note_ids(pk, *cid.replace("·", " ").replace(",", " ").split())
        return (x, y_top, w)

    def down(x, y1, y2, label, pk=None, ids=()):
        ax.add_patch(FancyArrowPatch((x, y1), (x, y2), arrowstyle="-|>", mutation_scale=16, lw=1.8, color=DARK, zorder=1))
        ax.text(x + 1.3, (y1 + y2) / 2, label, fontsize=12, color=DARK, va="center", zorder=3)
        if pk:
            note_ids(pk, *ids)

    def arrow(p1, p2, label=None, lx=None, ly=None, pk=None, ids=(), style="-|>", color=DARK, ls="-"):
        ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle=style, mutation_scale=14, lw=1.6, color=color, zorder=1,
                                     linestyle=ls, shrinkA=0, shrinkB=0))
        if label:
            ax.text(lx, ly, label, fontsize=11.5, color=DARK, va="center", zorder=3)
        if pk:
            note_ids(pk, *ids)

    def title(px, t, sub):
        ax.text(px + 0.3, 67.2, t, fontsize=17, fontweight="bold", color=DARK, va="center")
        ax.text(px + 0.3, 64.4, sub, fontsize=12, color=SLATE, va="center")

    def box(px, y0, h, lines, face="#F1F5F5"):
        ax.add_patch(FancyBboxPatch((px + 0.4, y0), 49.4, h, boxstyle="round,pad=0,rounding_size=0.9", fc=face, ec="none",
                                    zorder=0))
        for i, (t, kw) in enumerate(lines):
            ax.text(px + 1.4, y0 + h - 1.9 - i * 2.75, t, fontsize=kw.get("size", 11.3), color=kw.get("color", DARK),
                    fontweight=kw.get("weight", "normal"), va="center", zorder=3)

    rows = [61.5 - i * (NH + GAP) for i in range(6)]          # node tops
    MW, SW = 24.5, 22.0                                         # main / side node widths

    # ---- 1  methylotrophic methanogenesis (curated Methanolobus)
    px = 0.0
    pk = "path_methyl"
    title(px, "1  Methylotrophic methanogenesis", "curated Methanolobus model · k = 126 mmol CH₄ g⁻¹")
    mx, sx = px + 0.5, px + 27.8
    node(mx, rows[0], MW, "Trimethylamine (TMA)", "cpd00441", pw("tma"), "meas", pk)
    down(mx + 3, rows[0] - NH, rows[1], "MttB/MttC · rxn24612", pk, ("rxn24612",))
    node(mx, rows[1], MW, "Dimethylamine (DMA)", "cpd00425", pw("dma"), "meas", pk)
    down(mx + 3, rows[1] - NH, rows[2], "MtbB/MtbC · rxn24610", pk, ("rxn24610",))
    node(mx, rows[2], MW, "Methylamine (MMA)", "cpd00187", pw("mma"), "meas", pk)
    down(mx + 3, rows[2] - NH, rows[3], "MtmB/MtmC · rxn24608", pk, ("rxn24608",))
    node(mx, rows[3], MW, "Ammonium (NH₄⁺)", "cpd00013", f"bulk NH₄-N {C['nh4']['Unrestored']['text']} mg kg⁻¹", "meas", pk)
    # methanol: offered, not usable
    node(sx, rows[0], SW, "Methanol", "cpd00116 · not usable", pw("methanol"), "meas", pk)
    # methyl transfer to CoM
    cm_top = rows[1] - 0.5
    node(sx, cm_top, SW, "Methyl-coenzyme M", "cpd02438 (CH₃-S-CoM)", "intracellular", "int", pk)
    for r_top in rows[:3]:
        arrow((mx + MW, r_top - NH / 2), (sx, cm_top - NH / 2), color=SLATE)
    ax.text(sx + 0.4, cm_top + 1.3, "MtbA · rxn24613, rxn24611, rxn24609", fontsize=11, color=DARK, va="center")
    note_ids(pk, "rxn24613", "rxn24611", "rxn24609")
    ch4_top = rows[3] + 1.5
    down(sx + 3, cm_top - NH, ch4_top, "Mcr · rxn03127† (+ CoB)", pk, ("rxn03127", "cpd02817"))
    node(sx, ch4_top, SW, "Methane", "cpd01024", f"flux {S_CH4_TEXT()} µmol m⁻² d⁻¹", "flux", pk)
    ax.text(sx + 0.4, ch4_top - NH - 1.6, "CoM-S-S-CoB cpd02935", fontsize=10.8, color=DARK, va="center")
    ax.text(sx + 0.4, ch4_top - NH - 3.9, "→ HdrDE MCUR_HDRDE*", fontsize=10.8, color=DARK, va="center")
    note_ids(pk, "cpd02935", "MCUR_HDRDE")
    box(px, 1.0, 12.4, [("1 methyl in 4 → CO₂ (cpd00011), reverse C1 pathway:", {"weight": "bold"}),
                        ("Mtr rxn03020 → Mer rxn03085 → Mtd rxn03079 → Mch rxn02480", {}),
                        ("→ Ftr rxn02431 → Fwd MCUR_FWD*; Fpo MCUR_FPO*, Rnf rxa45615†,", {}),
                        ("A₁A₀ ATP synthase rxn08173 · 4 TMA → 9 CH₄ + 3 CO₂ + 4 NH₄⁺", {"weight": "bold"})])
    note_ids(pk, "cpd00011", "rxn03020", "rxn03085", "rxn03079", "rxn02480", "rxn02431", "MCUR_FWD", "MCUR_FPO", "rxa45615",
             "rxn08173")

    # ---- 2  MPn scavenging (C-P lyase)
    px = 53.0
    pk = "path_mpn"
    title(px, "2  Methylphosphonate scavenging", "C–P lyase · Roseovarius.10 model (38 MPn models)")
    mx, sx = px + 0.5, px + 27.8
    node(mx, rows[0], MW, "Methylphosphonate (out)", "cpd25960", "GC-MS: trace, not quantified", "none", pk)
    down(mx + 3, rows[0] - NH, rows[1], "PhnCDE · rxs00001*", pk, ("rxs00001",))
    node(mx, rows[1], MW, "Methylphosphonate (in)", "cpd25960", "intracellular", "int", pk)
    down(mx + 3, rows[1] - NH, rows[2], "PhnGHIL · rxn26456 (+ATP)", pk, ("rxn26456",))
    node(mx, rows[2], MW, "Ribose-MPn triphosphate", "cpd26518 (RPnTP)", "intracellular", "int", pk)
    down(mx + 3, rows[2] - NH, rows[3], "PhnM · rxn26457 (−PPi)", pk, ("rxn26457",))
    node(mx, rows[3], MW, "Ribose-MPn phosphate", "cpd26519 (PRPn)", "intracellular", "int", pk)
    down(mx + 3, rows[3] - NH, rows[4], "PhnJ · rxn26459 (+SAM)", pk, ("rxn26459",))
    node(mx, rows[4], MW, "Ribose cyclic phosphate", "cpd26508 (PRcP)", "intracellular", "int", pk)
    down(mx + 3, rows[4] - NH, rows[5], "PhnP rxn26447* → PhnN rxn04651", pk, ("rxn26447", "rxn04651", "cpd00847"))
    node(mx, rows[5], MW, "PRPP → nucleotides", "cpd00103 (P assimilated)", "intracellular", "int", pk)
    # Pi, ratio constraint, CH4
    node(sx, rows[0], SW, "Phosphate (Pi)", "cpd00009 · uptake rxn05313",
         f"Olsen-P {C['olsen_p']['Unrestored']['text']} mg kg⁻¹", "meas", pk)
    note_ids(pk, "rxn05313")
    ax.add_patch(FancyBboxPatch((sx, rows[1] - NH + 0.5), SW, NH - 1, boxstyle="round,pad=0,rounding_size=0.9",
                                fc="#FDF1E3", ec=ORANGE, lw=1.6, zorder=2))
    ax.text(sx + SW / 2, rows[1] - NH / 2 + 1.1, "uptake ratio u_MPn = r · u_Pi", fontsize=12.5, fontweight="bold",
            ha="center", va="center", color=DARK, zorder=3)
    ax.text(sx + SW / 2, rows[1] - NH / 2 - 1.3, "r = 0.07 or 0.33 (or Pi closed)", fontsize=11.5, ha="center",
            va="center", color=DARK, zorder=3)
    node(sx, rows[4] + 1.0, SW, "Methane", "cpd01024 (1 per MPn)", "released with each Pi", "int", pk)
    arrow((mx + MW, rows[3] - NH - GAP / 2), (sx, rows[4] + 1.0 - NH / 2), color=SLATE)
    ax.text(sx + 0.4, rows[5] - 2.0, "SAM → Met + 5'-dA (cpd03091)", fontsize=10.8, color=DARK, va="center")
    note_ids(pk, "cpd03091")
    ax.text(sx + 0.4, rows[5] - 4.7, "k = r/(1+r) · P_bio = 0.043 mmol g⁻¹", fontsize=11.5, color=DARK, va="center",
            fontweight="bold")

    # ---- 3  glycine betaine decomposition
    px = 106.0
    pk = "path_betaine"
    title(px, "3  Glycine betaine decomposition", "betaine reductase · M55B127.1 model (18 betaine models)")
    mx, sx = px + 0.5, px + 27.8
    node(mx, rows[0], MW, "Glycine betaine (out)", "cpd00540", pw("betaine"), "meas", pk)
    down(mx + 3, rows[0] - NH, rows[1], "BCCT/OpuD · rxn05579 (H⁺)", pk, ("rxn05579",))
    node(mx, rows[1], MW, "Glycine betaine (in)", "cpd00540", "intracellular", "int", pk)
    down(mx + 3, rows[1] - NH, rows[2], "GrdHI reductase · rxn17220*", pk, ("rxn17220",))
    node(mx, rows[2], MW, "Trimethylamine (TMA)", "cpd00441", pw("tma"), "meas", pk)
    down(mx + 3, rows[2] - NH, rows[3], "export · rxn_TMA_transport*", pk)
    node(mx, rows[3], MW, "TMA → methanogens", "uptake rxn09318 → MttB (1)", "0.06 CH₄ per TMA (microcosm)", "int", pk)
    note_ids(pk, "rxn09318")
    node(sx, rows[1], SW, "Reduced thioredoxin", "cpd11421 ← TrxB rxn05289", "+ Pi", "int", pk)
    note_ids(pk, "rxn05289")
    arrow((sx, rows[1] - NH / 2), (mx + MW, rows[1] - NH - GAP / 2), color=SLATE)
    node(sx, rows[2], SW, "Acetyl phosphate", "cpd00196", "intracellular", "int", pk)
    arrow((mx + MW, rows[1] - NH - GAP / 2), (sx, rows[2] - NH / 2), color=SLATE)
    down(sx + 3, rows[2] - NH, rows[3], "AckA · rxn00225 (→ ATP)", pk, ("rxn00225",))
    node(sx, rows[3], SW, "Acetate", "cpd00029", pw("acetate"), "meas", pk)
    box(px, 1.0, 12.4, [("Oxidative demethylation, incomplete in the models:", {"weight": "bold"}),
                        ("betaine → BHMT rxn02028 (absent) → DMG cpd00756", {}),
                        (f"({pw('dmg')}) → DmgDH (absent) → sarcosine", {}),
                        ("cpd00183 (not measured) → SoxBDAG rxn00433 → glycine", {})])
    note_ids(pk, "rxn02028", "cpd00756", "cpd00183", "rxn00433")
    save(fig, "F_pathways.png")
    # every id drawn must appear in the verified workflow record of its pathway (or a sibling pathway's)
    allids = set().union(*(_ids(k) for k in used))
    missing = {k: sorted(i for i in v if i.startswith(("rxn", "rxs", "rxa", "cpd", "MCUR")) and i not in allids)
               for k, v in used.items()}
    assert not any(missing.values()), missing
    FD["pathway_ids_checked"] = {k: len(v) for k, v in used.items()}


def S_CH4_TEXT():
    c = FD["conc"]["ch4"]["Unrestored"]
    return f"{c['min']:,.0f}–{c['max']:,.0f}"


def copy_manuscript_figures():
    for src, dst in ((f"{RA}/community_ko/figures/figure1_2026.png", "M_figure1.png"),
                     (f"{MOD}/simulations/figure7_pergram.png", "M_figure7.png"),
                     (f"{MOD}/synthesis/figure10_pathways.png", "M_figure10.png")):
        shutil.copyfile(src, os.path.join(HERE, dst))
        print("copied", dst)


def numbers_status():
    z = json.load(open("zenodo/zenodo_state.json"))
    dois = [z[k]["published"]["doi"] for k in sorted(z)]             # record DOIs (not the concept DOIs)
    FD["status"] = {"zenodo_dois": dois}


# ----------------------------------------------------------------------------------------- added 2026-12-03
DP_STYLE = {"R1": (ORANGE, "o", "unrestored R1"), "R2": (ORANGE, "s", "unrestored R2"),
            "SF2": (TEAL, "D", "restored SF2"), "R2A": (NAVY, "^", "reference R2A")}
DP_LINY, DP_LINX = 10, 0.005          # symlog: linear within ±10 µmol m-2 d-1 (R2A's net uptake) and below 0.005 on x
DP_FITS = {}                          # key -> {'12_cores': R², '6_unrestored': R²} of the lines drawn by _dotprod_panel
DP_KEYS = ("term_mcrA", "term_phnJ_0.07", "term_grdI", "D_terminal_0.07", "D_mcrA_grdI", "D_with_betaine_0.07")


def _fmt_num(v, _=None):
    if v == 0:
        return "0"
    s = f"{v:,.0f}" if abs(v) >= 1 else f"{v:.10f}".rstrip("0")
    return s.replace("-", "−")


def _callout_labels(fig, ax, pts, fs, gap=10, row=0.9):
    """Label the unrestored cores, which log y packs into half a decade: one row of labels above them, in the order of
    their x, each joined to its marker by a leader line (so the lines do not cross)."""
    fig.canvas.draw()
    rend = fig.canvas.get_renderer()
    axbb = ax.get_window_extent(rend)
    pts = sorted(pts, key=lambda p: (ax.transData.transform(p[1:])[0], -p[2]))
    widths = []
    for lab, *_ in pts:
        tmp = ax.text(0, 0, lab, fontsize=fs)
        widths.append(tmp.get_window_extent(rend).width)
        tmp.remove()
    total = sum(widths) + gap * (len(pts) - 1)
    cx = sum(ax.transData.transform(p[1:])[0] for p in pts) / len(pts)
    x = min(max(cx - total / 2, axbb.x0 + 6), axbb.x1 - 6 - total)
    for (lab, px_, py_), w in zip(pts, widths):
        xa = (x + w / 2 - axbb.x0) / axbb.width
        ax.annotate(lab, (px_, py_), xytext=(xa, row), textcoords="axes fraction", ha="center", va="bottom",
                    fontsize=fs, color=SLATE, zorder=4,
                    arrowprops={"arrowstyle": "-", "color": SLATE, "lw": 0.9, "shrinkA": 1, "shrinkB": 5,
                                "relpos": (0.5, 0.0)})
        x += w + gap


def _dotprod_panel(ax, t, c, col, key, head, *, fs_txt, fs_head, size=170, band_note=False):
    """One scatter of measured CH4 against Σ abundance × k; log x (symlog where a core has 0), symlog y.
    Returns the unrestored cores' labels and all markers, for _callout_labels once the layout is final."""
    xs, ys, obst = [], [], []
    for site, (colr, mk, lab) in DP_STYLE.items():
        ks = [k for k in t if k.split("_")[0] == site]
        x, y = [float(t[k][col]) for k in ks], [float(t[k]["CH4_umol_m2_d"]) for k in ks]
        ax.scatter(x, y, s=size, c=colr, marker=mk, edgecolors=PAPER, linewidths=2, label=lab, zorder=3)
        xs += x
        ys += y
    assert len(xs) == 12 and all(v == v for v in xs + ys), col           # every core plotted
    obst = list(zip(xs, ys))
    if min(xs) <= 0:                                   # mcrA alone: R2A has no methanogen mcrA reads
        assert min(xs) == 0, col
        ax.set_xscale("symlog", linthresh=DP_LINX, linscale=0.35)
        ax.axvspan(-DP_LINX, DP_LINX, color=GRID, alpha=0.55, lw=0, zorder=0)
        ax.set_xlim(-0.0012, max(xs) * 3)
        ax.set_xticks([0] + [10.0 ** e for e in range(-2, 1)])
    else:
        ax.set_xscale("log")
        ax.set_xlim(min(xs) / 1.8, max(xs) * 3)
    ax.xaxis.set_major_formatter(_fmt_num)
    ax.set_yscale("symlog", linthresh=DP_LINY, linscale=0.45)
    ax.axhspan(-DP_LINY, DP_LINY, color=GRID, alpha=0.55, lw=0, zorder=0)
    ax.set_ylim(-35, 12000)                            # headroom for the row of core labels
    ax.set_yticks([-10, 0, 10, 100, 1000])
    ax.set_yticks([-30, -20] + [m * 10 ** e for e in (1, 2, 3) for m in range(2, 10)], minor=True)
    ax.yaxis.set_major_formatter(_fmt_num)
    ax.axhline(0, color=SLATE, lw=1.2, zorder=1)
    # least-squares lines on the plotted scales (Andrew, 12-04 1:15 and 1:21 PM CST): fitted in the axes' own coordinates
    # (log x, or symlog x where R2A is 0; y symlog, linear within ±10), so they are straight on the figure and R² is
    # what the figure shows. Solid over the 12 cores, dashed over the 6 unrestored. A fit in linear units (first
    # version) let the six unrestored cores, which hold nearly all the variance, decide R² alone.
    import numpy as np
    from matplotlib.scale import SymmetricalLogTransform
    ty = SymmetricalLogTransform(10, DP_LINY, 0.45)
    tx = SymmetricalLogTransform(10, DP_LINX, 0.35) if min(xs) <= 0 else None
    fx_ = (lambda v: tx.transform(np.asarray(v, float))) if tx else (lambda v: np.log10(np.asarray(v, float)))
    ix_ = (lambda v: tx.inverted().transform(v)) if tx else (lambda v: 10.0 ** v)
    ux = [float(t[k][col]) for k in UNRESTORED]
    uy = [float(t[k]["CH4_umol_m2_d"]) for k in UNRESTORED]
    lo, hi = ax.get_xlim()
    r2v = {}
    for grp, fx, fy, (g0, g1), sty in (
            ("12_cores", xs, ys, (max(lo, 0.0) if tx else lo, hi),
             {"color": DARK, "ls": "-", "label": "fit, 12 cores"}),
            ("6_unrestored", ux, uy, (min(ux), max(ux)),
             {"color": ORANGE, "ls": (0, (5, 2.5)), "label": "fit, 6 unrestored"})):
        X, Y = fx_(fx), ty.transform(np.asarray(fy, float))
        b, a0 = np.polyfit(X, Y, 1)
        r2v[grp] = 1 - ((Y - a0 - b * X) ** 2).sum() / ((Y - Y.mean()) ** 2).sum()
        G = np.linspace(fx_([g0])[0], fx_([g1])[0], 300)
        ax.plot(ix_(G), ty.inverted().transform(a0 + b * G), lw=2.4, zorder=2, solid_capstyle="round", **sty)
    DP_FITS[key] = r2v
    if band_note:
        from matplotlib.transforms import blended_transform_factory
        ax.text(0.985, -5, "linear within ±10", transform=blended_transform_factory(ax.transAxes, ax.transData),
                ha="right", va="center", fontsize=fs_txt * 0.8, color=SLATE)
    ax.grid(True, which="major")
    ax.set_title(head, loc="left", fontsize=fs_head)
    a, u = c[f"relative|{key}|12_cores"], c[f"relative|{key}|6_unrestored"]
    from matplotlib.transforms import blended_transform_factory
    ax.text(0.98, 16, f"12 cores  ρ = {a['spearman_rho']:.2f} (p = {a['p_spearman']:.3f})  R² = {r2v['12_cores']:.2f}\n"
                      f"6 unrestored  ρ = {u['spearman_rho']:.2f} (p = {u['p_spearman']:.2f})  R² = {r2v['6_unrestored']:.2f}"
                      .replace("-", "−"),                # the empty right middle
            transform=blended_transform_factory(ax.transAxes, ax.transData), ha="right", va="bottom",
            fontsize=fs_txt, linespacing=1.35, zorder=2.5,  # middle, between the sediments (≤ 50) and the unrestored (≥ 490)
            bbox={"facecolor": PAPER, "edgecolor": "none", "alpha": 0.85, "pad": 2})   # over the fit lines, under markers
    return [(k.replace("_", " "), float(t[k][col]), float(t[k]["CH4_umol_m2_d"])) for k in UNRESTORED], obst


def fig_dotprod():
    """Measured CH4 against Σ read abundance × per-gram CH4 yield (modelling_2026/synthesis/dot_product_correlation).
    F_dotprod.png: the two sums of slide 29; F_dotprod_all.png: each gene alone and every sum with mcrA."""
    t = {r["core"]: r for r in tsv(f"{MOD}/synthesis/dot_product_correlation.tsv")}
    js = json.load(open(f"{MOD}/synthesis/dot_product_correlation.json"))
    c = js["correlations"]
    xlab = "Σ abundance × k  (fraction of genomes × mmol CH₄ g⁻¹)"
    ylab = "measured CH₄ flux (µmol m⁻² d⁻¹)"
    panels = (("rel_D_terminal_0.07", "D_terminal_0.07", "a   mcrA·k + phnJ·k"),
              ("rel_D_with_betaine_0.07", "D_with_betaine_0.07", "b   + grdI·k (betaine, via TMA)"))
    fig, axes = plt.subplots(1, 2, figsize=(15, 6.6), sharey=True)
    lab = []
    for ax, (col, key, head) in zip(axes, panels):
        lab.append(_dotprod_panel(ax, t, c, col, key, head, fs_txt=18, fs_head=20, band_note=ax is axes[1]))
        ax.set_xlabel(xlab, fontsize=19)
    axes[0].set_ylabel(ylab)
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=3, frameon=False, bbox_to_anchor=(0.5, -0.13))
    fig.tight_layout()
    for ax, (pts, obst) in zip(axes, lab):
        _callout_labels(fig, ax, pts, 16)
    save(fig, "F_dotprod.png")

    allp = (("rel_term_mcrA", "term_mcrA", "a   mcrA·k  (methanogens)"),
            ("rel_term_phnJ_0.07", "term_phnJ_0.07", "b   phnJ·k  (MPn, C–P lyase)"),
            ("rel_term_grdI", "term_grdI", "c   grdI·k  (betaine, via TMA)"),
            ("rel_D_terminal_0.07", "D_terminal_0.07", "d   mcrA·k + phnJ·k"),
            ("rel_D_mcrA_grdI", "D_mcrA_grdI", "e   mcrA·k + grdI·k"),
            ("rel_D_with_betaine_0.07", "D_with_betaine_0.07", "f   mcrA·k + phnJ·k + grdI·k"))
    fig, axes = plt.subplots(2, 3, figsize=(20, 9.4), sharey=True)
    lab = []
    for ax, (col, key, head) in zip(axes.flat, allp):
        lab.append(_dotprod_panel(ax, t, c, col, key, head, fs_txt=16, fs_head=21, size=120,
                                  band_note=ax is axes[0, 2]))
        ax.tick_params(labelsize=18)
    for ax in axes[1]:
        ax.set_xlabel("Σ abundance × k", fontsize=20)
    for ax in axes[:, 0]:
        ax.set_ylabel("measured CH₄ (µmol m⁻² d⁻¹)", fontsize=20)
    h, l = axes[0, 0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=6, frameon=False, bbox_to_anchor=(0.5, -0.045), fontsize=20)
    fig.tight_layout(h_pad=1.6)
    for ax, (pts, obst) in zip(axes.flat, lab):
        _callout_labels(fig, ax, pts, 17, gap=8)
    save(fig, "F_dotprod_all.png")
    from scipy.stats import rankdata
    rk = lambda col, ks: list(rankdata([float(t[k][col]) for k in ks]))           # noqa: E731
    cores = list(t)
    with_mcra = [k for k in cores if float(t[k]["rel_term_mcrA"]) > 0]
    assert rk("rel_D_mcrA_grdI", cores) == rk("rel_term_grdI", cores) == rk("rel_D_with_betaine_0.07", cores)
    assert rk("rel_D_terminal_0.07", with_mcra) == rk("rel_term_mcrA", with_mcra)
    import numpy as np                                 # slides 29-30 notes, checked: R² of the 12 cores on the plotted
    from matplotlib.scale import SymmetricalLogTransform                           # scales, wherever the y axis turns linear
    from scipy.stats import spearmanr
    low = [k for k in cores if k.split("_")[0] in ("SF2", "R2A")]
    r2_thresh = {}
    for col, key, _ in allp:
        xv = np.array([float(t[k][col]) for k in cores])
        X = SymmetricalLogTransform(10, DP_LINX, 0.35).transform(xv) if xv.min() <= 0 else np.log10(xv)
        r2_thresh[key] = []
        for lt in (1, 10, 30):
            Y = SymmetricalLogTransform(10, lt, 0.45).transform(np.array([float(t[k]["CH4_umol_m2_d"]) for k in cores]))
            b, a0 = np.polyfit(X, Y, 1)
            r2_thresh[key].append(1 - ((Y - a0 - b * X) ** 2).sum() / ((Y - Y.mean()) ** 2).sum())
        assert abs(r2_thresh[key][1] - DP_FITS[key]["12_cores"]) < 1e-9, key        # the drawn line is the lt = 10 fit
    for i in range(3):                                 # the mcrA panels (a, d) have the highest R², phnJ the lowest
        col_r2 = {k: v[i] for k, v in r2_thresh.items()}
        assert max(col_r2, key=col_r2.get) in ("term_mcrA", "D_terminal_0.07"), col_r2
        assert min(col_r2, key=col_r2.get) == "term_phnJ_0.07", col_r2
    assert spearmanr([float(t[x]["rel_term_phnJ_0.07"]) for x in low], [float(t[x]["CH4_umol_m2_d"]) for x in low])[0] < 0
    assert min(float(t[x]["rel_term_phnJ_0.07"]) for x in low if x.startswith("R2A")) > \
        max(float(t[x]["rel_term_phnJ_0.07"]) for x in low if x.startswith("SF2"))      # R2A carry more phnJ than SF2
    sh = js["term_share_of_D"]
    nul, sens, bench = js["KO_null_12_cores"], js["depth_merge_sensitivity_spearman"], js["benchmarks_spearman"]

    def cc(k):
        return [round(c[k]["spearman_rho"], 2), round(c[k]["p_spearman"], 3), round(c[k]["pearson_r"], 2)]
    FD["dotprod"] = {
        "k": {k: round(v, 3) for k, v in js["k_mmol_CH4_per_g"].items()},
        "term12": cc("relative|D_terminal_0.07|12_cores"), "term6": cc("relative|D_terminal_0.07|6_unrestored"),
        "bet12": cc("relative|D_with_betaine_0.07|12_cores"), "bet6": cc("relative|D_with_betaine_0.07|6_unrestored"),
        "areal_term12": cc("areal|D_terminal_0.07|12_cores"), "areal_term6": cc("areal|D_terminal_0.07|6_unrestored"),
        "share_mcrA_terminal": rng(sh["relative|terminal_0.07"]["mcrA"], 100, 1),
        "share_phnJ_terminal": rng(sh["relative|terminal_0.07"]["phnJ_0.07"], 100, 1),
        "share_phnJ_terminal_onlyP": rng(sh["relative|terminal_onlyP"]["phnJ_onlyP"], 100),
        "share_grdI_betaine": rng(sh["relative|with_betaine_0.07"]["grdI"], 100),
        "ko_n": nul["n_KOs"], "ko_ge_term": round(nul["frac_KOs_rho_ge_D_terminal_0.07"] * nul["n_KOs"]),
        "ko_ge_bet": round(nul["frac_KOs_rho_ge_D_with_betaine_0.07"] * nul["n_KOs"]),
        "ko_top": list(nul["top5"].items())[:2],
        "sens_term6": [round(sens[f"{m}|D_terminal_0.07|6_unrestored"][0], 2) for m in ("plain_mean", "layer_5_10")],
        "sens_p6": [round(sens[f"{m}|D_terminal_0.07|6_unrestored"][1], 2) for m in ("plain_mean", "layer_5_10")],
        "sens_term12": [round(sens[f"{m}|D_terminal_0.07|12_cores"][0], 2) for m in ("plain_mean", "layer_5_10")],
        "so4": round(bench["SO4_S|12_cores"], 2), "nh4": round(bench["NH4|12_cores"], 2),
        "salinity": round(bench["Salinity|12_cores"], 2),
        "mcrA_per100GE_R1A": round(float(t["R1_A"]["rel_copies_per_100GE_mcrA"]), 2),
        "mcrA_per100GE_other_unrestored": rng([float(t[k]["rel_copies_per_100GE_mcrA"]) for k in UNRESTORED[1:]], nd=2),
        "mcrA_R2A_zero": all(float(t[k]["rel_copies_per_100GE_mcrA"]) == 0 for k in ("R2A_A", "R2A_B", "R2A_C")),
        # every comparison of F_dotprod_all.png: [rho, p] for 12 cores, then for the 6 unrestored
        "all": {key: [round(c[f"relative|{key}|12_cores"]["spearman_rho"], 2), round(c[f"relative|{key}|12_cores"]["p_spearman"], 3),
                      round(c[f"relative|{key}|6_unrestored"]["spearman_rho"], 2), round(c[f"relative|{key}|6_unrestored"]["p_spearman"], 2)]
                for key in ("term_mcrA", "term_phnJ_0.07", "term_grdI", "D_terminal_0.07", "D_mcrA_grdI", "D_with_betaine_0.07")},
        "share_grdI_mg": rng([float(t[k]["rel_term_grdI"]) / float(t[k]["rel_D_mcrA_grdI"]) for k in UNRESTORED], 100),
        "r2a_ch4": sorted(round(float(t[k]["CH4_umol_m2_d"]), 1) for k in ("R2A_A", "R2A_B", "R2A_C")),
        "unres_ch4": rng([float(t[k]["CH4_umol_m2_d"]) for k in UNRESTORED]),
        # the figures' lines, fitted on the plotted scales: [R² 12 cores, R² 6 unrestored]; R² of the 12 cores with the
        # y axis turning linear at 1, 10 (as drawn) and 30; R² in linear units; ρ among the 6 SF2 + R2A cores
        "r2": {k: [round(DP_FITS[k]["12_cores"], 2), round(DP_FITS[k]["6_unrestored"], 2)] for k in DP_KEYS},
        "r2_thresh": {k: [round(v, 2) for v in r2_thresh[k]] for k in DP_KEYS},
        "r2_linear": {k: round(c[f"relative|{k}|12_cores"]["pearson_r"] ** 2, 2) for k in DP_KEYS},
        "rho_low6": {k: round(spearmanr([float(t[x]["rel_" + k]) for x in low], [float(t[x]["CH4_umol_m2_d"]) for x in low])[0], 2)
                     for k in DP_KEYS},
        "cutC12": [round(c["relative|abundance_cutC_cntA|12_cores"]["spearman_rho"], 2),
                   round(c["relative|abundance_cutC_cntA|12_cores"]["p_spearman"], 3)],
    }


def numbers_ledger():
    d = json.load(open(f"{MOD}/synthesis/methanogen_n_proton_ledger.json"))
    g, z, sd = d["growth_per_g_biomass"], d["zero_growth_per_TMA"], d["sediment"]
    n = g["nh4_ledger"]
    other = -sum(v for r, v in n.items() if v < 0 and r not in ("rxn05466_c0", "rxn00182_c0"))
    other += sum(v for r, v in n.items() if v > 0 and r != "rxn24608_c0") * -1      # small N releases net against it
    FD["ledger"] = {
        "tma_N": round(g["tma_N_in"], 1), "excreted": round(g["nh4_excreted"], 1), "to_biomass": round(g["N_to_biomass"], 1),
        "gdh": round(-n["rxn00182_c0"], 1), "other_assim": round(other, 1),
        "excreted_share": round(g["nh4_excreted"] / g["tma_N_in"], 3),
        "h_out": {"Fpo": round(g["h_to_outside"]["MCUR_FPO_c0"], 1), "HdrDE": round(g["h_to_outside"]["MCUR_HDRDE_c0"], 1),
                  "ATPsynthase": round(g["h_to_outside"]["rxn08173_c0"], 1),
                  "antiporter": round(g["h_to_outside"]["rxn05209_c0"], 1),
                  "succinate": round(g["h_to_outside"].get("rxn05654_c0", 0), 1),
                  "exported": round(g["h_exported_net"], 1)},
        "na_out": {k: round(v, 1) for k, v in g["na_to_outside"].items()},
        "atp_synthase_flux": g["fva"]["rxn08173_c0"][0], "gogat_min": g["fva"]["rxn00085_c0"][0],
        "gs_fva": g["fva"]["rxn00187_c0"], "fixed_ok": all(abs(g["fva"][r][0] - g["fva"][r][1]) < 1e-3 for r in
                                                           ("MCUR_FPO_c0", "MCUR_HDRDE_c0", "rxn08173_c0", "rxn05209_c0",
                                                            "EX_cpd00067_e0", "EX_cpd00013_e0", "rxn24608_c0")),
        "zero": {"ATP": z["ATP"], "Fpo": z["h_to_outside"]["MCUR_FPO_c0"], "HdrDE": z["h_to_outside"]["MCUR_HDRDE_c0"],
                 "antiporter": z["h_to_outside"]["rxn05209_c0"], "ATPsynthase": z["h_to_outside"]["rxn08173_c0"],
                 "Rnf_Na": z["na_to_outside"]["rxa45615_c0"], "Mtr_Na": z["na_to_outside"]["rxn03020_c0"],
                 "h_exchange": z["exchanges"].get("EX_cpd00067_e0", 0.0)},
        "nh4_per_ch4": g["nh4_per_ch4_exported"],
        "years": sd["pool_over_release_years"], "release": sd["release_mmol_m2_d_if_all_CH4_from_TMA"],
        "pool": sd["pool_mmolN_m2_0_15cm"], "nh4_mgkg": sd["nh4_mgN_kg_core_mean"],
        "rho_nh4": {k: [round(v[0], 2), round(v[1], 3)] for k, v in sd["spearman_nh4_vs_ch4"].items()},
        "variants": {k: {"k": v["growth_per_g"]["CH4"], "atp": v["zero_growth_per_TMA"]["ATP"],
                         "h_transporters": v["growth_per_g"]["H_via_transporters"],
                         "h_exchange": v["growth_per_g"]["H_exchange"]} for k, v in d["transport_variants"].items()},
        "variants_detail": {k: v["growth_per_g"] for k, v in d["transport_variants"].items()},
    }
    assert FD["ledger"]["fixed_ok"]


def fig_nitrogen():
    L = FD["ledger"]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(15, 6.6), gridspec_kw={"width_ratios": [1, 1.25]})
    parts = (("excreted as NH₄⁺\n(Amt transporter)", L["excreted"], SLATE),          # one series: one colour
             ("glutamate\ndehydrogenase", L["gdh"], SLATE), ("other N\nassimilation", L["other_assim"], SLATE))
    y = [2, 1, 0]
    for yi, (lab, v, colr) in zip(y, parts):
        a1.barh(yi, v, color=colr, height=0.6)
        a1.text(v + 1, yi, f"{v:.1f}", va="center", fontsize=19)
    a1.set_yticks(y, [p[0] for p in parts], fontsize=18)
    a1.set_xlim(0, 65)
    a1.set_xlabel("mmol N per g biomass formed")
    a1.set_title(f"a   fate of the {L['tma_N']:.1f} mmol TMA-N per g (model)", loc="left", fontsize=20)
    a1.grid(axis="y", visible=False)
    cores = UNRESTORED
    yy = list(range(len(cores)))[::-1]
    for yi, k in zip(yy, cores):
        v = L["years"][k]
        a2.barh(yi, v, color=ORANGE, height=0.6)                               # all six cores are unrestored
        a2.text(v + 0.6, yi, f"{v:.1f} y   ({L['nh4_mgkg'][k]:.0f} mg N kg⁻¹)", va="center", fontsize=17)
    a2.set_yticks(yy, [k.replace("_", " ") for k in cores], fontsize=18)
    a2.set_xlim(0, 62)
    a2.set_xlabel("years of methanogen NH₄⁺ output (0–15 cm)")
    a2.set_title("b   NH₄⁺ pool ÷ release if all CH₄ came from TMA", loc="left", fontsize=20)
    a2.grid(axis="y", visible=False)
    fig.tight_layout()
    save(fig, "F_nitrogen.png")


def fig_thermo():
    d = json.load(open(f"{MOD}/synthesis/tma_thermodynamics.json"))
    ov = d["overall"]
    subs = (("TMA", "trimethylamine"), ("DMA", "dimethylamine"), ("MMA", "methylamine"), ("methanol", "methanol"))
    srcs = (("eQuilibrator", TEAL, "o"), ("Group contribution", ORANGE, "s"), ("dGPredictor", NAVY, "D"))
    fig, ax = plt.subplots(figsize=(15, 6.6))
    y = list(range(len(subs)))[::-1]
    for yi, (k, lab) in zip(y, subs):
        v = ov[k]["canonical"]["kJ_per_CH4"]
        ax.barh(yi, v, color=SEQ[3] if k != "TMA" else SEQ[2], height=0.62, zorder=2)
        ax.text(-1.5, yi, f"{v:.0f}".replace("-", "−"), va="center", ha="right", fontsize=19, color=DARK, zorder=4)
        for j, (s, colr, mk) in enumerate(srcs):
            ax.scatter(ov[k][s]["kJ_per_CH4"], yi - 0.12 + 0.12 * j, s=150, c=colr, marker=mk, edgecolors=PAPER,
                       linewidths=1.5, zorder=3, label=s if yi == y[0] else None)
    ax.set_yticks(y, [f"{lab}\n{ov[k]['n_substrate']} → {ov[k]['n_CH4']} CH₄" for k, lab in subs], fontsize=18)
    ax.set_xlim(-100, 0)
    ax.set_xlabel("ΔG'° per CH₄ (kJ mol⁻¹): bar = ModelSEED deltag; markers = the database's three sources")
    ax.grid(axis="y", visible=False)
    ax.legend(loc="lower left", frameon=False, ncol=3, bbox_to_anchor=(0, -0.3))
    save(fig, "F_thermo.png")
    t = ov["TMA"]
    assert all(ov[k]["balance"]["balanced"] for k, _ in subs)            # full net reactions, atoms and charge
    FD["thermo"] = {
        "commit": d["commit"], "commit_date": d["commit_date"], "ref": d["ref"], "conditions": d["conditions"],
        "tma": {s: t[s] for s in ("canonical", "eQuilibrator", "Group contribution", "dGPredictor")},
        "balance": {k: ov[k]["balance"] for k, _ in subs}, "equation": {k: ov[k]["equation"] for k, _ in subs},
        "all_balanced": all(ov[k]["balance"]["balanced"] for k, _ in subs),
        "gc_vs_eq": d["group_contribution_vs_eQuilibrator"],
        "insitu": d["insitu_bicarbonate_TMA"],
        "speciation": d["speciation"],
        "steps_status": {k: v["database_status"] for k, v in d["steps"].items()},
        "per_ch4": {k: {s: ov[k][s]["kJ_per_CH4"] for s in ("canonical", "eQuilibrator", "Group contribution",
                                                             "dGPredictor")} for k, _ in subs},
        "atp_per_tma": d["model_ATP_per_substrate"]["TMA"],
        "kj_per_atp_range": [min(t[s]["kJ_per_ATP"] for s in ("eQuilibrator", "Group contribution", "dGPredictor")),
                             max(t[s]["kJ_per_ATP"] for s in ("eQuilibrator", "Group contribution", "dGPredictor"))],
        "steps": {k: {"eQ": v["eQuilibrator"], "canonical": v["canonical_kJ"], "label": v["label"]}
                  for k, v in d["steps"].items()},
    }


# ------------------------------------------- unassembled reads placed on the MAGs (GPU campaign, 2026-12-04)
UG = f"{RA}/unassembled_gpu/results"
UNRESTORED_SAMPLES = [f"{c}_{d}" for c in UNRESTORED for d in ("D1", "D2")]
MAGP = os.path.expanduser("~/Documents/prFBA/mag_pipeline/runs/R2A_B_H2O.v2")   # prFBA's probabilistic-genome pilot


def ugroup(s):
    site = "R2 restored" if s.startswith("R2_restored") else s.split("_")[0]
    return site, ("water" if s.endswith("H2O") else "sediment")


def fig_unassembled():
    t = tsv(f"{UG}/tiers_by_sample.tsv")
    for r in t:
        for k in ("pairs", "unassembled_pairs", "own:leaf", "own:clade", "dataset:leaf", "dataset:clade", "U",
                  "dataset_no_hit", "dataset_subthreshold"):
            r[k] = int(float(r[k]))
    rel = {r["Genome"]: r for r in tsv(f"{RA}/abundance_final/final585_relabund.tsv")}["unbinned_reads"]
    order = [(s, h) for h in ("sediment", "water") for s in ("R1", "R2", "R2 restored", "R2A", "SF2")]
    bars = []
    for site, hab in order:
        rows = [r for r in t if ugroup(r["sample"]) == (site, hab)]
        P = sum(r["pairs"] for r in rows)
        asm = sum(r["pairs"] - r["unassembled_pairs"] for r in rows) / P
        leaf = sum(r["own:leaf"] + r["dataset:leaf"] for r in rows) / P
        clade = sum(r["own:clade"] + r["dataset:clade"] for r in rows) / P
        u = sum(r["U"] for r in rows) / P
        bars.append((f"{site} {hab}" + ("s" if hab == "sediment" else "s") + f" ({len(rows)})", asm, leaf, clade, u))
    fig, ax = plt.subplots(figsize=(11.5, 7.2))
    labels = [b[0] for b in bars][::-1]
    segs = [("assembled into a contig ≥ 1 kb (binned or not)", SEQ[0]), ("unassembled, on a salterns MAG species (≥ 95 %)", SEQ[1]),
            ("unassembled, near a MAG (80–95 %, genus or family call)", SEQ[2]), ("unassembled, no MAG hit (U)", SEQ[3])]
    left = [0.0] * len(bars)
    for j, (lab, col) in enumerate(segs):
        vals = [b[1 + j] for b in bars][::-1]
        ax.barh(labels, vals, left=left, color=col, edgecolor=PAPER, linewidth=2, height=0.72, label=lab)
        left = [a + v for a, v in zip(left, vals)]
    for i, b in enumerate(bars[::-1]):
        ax.text(1.01, i, f"{100 * b[4]:.0f} %", va="center", ha="left", fontsize=19, color=DARK)
    ax.set_xlim(0, 1)
    ax.set_xticks([0, 0.25, 0.5, 0.75, 1])
    ax.set_xticklabels(["0", "25", "50", "75", "100 %"])
    ax.set_xlabel("share of all read pairs (pooled per group)")
    ax.grid(axis="y", visible=False)
    ax.axhline(4.5, color=SLATE, lw=1)
    ax.legend(loc="upper center", bbox_to_anchor=(0.45, -0.13), ncol=2, frameon=False, fontsize=17, handlelength=1.2)
    ax.text(1.01, len(bars) - 0.35, "U", ha="left", va="bottom", fontsize=17, color=SLATE)
    save(fig, "F_unasm.png")

    def rg(vals, nd=0):
        return [round(100 * min(vals), nd), round(100 * max(vals), nd)]
    un = [r for r in t if r["sample"] in UNRESTORED_SAMPLES]
    hs = [r for r in t if ugroup(r["sample"])[0] in ("R2A", "SF2") and ugroup(r["sample"])[1] == "sediment"]
    allp = sum(r["pairs"] for r in t)
    hosts = {}
    for r in t:
        hosts[r["host"]] = hosts.get(r["host"], 0) + 1
    sub_share = [r["dataset_subthreshold"] / (r["dataset_subthreshold"] + r["dataset_no_hit"]) for r in t]
    FD["unasm"] = {
        "n": len(t), "pairs_B": round(allp / 1e9, 2), "unasm_B": round(sum(r["unassembled_pairs"] for r in t) / 1e9, 2),
        "hosts": hosts,
        "unrestored": {"unasm": rg([r["unassembled_pairs"] / r["pairs"] for r in un]),
                       "U_total": rg([r["U"] / r["pairs"] for r in un]),
                       "U_unasm": rg([r["U"] / r["unassembled_pairs"] for r in un]),
                       "leaf_unasm": rg([(r["own:leaf"] + r["dataset:leaf"]) / r["unassembled_pairs"] for r in un]),
                       "mag_reads": rg([1 - float(rel[r["sample"]]) for r in un])},
        "r2a_sf2_sed": {"unasm": rg([r["unassembled_pairs"] / r["pairs"] for r in hs]),
                        "U_total": rg([r["U"] / r["pairs"] for r in hs]),
                        "U_unasm": rg([r["U"] / r["unassembled_pairs"] for r in hs]),
                        "mag_reads": rg([1 - float(rel[r["sample"]]) for r in hs])},
        "U_subthreshold": rg(sub_share), "U_nohit": rg([1 - x for x in sub_share]),
        "max_U_plus_mag": round(max(r["U"] / r["pairs"] + 1 - float(rel[r["sample"]]) for r in t), 2),
        "sub_check": [json.load(open(f"{UG}/subthreshold_{x}.json")) for x in ("R2_A_D1", "SF2_A_D1")],
        "bars": [[b[0], round(b[1], 4), round(b[2], 4), round(b[3], 4), round(b[4], 4)] for b in bars],
    }
    # leading families of the placed unassembled pairs, R1 + R2 sediments and R2 waters
    fam = tsv(f"{UG}/families_by_sample.tsv")
    unas = {r["sample"]: r["unassembled_pairs"] for r in t}

    def top(pred, n=3, key="family"):
        acc, den = {}, sum(v for s, v in unas.items() if pred(s))
        for r in fam:
            if pred(r["sample"]):
                acc[r[key]] = acc.get(r[key], 0) + int(r["pairs"])
        return [[k, round(100 * v / den, 1)] for k, v in sorted(acc.items(), key=lambda kv: -kv[1])[:n]]
    FD["unasm"]["fam_unrestored_sed"] = top(lambda s: ugroup(s) in (("R1", "sediment"), ("R2", "sediment")))
    FD["unasm"]["fam_r2_water"] = top(lambda s: ugroup(s) == ("R2", "water"))
    FD["unasm"]["fam_r2a_sf2_sed"] = top(lambda s: ugroup(s)[0] in ("R2A", "SF2") and ugroup(s)[1] == "sediment")


def fig_lobus():
    pos = tsv(f"{UG}/methanolobus_positions.tsv")
    gl = [r for r in tsv(f"{UG}/guilds_by_sample.tsv") if r["guild"] == "methanogen"]
    cov = {r["sample"]: float(r["coverm_pairs"]) for r in gl}
    leaf, rep = {}, {}
    for r in pos:
        leaf[r["sample"]] = leaf.get(r["sample"], 0) + int(r["leaf_pairs"])
        rep[r["sample"]] = rep.get(r["sample"], 0) + int(r["at_AATn_repeat"])
    home = ("R1_A_D1", "R1_A_D2")
    fig, ax = plt.subplots(figsize=(13.0, 6.9))
    xs = sorted(cov)
    lo, hi = 0.6, 2e5
    ax.plot([lo, hi], [lo, hi], color=SLATE, lw=1.5, ls="--", zorder=1)
    ax.text(4.5e4, 1.15e5, "1 : 1", color=SLATE, fontsize=18, ha="right")
    for s in xs:
        if rep[s] and leaf[s] - rep[s] > 0 and rep[s] / leaf[s] > 0.2:
            ax.plot([cov[s], cov[s]], [leaf[s] - rep[s], leaf[s]], color=ORANGE, lw=1.6, zorder=2)
    raw = [s for s in xs if rep[s] / max(leaf[s], 1) > 0.2]
    ax.scatter([cov[s] for s in raw], [leaf[s] for s in raw], s=110, facecolor=PAPER, edgecolor=ORANGE, lw=2.2,
               zorder=3, label="as called (incl. the (AAT)n repeat)")
    oth = [s for s in xs if s not in home]
    ax.scatter([cov[s] for s in oth], [max(leaf[s] - rep[s], 0.7) for s in oth], s=110, color=TEAL, edgecolor=PAPER,
               lw=1.5, zorder=4, label="other samples, repeat removed")
    ax.scatter([cov[s] for s in home], [leaf[s] - rep[s] for s in home], s=150, marker="D", color=NAVY, edgecolor=PAPER,
               lw=1.5, zorder=4, label="R1_A_D1/D2 (where the MAG assembled)")
    for s, dx, dy, ha in (("R2_A_D1", 1.6, 0.2, "center"), ("R1_A_D1", 0.8, 1.7, "right"), ("SF2_A_H2O", 1.25, 1.0, "left")):
        y = leaf[s] if s == "SF2_A_H2O" else leaf[s] - rep[s]
        ax.annotate(s, (cov[s], y), xytext=(cov[s] * dx, y * dy), fontsize=16, color=DARK, ha=ha, va="center",
                    arrowprops=dict(arrowstyle="-", color=SLATE, lw=1) if s == "R2_A_D1" else None)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(lo, hi)
    ax.set_ylim(lo, hi)
    ax.set_xlabel("Methanolobus read pairs counted by CoverM (all reads)")
    ax.set_ylabel("unassembled pairs called Methanolobus")
    ax.legend(loc="upper left", frameon=False, fontsize=16, handletextpad=0.3)
    save(fig, "F_lobus.png")

    j = json.load(open(f"{UG}/methanolobus_readjoin_R2_A_D1.json"))
    full = ("R2_A_D1", "R2_A_D2", "R2_B_D2", "R2_C_D2", "R1_A_H2O", "R1_B_H2O", "R1_C_H2O")
    lowish = [s for s in xs if cov[s] < 100]
    g = tsv(f"{UG}/guilds_by_sample.tsv")

    def pooled(guild, samples):
        rows = [r for r in g if r["guild"] == guild and r["sample"] in samples]
        a = sum(float(r["unassembled_pairs"]) for r in rows)
        b = sum(float(r["coverm_pairs"]) for r in rows if r["coverm_pairs"])
        return a, b
    l12, c12 = pooled("methanogen", UNRESTORED_SAMPLES)
    fam12, _ = pooled("Methanosarcinaceae_family_or_genus_call", UNRESTORED_SAMPLES)
    FD["lobus"] = {
        "full_ratio": [round(min((leaf[s] - rep[s]) / cov[s] for s in full), 2), round(max((leaf[s] - rep[s]) / cov[s] for s in full), 2)],
        "home_ratio": round(max(leaf[s] / cov[s] for s in home), 3),
        "join_in_rep": round(100 * j["leaf_in_rep_share"], 1), "join_leaf": j["gpu_leaf_pairs"],
        "join_rep_pairs": j["pairs_on_rep_95_75"], "join_unasm": round(100 * j["rep_pairs_unassembled_share"], 1),
        "repeat_pairs": sum(rep.values()), "leaf_pairs": sum(leaf.values()),
        "raw_ratio_max": round(max(leaf[s] / cov[s] for s in lowish), 1),
        "clean_ratio_low": [round(min((leaf[s] - rep[s]) / cov[s] for s in lowish if leaf[s] - rep[s] > 0), 1),
                            round(max((leaf[s] - rep[s]) / cov[s] for s in lowish), 1)],
        "leaf12": int(l12), "fam12": int(fam12), "pooled12": round(l12 / c12, 2),
        "mpn12": round(pooled("mepn_consumer", UNRESTORED_SAMPLES)[0] / pooled("mepn_consumer", UNRESTORED_SAMPLES)[1], 2),
        "bet12": round(pooled("betaine_reducer", UNRESTORED_SAMPLES)[0] / pooled("betaine_reducer", UNRESTORED_SAMPLES)[1], 2),
    }
    # novelty of the binned set (GTDB names of the 585 species representatives)
    gf = list(csv.DictReader(open("correlational/final585/guilds_final585.csv")))
    FD["lobus"]["novel"] = {"species": len(gf), "no_species": sum(not r["species"] for r in gf),
                            "no_genus": sum(not r["genus"] for r in gf), "no_family": sum(not r["family"] for r in gf)}
    # prFBA mag_pipeline (probabilistic genomes for unbinned sequence): pilot status
    rs = json.load(open(f"{MAGP}/recruit/summary.json"))
    st = json.load(open(f"{MAGP}/pipeline.json"))["stages"]
    c = rs["contigs"]
    # steps 7-9 on the pilot (step 9 finished 2026-12-04 1:22 PM CST; files and keys from the prFBA session)
    f7 = json.load(open(f"{MAGP}/fragments/summary.json"))
    p8 = json.load(open(f"{MAGP}/clusters/work/pool.json"))
    t8 = json.load(open(f"{MAGP}/clusters/work/tophits.json"))["counts"]
    c9 = json.load(open(f"{MAGP}/clusters/summary.json"))
    gate = f7["pool"]["recruit_gate"]
    assert gate["state"] == "applied" and not c9["warnings"]
    pst = p8["contigs"]["status_counts"]                # post-gate statuses (recruit/summary.json's are pre-gate)
    rt = f7["routing"]["by_route"]
    assert rt["own_genome"] + rt["pool"] == c["n"] - pst["RECRUITED"] and pst["GATE_REVERTED"] == gate["n_gate_reverted"]
    assert p8["n_contigs"] == rt["pool"] and p8["reads"]["n_pool"] == p8["n_read_pairs"]
    rp8, ct8 = t8["read_pair"], t8["contig"]
    assert rp8["clustered"] + rp8["no_hit"] + rp8["uninformative"] == p8["reads"]["n_pool"]     # capped is a subset
    assert ct8["clustered"] + ct8["no_hit"] + ct8["uninformative"] == p8["n_contigs"]
    cn, cs9 = c9["consensus"], c9["clustering"]
    assert cn["status_counts"]["built"] + cn["status_counts"]["too_small"] == cs9["n_clusters"]
    assert sum(cn["tier_counts"].values()) == cn["status_counts"]["built"]
    steps79 = {
        "gate": {"created": gate["created"], "mags_accepted": len(gate["accepted"]), "mags_reverted": len(gate["reverted"]),
                 "recruited_kept": pst["RECRUITED"], "reverted_contigs": gate["n_gate_reverted"]},
        "s7": {"pool_contigs": rt["own_genome"] + rt["pool"], "own_genome": rt["own_genome"], "to_step8": rt["pool"],
               "genomes": f7["genomes"]["built"], "mbp": round(f7["genomes"]["bp_own_genome"] / 1e6, 1),
               "l_e1": f7["floors"]["e1"]["min_len"], "l_e2": f7["floors"]["e2"]["min_len"]},
        "s8": {"pairs_uncredited": p8["reads"]["n_pool_before_cap"], "pairs": p8["reads"]["n_pool"],
               "seed": p8["params"]["seed"], "contigs": p8["n_contigs"], "contig_mbp": round(p8["contig_bp"] / 1e6, 1),
               "ref_genomes": c9["mapping"]["targets"]["n"],
               "pairs_clustered": rp8["clustered"], "pairs_no_hit": rp8["no_hit"], "pairs_uninformative": rp8["uninformative"],
               "contigs_clustered": ct8["clustered"], "contigs_no_hit": ct8["no_hit"],
               "contigs_uninformative": ct8["uninformative"]},
        "s9": {"rule": cs9["rule"], "k": cs9["k"], "clusters": cs9["n_clusters"], "built": cn["status_counts"]["built"],
               "too_small": cn["status_counts"]["too_small"], "tiers": cn["tier_counts"], "finished": c9["created"],
               "tier_certified": "not certified" not in c9["tier_calibration"]}}
    # built cluster genomes whose consensus references include one that step 6 uses to credit a pilot MAG
    # (recruit/plan.json 'groups': reference gid -> MAG); the definition of prFBA analysis/read_flow (12-04)
    import pyarrow.parquet as pq
    groups = json.load(open(f"{MAGP}/recruit/plan.json"))["groups"]
    built = {int(r["cluster"]): r for r in tsv(f"{MAGP}/clusters/clusters.tsv") if r["status"] == "built"}
    assert len(built) == steps79["s9"]["built"]
    onmag = {k for k, r in built.items() if set(r["top_gids"].split(";")) & set(groups)}
    ft = pq.read_table(f"{MAGP}/clusters/fragment_clusters.parquet", columns=["kind", "cluster"]).to_pydict()
    pc = [c for k, c in zip(ft["kind"], ft["cluster"]) if k == "read_pair" and c is not None]
    mr = {"genomes": len(onmag), "pairs": sum(c in onmag for c in pc), "pairs_built": sum(c in built for c in pc),
          "mags": len({groups[g] for k in onmag for g in built[k]["top_gids"].split(";") if g in groups})}
    rfj = os.path.expanduser("~/Documents/prFBA/mag_pipeline/analysis/read_flow/read_flow.json")
    if os.path.exists(rfj):   # the prFBA session's independent count must agree
        rm = json.load(open(rfj))["step9"]["mag_ref"]
        assert (rm["n_clusters"], rm["pairs"]) == (mr["genomes"], mr["pairs"]), (rm, mr)
    steps79["s9"]["mag_ref"] = mr
    # decision 8 (Andrew, 12-05): cluster genomes held to the MAG filters on their member contigs -> pool/manifest.json
    pm = json.load(open(f"{MAGP}/pool/manifest.json"))
    ps = pm["_meta"]["summary"]
    oc, om = ps["outcomes"], ps["on_mag_reference_outcomes"]
    assert sum(oc.values()) == ps["clusters"] == steps79["s9"]["built"] and ps["on_mag_reference"] == mr["genomes"]
    assert sum(om.values()) == mr["genomes"] and ps["pool_clusters"] == oc["POOLED_HQ"] + oc["POOLED_MQ"]
    pooled = {k: v for k, v in pm.items() if k != "_meta" and v.get("source") == "cluster_genome"}
    assert len(pooled) == ps["pool_clusters"] and sum(v.get("source") == "mag" for k, v in pm.items() if k != "_meta") == ps["pool_mags"]
    steps79["pool"] = {"created": pm["_meta"]["created"], "code_dirty": pm["_meta"]["code"]["dirty"],
                       "mags": ps["pool_mags"], "mags_hq": ps["pool_mags_hq"], "clusters": ps["pool_clusters"],
                       "clusters_hq": ps["pool_clusters_hq"], "failed": oc["FAILED_QC"], "not_assessable": oc["NOT_ASSESSABLE"],
                       "flagged_failed": om["FAILED_QC"], "flagged_not_assessable": om["NOT_ASSESSABLE"],
                       "flagged_pooled": om["POOLED_HQ"] + om["POOLED_MQ"],
                       "pooled": [{"name": k.split("__")[1], "tier": v["tier"], "compl": v["checkm2_completeness"],
                                   "contam": v["checkm2_contamination"], "n_contigs": v["n_contigs"],
                                   "mbp": round(v["contig_bp"] / 1e6, 2)} for k, v in pooled.items()]}
    # pooled MAGs without a probabilistic genome (step 1 abstained: no reference close enough); they keep their bins
    steps79["pool"]["mags_no_genome"] = sorted(k.split("__")[1] for k, v in pm.items()
                                               if k != "_meta" and v.get("source") == "mag" and not v.get("genomes"))
    # a pooled cluster is flagged only when it shares a reference genome ID with a MAG; also record a shared NCBI
    # taxon (BV-BRC ids are taxid.n), which the flag does not test
    qc = {r["genome_key"]: r for r in tsv(f"{MAGP}/pool/cluster_qc.tsv")}
    mag_tax = {}
    for k, v in pm.items():
        if k != "_meta" and v.get("source") == "mag":
            for g in v.get("genomes") or []:
                mag_tax.setdefault(str(g).split(".")[0], set()).add((k.split("__")[1], str(g)))
    for k, e in zip(pooled, steps79["pool"]["pooled"]):
        refs = [x for x in qc[k]["built_refs"].split(";") if x]
        e["refs"] = refs
        e["taxon_shared"] = sorted({m for r in refs for m in mag_tax.get(r.split(".")[0], ())})
        e["taxon_name"] = json.load(open(f"{MAGP}/clusters/synth/genome_objects/{k}.json"))["scientific_name"]
        e["refs_step6_decoy"] = [r for r in refs if r in json.load(open(f"{MAGP}/recruit/plan.json"))["decoys"]]
    FD["magp"] = {"sample": rs["sample"], "mags": rs["plan"]["mags"], "refs": rs["db"]["refs"],
                  "unbinned": c["n"], "unbinned_mbp": round(c["bp"] / 1e6, 1),
                  "recruited": c["by_status"]["RECRUITED"]["n"], "recruited_mbp": round(c["by_status"]["RECRUITED"]["bp"] / 1e6, 1),
                  "recruited_mags": c["recruited_mags"],
                  "unclassified": c["by_status"]["UNCLASSIFIED"]["n"],
                  "unclassified_mbp": round(c["by_status"]["UNCLASSIFIED"]["bp"] / 1e6, 1),
                  "stages_done": [k for k, v in st.items() if v.get("status") == "done"],
                  "keep_hq": [int(x) for x in __import__("re").search(
                      r"KEEP (\d+) -> (\d+), HQ (\d+) -> (\d+)", open(f"{MAGP}/PIPELINE_REPORT.md").read()).groups()],
                  "fragments_run": os.path.exists(f"{MAGP}/fragments/summary.json"),
                  "clusters_run": os.path.exists(f"{MAGP}/clusters/summary.json"), **steps79}
    assert FD["magp"]["keep_hq"][1] == steps79["pool"]["mags"] and FD["magp"]["keep_hq"][3] == steps79["pool"]["mags_hq"]
    # contigs that hit something but fail a recruitment gate (LOW_IDENTITY, DECOY = best hit on a panel
    # reference that is no MAG's own species, COMP_COV_OUTLIER, LOW_COVERAGE, AMBIGUOUS, ...)
    gated = {k: v for k, v in c["by_status"].items() if k not in ("RECRUITED", "UNCLASSIFIED")}
    FD["magp"].update({"gated": sum(v["n"] for v in gated.values()),
                       "gated_mbp": round(sum(v["bp"] for v in gated.values()) / 1e6, 1),
                       "low_identity": gated["LOW_IDENTITY"]["n"], "decoy": gated["DECOY"]["n"]})
    assert FD["magp"]["recruited"] + FD["magp"]["unclassified"] + FD["magp"]["gated"] == c["n"]
    # step-8 cluster rule: simulation verdict (prFBA validation/cluster_sim, full run 2026-12-04)
    cs = os.path.expanduser("~/Documents/prFBA/mag_pipeline/validation/cluster_sim")
    cal = json.load(open(f"{cs}/CALIBRATION.json"))
    sc = json.load(open(f"{cs}/work/full/score.json"))
    lead = {}
    for x in sc["cluster_cells"]:                     # genome-eligible clusters, by the simulated genome that leads each
        lead[x["majority_src"]] = lead.get(x["majority_src"], 0) + 1
    sep = sc["gene_capture"]["separation"]
    FD["magp"]["sim"] = {"passed": cal["passed"], "date": cal["date"], "rule": sc["rule"]["constants"]["rule"],
                         "sources": sc["clustering"]["gate"]["n_sources"], "clusters": sc["counts"]["clusters"],
                         "eligible": len(sc["cluster_cells"]), "leading": len(lead),
                         "per_source_median": median(lead.values()), "per_source_max": max(lead.values()),
                         "c4_separated": sep["n_separated"], "c4_groups": sep["n_evaluable"],
                         "ari": round(sc["clustering"]["gate"]["ari"], 2),
                         "purity": round(sc["clustering"]["gate"]["purity"], 2),
                         "v1_passed": sc["verdicts"]["v1"]["passed"]}
    # genome-eligible clusters left after merging clusters with identical consensus reference sets
    elig = {x["cluster"] for x in sc["cluster_cells"]}
    FD["magp"]["sim"]["eligible_merged"] = len(elig) - sum(
        max(sum(c in elig for c in g["clusters"]) - 1, 0) for g in sc["merged_identical_consensus"]["groups"])
    # step-6 read pairs: unbinned pool and its status (reads are not gated); no hit = none of the 113 db genomes
    rp = rs["reads"]
    FD["magp"]["reads"] = {"pairs": rp["pool"]["pairs"], "unbinned": rp["pool"]["unbinned_pairs"],
                           "unclassified": rp["by_status"]["UNCLASSIFIED"], "db_genomes": rs["db"]["genomes"]}
    # MAG-level novelty in the pilot: step-1 abstentions (no GTDB r226 genome within 83 % ANI) that are HQ
    sel = json.load(open(f"{MAGP}/final/selection.json"))
    rsum = {r["mag"]: r for r in csv.DictReader(open(f"{MAGP}/final/refine_summary.tsv"), delimiter="\t")}
    FD["magp"]["abstain_hq"] = sorted(m.split("__", 1)[1] for m, v in sel.items()
                                      if "abstain_below_family" in v["flags"] and rsum[m]["hq_final"] == "1")
    gt = {r["user_genome"]: r["classification"] for r in
          csv.DictReader(open(f"{RA}/rollout_final/gtdbtk/gtdbtk.bac120.summary.tsv"), delimiter="\t")}
    smp = rs["sample"]
    FD["magp"]["abstain_hq_gtdbtk"] = {m: {"genus": gt[f"{smp}__{m}"].split(";g__")[1].split(";")[0],
                                           "species": gt[f"{smp}__{m}"].split(";s__")[1]}
                                       for m in FD["magp"]["abstain_hq"]}
    # what steps 1-6 (contig audit, recruitment) did to the pilot's bins (reassembly_2026/mag_pipeline_pilot/)
    au = json.load(open(f"{RA}/mag_pipeline_pilot/results/pilot_audit_impact.json"))
    assert au["run"] == MAGP
    assert (au["recruit"]["contigs_accepted"], au["recruit"]["contigs_reverted"], au["recruit"]["bins_accepted"]) == \
        (steps79["gate"]["recruited_kept"], steps79["gate"]["reverted_contigs"], steps79["gate"]["mags_accepted"])
    pb = {p["bin"]: p for p in au["per_bin"]}
    FD["magp_audit"] = {k: au[k] for k in ("refine", "recruit", "salterns", "rescued", "still_contaminated_ge10")}
    FD["magp_audit"]["moved"] = {b: {"completeness": pb[b]["completeness"], "contamination": pb[b]["contamination"],
                                     "bp_0": pb[b]["bp_0"], "contigs_removed": pb[b]["contigs_removed"],
                                     "bp_removed": pb[b]["bp_removed"]}
                                 for b in au["salterns"]["moved_gt2"]}
    # validation of each mag_pipeline step (prFBA mag_pipeline/validation/; pilot = R2A_B_H2O)
    vd = os.path.expanduser("~/Documents/prFBA/mag_pipeline/validation")
    re_ = __import__("re")
    # steps 2-5: planted contaminants (real-chimera arm; pilot scored, full run's chimeras made)
    pc = json.load(open(f"{vd}/planted/work/score_pilot/criterion.json"))
    pooled = {r["rule"]: r for r in csv.DictReader(open(f"{vd}/planted/work/score_pilot/pooled.tsv"), delimiter="\t")
              if r["is_default"] == "1"}
    full = [json.load(open(f)) for f in sorted(glob.glob(f"{vd}/planted/work/*/chimeras.json"))]
    planted = {"criterion": pc["criterion"], "pilot_chimeras": pc["decision"]["chosen"]["n_chimeras"],
               "pilot_samples": pc["samples"],
               "default_rule": "competitive",
               "pilot_default": {k: round(float(pooled["competitive"][k]), 3) for k in ("bp_precision", "bp_recall")},
               "full_samples": len(full), "full_chimeras": sum(len(d["chimeras"]) for d in full),
               "full_scored": os.path.exists(f"{vd}/planted/work/score_sample/criterion.json")}
    if planted["full_scored"]:                         # the full run, deciding scope 'sample' (postmerge_chain.sh)
        def _chosen(d):
            c = json.load(open(f"{vd}/planted/work/{d}/criterion.json"))
            ch = c["decision"]["chosen"]
            return {"rule": ch["rule"], "grid": ch["grid_id"], "is_default": ch["is_default"],
                    "bp_precision": round(ch["bp_precision"], 3), "bp_recall": round(ch["bp_recall"], 3),
                    "n_qualifying": c["decision"]["n_qualifying"], "samples": len(c["samples"]),
                    "chimeras": c["n_chimeras"], "partial": c["partial"], "scope": c["scope"]}
        planted["full"] = _chosen("score_sample")
        planted["full_wo_pilot"] = _chosen("score_sample_wo_R2A_B_H2O")
        assert planted["full"]["scope"] == "sample" and not planted["full"]["partial"]
        dflt = {r["rule"]: r for r in csv.DictReader(open(f"{vd}/planted/work/score_sample/pooled.tsv"), delimiter="\t")
                if r["is_default"] == "1"}
        planted["full_default"] = {k: round(float(dflt["competitive"][k]), 3) for k in ("bp_precision", "bp_recall")}
        # the chain's last stage ('beside': the deciding score again with the panel arm beside it)
        planted["chain_done"] = os.path.isdir(f"{vd}/planted/work/panel/run/beside")
    assert au["refine"]["rules"] == [planted["default_rule"]]          # production ran the rule scored here
    # steps 4-5: QC gate in the loop, CheckM1 with fixed marker sets outside it
    rep = open(f"{MAGP}/final/REPORT.md").read()
    m = re_.search(r"\| CheckM1, iteration-0 set, metric .*?\n\|[-| ]+\n(?:.*\n)*?\| contamination \| ([-+0-9.]+) \|"
                   r" [^|]+\| [^|]+\| (\d+) \| (\d+) \| (\d+) \|", rep)
    checkm1 = {"median_d_contamination": float(m.group(1)), "better": int(m.group(2)), "worse": int(m.group(3)),
               "n": int(m.group(2)) + int(m.group(3)) + int(m.group(4))}
    assert checkm1["n"] == au["refine"]["bins_changed"]
    # step 6: held-out contigs and leave-MAG-out
    # the 12-04 rerun on the production pilot run dir (prod_gate snapshot), as the decision-1 slides use; the 12-03
    # stand-in (work/holdout) gave the same hold-out result and 1,099 instead of 1,100 leave-MAG-out contigs
    hd = f"{vd}/recruit_holdout/work/prod_gate_2026-12-04/R2A_B_H2O.v2"
    ho = json.load(open(f"{hd}/holdout.json"))
    ab = json.load(open(f"{hd}/absent.json"))
    assert ho["run_dir"].endswith("/runs/R2A_B_H2O.v2") and ab["run_dir"].endswith("/runs/R2A_B_H2O.v2")
    grp = {r["key"]: r for r in ho["by_ref_class"]}
    holdout = {"frac": ho["frac"], "n_mags": ho["n_eligible"], "n": ho["overall"]["n"],
               "back": ho["overall"]["recruited_correct"], "wrong": ho["overall"]["recruited_wrong"],
               "precision": ho["overall"]["precision"], "recall": ho["overall"]["recall"],
               "recall_grouped": grp["grouped"]["recall"], "recall_noref": grp["no_reference"]["recall"],
               "absent_n": ab["total"]["n"], "absent_false": ab["total"]["false_recruited"]}
    # step 7: length study (deciding rule excl_v4, common genome set) and its read arm
    ls = json.load(open(f"{vd}/length_study/work/full/report.json"))
    e1 = [x for x in ls["engines"]["e1"]["excl_v4"]["common"]["ladder"] if x["L"] == ls["deciding"]["e1"]["l_star"]][0]
    ra = json.load(open(f"{vd}/length_study/work/read_arm/report.json"))
    rrow = ra["rows"]["excl_v4"]["pair 2x150 (sr)"]
    length = {"n_genomes": ls["meta"]["n_genomes"], "windows": ls["meta"]["windows_per_genome"],
              "ladder": [ls["meta"]["ladder"][0], ls["meta"]["ladder"][-1]],
              "common": ls["deciding"]["e1"]["n_genomes"],
              "l_star_e1": ls["deciding"]["e1"]["l_star"], "l_star_e2": ls["deciding"]["e2"]["l_star"],
              "e1_diff": round(e1["cond"]["mean_diff"], 3), "e1_ci_lo": round(e1["cond"]["ci_lo"], 3),
              "e1_resolve": round(e1["window_resolve_rate"], 3), "v4_answer": round(ls["v4_sample"]["answer_rate"], 3),
              "e1_pop_diff": round(e1["pop"]["mean_diff"], 2),
              "read_diff": round(rrow["cond"]["mean_diff"], 3), "read_ci_lo": round(rrow["cond"]["ci_lo"], 3),
              "read_resolve": round(rrow["window_resolve_rate"], 3), "read_holds": ra["verdict"]["excl_v4"]["holds"]}
    # steps 8-9: cluster simulation (score.json / config.json of the full run)
    cfg = json.load(open(f"{vd}/cluster_sim/work/full/config.json"))
    clus = {"sources": cfg["n_sources"], "phyla": len({p["phylum"] for p in sc["per_source"]}),
            "targets": cfg["n_targets"], "pairs": cfg["n_pairs"], "fragments": cfg["n_fragments"],
            "clustered_pairs": round(sc["counts"]["clustered_fraction"]["read_pair"], 3),
            "c1": round(sc["gene_capture"]["amended"]["related"]["conditional"]["mean_diff"], 3),
            "c1_lo": round(sc["gene_capture"]["amended"]["related"]["conditional"]["ci_lo"], 3),
            "c1_n": sc["gene_capture"]["amended"]["related"]["conditional"]["n"],
            "c1_related": sc["gene_capture"]["amended"]["related"]["n_sources"],
            "c1_pop_all": round(sc["gene_capture"]["amended"]["all"]["population"]["mean_diff"], 3)}
    FD["magp_validation"] = {"planted": planted, "checkm1": checkm1, "holdout": holdout, "length": length,
                             "cluster": clus}


def main():
    """All figures and figure_data.json; `--only fig_a,fig_b` reruns just those and replaces only their keys in the
    existing figure_data.json (added 12-04 for slides 29-30 while fig_lobus's mag_pipeline assert is pending)."""
    import sys
    if "--only" in sys.argv:
        names = sys.argv[sys.argv.index("--only") + 1].split(",")
        g = globals()
        assert all(n.startswith(("fig_", "numbers_")) and callable(g.get(n)) for n in names), names
        for n in names:
            g[n]()
        out = os.path.join(HERE, "figure_data.json")
        old = json.load(open(out))
        old.update(FD)
        json.dump(old, open(out, "w"), indent=1, ensure_ascii=False)
        print("updated", sorted(FD), "in figure_data.json")
        return
    for fn in (fig_sites, fig_magsets, fig_guilds, fig_reads, fig_mcra, fig_corr, fig_ceiling, fig_oldfit,
               numbers_models, fig_attribution, fig_magreads, numbers_panel, numbers_status, fig_guild_abundance,
               numbers_kopanel, fig_read_lengths, numbers_concentrations, fig_pathways, copy_manuscript_figures,
               fig_dotprod, numbers_ledger, fig_nitrogen, fig_thermo, fig_unassembled, fig_lobus):
        fn()
    json.dump(FD, open(os.path.join(HERE, "figure_data.json"), "w"), indent=1, ensure_ascii=False)
    print("wrote figure_data.json")


if __name__ == "__main__":
    main()
