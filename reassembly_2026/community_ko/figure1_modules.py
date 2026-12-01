#!/usr/bin/env python
"""Figure 1 (2026, main text): the methylated-compound genes of Figure S12 summed into pathway modules, drawn at the
Doc's page width (6.5 in) with all text at 12 pt or larger.

Rows: 31 modules (MODULES below; also written to results/figure1_modules.tsv). A module's abundance in a sample is the
sum of its genes' copies per genome equivalent (GE) in all reads (read survey named in ../read_survey_current.json),
z-scored per module across the 24 sediment samples. Five generic genes are left out (glyA, sdaA, amtB, fdh, hepD);
every gene is shown in Figure S12.
Columns: the same Ward clustering (Ward.D2 criterion, Euclidean distance) of the 24 samples as Figure S12, i.e. on the
per-gene z-scores of all 107 detected genes, so both figures share the column order.
Statistics: Kruskal-Wallis across the three restoration types on the module sums (unrestored R1 + R2, n = 12;
restored SF2, n = 6; reference R2A, n = 6), Benjamini-Hochberg FDR over the 31 modules, Dunn's test with Holm
adjustment; 'Highest' = the type with the highest mean rank, shown when FDR < 0.05.
Writes figures/figure1_2026.png, results/figure1_modules.tsv, results/figure1_modules_stats.tsv,
results/figure1_modules_meta.json. Run after figure1.py (Figure S12), whose results/figure1_meta.json gives the
column order: ~/Documents/py_venv/bin/python figure1_modules.py
"""
import json
import os
import sys

import numpy as np
import pandas as pd
from scipy.cluster.hierarchy import linkage

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import heatmap_lib as H  # noqa: E402
import profiles as PR  # noqa: E402
import stats_lib as SL  # noqa: E402

TYPES = ["unrestored", "restored", "reference"]
REST_COL = {"reference": "#440154", "restored": "#21918c", "unrestored": "#fde725"}
FS = 12.0                                           # every text element, in pt

# (compound class, module label, genes as in ko_panel_methylated.tsv), in row order
MODULES = [
    ("TMA and TMAO", "TMAO → TMA", ["torA", "torZ"]),
    ("TMA and TMAO", "TMA, TMAO oxidation", ["tmm", "tdm", "tmd"]),
    ("TMA and TMAO", "TMA methyl transfer", ["mttB", "mttC"]),
    ("Choline and carnitine", "Choline → TMA", ["cutC", "cutD"]),
    ("Choline and carnitine", "Carnitine → TMA", ["cntA", "cntB"]),
    ("Choline and carnitine", "Choline → GB", ["betA", "gbsB", "betB", "CMO"]),
    ("GB, DMG and sarcosine", "GB → TMA (grd)", ["grdH", "grdI"]),
    ("GB, DMG and sarcosine", "GB methyl transfer", ["mtgB"]),
    ("GB, DMG and sarcosine", "GB synthesis (methylation)", ["gsdmt", "sdmt"]),
    ("GB, DMG and sarcosine", "GB → DMG → sarcosine", ["gbcA", "gbcB", "dmgdh", "dmgo", "dgcA", "bhmt"]),
    ("GB, DMG and sarcosine", "Sarcosine oxidation", ["soxA (monomeric)", "soxA", "soxB", "soxD", "soxG", "sardh"]),
    ("DMA", "DMA oxidation", ["dmmA", "dmmB", "dmmC"]),
    ("DMA", "DMA methyl transfer", ["mtbB", "mtbC"]),
    ("MMA", "MMA oxidation (mau)", ["mauA", "mauB"]),
    ("MMA", "MMA, N-methylglutamate", ["gmaS", "mgsA", "mgsB", "mgsC", "mgdA", "mgdB", "mgdC", "mgdD"]),
    ("MMA", "MMA methyl transfer", ["mtmB", "mtmC", "mtbA"]),
    ("Methanol", "Methanol oxidation", ["mxaF", "mxaI", "xoxF", "mdh", "mdo"]),
    ("Methanol", "Methanol methyl transfer", ["mtaA", "mtaB", "mtaC"]),
    ("Formaldehyde and C1", "Formaldehyde oxidation", ["frmA", "gfa", "fghA", "fdhA", "fae"]),
    ("Formaldehyde and C1", "C1 via H4F", ["folD", "fhs", "purU"]),
    ("DMS and sulfonates", "DMS production", ["dmsA", "mddA"]),
    ("DMS and sulfonates", "DMS, MeSH oxidation", ["ddhA", "ddhB", "ddhC", "dmoA", "MTO"]),
    ("DMS and sulfonates", "Methylsulfonate oxidation", ["ssuD/msuD", "sfnG", "msmA", "msmB"]),
    ("DMS and sulfonates", "MeSH methyl transfer", ["mtsA"]),
    ("DMSP and MMPA", "DMSP cleavage (ddd)", ["dddL", "dddP", "dddW", "dddY", "dddX", "dddD"]),
    ("DMSP and MMPA", "DMSP demethylation", ["dmdA", "dmdB", "dmdC", "dmdD"]),
    ("Phosphonates", "MPn synthesis (mpnS)", ["mpnS"]),
    ("Phosphonates", "C–P lyase (phn)", ["phnG", "phnH", "phnI", "phnJ", "phnK", "phnL", "phnM"]),
    ("Phosphonates", "Oxidative MPn (phnYZ)", ["phnY", "phnZ"]),
    ("Phosphonates", "Phosphonate uptake (phnD)", ["phnD"]),
    ("Methane", "Methyl-CoM reductase", ["mcrA", "mcrB", "mcrG"]),
]
LEFT_OUT = ["glyA", "sdaA", "amtB", "fdh", "hepD"]


