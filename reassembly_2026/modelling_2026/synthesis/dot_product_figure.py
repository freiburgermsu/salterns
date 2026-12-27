#!/usr/bin/env python
"""Figures for dot_product_correlation.py: measured CH4 against the abundance-weighted per-gram yield, 12 cores.

dot_product_correlation.png    (a) terminal producers, mcrA x 126.5 + phnJ x 0.043 at MPn:Pi 0.07;
                               (b) plus grdI x 191 (betaine via TMA).
dot_product_all_comparisons.png each hypothesis gene alone (a mcrA, b phnJ, c grdI), then the sums with mcrA
                               (d mcrA + phnJ, e mcrA + grdI, f mcrA + phnJ + grdI).
Axes (2026-12-04): x log; y symlog, linear within +-10 umol m-2 d-1 (shaded) because the three R2A cores take up
CH4 (-24.3, -7.1, -1.8). The mcrA-alone panel's x is symlog too (linear below 0.005): R2A has no methanogen mcrA
reads, so its x is 0. Spearman rho and permutation p are those of dot_product_correlation.json (scale-free).
Palette = the status deck's (teal, orange, navy, gray; checked for colour-blind separation on 2026-12-01), with a
marker shape per site as the second encoding.
Run: ~/Documents/py_venv/bin/python dot_product_figure.py
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.transforms import blended_transform_factory

HERE = Path(__file__).resolve().parent
t = pd.read_csv(HERE / "dot_product_correlation.tsv", sep="\t", index_col=0)
r = json.load(open(HERE / "dot_product_correlation.json"))["correlations"]
SITE = {"R1": ("Unrestored R1", "#028090", "o"), "R2": ("Unrestored R2", "#E8871A", "s"),
        "R2A": ("Reference R2A", "#4B5FA8", "^"), "SF2": ("Restored SF2", "#8E9AA0", "D")}
INK, MUTED, GRID = "#1F2328", "#57606A", "#E1E4E8"
LINY, LINX = 10, 0.005
UNRESTORED = [c for c in t.index if c.split("_")[0] in ("R1", "R2")]
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": MUTED,
                     "axes.labelcolor": INK, "xtick.color": MUTED, "ytick.color": MUTED})


def num(v, _=None):
    if v == 0:
        return "0"
    s = f"{v:,.0f}" if abs(v) >= 1 else f"{v:.10f}".rstrip("0")
    return s.replace("-", "−")


def panel(ax, col, key, title, size=60):
    for site, (lab, colr, mk) in SITE.items():
        sub = t[t.index.str.split("_").str[0] == site]
        ax.scatter(sub[col], sub.CH4_umol_m2_d, s=size, c=colr, marker=mk, edgecolors="white", linewidths=1.3,
                   label=lab, zorder=3)
    x = t[col]
    assert x.notna().all() and len(x) == 12
    if x.min() <= 0:                                   # mcrA alone: R2A has no methanogen mcrA reads
        assert x.min() == 0
        ax.set_xscale("symlog", linthresh=LINX, linscale=0.35)
        ax.axvspan(-LINX, LINX, color=GRID, alpha=0.6, lw=0, zorder=0)
        ax.set_xlim(-0.0012, x.max() * 3)
        ax.set_xticks([0, 0.01, 0.1, 1])
    else:
        ax.set_xscale("log")
        ax.set_xlim(x.min() / 1.8, x.max() * 3)
    ax.xaxis.set_major_formatter(num)
    ax.set_yscale("symlog", linthresh=LINY, linscale=0.45)
    ax.axhspan(-LINY, LINY, color=GRID, alpha=0.6, lw=0, zorder=0)
    ax.set_ylim(-35, 12000)
    ax.set_yticks([-10, 0, 10, 100, 1000])
    ax.set_yticks([-30, -20] + [m * 10 ** e for e in (1, 2, 3) for m in range(2, 10)], minor=True)
    ax.yaxis.set_major_formatter(num)
    ax.grid(True, which="major", color=GRID, lw=0.8, zorder=0)
    ax.axhline(0, color=MUTED, lw=0.8, zorder=1)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    a, u = r[f"relative|{key}|12_cores"], r[f"relative|{key}|6_unrestored"]
    ax.text(0.98, 16, f"12 cores: ρ = {a['spearman_rho']:.2f} (p = {a['p_spearman']:.3f})\n6 unrestored: "
                      f"ρ = {u['spearman_rho']:.2f} (p = {u['p_spearman']:.2f})".replace("-", "−"),
            transform=blended_transform_factory(ax.transAxes, ax.transData), ha="right", va="bottom", fontsize=9,
            color=INK)
    ax.set_title(title, loc="left", fontsize=11, color=INK)


def callouts(fig, ax, col, fs=8.5, gap=5):
    """One row of labels above the six unrestored cores (log y packs them into half a decade), in x order."""
    fig.canvas.draw()
    rend = fig.canvas.get_renderer()
    bb = ax.get_window_extent(rend)
    pts = sorted(UNRESTORED, key=lambda c: (t.loc[c, col], -t.loc[c, "CH4_umol_m2_d"]))
    w = []
    for c in pts:
        tmp = ax.text(0, 0, c.replace("_", " "), fontsize=fs)
        w.append(tmp.get_window_extent(rend).width)
        tmp.remove()
    total = sum(w) + gap * (len(pts) - 1)
    cx = sum(ax.transData.transform((t.loc[c, col], t.loc[c, "CH4_umol_m2_d"]))[0] for c in pts) / len(pts)
    x = min(max(cx - total / 2, bb.x0 + 4), bb.x1 - 4 - total)
    for c, wi in zip(pts, w):
        ax.annotate(c.replace("_", " "), (t.loc[c, col], t.loc[c, "CH4_umol_m2_d"]),
                    xytext=((x + wi / 2 - bb.x0) / bb.width, 0.9), textcoords="axes fraction", ha="center",
                    va="bottom", fontsize=fs, color=MUTED, zorder=4,
                    arrowprops={"arrowstyle": "-", "color": MUTED, "lw": 0.6, "shrinkA": 1, "shrinkB": 4,
                                "relpos": (0.5, 0.0)})
        x += wi + gap


YLAB = "Measured CH$_4$ flux (µmol m$^{-2}$ d$^{-1}$)"
XLAB = "Σ abundance × k  (fraction of genomes × mmol CH$_4$ g$^{-1}$)"

# ---- the two sums (deck slide 29)
PANELS = [("rel_D_terminal_0.07", "D_terminal_0.07", "a  Terminal producers: mcrA·k + phnJ·k"),
          ("rel_D_with_betaine_0.07", "D_with_betaine_0.07", "b  Plus betaine reducers: + grdI·k")]
fig, axes = plt.subplots(1, 2, figsize=(11, 5.0), sharey=True)
for ax, (col, key, title) in zip(axes, PANELS):
    panel(ax, col, key, title, size=70)
    ax.set_xlabel(XLAB)
axes[0].set_ylabel(YLAB)
axes[1].text(0.98, -5, "linear within ±10", transform=blended_transform_factory(axes[1].transAxes,
             axes[1].transData), ha="right", va="center", fontsize=8, color=MUTED)
h, l = axes[0].get_legend_handles_labels()
fig.legend(h, l, loc="lower center", ncol=4, frameon=False, fontsize=9.5)
fig.tight_layout(rect=(0, 0.07, 1, 1))
for ax, (col, _, _) in zip(axes, PANELS):
    callouts(fig, ax, col)
fig.savefig(HERE / "dot_product_correlation.png", dpi=200)
print("wrote", HERE / "dot_product_correlation.png")

# ---- every comparison: each gene alone, then each sum with mcrA
ALL = [("rel_term_mcrA", "term_mcrA", "a  mcrA·k (methanogens)"),
       ("rel_term_phnJ_0.07", "term_phnJ_0.07", "b  phnJ·k (MPn, C–P lyase)"),
       ("rel_term_grdI", "term_grdI", "c  grdI·k (betaine, via TMA)"),
       ("rel_D_terminal_0.07", "D_terminal_0.07", "d  mcrA·k + phnJ·k"),
       ("rel_D_mcrA_grdI", "D_mcrA_grdI", "e  mcrA·k + grdI·k"),
       ("rel_D_with_betaine_0.07", "D_with_betaine_0.07", "f  mcrA·k + phnJ·k + grdI·k")]
fig, axes = plt.subplots(2, 3, figsize=(14, 8.2), sharey=True)
for ax, (col, key, title) in zip(axes.flat, ALL):
    panel(ax, col, key, title)
for ax in axes[1]:
    ax.set_xlabel("Σ abundance × k  (fraction of genomes × mmol CH$_4$ g$^{-1}$)", fontsize=9)
for ax in axes[:, 0]:
    ax.set_ylabel(YLAB)
axes[0, 2].text(0.98, -5, "linear within ±10", transform=blended_transform_factory(axes[0, 2].transAxes,
                axes[0, 2].transData), ha="right", va="center", fontsize=8, color=MUTED)
h, l = axes[0, 0].get_legend_handles_labels()
fig.legend(h, l, loc="lower center", ncol=4, frameon=False, fontsize=9.5)
fig.tight_layout(rect=(0, 0.04, 1, 1), h_pad=1.5)
for ax, (col, _, _) in zip(axes.flat, ALL):
    callouts(fig, ax, col)
fig.savefig(HERE / "dot_product_all_comparisons.png", dpi=200)
print("wrote", HERE / "dot_product_all_comparisons.png")