def main():
    P = PR.panel()
    P1 = P[P.status != "FigS4"].set_index("ko")
    meta_full = json.load(open(os.path.join(HERE, "results", "figure1_meta.json")))
    st_full = pd.read_csv(os.path.join(HERE, "results", "figure1_stats.tsv"), sep="\t", index_col=0)
    kos_det = list(st_full.index)                   # the 107 genes of Figure S12
    gene2ko = {P1.loc[k, "gene"]: k for k in kos_det}
    used = [g for _, _, gs in MODULES for g in gs]
    assert len(used) == len(set(used)), "gene in two modules"
    missing = [g for g in used if g not in gene2ko]
    assert not missing, ("not among the detected genes", missing)
    rest = sorted(set(gene2ko) - set(used))
    assert rest == sorted(LEFT_OUT), rest

    t = PR.profile("read")
    W = PR.wide(t, "copies_per_GE", PR.SED, kos=kos_det).astype(float)
    # column order and dendrogram: the per-gene Ward clustering of Figure S12
    sd = W.std(axis=1, ddof=1)
    Zg = W.sub(W.mean(axis=1), axis=0).div(sd, axis=0)
    Zl = linkage(Zg.T.values, method="ward")
    from scipy.cluster.hierarchy import leaves_list
    cols = [Zg.columns[i] for i in leaves_list(Zl)]
    assert cols == meta_full["column_order"], "column order differs from Figure S12 (rerun figure1.py)"

    rows, recs = [], []
    M = {}
    for cls, lab, genes in MODULES:
        v = W.loc[[gene2ko[g] for g in genes]].sum(axis=0)
        M[lab] = v
        recs.append(dict(module=lab, compound_class=cls, genes=", ".join(genes),
                         kos=", ".join(gene2ko[g] for g in genes)))
    Mdf = pd.DataFrame(M).T[PR.SED]
    types = [SL.site_type(s) for s in PR.SED]
    srows = []
    for lab in Mdf.index:
        v = Mdf.loc[lab].values
        r = SL.kw_dunn(v, types)
        mr = pd.Series(v).rank().groupby(pd.Series(types)).mean()
        srows.append(dict(module=lab, H=r["H"], p=r["p"], highest=mr.idxmax(), lowest=mr.idxmin(),
                          **{f"mean_per100GE_{ty}": float(np.mean(v[[x == ty for x in types]]) * 100) for ty in TYPES},
                          **{f"letter_{ty}": r["letters"][ty] for ty in TYPES}))
    st = pd.DataFrame(srows).set_index("module")
    st["q"] = SL.bh(st.p.values)
    os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
    pd.DataFrame(recs).to_csv(os.path.join(HERE, "results", "figure1_modules.tsv"), sep="\t", index=False)
    st.join(pd.DataFrame(recs).set_index("module")[["compound_class", "genes"]]).to_csv(
        os.path.join(HERE, "results", "figure1_modules_stats.tsv"), sep="\t")
    Z = Mdf.sub(Mdf.mean(axis=1), axis=0).div(Mdf.std(axis=1, ddof=1), axis=0)
    meta = dict(n_modules=len(MODULES), n_genes=len(used), left_out=LEFT_OUT, n_q05=int((st.q < 0.05).sum()),
                highest_q05=st[st.q < 0.05].highest.value_counts().to_dict(), column_order=cols, font_pt=FS)
    json.dump(meta, open(os.path.join(HERE, "results", "figure1_modules_meta.json"), "w"), indent=1)
    print(f"{len(MODULES)} modules from {len(used)} genes; KW q < 0.05: {meta['n_q05']}; highest: {meta['highest_q05']}")

    # ---- draw (inches; the figure is placed at 6.5 in wide, so 12 pt here prints at 12 pt)
    W_in = 6.5
    rh, cw = 0.185, 0.152
    gap = 0.07                                      # between compound classes
    hl_w, hl_gap = 0.17, 0.06                       # 'Highest' bar
    x_hl = 0.05
    x_hm = x_hl + hl_w + hl_gap
    x_lab = x_hm + cw * 24 + 0.07
    dend_h, bar_h = 0.42, 0.17
    y_d = 0.05
    y_bar = y_d + dend_h + 0.04
    y_hm = y_bar + bar_h + 0.07
    classes = [c for c, _, _ in MODULES]
    ys, y = [], y_hm
    for i, c in enumerate(classes):
        if i and c != classes[i - 1]:
            y += gap
        ys.append(y)
        y += rh
    y_end = y
    lab_h = 0.86                                    # rotated sample labels
    H_in = y_end + 0.06 + lab_h + 0.06
    c = H.Canvas(W_in, H_in)
    ad = c.ax(x_hm, y_d, cw * 24, dend_h)
    H.draw_dendro(ad, Zl, 24)
    ab = c.ax(x_hm, y_bar, cw * 24, bar_h)
    H.color_bar(ab, [REST_COL[SL.site_type(s)] for s in cols], vertical=False)
    vmin, vmax = -3, 3
    labs = list(Mdf.index)
    for i, lab in enumerate(labs):
        a = c.ax(x_hm, ys[i], cw * 24, rh)
        a.imshow(Z.loc[[lab], cols].clip(vmin, vmax).values, aspect="auto", cmap=H.BWR, vmin=vmin, vmax=vmax,
                 interpolation="nearest")
        H.blank(a)
        a2 = c.ax(x_hl, ys[i], hl_w, rh)
        col = REST_COL[st.loc[lab, "highest"]] if st.loc[lab, "q"] < 0.05 else "#ffffff"
        H.color_bar(a2, [col], vertical=True)
        a2.add_patch(H.Rectangle((0, 0), 1, 1, facecolor="none", edgecolor="#bebebe", lw=0.4))
        c.fig.text(x_lab / W_in, 1 - (ys[i] + rh / 2) / H_in, lab, fontsize=FS, va="center")
    for j, s in enumerate(cols):
        c.fig.text((x_hm + cw * (j + 0.5)) / W_in, 1 - (y_end + 0.06) / H_in, s.replace("_", " "), rotation=90,
                   ha="center", va="top", fontsize=FS)
    c.fig.text((x_hl + hl_w / 2) / W_in, 1 - (y_end + 0.06) / H_in, "Highest", rotation=90, ha="center", va="top",
               fontsize=FS)
    # z-score bar: top right, beside the dendrogram
    c.fig.text((x_lab + 0.02) / W_in, 1 - (y_d + 0.02) / H_in, "z score", fontsize=FS, va="top")
    a = c.ax(x_lab + 0.08, y_d + 0.3, 1.5, 0.15)
    grad = np.linspace(vmin, vmax, 256)[None, :]
    a.imshow(grad, aspect="auto", cmap=H.BWR, vmin=vmin, vmax=vmax, extent=[vmin, vmax, 0, 1])
    a.set_yticks([]); a.set_xticks([-3, 0, 3]); a.set_xticklabels(["−3", "0", "3"], fontsize=FS)
    a.tick_params(axis="x", length=0, pad=2)
    for s_ in a.spines.values():
        s_.set_visible(False)
    # restoration colours: bottom right, beside the sample labels
    y = y_end + 0.14
    for ty, nm in (("unrestored", "Unrestored"), ("restored", "Restored"), ("reference", "Reference")):
        a = c.ax(x_lab + 0.02, y, 0.17, 0.17)
        a.add_patch(H.Rectangle((0, 0), 1, 1, facecolor=REST_COL[ty], edgecolor="none")); a.set_xlim(0, 1)
        a.set_ylim(0, 1); H.blank(a)
        c.fig.text((x_lab + 0.27) / W_in, 1 - (y + 0.085) / H_in, nm, fontsize=FS, va="center")
        y += 0.25
    out = os.path.join(HERE, "figures", "figure1_2026.png")
    c.fig.savefig(out, dpi=300, facecolor="white")
    # check: every text fits inside the canvas and none is below 12 pt
    c.fig.canvas.draw()
    rend = c.fig.canvas.get_renderer()
    for tx in c.fig.texts:
        if not tx.get_text():
            continue
        assert tx.get_fontsize() >= 12, tx.get_text()
        bb = tx.get_window_extent(rend)
        assert bb.x0 >= 0 and bb.x1 <= c.fig.bbox.width + 0.5 and bb.y0 >= 0 and bb.y1 <= c.fig.bbox.height + 0.5, (tx.get_text(), bb)
    print("wrote", out, f"{W_in:.2f} x {H_in:.2f} in")


if __name__ == "__main__":
    main()
