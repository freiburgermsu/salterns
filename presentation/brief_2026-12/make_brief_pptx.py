#!/usr/bin/env python
"""make_brief_pptx.py -- the December 2026 status deck of the salterns methane study, as a PowerPoint file in
the style of the EmilyKin and codiffusion_bioreactor briefs (same palette, Cambria headings over Calibri, one
figure per slide with stat cards beside it, a sources footer, and the explanation in the speaker notes).

It covers the new pipeline (re-assembly, guild annotation, read survey, rebuilt models), the new findings, and
how both changed from the 2020 MAGs, models and correlations behind the draft. The numbers on the slides are
read from figure_data.json, which make_brief_figures.py computes from the repository's result files (run it
first); the style helpers are copied from codiffusion_bioreactor/presentation/brief_2026-11/make_brief_pptx.py.

  ~/Documents/py_venv/bin/python presentation/brief_2026-12/make_brief_figures.py
  ~/Documents/py_venv/bin/python presentation/brief_2026-12/make_brief_pptx.py
  -> presentation/brief_2026-12/salterns_brief_panels_2026-12.pptx
"""
import json
import os

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "salterns_brief_panels_2026-12.pptx")
FD = json.load(open(os.path.join(HERE, "figure_data.json")))


def r2(lo_hi, unit=""):
    """'a–b' from a [lo, hi] pair, without decimals where they are zero."""
    def f(v):
        return f"{v:,.0f}" if float(v).is_integer() else f"{v:,}"
    lo, hi = lo_hi
    return (f(lo) if lo == hi else f"{f(lo)}–{f(hi)}") + unit


def span(lo_hi):
    """'−24 to 41': a range that crosses zero, with a true minus sign."""
    f = lambda v: f"{v:,.0f}".replace("-", "−")
    return f"{f(lo_hi[0])} to {f(lo_hi[1])}"


def hu(v):
    """Round half up (Python's format rounds 60.5 to 60)."""
    return int(v + 0.5)


def pct(v, nd=0):
    return f"{100 * v:.{nd}f} %"


S, MS, G, RD, MC = FD["sites"], FD["magsets"], FD["guilds"], FD["reads"], FD["mcrA"]
CO, CE, OF, MO, AT = FD["corr"], FD["ceiling"], FD["oldfit"], FD["models"], FD["attribution"]
TO, MR, PA = FD["turnover_d"], FD["magreads"], FD["panel"]
A07, A033, AP, A10, AP10 = (AT[k] for k in ("mpn_0.07 x1", "mpn_0.33 x1", "mpn_onlyP x1", "mpn_0.07 x10", "mpn_onlyP x10"))
FOLDS = [RD[g]["fold_median"] for g in ("methanogen", "mepn_consumer", "betaine_reducer")]
UNASM = [RD[g]["frac_unassembled"] for g in ("methanogen", "mepn_consumer", "betaine_reducer", "tma_candidate_one_sided")]
INMAG = [RD[g]["frac_in_mag"] for g in ("methanogen", "mepn_consumer", "betaine_reducer", "tma_candidate_one_sided")]
OLD_DNA, NEW_DNA = CO["old_mepn_consumer_dna"], CO["mepn_consumer_dna"]
DOIS = FD["status"]["zenodo_dois"]
DP, LG, TH = FD["dotprod"], FD["ledger"], FD["thermo"]
VA = LG["variants"]
VAN = FD["ledger"]["variants_detail"]["both neutral"]
K_NEU = VA["both neutral"]["k"]
K_NEU_PCT = -100 * (VA["both neutral"]["k"] / VA["cations (as modelled)"]["k"] - 1)   # % lower if amines cross neutral
_sp = TH["speciation"]["by_site"]
SPC = {"un_ph": [round(min(_sp[x]["sediment_pH"][0] for x in ("R1", "R2")), 1),
                 round(max(_sp[x]["sediment_pH"][1] for x in ("R1", "R2")), 1)],
       "un_water_ph_max": max(_sp[x]["water_pH"][1] for x in ("R1", "R2")),
       "tma_min": min(_sp[x]["TMA_protonated_pct_sediment_pH"][0] for x in ("R1", "R2")),
       "tma_min_water": min(_sp[x]["TMA_protonated_pct_water_pH"][0] for x in ("R1", "R2")),
       "nh4_min": min(_sp[x]["NH4_protonated_pct_sediment_pH"][0] for x in ("R1", "R2"))}


def mn(v, nd=0):
    """A number with a true minus sign."""
    return f"{v:,.{nd}f}".replace("-", "−")

# ------------------------------------------------ palette and type (prFBA make_deck.py)
INK = RGBColor(0x10, 0x29, 0x2E)
DEEP = RGBColor(0x05, 0x34, 0x3D)
CARD_DARK = RGBColor(0x0A, 0x4A, 0x55)
TEAL = RGBColor(0x02, 0x80, 0x90)
SEAFOAM = RGBColor(0x00, 0xA8, 0x96)
MINT = RGBColor(0x02, 0xC3, 0x9A)
AMBER = RGBColor(0xE8, 0x87, 0x1A)
AMBER_TXT = RGBColor(0xC9, 0x6E, 0x0A)
MUTED = RGBColor(0x5B, 0x71, 0x79)
LIGHT = RGBColor(0xEF, 0xF5, 0xF5)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
PAPER = RGBColor(0xFA, 0xFC, 0xFC)            # content-slide background, the charts' own
PALE_MINT = RGBColor(0xCF, 0xE3, 0xE3)
HEAD, BODY = "Cambria", "Calibri"
W, H = 13.333, 7.5
M = 0.6
TITLE_Y, TITLE_H = 0.42, 0.85
BODY_TOP = 1.5


# ------------------------------------------------ helpers (prFBA make_deck.py)
def textbox(slide, x, y, w, h, *, anchor=MSO_ANCHOR.TOP):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    return tf


def para(tf, text, *, size=15, bold=False, color=INK, font=BODY, space_after=6,
         align=PP_ALIGN.LEFT, italic=False, first=False, line=None):
    p = tf.paragraphs[0] if first else tf.add_paragraph()
    p.alignment = align
    p.space_after = Pt(space_after)
    if line:
        p.line_spacing = line
    r = p.add_run()
    r.text = text
    f = r.font
    f.size, f.bold, f.italic, f.name = Pt(size), bold, italic, font
    f.color.rgb = color
    return p


def rect(slide, x, y, w, h, fill, *, shape=MSO_SHAPE.ROUNDED_RECTANGLE, line=None, adj=0.06):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    s.fill.solid()
    s.fill.fore_color.rgb = fill
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line
        s.line.width = Pt(1)
    s.shadow.inherit = False
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        try:
            s.adjustments[0] = adj
        except (IndexError, AttributeError):
            pass
    s.text_frame.word_wrap = True
    s.text_frame.vertical_anchor = MSO_ANCHOR.TOP
    return s


def blank(prs):
    return prs.slides.add_slide(prs.slide_layouts[6])


def background(slide, color):
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = color


def title(slide, text, *, sub=None, dark=False):
    tf = textbox(slide, M, TITLE_Y, W - 2 * M, TITLE_H)
    para(tf, text, size=30, bold=True, color=WHITE if dark else INK, font=HEAD, first=True, space_after=2)
    if sub:
        para(tf, sub, size=13.5, color=MINT if dark else MUTED, space_after=0)


def stat(slide, x, y, w, value, label, *, color=TEAL, vsize=28, h=1.45, tint=LIGHT, label_color=MUTED,
         label_size=12):
    card = rect(slide, x, y, w, h, tint)
    tf = card.text_frame
    tf.margin_left = tf.margin_right = Inches(0.16)
    tf.margin_top = tf.margin_bottom = Inches(0.12)
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    para(tf, value, size=vsize, bold=True, color=color, font=HEAD, first=True, space_after=2)
    para(tf, label, size=label_size, color=label_color, space_after=0, line=0.95)
    return card


def footer(slide, text, *, dark=False):
    tf = textbox(slide, M, H - 0.6, W - 2 * M, 0.3)
    para(tf, text, size=11, color=MINT if dark else MUTED, first=True, space_after=0)


def notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def picture(slide, name, x, y, *, w=None, h=None, alt=""):
    kw = {}
    if w is not None:
        kw["width"] = Inches(w)
    if h is not None:
        kw["height"] = Inches(h)
    pic = slide.shapes.add_picture(os.path.join(HERE, name), Inches(x), Inches(y), **kw)
    pic.name = name.rsplit(".", 1)[0]
    if alt:                                    # alt text, for screen readers
        pic._element.nvPicPr.cNvPr.set("descr", alt)
    return pic


# ------------------------------------------------ the figure-and-cards slide
FIG_W = 8.55                                 # chart width; the cards take the rest
CARD_X = M + FIG_W + 0.3
CARD_W = W - M - CARD_X


def figure_slide(prs, *, head, sub, fig, alt, cards, foot, text):
    """One chart on the left, three stat cards on the right (prFBA brief slides 6-8)."""
    s = blank(prs)
    background(s, PAPER)
    title(s, head, sub=sub)
    picture(s, fig, M, BODY_TOP + 0.15, w=FIG_W, alt=alt)
    for i, (value, label, color) in enumerate(cards):
        stat(s, CARD_X, BODY_TOP + 0.15 + i * 1.62, CARD_W, value, label, color=color, h=1.42)
    footer(s, foot)
    notes(s, text)
    return s



# ------------------------------------------------ salterns additions to the helpers
def fig_slide(prs, *, head, sub, fig, alt, cards, foot, text, fig_w=FIG_W):
    """figure_slide with the chart centred vertically on the card column."""
    from PIL import Image
    s = blank(prs)
    background(s, PAPER)
    title(s, head, sub=sub)
    wpx, hpx = Image.open(os.path.join(HERE, fig)).size
    fh = fig_w * hpx / wpx
    top, bottom = BODY_TOP + 0.15, BODY_TOP + 0.15 + 2 * 1.62 + 1.42
    picture(s, fig, M, max(top, top + (bottom - top - fh) / 2), w=fig_w, alt=alt)
    cx = M + fig_w + 0.3
    for i, (value, label, color) in enumerate(cards):
        stat(s, cx, top + i * 1.62, W - M - cx, value, label, color=color, h=1.42, vsize=26)
    footer(s, foot)
    notes(s, text)
    return s


def stage_cards(s, stages, *, y, h, num_size=28):
    """The pipeline row of the EmilyKin/codiffusion decks: cards joined by arrows, the last one dark."""
    arrow_w, gap = 0.3, 0.08
    n = len(stages)
    cw = (W - 2 * M - (n - 1) * (arrow_w + 2 * gap)) / n
    for i, (num, name, detail, crit) in enumerate(stages):
        x = M + i * (cw + arrow_w + 2 * gap)
        last = i == n - 1
        card = rect(s, x, y, cw, h, DEEP if last else LIGHT)
        tf = card.text_frame
        tf.margin_left = tf.margin_right = Inches(0.14)
        tf.margin_top = Inches(0.18)
        para(tf, num, size=num_size, bold=True, color=MINT if last else TEAL, font=HEAD, first=True, space_after=2)
        para(tf, name, size=14.5, bold=True, color=WHITE if last else INK, space_after=5)
        para(tf, detail, size=11.5, color=PALE_MINT if last else MUTED, space_after=5, line=0.98)
        para(tf, crit, size=11.5, color=WHITE if last else INK, space_after=0, line=0.98)
        if not last:
            ar = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x + cw + gap), Inches(y + h / 2 - 0.13),
                                    Inches(arrow_w), Inches(0.26))
            ar.fill.solid()
            ar.fill.fore_color.rgb = TEAL
            ar.line.fill.background()
            ar.shadow.inherit = False


def band(s, y, head, text, *, h=0.95):
    b = rect(s, M, y, W - 2 * M, h, WHITE, line=RGBColor(0xCF, 0xE0, 0xE1))
    tf = b.text_frame
    tf.margin_left = tf.margin_right = Inches(0.3)
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = para(tf, head + "   ", size=13, bold=True, color=TEAL, first=True, space_after=0)
    r = p.add_run()
    r.text = text
    r.font.size, r.font.name, r.font.color.rgb = Pt(13.5), BODY, INK


def table_rows(s, header, rows, *, y, widths, row_h, size=12.5, head_size=12, first_bold=True):
    """A plain table of rounded rows: a teal header line, then one light card per row."""
    x0 = M
    tf = None
    xs = [x0]
    for w in widths[:-1]:
        xs.append(xs[-1] + w)
    for x, w, t in zip(xs, widths, header):
        tf = textbox(s, x + 0.15, y, w - 0.3, 0.3)
        para(tf, t, size=head_size, bold=True, color=TEAL, first=True, space_after=0)
    y += 0.36
    for i, row in enumerate(rows):
        rect(s, x0, y, sum(widths), row_h - 0.08, LIGHT if i % 2 == 0 else WHITE,
             line=None if i % 2 == 0 else RGBColor(0xDC, 0xE6, 0xE6))
        for j, (x, w, t) in enumerate(zip(xs, widths, row)):
            tf = textbox(s, x + 0.15, y + 0.05, w - 0.3, row_h - 0.18, anchor=MSO_ANCHOR.MIDDLE)
            para(tf, t, size=size, bold=(j == 0 and first_bold), color=INK if j != 1 else MUTED, first=True,
                 space_after=0, line=0.95)
        y += row_h
    return y


# ------------------------------------------------ slides
def s_cover(prs):
    s = blank(prs)
    background(s, DEEP)
    tf = textbox(s, M, 1.3, W - 2 * M, 2.3)
    para(tf, "Saltern methane", size=60, bold=True, color=WHITE, font=HEAD, first=True, space_after=2)
    para(tf, "Metagenomes, MAGs and metabolic models of the methane from unrestored South San Francisco Bay "
             "salterns: the 2026 re-analysis", size=22, color=MINT, font=HEAD, space_after=0)
    chips = (f"39 metagenomes → {MS['final_mags']:,} MAGs, {MS['final_species']} species",
             f"Methylotrophic methanogens: {r2(A07['methylotrophic'])} % of CH₄ (equal growth)",
             f"MPn degradation: {r2(A07['MPn'])} %, secondary")
    gap = 0.3
    cw = (W - 2 * M - gap * (len(chips) - 1)) / len(chips)
    for i, t in enumerate(chips):
        c = rect(s, M + i * (cw + gap), 4.0, cw, 0.75, CARD_DARK, line=SEAFOAM)
        ctf = c.text_frame
        ctf.margin_top = ctf.margin_bottom = 0
        ctf.vertical_anchor = MSO_ANCHOR.MIDDLE
        para(ctf, t, size=16, bold=True, color=WHITE, align=PP_ALIGN.CENTER, first=True, space_after=0)
    tf2 = textbox(s, M, 5.9, W - 2 * M, 0.7)
    para(tf2, "Andrew Freiburger  ·  manuscript with C. Bueno de Mesquita, …, S. Tringe (target: Biogeochemistry)  ·  "
              "Status update, 3 December 2026", size=13, color=MINT, first=True, space_after=0)
    notes(s, "A status update on the salterns methane study: the metagenome and modelling half of the manuscript "
             "'Substrates and metabolic shifts associated with increased methane emissions in unrestored hypersaline "
             "salterns'. The draft argued that methylphosphonate (MPn) degradation by aerobic bacteria is the main "
             "source of the methane. Between late October and the end of November 2026 every MAG-dependent analysis was "
             "redone: the 39 metagenomes were re-assembled and re-binned, the MAGs re-annotated, all 2.08 billion reads "
             "surveyed for the methane genes, and the guild models rebuilt. The deck walks through that pipeline, what "
             "it found, and how each finding differs from the draft's. Every number is read from the result files of "
             "the freiburgermsu/salterns repository by presentation/brief_2026-12/make_brief_figures.py "
             "(figure_data.json); the three manuscript figures shown are copied unchanged.")


def s_system(prs):
    lo, hi = S["ch4_unrestored"]
    fig_slide(
        prs, head="Only the unrestored salterns emit methane",
        sub="Measured CH₄ flux of the 12 sediment cores (July 2014), three per site, four sites of the South Bay salt ponds",
        fig="F_sites.png",
        alt="Bar chart of measured methane flux per core: six unrestored cores from 490 to 1,607 µmol per square metre "
            "per day, restored and reference cores near zero",
        cards=((f"{lo:,.0f}–{hi:,.0f}", "µmol CH₄ m⁻² d⁻¹ in the six unrestored cores (R1, R2): the cores the "
                                         "modelling must explain", TEAL),
               (span(S["ch4_other"]), "µmol m⁻² d⁻¹ in the restored (SF2) and reference (R2A) cores", TEAL),
               ("39", "metagenomes: 24 sediment layers, 12 waters, 3 restored-R2 samples · 344 Gbp, HiSeq 2×151",
                MINT)),
        foot="data/Cliff_Sample_Metadata_BGC_NMR.csv · reassembly_2026/manifest.tsv · reassembly_2026/provenance/PROVENANCE.md",
        text=f"The study compares four sites of the South San Francisco Bay salt ponds: two unrestored solar salterns "
             f"(R1, R2; porewater salinity {r2(S['salinity_unrestored'])}), a restored saltern (SF2) and a reference "
             f"tidal marsh (R2A; restored and reference salinity {r2(S['salinity_other'])}). Three cores per site were "
             f"taken in July 2014, each split into two sediment layers (D1 0-5 cm, D2 5-15 cm), with a water sample per "
             f"core; three more samples from a restored part of R2 were taken in March 2015. Methane flux was measured "
             f"per core: {lo:,.0f} to {hi:,.0f} µmol m⁻² d⁻¹ in the six unrestored cores and {span(S['ch4_other'])} in "
             "the others. Every metagenome (39 in all, JGI proposal 1890, 344 Gbp) was re-processed in 2026. Because "
             "the restored and reference cores emit almost nothing, the across-site contrast is large but confounded "
             "with salinity, sulfate and everything else that differs between the sites; the hard question is what "
             "explains the methane among the six unrestored cores. Note: the draft says 24 metagenomes and a MEGAHIT "
             "assembly; the MAGs actually came from all 39 libraries and a Tringe-lab Tadpole + SPAdes assembly.")


def s_draft(prs):
    s = blank(prs)
    background(s, PAPER)
    title(s, "What the draft concluded, and what it rested on",
          sub="Claim: methylphosphonate (MPn) cleavage by aerobic halotolerant bacteria is the primary source of the methane")
    lw = 6.55
    card = rect(s, M, BODY_TOP + 0.1, lw, 5.0, LIGHT)
    tf = card.text_frame
    tf.margin_left = tf.margin_right = Inches(0.3)
    tf.margin_top = Inches(0.22)
    para(tf, "THE 2020 METHODS", size=12, bold=True, color=TEAL, first=True, space_after=6)
    items = (("MAGs", f"{MS['orig_dereplicated']} dereplicated (450 in all) from a Tringe-lab Tadpole + SPAdes "
                      "assembly, binned per sample; the draft says MEGAHIT and 24 metagenomes"),
             ("Genes", "RAST on the MAGs; community genes from IMG KO counts and DESeq2: 39 KOs, none for mcr, phn or grd"),
             ("Models", "KBase/ModelSEED models gap-filled with MPn as the only P source; modelled CH₄ against "
                        "measured, both divided by soil DNA, six cores"),
             ("Statistics", "guild abundance ÷ DNA against CH₄ over 12 cores; taxonomy from an older GTDB release"),
             ("Not redone", "NMR metabolites, substrate-addition microcosms and the Halomonas cultures (Figures 2–6) "
                            "stand as they were; the revision re-reads them"))
    for head, body in items:
        p = para(tf, head + "  ", size=14, bold=True, color=INK, space_after=8, line=1.0)
        r = p.add_run()
        r.text = body
        r.font.size, r.font.name, r.font.color.rgb, r.font.bold = Pt(14), BODY, MUTED, False
    x = M + lw + 0.3
    cw = W - M - x
    cards = ((f"R² = {OF['steps'][0][1]:.3f}", "MPn-consumer models against measured CH₄, n = 6 (Figure 7 drew 0.89)"),
             ("R² = 0.974", "MPn-consumer abundance against CH₄, 12 cores (0.966 in the unrestored); "
                            "betaine consumers 0.852"),
             ("Halomonas", "isolates grow on MPn and release CH₄ (Figures 5, 6): read as the in-situ degrader"))
    for i, (v, lab) in enumerate(cards):
        stat(s, x, BODY_TOP + 0.1 + i * 1.7, cw, v, lab, color=AMBER_TXT, h=1.5, vsize=26, label_size=12.5)
    footer(s, "Draft: Metabolic Manuscript.docx and the Google Doc before 25 Nov 2026 · clauded_insights/numbers_to_reconcile.md · "
              "clauded_insights/modelling_numbers_r232.json")
    notes(s, "The draft's case for MPn rested on three lines of evidence that this re-analysis could test, plus the "
             "microcosm and culture experiments it leaves unchanged. First, metabolic models of the MPn-consuming MAGs, "
             f"run with an MPn:phosphate uptake ratio, reproduced the six unrestored cores' methane with R² = "
             f"{OF['steps'][0][1]:.3f} in the text (0.89 in Figure 7; betaine models {OF['betaine_old_text_r2']:.3f}). "
             "Second, the text reported that MPn-consumer abundance tracked methane (R² = 0.974 over all cores, 0.966 "
             "within the unrestored ones) better than betaine-consumer abundance (0.852, 0.798); these values reproduce "
             "no current computation. The October review then tested specificity on the 310 MAGs: DNA-normalised MPn "
             f"consumers (phnJ) gave ρ = {OLD_DNA[0]:.2f}, matched by only {pct(OLD_DNA[1], 1)} of random species sets. "
             "Third, Halomonas "
             "isolates grew on MPn and made methane. Several method facts in the draft were also wrong and are corrected in "
             "the revision: the MAGs came from all 39 metagenomes and a Tadpole + SPAdes re-assembly (not 24 and MEGAHIT); "
             "the restored-R2 samples were taken in March 2015; 5 of the 39 KOs of the old community-gene figure are "
             "assigned by KOfam to unrelated functions (FlhA, catalase and others), and the panel had no methanogenesis, "
             "C-P lyase or betaine-reductase genes. Sources: reassembly_2026/provenance/PROVENANCE.md and the review notes.")


def s_layers(prs):
    s = blank(prs)
    background(s, PAPER)
    title(s, "Seven layers redone, October to November 2026",
          sub="Each layer feeds the next; every MAG-dependent table and figure of the manuscript was regenerated from them")
    rows = (("MAGs", f"{MS['orig_dereplicated']} dereplicated (2018 assembly), single-sample binning",
             f"39 metagenomes re-assembled and re-binned with site coverage, plus site co-assemblies → "
             f"{MS['final_mags']:,} MAGs in {MS['final_species']} species"),
            ("Taxonomy", "GTDB-Tk with an older GTDB release", "GTDB-Tk 2.8.0 with GTDB R232 (Halomonas split; isolates "
                                                                 "stay Halomonas)"),
            ("Genes per MAG", "RAST", "Prodigal + KOfam 2026-10-26 (DRAM rule) + selenocysteine read-through rescue"),
            ("Abundance", "relative abundance of the 310 MAGs", "CoverM 0.7.0 of the 585 species in all 39 libraries"),
            ("Community genes", "IMG KO counts + DESeq2; 39 KOs, 5 misassigned, no mcr/phn/grd",
             "all 2.08 billion reads searched with DIAMOND: 138-KO panel, decoy paralogs, copies per genome equivalent"),
            ("Models", "2020 KBase models; CH₄ per core after ÷ DNA, an implicit growth rate of 1 h⁻¹",
             f"{MO['n_mepn_models']} MPn + {MO['n_betaine_models']} betaine models on curated templates, a curated "
             "Methanolobus; CH₄ per gram of biomass formed"),
            ("Statistics", "correlations on n = 6, abundance ÷ DNA",
             "random-species-set nulls (4,000 sets), exact rank tests, a 30-input ceiling test"))
    table_rows(s, ("LAYER", "BEFORE (DRAFT)", "AFTER (2026)"), rows, y=BODY_TOP + 0.05, widths=(2.15, 4.2, 5.78),
               row_h=0.7, size=12.5)
    footer(s, "reassembly_2026/WORKFLOW.md · read_markers_v2/README.md · modelling_2026/models/README.md · "
              "correlational/final585/README.md · FIGURES.md")
    notes(s, "The overview of what changed. MAGs: the 39 metagenomes were assembled and binned again (next three "
             "slides). Taxonomy: GTDB-Tk 2.8.0 on GTDB release 232, which splits Halomonas (some former Halomonas are now "
             "Vreelandella; both isolates stay Halomonas). Genes: KOfam profiles replace RAST names for the guild calls, "
             "with a rescue for selenoproteins. Abundance: CoverM genome mode (95 % identity, 75 % aligned) over the 585 "
             "species representatives. Community genes: instead of IMG's KO counts on assembled genes, every read was "
             "searched against a curated panel of 138 KOs with decoy paralogs, normalised to genome equivalents from "
             "eight ribosomal-protein genes. Models: one per guild species of the new set, on templates that carry all "
             "of this lab's curations, compared per gram of biomass rather than per square metre. Statistics: every "
             "guild correlation is now judged against random species sets of the same size, and the six unrestored "
             "cores are tested with exact rank statistics.")


def s_pipeline(prs):
    s = blank(prs)
    background(s, PAPER)
    title(s, "New pipeline 1 · from reads to a final MAG set",
          sub="KBase first pass → read-preparation pilot → per-sample second pass on poplar and FM → co-assembly QC → species")
    stages = (("39", "metagenomes", "JGI HiSeq 2500, 2×151 bp, 6.1–12.4 Gbp each; from SRA, spots and bases checked",
               "BBDuk: adapters, artifacts, phiX; q-trimmed copies for mapping"),
              (f"{MS['first_mags_all']:,}", "first-pass MAGs", "KBase: Trimmomatic → metaSPAdes; MEGAHIT site "
               "co-assemblies; MetaBAT2, MaxBin2, CONCOCT on site coverage; DAS Tool 1.1.7",
               f"Too fragmented: median N50 {MS['n50_first']} kb against {MS['n50_orig']} kb in the originals"),
              ("Arm C", "pilot on 2 samples", "bbmerge (rem, extend2, ecct) + Tadpole correction + SPAdes 3.15.3 in "
               "default (not meta) mode",
               "Regenerates the original assembly (0.93× / 1.02× of its Mbp in contigs ≥ 2.5 / ≥ 10 kb)"),
              (f"{MS['second_kept']} + {MS['coasm_kept']}", "kept MAGs", "Arm C on all 39, same binners + DAS Tool; "
               f"plus the {MS['coasm_bins']} first-pass co-assembly bins, re-scored",
               "Keep: CheckM2 ≥ 50 % complete, < 10 % contaminated, GUNC pass"),
              (f"{MS['final_species']}", "species", f"{MS['final_mags']:,} MAGs clustered with skani (95 % ANI, 50 % AF); "
               "GTDB-Tk 2.8.0 / R232", f"{MS['final_hq_reps']} high-quality representatives; "
               f"{MS['final_archaeal_species']} archaeal"))
    stage_cards(s, stages, y=BODY_TOP + 0.1, h=3.85)
    band(s, BODY_TOP + 4.2, "THEN", "KOfam guilds on every MAG → CoverM abundance of the 585 species in 39 libraries "
         "→ read survey → correlations, models and attribution on the final set")
    footer(s, "reassembly_2026/WORKFLOW.md (versions, DB md5s, commands) · annotation_runs/{tadpole,binning_test,rollout}/ · "
              "comparison_rollout/summary.json · KBase narrative 275645 (public)")
    notes(s, "How the final MAG set was made. First pass (5-11 Nov, KBase narrative 275645): Trimmomatic, metaSPAdes per "
             "sample and MEGAHIT co-assemblies of each site's six sediment layers, three binners with multi-sample site "
             "coverage, DAS Tool 1.1.7 run locally (KBase's 1.1.2 has a scoring bug), CheckM, then GTDB-Tk R232 locally. "
             f"It gave {MS['first_mags_all']:,} MAGs, but about three times as fragmented as the originals. The "
             "provenance search showed the originals came from an unpublished Tringe-lab per-sample re-assembly with "
             "Tadpole and SPAdes; a pilot on R1_A_D1 and SF2_C_D1 found that read merging (2.5×) and SPAdes' default "
             "mode (a further 1.6×) restore that contiguity, while Tadpole correction alone does nothing. A pre-registered "
             "binning test passed on R1_A_D1 and failed one contamination criterion on SF2_C_D1; Andrew chose to roll "
             "out all 39 samples with a QC filter (CheckM2 + GUNC). The rollout ran on poplar and the workstation from "
             f"13 to 19 Nov: {MS['second_kept']} kept MAGs ({MS['second_hq']} high quality). The {MS['coasm_bins']} "
             f"first-pass co-assembly bins went through the same QC ({MS['coasm_kept']} kept, {MS['coasm_hq']} HQ). "
             f"Clustered at GTDB's species thresholds, the {MS['final_mags']:,} MAGs form {MS['final_species']} species: "
             f"{MS['species_rollout_only']} only from the second pass, {MS['species_coasm_only']} only from co-assemblies, "
             f"{MS['species_both']} from both.")


def s_magsets(prs):
    fig_slide(
        prs, head=f"Second pass: original contiguity, {MS['second_hq'] / MS['orig_hq']:.1f}× the HQ MAGs",
        sub="Per-sample MAGs of the 39 metagenomes, all scored with one rule (CheckM2 1.1.0 + GUNC 1.1.1)",
        fig="F_magsets.png",
        alt="Bar charts: MAGs kept and high-quality MAGs for the original, first-pass and second-pass sets, and their "
            "median N50",
        cards=((f"{MS['second_hq']} vs {MS['orig_hq']}", f"high-quality MAGs, second pass vs originals "
                                                          f"({MS['first_hq']} in the first pass)", TEAL),
               (f"{MS['final_species']} vs {MS['orig_species']}", f"species, final set vs originals; archaeal "
                f"{MS['final_archaeal_species']} vs {MS['orig_archaeal_species']}", TEAL),
               (f"{MS['originals_recovered']} of {MS['orig_dereplicated']}", "original MAGs whose species is in the "
                f"final set; {MS['species_coasm_only']} species come only from co-assemblies", MINT)),
        foot="reassembly_2026/manuscript_numbers_2026-11-19.json · comparison_rollout/summary.json · "
             "Table S7 (per sample) and Table S8 (1,455 MAGs)",
        text=f"The three per-sample sets are compared under one rule: CheckM2 completeness at least 50 %, contamination "
             f"below 10 %, and a GUNC pass (high quality: at least 90 % and below 5 %). Of the 450 original MAGs "
             f"{MS['orig_kept']} pass it ({MS['orig_hq']} HQ); the KBase first pass gives {MS['first_kept']} "
             f"({MS['first_hq']} HQ) but a median N50 of {MS['n50_first']} kb; the second pass gives {MS['second_kept']} "
             f"({MS['second_hq']} HQ) at {MS['n50_second']} kb, the originals' contiguity ({MS['n50_orig']} kb). The final "
             f"set adds the co-assembly MAGs: {MS['final_mags']:,} MAGs, {MS['final_species']} species, "
             f"{MS['final_hq_reps']} with a high-quality representative, {MS['final_archaeal_species']} archaeal. "
             f"{MS['originals_recovered']} of the {MS['orig_dereplicated']} original MAGs fall in a final species. "
             "Even so, about half of the reads in the unrestored cores and most in the restored and reference cores "
             "belong to no MAG; the read survey shows this is an assembly limit.")


def s_guilds(prs):
    fig_slide(
        prs, head="New pipeline 2 · guilds from KOfam, with a selenocysteine rescue",
        sub="Prodigal genes + KOfam 2026-10-26 under DRAM's call rule; a species is in a guild when any of its MAGs "
            "carries the marker",
        fig="F_guilds.png",
        alt="Bar chart of species per guild: RAST on the 310 originals against KOfam on the 585 final species",
        cards=((f"{G['grdH_before']} → {G['grdH_after']}", "grdH genes once Prodigal's pieces are joined across the "
                                                           "selenocysteine (TGA) codon", TEAL),
               (f"{G['rast_mepn_recovered']} of {G['rast_mepn_species']}", "RAST-era MPn species recovered with a phnJ "
                f"call; {G['mepn_new_species']} new species; {G['mepn_rhodobacteraceae']} Rhodobacteraceae, "
                f"{G['mepn_haloarchaea']} haloarchaea", TEAL),
               ("0", "complete TMA producers (cutC+D or cntA+B); Methanolobus is the only mcrA species "
                     f"({G['methanogen_mags']} MAGs)", AMBER_TXT)),
        foot="reassembly_2026/annotation_runs/kofam*/ · comparison_rollout/final_guilds_summary.json · "
             "WORKFLOW.md §7.3 (guild rules)",
        text=f"Genes were called with Prodigal (meta mode) and searched with HMMER against all 27,981 KOfam profiles, "
             "calling a KO as DRAM 1.5 does. Guild rules: methanogen = mcrA; MPn consumer = phnJ (the C-P lyase core); "
             "betaine reducer = grdH or grdI; methylamine user = mttB/mtbB/mtmB only in an mcrA genome; TMA producer = "
             "cutC with cutD or cntA with cntB. Betaine reductase GrdH is a selenoprotein, so Prodigal stops at its "
             f"TGA codon; joining the pieces through the TGA raised grdH calls from {G['grdH_before']} to "
             f"{G['grdH_after']}. Final set: {G['mepn_species']} MPn species ({G['mepn_mags']} MAGs), "
             f"{G['betaine_species']} betaine species ({G['betaine_mags']} MAGs, {G['betaine_bacillota']} Bacillota), one "
             "methanogen species (Methanolobus). No MAG carries a complete TMA pair (cutC alone in "
             f"{G['cutC_only_mags']} MAGs, cntA alone in {G['cntA_only_mags']}). Changes against the old calls: Albimonas, "
             f"which the old models counted, has no callable phnJ in any of its {G['albimonas_mags']} MAGs (its old C-P "
             "lyase genes were frameshifted); neither Halomonadaceae MAG carries C-P lyase, so in situ the MPn degraders "
             "are mostly Roseovarius and Marivita, and the Halomonas isolates become a culture case study. The "
             "mttB-family KO is called in almost every Rhodobacteraceae MAG without mcrA, so it is not read as "
             "methylamine use.")


def s_reads(prs):
    lo, hi = min(FOLDS), max(FOLDS)
    return fig_slide(
        prs, head="New pipeline 3 · a read survey counts what the MAGs miss",
        sub="All 2.08 billion reads searched with DIAMOND against a 138-KO panel plus 136 decoy paralogs · 12 samples of "
            "the six unrestored cores",
        fig="F_reads.png",
        alt="Left: guild abundance in reads divided by MAG abundance, median and range per guild. Right: where each "
            "guild's marker reads lie: in a guild MAG, another bin, an unbinned contig, or unassembled",
        cards=(("≥ 0.99 / ≥ 0.93", "recall / precision on simulated reads of held-out genes (mcrA, phnJ, grdI)", TEAL),
               (f"{lo:.1f}–{hi:.1f}×", "median reads ÷ MAG abundance for the three guilds; mcrA reaches "
                f"{RD['methanogen']['fold_range'][1]:.0f}× in single samples", TEAL),
               (f"{100 * min(UNASM):.0f}–{100 * max(UNASM):.0f} %", "of each guild's marker reads (pooled) lie in no "
                "contig: an assembly limit, not a binning one", AMBER_TXT)),
        foot=f"reassembly_2026/read_markers_v2/ (read survey {FD['read_survey']['version']}: README, validation/, "
             "results/key_unrestored_cores_summary.tsv)",
        text="The read survey (v1 on 24 Nov, v2 with the full panel on 26 Nov) searched every quality-trimmed read of the "
             "39 metagenomes with DIAMOND (mid-sensitive) against reference proteins for 138 KOs of methylated-compound "
             "and methanogenesis metabolism, plus 136 close paralogs as decoys, so that a read is counted only when its "
             "best hit is the target. Cut-offs were set on simulated reads from held-out genes: recall at least 0.99 and "
             "precision at least 0.93 for the three guild markers (mcrA 0.998 / 1.000, phnJ 0.997 / 0.962, grdI 0.992 / "
             "0.934); grdH is too confused with grdB at read level, so grdI stands for the betaine reducers. Copies are "
             "expressed per genome equivalent, from eight single-copy ribosomal-protein genes. Left: each guild is "
             f"{lo:.1f}-{hi:.1f} times more abundant in the reads than in its MAGs (median over the 12 samples); the large "
             "mcrA excesses are three R2 samples where the Methanolobus MAG is scarce. Right (reads pooled over the 12 "
             f"samples): {100 * min(INMAG):.0f}-{100 * max(INMAG):.0f} % of a guild's marker reads lie in any kept MAG of "
             f"their sample, and {100 * min(UNASM):.0f}-{100 * max(UNASM):.0f} % lie in no contig at all, so more binning "
             "cannot recover them; deeper or long-read sequencing would. Read-based abundances are used as a sensitivity alongside the "
             "MAG-based ones from here on.")


def sig2(v):
    """Two significant figures, as text (0.152 -> 0.15, 9.43 -> 9.4, 15.2 -> 15)."""
    from math import floor, log10
    if v == 0:
        return "0"
    d = max(0, 1 - int(floor(log10(abs(v)))))
    return f"{v:.{d}f}"


def srange(lo_hi, unit=" %"):
    return f"{sig2(lo_hi[0])}–{sig2(lo_hi[1])}{unit}"


def s_kopanel(prs):
    KP = FD["kopanel"]
    s = blank(prs)
    background(s, PAPER)
    title(s, f"The read screen: {KP['n']} KOs in six pathway classes",
          sub=f"Counted in all 2.08 billion reads against {KP['screen_decoys']} decoy paralogs; "
              f"{KP['screen_markers']} ribosomal-protein KOs give the genome equivalents ({KP['screen_total']} KOs in all)")
    widths = (2.55, 0.75, 5.6, 1.6, 1.63)
    xs = [M]
    for w in widths[:-1]:
        xs.append(xs[-1] + w)
    y = BODY_TOP - 0.05
    for x, w, t in zip(xs, widths, ("PATHWAY CLASS", "KOs", "GENES", "2020 PANEL", "DIFFER BY SITE")):
        tf = textbox(s, x + 0.12, y, w - 0.2, 0.3)
        para(tf, t, size=11.5, bold=True, color=TEAL, first=True, space_after=0)
    y += 0.34
    row_h = 0.66
    for i, c in enumerate(KP["classes"]):
        rect(s, M, y, sum(widths), row_h - 0.08, LIGHT if i % 2 == 0 else WHITE,
             line=None if i % 2 == 0 else RGBColor(0xDC, 0xE6, 0xE6))
        old = (f"{c['kept']} kept" + (f", {c['replaced']} fixed" if c["replaced"] else "") + f", {c['added']} new"
               if c["kept"] or c["replaced"] else f"none ({c['added']} new)")
        cells = ((c["name"], 12.5, True, INK, BODY), (str(c["n"]), 20, True, TEAL, HEAD),
                 (c["genes"], 12, False, INK, BODY), (old, 12, False, MUTED, BODY),
                 (f"{c['differ']} of {c['detected']}", 12.5, False, MUTED, BODY))
        for x, w, (t, sz, b, col, font) in zip(xs, widths, cells):
            tf = textbox(s, x + 0.12, y + 0.04, w - 0.2, row_h - 0.16, anchor=MSO_ANCHOR.MIDDLE)
            para(tf, t, size=sz, bold=b, color=col, font=font, first=True, space_after=0, line=0.95)
        y += row_h
    band(s, y + 0.08, "VS 2020",
         f"{KP['kept']} of the {KP['old_n']} original KOs kept ({KP['relabel']} relabelled); {KP['replaced']} KOs replace the "
         f"{KP['old_n'] - KP['kept']} that KOfam assigns to unrelated functions; {KP['added']} added, plus {KP['figS4']} "
         "methanogenesis KOs for Figure S4", h=0.62)
    footer(s, "community_ko/ko_panel_methylated.tsv (Table S1) · read_markers_v2/meta/ko_panel_v2.tsv · "
              "community_ko/results/panel_stats_read.tsv (Kruskal–Wallis, BH q < 0.05, 24 sediment samples)")
    notes(s, f"What the read survey screened for. The panel has {KP['n']} KOs, grouped here into six pathway classes "
             "(the panel's own compound groups, merged): methylamines and TMAO (oxidation, demethylation, and the "
             "methanogens' methyltransferases MttB, MtbB, MtmB with their corrinoid proteins); choline, carnitine and "
             "glycine betaine, including betaine reductase (grdH, grdI) and the betaine demethylation path through "
             "dimethylglycine and sarcosine; methanol and one-carbon metabolism; methylated sulfur compounds (DMS, DMSO, "
             "DMSP, methanethiol, methanesulfonate); phosphonates, the C-P lyase operon phnGHIJKLM plus phnY, phnZ, "
             "mpnS, phnD and hepD; and methanogenesis (mcrABG, the Mtr complex, the hydrogenotrophic Fwd-Ftr-Mch-Mer "
             "steps and acetate activation with CODH/ACS, the last three for Figure S4). The 2020 panel of the old "
             f"Figure 1 had {KP['old_n']} KOs and none of the methanogenesis, C-P lyase or betaine-reductase genes; "
             f"{KP['old_n'] - KP['kept']} of its KOs were functions KOfam assigns elsewhere (FlhA, catalase and others) and "
             f"were replaced by {KP['replaced']} correct ones. {KP['generic']} panel KOs are generic (glyA, amtB, fdh, "
             "acetate and CODH/ACS genes) and are reported but left out of the Figure 1 modules. Every KO has 'decoy' "
             f"paralogs in the database ({KP['screen_decoys']} in all) so that, say, an mtgB read is not counted as mttB; "
             f"two methanotrophy KOs ({', '.join(KP['extra_targets'])}) were screened too and are negligible. "
             "'Differ by site' counts the KOs whose read-based copies per genome equivalent differ among unrestored, "
             "restored and reference sediments (Kruskal-Wallis, BH q < 0.05) out of those detected.")


def s_abundance(prs):
    A = FD["abundance"]
    mt, mp, bt = A["methanogen"], A["mepn_consumer"], A["betaine_reducer"]
    ratio = mp["reads_median_un"] / mt["reads_median_un"]
    fig_slide(
        prs, head="Methanogens are rare next to the MPn and betaine guilds",
        sub="Abundance per core (mean of D1, D2) as % of genomes, from the MAGs (filled) and from all reads (open); "
            "log scale",
        fig="F_abundance.png", fig_w=7.35,
        alt="Three panels, log scale: methanogens, MPn consumers and betaine reducers per core; MAG-based and "
            "read-based abundance, high in the unrestored cores and low in the restored and reference cores",
        cards=((srange(mp["reads_un"]), "MPn consumers in the unrestored cores by reads "
                f"({srange(mp['mag_un'])} from MAGs); {srange(A['ref_mepn_reads'], '')} % in the reference marsh, "
                f"≤ {sig2(A['ref_mepn_mag_max'])} % from MAGs", AMBER_TXT),
               (srange(bt["reads_un"]), f"betaine reducers in the unrestored cores by reads ({srange(bt['mag_un'])} "
                f"from MAGs); ≤ {sig2(bt['reads_other'][1])} % at the other sites", TEAL),
               (srange(mt["reads_un"]), f"methanogens in the unrestored cores by reads, ~{ratio:.0f}× fewer than MPn "
                f"consumers; Methanolobus MAG {srange(mt['mag_un'])}", TEAL)),
        foot="read_markers_v2/results/per_guild_read_vs_MAG.tsv (MAG genomes per GE from CoverM; read copies per GE "
             "of mcrA, phnJ, grdI)",
        text="Each guild's abundance in each of the 12 cores (mean of the two sediment layers), on the read survey's "
             "common unit, the share of genomes (genome equivalents from eight ribosomal-protein genes). Filled: the "
             "guild's MAGs (CoverM reads per MAG length, so small genomes are not underweighted). Open: all reads of the "
             "guild's marker gene (mcrA, phnJ, grdI). In the unrestored cores MPn consumers are "
             f"{srange(mp['reads_un'])} of genomes by reads, betaine reducers {srange(bt['reads_un'])} and methanogens "
             f"{srange(mt['reads_un'])}: about {ratio:.0f} times fewer methanogens than MPn consumers (medians). That is "
             "why the per-gram yields decide the attribution: a rare guild with a high yield can still make most of the "
             "methane. The MAGs carry about half of each guild there. In the restored and reference cores, where only "
             "about 15 % of reads assemble, the MAGs miss most of each guild: MPn consumers are "
             f"{srange(A['ref_mepn_reads'], ' %')} of genomes by reads in the reference marsh but at most "
             f"{sig2(A['ref_mepn_mag_max'])} % in its MAGs, so the across-site contrast of MAG abundance (used in the "
             "correlations) is partly an assembly effect. The manuscript's relative abundance is the CoverM read share: "
             f"in the unrestored cores MPn consumers {srange(mp['share_un'])}, betaine reducers "
             f"{srange(bt['share_un'])}, Methanolobus {srange(mt['share_un'])}.")


def s_readlen(prs):
    R = FD["readlen"]
    fig_slide(
        prs, head=f"The {R['total'] / 1e9:.2f} billion reads: {100 * R['full_share']:.0f} % keep their full {R['full']} nt",
        sub=f"Every QC read the survey searched (each mate one read): BBDuk adapter trim to a multiple of 5 nt, artifact "
            f"and phiX removal, q10 trimming, minimum {R['min']} nt",
        fig="F_readlen.png",
        alt="Left: distribution of read lengths over all reads on a log scale, most at the full 150 nt. Right: share of "
            "full-length reads per sample, mate 1 and mate 2, by site",
        cards=((f"{100 * R['full_share']:.1f} %", f"of all reads at the full {R['full']} nt; "
                f"{100 * R['ge140']:.1f} % are at least 140 nt", TEAL),
               (f"{R['mean']:.1f} nt", f"mean length (median {R['median']} nt); {r2(R['sample_mean'])} nt per sample and "
                "mate", TEAL),
               (f"{100 * R['lt100']:.2f} %", f"of reads shorter than 100 nt (minimum {R['min']} nt); full length per "
                f"sample: mate 1 {r2(R['full_mate1'])} %, mate 2 {r2(R['full_mate2'])} %", MINT)),
        foot="presentation/brief_2026-12/read_length_hist.sh (poplar, rollout/reads/<sample>/map_{1,2}.fq.gz) → "
             "read_lengths/ · totals checked against read_markers_v2/results/genome_equivalents.tsv",
        text=f"Every read the survey searched was counted by length: {R['total']:,} reads (each mate of a pair counted "
             "once), the BBDuk-cleaned map_1/map_2 files of the 39 samples. The raw reads are HiSeq 2500 2×151 bp; BBDuk's "
             f"adapter step trims each read to a multiple of 5 nt (ftm=5), so the full length after QC is {R['full']} nt, "
             f"and quality trimming at q10 with a {R['min']} nt minimum removes the rest. {100 * R['full_share']:.1f} % of "
             f"the reads keep the full {R['full']} nt, {100 * R['ge140']:.1f} % are at least 140 nt and only "
             f"{100 * R['lt100']:.2f} % are shorter than 100 nt; the mean is {R['mean']:.1f} nt. Per sample, "
             f"{r2(R['full_mate1'])} % of mate-1 reads and {r2(R['full_mate2'])} % of mate-2 reads keep the full length "
             "(mate 1 is trimmed slightly more here; the cause was not traced). Why it matters: DIAMOND blastx needs an alignment of at "
             "least 30 amino acids (90 nt), which nearly every read allows, and the genome-equivalent normalisation uses "
             "each sample's mean read length; with means this uniform, read length cannot distort the comparison of "
             "samples. The counts were made on poplar with read_length_hist.sh, and each sample's two mates sum exactly "
             "to its QC read total.")


def s_mcra(prs):
    gs = MC["genus_share"]
    fig_slide(
        prs, head="Most methanogens are methylotrophic and unassembled",
        sub="Genus of every methanogen mcrA read in the 12 unrestored-core samples, and where the read lies",
        fig="F_mcrA.png",
        alt="Horizontal stacked bars of mcrA reads per methanogen genus: Methanolobus 479 reads, partly in its MAGs; "
            "Methanohalophilus, Methanogenium, Methanococcoides and 15 other genera almost entirely unassembled",
        cards=((pct(MC["group_share"]["methylotrophic"]), "of methanogen mcrA reads from methylotrophic genera; "
                f"{pct(MC['group_share']['hydrogenotrophic'])} hydrogenotrophic, acetoclasts 3 reads", TEAL),
               (pct(gs["Methanolobus"], 1), "Methanolobus, the only methanogen species reconstructed; "
                f"{pct(MC['methanolobus_in_mag'])} of its reads lie in kept MAGs", TEAL),
               (pct(MC["non_methanolobus_unassembled"]), "of the other methanogens' mcrA reads are unassembled "
                "(Methanohalophilus, Methanogenium, Methanococcoides …)", AMBER_TXT)),
        foot="modelling_2026/synthesis/mcrA_genus_placement.tsv · read_markers_v2/results/mcrA_taxonomy_unrestored_pooled.tsv",
        text=f"{MC['reads']} methanogen mcrA reads were found in the 12 samples of the six unrestored cores (13 reads of the "
             "ANME-related Methanospirare are excluded). Their genus comes from the best hit among salterns MAGs and KEGG "
             f"genomes, mapped to GTDB R232. {pct(gs['Methanolobus'], 1)} are Methanolobus, "
             f"{pct(gs['Methanohalophilus'], 1)} Methanohalophilus, {pct(gs['Methanogenium'], 1)} the hydrogenotrophic "
             f"Methanogenium and {pct(gs['Methanococcoides'], 1)} Methanococcoides; {MC['n_genera']} genera in all, "
             f"{pct(MC['group_share']['methylotrophic'])} of the reads from genera that use methyl compounds. Only "
             "Methanolobus was reconstructed (four MAGs of one species, 99.8-99.9 % complete); a 55 %-complete "
             "Methanohalophilus MAG exists only among the first-pass co-assembly bins and fails the final QC. No "
             "hydrogenotrophic or acetoclastic methanogen was reconstructed in any MAG set. So the MAGs alone understate "
             "the methanogens about twofold, and miss their diversity entirely.")


def s_corr(prs):
    fig_slide(
        prs, head="No guild tracks methane better than random sets of species",
        sub="Guild abundance against CH₄ over the 12 cores, judged against 4,000 random species sets of the same size",
        fig="F_corr.png",
        alt="Bar chart: percent of random species sets that correlate with methane as well as each guild; only the "
            "DNA-normalised MPn consumers of the 310 original MAGs fall below 5 percent",
        cards=((f"{pct(OLD_DNA[1], 1)} → {pct(NEW_DNA[1])}", "random sets matching the DNA-normalised MPn consumers: "
                "310 originals vs 585 species; the specificity claim is withdrawn", AMBER_TXT),
               (f"{CO['per_species_q05']} of {CO['n_species']}", "species correlate with CH₄ on their own (BH q < 0.05): "
                "the sites differ in everything", TEAL),
               (f"{CO['fdr_pass']} pairs", "pass FDR in the within-site co-occurrence test; the Glasso network has "
                f"fewer edges than all {CO['null_n']} shuffled tables", TEAL)),
        foot="correlational/final585/ (guild_methane_correlations_final585.csv, summary_final585.json) · "
             "correlational/r232/ (310 original MAGs)",
        text="Each guild's summed abundance was correlated with the cores' methane (Spearman, 12 cores), both as areal "
             "abundance and divided by soil DNA as in the draft. The null is 4,000 random sets of species of the same "
             f"size. On the 310 original MAGs (phnJ rule, October review), the DNA-normalised MPn consumers reached ρ = {OLD_DNA[0]:.2f} and only "
             f"{pct(OLD_DNA[1], 1)} of random sets matched them. On the 585 species of the final set the same guild gives "
             f"ρ = {NEW_DNA[0]:.2f}, and {pct(NEW_DNA[1], 1)} of random sets match it; on areal abundance "
             f"{pct(CO['mepn_consumer_raw'][1])} do. No guild is specific: the across-site correlation reflects the "
             f"high-methane unrestored salterns standing apart, and {CO['per_species_q05']} of {CO['n_species']} species "
             "correlate individually. Within the six unrestored cores, only the DNA-normalised MPn sum is nominal "
             f"(ρ = {CO['mepn_dna_six'][0]}, p = {CO['mepn_dna_six'][1]}), and {pct(CO['mepn_dna_six'][2])} of random sets "
             f"match even that. These nulls are the review's own; the draft reported abundance R² values instead. Co-occurrence: the Louvain network has {CO['modules']} modules (Q = {CO['louvain_Q']}), but "
             f"no pair passes FDR; the network ({CO['obs_edges_all']} Glasso edges) is smaller than every one of "
             f"{CO['null_n']} shuffled tables ({CO['null_edges'][0]}-{CO['null_edges'][1]} edges) and "
             f"{pct(CO['null_frac_Q_ge'])} of them reach its modularity. Roseovarius, Marivita and "
             "Methanolobus have no edges, mainly because of their low residual variance.")


def s_ceiling(prs):
    b = CE["best"]
    fig_slide(
        prs, head="Nothing measured ranks the six unrestored cores",
        sub=f"Ceiling test: {CE['n_inputs']} pre-specified inputs against CH₄, exact Spearman, n = 6 · the "
            f"{CE['n_shown']} strongest shown",
        fig="F_ceiling.png",
        alt="Horizontal bars of Spearman correlation with methane for the 12 strongest of 30 inputs; none reaches the "
            "0.89 needed for p below 0.05",
        cards=((f"{CE['n_p05']} of {CE['n_inputs']}", "inputs rank the cores' CH₄ at p < 0.05: chemistry, metabolites, "
                "guild abundance and biomass", AMBER_TXT),
               (f"ρ {b[1]:.2f}, p {b[2]:.3f}", "the best input: porewater glycine betaine; the MPn models' input ranks at "
                f"ρ {OF['steps'][-1][2]:+.2f}", TEAL),
               ("0.16 µg g⁻¹", "soil DNA in R2_B_D1 and R2_C_D2, the two highest-CH₄ cores; every ÷ DNA basis hinges on "
                "these two values", AMBER_TXT)),
        foot="reassembly_2026/modelling_2026/community_eval/ (EVALUATION.md, input_signal_check.tsv)",
        text=f"Before trusting any model to rank the six unrestored cores, {CE['n_inputs']} inputs were fixed in advance "
             "and each was correlated with the cores' methane: porewater chemistry, NMR metabolites, guild abundances and "
             "areal biomasses. With six cores an exact two-sided p below 0.05 needs |ρ| of at least 0.89. None reaches it; "
             f"the best is porewater betaine (ρ = {b[1]}, p = {b[2]}), and the rest of the 30 have |ρ| at most "
             f"{CE['rest_max_abs_rho']} beyond those shown. So no model built on these inputs can be expected to reproduce "
             "the pattern among the cores, and the models are judged on magnitude and sufficiency instead. The same check "
             "evaluated the EmilyKin and codiffusion community-modelling pipelines: their agreement with measured gas "
             "comes from imposed input fluxes, so they were not ported here. One data question is still open: two DNA "
             "values (R2_B_D1 and R2_C_D2) read exactly 0.16 µg/g, in the two cores with the most methane; any basis that "
             "divides by DNA depends on them.")


def s_oldfit(prs):
    s = blank(prs)
    background(s, PAPER)
    title(s, "Why the old model fit fell apart",
          sub="The MPn-consumer models against the six unrestored cores, from the draft's fit to the 2026 rebuild")
    lw = 4.45
    card = rect(s, M, BODY_TOP + 0.1, lw, 5.0, DEEP)
    tf = card.text_frame
    tf.margin_left = tf.margin_right = Inches(0.28)
    tf.margin_top = Inches(0.25)
    para(tf, "FOUR REASONS", size=12, bold=True, color=MINT, first=True, space_after=8)
    reasons = ("Both axes were divided by soil DNA: the 1/DNA term alone made the fit. On one consistent basis, "
               f"R² {OF['steps'][3][1]:.2f}, ρ {OF['steps'][3][2]:+.2f}",
               "Three of 20 models needed MPn only through gap-filling holes (no PurU, homoserine kinase or Prs); they "
               "made 72 % of the modelled CH₄, 18 % once repaired",
               "The areal conversion assumed every member grows at 1 h⁻¹",
               f"Rebuilt for all {MO['n_mepn_models']} MPn species in 2026: none needs MPn to grow, ρ "
               f"{OF['steps'][-1][2]:+.2f}")
    for i, t in enumerate(reasons, 1):
        para(tf, f"{i}  {t}", size=14.5, color=WHITE, space_after=10, line=1.0)
    fx = M + lw + 0.3
    picture(s, "F_oldfit.png", fx, BODY_TOP + 0.25, w=W - M - fx,
            alt="Bars of R squared and diamonds of Spearman rho for six versions of the MPn model fit, falling from "
                "R squared 0.98 to 0.02")
    tf = textbox(s, fx, BODY_TOP + 4.15, W - M - fx, 0.9)
    para(tf, f"Modelled ÷ measured CH₄ (MPn:Pi 0.07): {OF['mag_over_measured_before']:.2f} as built, "
             f"{OF['mag_over_measured_repaired']:.2f} after the repairs, {OF['new_over_measured_007']:.2f} with the 2026 "
             "models, still at the hidden 1 h⁻¹; the per-gram framing (two slides on) replaces it.",
         size=13.5, color=MUTED, first=True, space_after=0, line=1.0)
    footer(s, "clauded_insights/modelling_numbers_r232.json · modelling_consistent_basis_r232.json · "
              "mepn_obligacy_check/README.md · modelling_2026/simulations/figure7_final_stats.json")
    notes(s, f"From left to right. The draft's R² = {OF['steps'][0][1]} came from a notebook fit in which both the "
             f"measured and the modelled methane carried a 1/DNA factor; the submitted Figure 7 divided the measured "
             f"methane by DNA (R² {OF['steps'][1][1]:.2f}). Two cores, R2_B_D1 and R2_C_D2, have 0.16 µg/g DNA, so dividing "
             "by DNA alone produces the trend. The October 'areal' comparison removed DNA from the measured axis, but the "
             "model input was still the depth mean of abundance ÷ DNA, so it kept the factor: R² "
             f"{OF['steps'][2][1]:.2f} (ρ {OF['steps'][2][2]}, p 0.21). On a basis where the model input and the "
             "comparison are computed the same way (flux per unit model abundance × relative abundance × DNA × layer "
             f"volume), R² is {OF['steps'][3][1]:.2f} and ρ {OF['steps'][3][2]}. Three of the 20 simulated models "
             "(Roseovarius.9, Albimonas.1, Roseovarius.11) could not grow without MPn, because gap-filling on a Pi-free "
             "medium never filled their one-carbon or PRPP gaps and a template drain made each MPn force a purine "
             "rebuild; Albimonas.1's C-P lyase genes are frameshifted. Repaired with one reaction each, all models make "
             "the same MPn-derived methane per gram, fixed by the biomass phosphorus content, and the three models' "
             f"share falls from 72 % to 18 %. Then the areal conversion multiplied methane per gram formed by standing "
             "biomass per hour, which silently assumes a growth rate of 1 per hour. The 2026 rebuild on the new MAG set "
             f"has no MPn-obligate model, and its pattern among the cores is flat (ρ {OF['steps'][-1][2]}). The "
             "modelling therefore now answers a different question: how fast each guild would have to grow to supply "
             "the methane.")


def s_models(prs):
    s = blank(prs)
    background(s, PAPER)
    title(s, "New pipeline 4 · rebuilt guild models, compared per gram",
          sub="One model per guild species of the final set, on templates that carry every curation of this lab")
    stages = (("58", "guild builds", "39 MPn consumers, 18 betaine reducers, 1 methanogen (Methanolobus) from the "
               "KOfam guilds", "One per species and guild; UBA8670 is in both guilds (56 species)"),
              ("RAST", "annotation", "RAST service on the KOfam tracks' Prodigal genes; pre-registered test against "
               "+ KOfam, + eggNOG, + Bakta", "No merged arm met all five criteria, so RAST (arm A)"),
              ("Curated", "templates", "ModelSEED main + this lab's curations (codif-curated, PRs 14–17): GramNeg and "
               "GramPos V7, Archaea V6", "No free ATP after ATP correction; growth 18–28 % below upstream"),
              (f"{MO['n_mepn_models']} + {MO['n_betaine_models']}", "MPn and betaine models", "Draft → ATP correction "
               "(54 media) → MSGapfill; MPn models keep the 2020 protocol (C–P lyase, transporter)",
               "None needs MPn; JASFMS01 dropped (no growth); PrmA blocked in 2 Roseovarius"),
              (f"{MO['k_methanogen']:.0f}", "mmol CH₄ g⁻¹, Methanolobus", "The build grew as an acetogen; 19 "
               "gene-justified changes repaired Fpo, HdrDE and Rnf",
               "Methanogenic on MMA, DMA, TMA; no MtaB/MtaC, so no methanol"))
    stage_cards(s, stages, y=BODY_TOP + 0.1, h=3.85, num_size=26)
    band(s, BODY_TOP + 4.2, "THEN, PER GUILD", "CH₄ per gram of biomass formed (FBA, GLPK) × biomass from relative "
         "abundance × soil DNA (10 % of dry mass) → the growth rate each guild would need to supply the measured CH₄")
    footer(s, "modelling_2026/models/README.md · annotation_comparison/RESULTS.md · templates/PROVENANCE.md · "
              "models/methanogen/CURATION.md · simulations/README.md")
    notes(s, "The 2026 models. Species: every MPn-consumer and betaine-reducer species of the final set and the one "
             "methanogen. Annotation: four arms were compared under criteria fixed in advance (more gene-associated "
             "reactions, fewer gap-filled, guild support, no ATP loops, blocked fraction within 2 points); every merged "
             "arm failed the blocked-fraction limit and two made free ATP, so the RAST service functions were used. "
             "Templates: upstream ModelSEEDTemplates plus the curated branches and PRs of this lab, merged into one set "
             "(salterns-2026-combined); they close the upstream GAPN draft leak and make no ATP from nothing. Build: "
             "ModelSEEDpy draft, ATP correction against 54 media, MSGapfill; the MPn models reuse the 2020 gap-filling "
             "protocol (hand-built C-P lyase and MPn transporter), and none of them needs MPn to grow. One species "
             "(JASFMS01) never grew and was dropped. Two Roseovarius carry a RAST 'methane monooxygenase' that is "
             "propane 2-monooxygenase (PrmA, in a prmABCD operon), so its reaction was closed. Methanolobus: the "
             "automatic build had no route to reduce methanophenazine (Fpo reverse-only, hdrDE unmapped, Rnf filtered) "
             "and grew as an acetogen; 19 gene-justified changes made it methanogenic on mono-, di- and trimethylamine "
             f"with textbook stoichiometry and no free ATP: {MO['k_methanogen']} mmol CH4 per g biomass formed (7.9 g per "
             "mol CH4, at the efficient end of published yields; "
             f"{K_NEU:.1f} if TMA and ammonia crossed the membrane as neutral molecules rather than as the cations the "
             "model moves, see the proton-pump slide). Its genome lacks MtaB and MtaC, so it cannot use "
             "methanol. The output is now methane per gram of biomass formed; combined with each guild's biomass in a "
             "core it gives the growth rate needed to supply the measured flux, instead of assuming one.")


# ------------------------------------------------ pathways, concentrations, environments, constraints
def grid(s, header, rows, widths, *, y, row_h, size=11, head_size=11, colors=None, bold_first=True, line=0.93):
    """Header line in teal, then alternating light rows; colors[j] is column j's ink."""
    xs = [M]
    for w in widths[:-1]:
        xs.append(xs[-1] + w)
    colors = colors or [INK] * len(widths)
    for x, w, t in zip(xs, widths, header):
        tf = textbox(s, x + 0.1, y, w - 0.16, 0.3)
        para(tf, t, size=head_size, bold=True, color=TEAL, first=True, space_after=0)
    y += 0.33
    for i, row in enumerate(rows):
        rh = row_h[i] if isinstance(row_h, (list, tuple)) else row_h
        rect(s, M, y, sum(widths), rh - 0.05, LIGHT if i % 2 == 0 else WHITE,
             line=None if i % 2 == 0 else RGBColor(0xDC, 0xE6, 0xE6), adj=0.12)
        for j, (x, w, t) in enumerate(zip(xs, widths, row)):
            tf = textbox(s, x + 0.1, y + 0.02, w - 0.16, rh - 0.09, anchor=MSO_ANCHOR.MIDDLE)
            para(tf, t, size=size, bold=(j == 0 and bold_first), color=colors[j], first=True, space_after=0, line=line)
        y += rh
    return y


def s_pathways(prs):
    s = blank(prs)
    background(s, PAPER)
    title(s, "The three pathways as modelled, with their concentrations",
          sub="ModelSEED ids from the model files · teal: measured in the unrestored cores · * added by hand · "
              "† template reaction re-curated by hand")
    from PIL import Image
    wpx, hpx = Image.open(os.path.join(HERE, "F_pathways.png")).size
    pw = W - 2 * M
    picture(s, "F_pathways.png", M, BODY_TOP - 0.12, w=pw,
            alt="Three pathway diagrams with compound and reaction ids: methylotrophic methanogenesis from TMA, DMA and "
                "MMA through methyl-coenzyme M to methane; methylphosphonate uptake and C–P lyase to methane and PRPP; "
                "glycine betaine reduction to TMA and acetyl phosphate, with measured porewater concentrations")
    footer(s, "ids: workflow_pathways_media_constraints.json (verified against the models and ModelSEEDDatabase) · "
              "concentrations: data/Cliff_Sample_Metadata_BGC_NMR.csv")
    P = FD["conc"]
    notes(s, "Each pathway as it exists in the 2026 models, with the ModelSEED ids. 1, methylotrophic methanogenesis "
             "(curated Methanolobus): TMA, DMA and MMA enter by gene-less diffusion transporters as the protonated "
             f"cations (≥ {SPC['tma_min']:.0f} % of TMA at the cores' pH {r2(SPC['un_ph'])}); the pyrrolysine "
             "methyltransferases MttB, MtbB and MtmB with their corrinoid proteins (rxn24612, rxn24610, rxn24608) and "
             "MtbA (rxn24613, rxn24611, rxn24609) pass each methyl to coenzyme M; methyl-CoM reductase (rxn03127) makes "
             "CH4 and the heterodisulfide, which HdrDE regenerates; one methyl in four is oxidised to CO2 through the "
             "reverse C1 pathway, and Fpo, Rnf and the A1AO ATP synthase conserve energy. Net 4 TMA + 6 H2O -> 9 CH4 + "
             "3 CO2 + 4 NH4+, checked at zero growth; k = 126.5 mmol CH4 per g "
             f"({K_NEU:.1f} if the amines cross the membrane as neutral molecules). Methanol has an exchange but cannot be "
             "used: the genome has no MtaB or MtaC. 2, MPn scavenging (Roseovarius.10): the hand-built PhnCDE transporter "
             "(rxs00001, all 38 models), PhnGHIL (rxn26456), PhnM (rxn26457) and the radical-SAM C-P lyase PhnJ "
             "(rxn26459) release one CH4 per MPn, and PhnP (rxn26447, hand-added in all 38) and PhnN (rxn04651) return "
             "the phosphate as PRPP. PhnJ rxn26459 is in 34 of the 38 models; the other four (JAWLGC01.1, Halorubrum.5, "
             "Halonotius.4, Lentibacter.1) use the hand-built 2020 lyase rxs43120, and PhnGHIL, PhnM and PhnN were "
             "hand-added in 4, 8 and 19 models. The ratio constraint makes the cell take MPn in a fixed proportion to phosphate, so CH4 = "
             "r/(1+r) x the biomass P content. 3, glycine betaine decomposition (M55B127.1; all 18 models): betaine "
             "enters by H+ symport (rxn05579), the hand-added selenoprotein betaine reductase (rxn17220) uses reduced "
             "thioredoxin and phosphate to make TMA and acetyl phosphate, and acetate kinase (rxn00225, in reverse) "
             "makes ATP. TMA is exported for the methanogens. The oxidative route through dimethylglycine and sarcosine "
             "is not complete in any model (BHMT and DMG dehydrogenase absent). Concentrations: porewater NMR of the "
             f"12 unrestored-core samples (µM): betaine {P['betaine']['Unrestored']['text']}, TMA "
             f"{P['tma']['Unrestored']['text']}, DMA {P['dma']['Unrestored']['text']}, MMA {P['mma']['Unrestored']['text']}, "
             f"methanol {P['methanol']['Unrestored']['text']}, acetate {P['acetate']['Unrestored']['text']}, DMG "
             f"{P['dmg']['Unrestored']['text']} ('nd' = below detection). MPn was detected by GC-MS only at trace level and "
             "not quantified; intracellular intermediates were not measured. The next slide gives every site type and "
             "the literature values.")


LIT = {  # provenance per entry in workflow_pathways_media_constraints.json (reviews named where the primary was not read)
    "betaine": "hypersaline mats ≤ 0.1 mmol g⁻¹ dry sediment, solid phase (Watkins et al. 2014); seawater ≤ 1.5 nM "
               "(Mausz et al. 2022)",
    "dmg": "no sediment or porewater value found",
    "sarcosine": "no value found",
    "choline": "coastal seawater 0–45 nM (Roulier et al. 1990, in Mausz et al. 2022); no sediment value found",
    "tma": "hypersaline mat porewater 1–6 µM (King 1988, in Welsh 2000); salt marsh 0.1–0.6 µM (Wang & Lee 1994, "
           "in Mausz & Chen 2019)",
    "dma": "salt-marsh porewater 0.1–3.6 µM (Wang & Lee 1994, in Mausz & Chen 2019)",
    "mma": "salt marsh 0.1–1.7 µM (Wang & Lee 1994, in Mausz & Chen 2019); hypersaline marsh pool mostly < 3 µM, "
           "trace < 10 µM (Krause et al. 2025)",
    "methanol": "hypersaline brine-basin sediment 0.7–14 µM (Zhuang et al. 2016)",
    "tmao": "seawater 2–77 nM (Mausz & Chen 2019); no sediment value found",
    "acetate": "salt-marsh porewater, brackish and marine stations 45–72 µM; < 3 µM in the hypersaline pool "
               "(Krause et al. 2025)",
    "mpn": "coastal waters 'low µg L⁻¹' (Lohrer et al. 2020, abstract); 6–15 % of sediment ³¹P-NMR P is phosphonate "
           "(Sannigrahi & Ingall 2005); no saltern value found",
    "olsen_p": "water of Alviso salt pond A3W, South Bay: 0.035–2.2 mg L⁻¹ (Topping et al. 2013)",
    "ch4": "hypersaline marsh-pool porewater ≈ 10–15 µM CH₄ (3–28 µM across stations; Krause et al. 2025)",
}


def s_concentrations(prs):
    P = FD["conc"]
    s = blank(prs)
    background(s, PAPER)
    title(s, "Substrate concentrations, here and elsewhere",
          sub="Porewater NMR in µM (n = 12 unrestored, 1 SF2, 6 R2A samples) and bulk Olsen-P · literature from the "
              "closest environment found · nd = below detection")

    def cell(k, site, unit=""):
        r = P.get(k, {}).get(site)
        return (r["text"] + unit) if r else "—"
    nU, nS, nR = (P["betaine"][x]["n"] for x in ("Unrestored", "Restored", "Reference"))
    rows = [("Glycine betaine · cpd00540", "betaine → TMA", cell("betaine", "Unrestored", " µM"), cell("betaine", "Restored"),
             cell("betaine", "Reference"), LIT["betaine"]),
            ("N,N-Dimethylglycine · cpd00756", "betaine, oxidative", cell("dmg", "Unrestored", " µM"), cell("dmg", "Restored"),
             cell("dmg", "Reference"), LIT["dmg"]),
            ("Sarcosine · cpd00183", "betaine, oxidative", "not measured", "—", "—", LIT["sarcosine"]),
            ("Choline · cpd00098", "betaine synthesis", "not measured", "—", "—", LIT["choline"]),
            ("Trimethylamine · cpd00441", "betaine → methanogens", cell("tma", "Unrestored", " µM"), cell("tma", "Restored"),
             cell("tma", "Reference"), LIT["tma"]),
            ("Dimethylamine · cpd00425", "methanogenesis", cell("dma", "Unrestored", " µM"), cell("dma", "Restored"),
             cell("dma", "Reference"), LIT["dma"]),
            ("Methylamine · cpd00187", "methanogenesis", cell("mma", "Unrestored", " µM"), cell("mma", "Restored"),
             cell("mma", "Reference"), LIT["mma"]),
            ("Methanol · cpd00116", "not usable by Methanolobus", cell("methanol", "Unrestored", " µM"),
             cell("methanol", "Restored"), cell("methanol", "Reference"), LIT["methanol"]),
            ("TMAO · cpd00811", "TMA precursor", "not measured", "—", "—", LIT["tmao"]),
            ("Acetate · cpd00029", "betaine product", cell("acetate", "Unrestored", " µM"), cell("acetate", "Restored"),
             cell("acetate", "Reference"), LIT["acetate"]),
            ("Methylphosphonate · cpd25960", "C–P lyase substrate", "GC-MS trace, not quantified", "trace", "trace",
             LIT["mpn"]),
            ("Phosphate (Olsen-P) · cpd00009", "competing P source", cell("olsen_p", "Unrestored", " mg kg⁻¹"),
             cell("olsen_p", "Restored"), cell("olsen_p", "Reference"), LIT["olsen_p"]),
            ("Methane flux · cpd01024", "product", f"{S['ch4_unrestored'][0]:,.0f}–{S['ch4_unrestored'][1]:,.0f} µmol m⁻² d⁻¹",
             cell("ch4", "Restored"),
             cell("ch4", "Reference"), LIT["ch4"])]
    grid(s, ("COMPOUND · ID", "ROLE", "UNRESTORED", "SF2", "R2A",
             "LITERATURE, CLOSEST ENVIRONMENT"), rows, (2.45, 1.55, 1.75, 0.8, 0.95, 4.63), y=BODY_TOP - 0.12,
         row_h=0.375, size=10.2, head_size=10.5, colors=[INK, MUTED, TEAL, MUTED, MUTED, INK])
    footer(s, "data/Cliff_Sample_Metadata_BGC_NMR.csv (NMR µM, sheet 'Info'; Olsen-P mg kg⁻¹ bulk sediment) · "
              "workflow_pathways_media_constraints.json (citations with DOIs and the quoted passages)")
    notes(s, "Measured: sediment porewater (centrifuged, 0.22 µm filtered) by 1H NMR at 750 MHz with Chenomx quantitation, "
             "units µM as the data sheet states; phosphate is Olsen-P in bulk sediment (mg P per kg), methane is the "
             f"measured flux. Only one restored sample (SF2) has NMR data, and {nR} reference samples. MPn was detected by "
             "GC-MS at trace level in all 21 samples and not quantified, so no measured concentration exists. "
             "Literature: each value was found by the research workflow and re-checked by an adversarial verifier. Where "
             "the primary paper could not be opened, the slide names the review it was read in (Wang & Lee 1994 and Yang "
             "et al. 1993 in Mausz & Chen 2019; Roulier et al. 1990 in Mausz et al. 2022; King 1988 in Welsh 2000); Welsh "
             "2000 and Watkins et al. 2014 were read through summarising fetches of the full text, and Lohrer et al. 2020 "
             "from its abstract only. Sources: betaine, Watkins AJ et al. 2014 AEM "
             "80:289 (doi 10.1128/AEM.03076-13) and Mausz MA et al. 2022 L&O (doi 10.1002/lno.12056); TMA in a hypersaline "
             "Spirulina mat porewater, King GM 1988 AEM 54:130 as quoted in Welsh DT 2000 FEMS Microbiol Rev 24:263; "
             "methylamines at Flax Pond salt marsh, Wang & Lee 1994 and Yang et al. 1993 as tabulated in Mausz & Chen 2019 "
             "Curr Issues Mol Biol 33:133; Krause SJE et al. 2025 GCA (doi 10.1016/j.gca.2025.07.019), Carpinteria marsh "
             "including a 139-PSU hypersaline pool; Zhuang G-C et al. 2016 GCA (doi 10.1016/j.gca.2016.05.005), Orca Basin "
             "brine sediment; choline, Roulier et al. 1990 as cited in Mausz 2022; MPn, Lohrer C et al. 2020 Talanta "
             "(doi 10.1016/j.talanta.2020.120724) and phosphonate share of sediment P, Sannigrahi & Ingall 2005 Geochem "
             "Trans 6:52; phosphate, Topping BR et al. 2013 USGS OFR 2013-1128 (Alviso Pond A3W water column). Not found "
             "anywhere: MPn in saltern or salt-marsh sediment, dissolved betaine or choline in sediment porewater, "
             "sarcosine, DMG, TMAO in sediment.")


def s_environments(prs):
    s = blank(prs)
    background(s, PAPER)
    title(s, "The environment of each simulation",
          sub="Uptake bounds in mmol gDW⁻¹ h⁻¹ (fluxes, not concentrations) · every product may leave freely · each guild "
              "model is simulated alone")
    rows = [("MPn: community and reference k", "38 MPn",
             "cell-5 medium: L-lactate (only C and e⁻ donor), Pi ≤ 100 and MPn ≤ 1000, NH₃, SO₄²⁻, Na⁺ K⁺ Mg²⁺ Ca²⁺ Cl⁻, "
             "Fe³⁺ and trace metals, thiamin", "≤ 1000",
             "bio1 = a(core) or 10⁻³ h⁻¹ · min lactate uptake · u_MPn = r·u_Pi (r = 0.07, 0.33)"),
            ("MPn: MPn as the only P source", "38 MPn", "as above with Pi closed", "≤ 1000",
             "bio1 = 10⁻³ · min lactate uptake"),
            ("Betaine: community protocol", "18 betaine", "cell-5 medium without MPn, plus glycine betaine ≤ 0.1",
             "≤ 1000 (needed)", "bio1 = a(core) or 10⁻³ · min lactate uptake · FVA of TMA export"),
            ("Betaine: per-gram 'unbounded'", "18 betaine", "as above with betaine ≤ 1000", "≤ 1000",
             "bio1 = 10⁻³ · min lactate · k_TMA = FVA minimum"),
            ("Methanolobus: yield k", "curated", "one methylamine (TMA, DMA or MMA) ≤ 100, CO₂ 100, H₂S 1000, NH₃, Pi, "
             "ions, trace metals, thiamin; no sulfate, no acceptor", "none",
             "bio1 = 10⁻³ · min methyl-weighted uptake (MMA 1, DMA 2, TMA 3) · FVA"),
            ("Methanolobus: checks", "curated", "each methyl substrate, methanol, DMA + H₂ + CO₂, H₂/CO₂; zero-growth "
             "ATP per substrate; one aerobic check", "none",
             "max bio1, or max ATP with bio1 = 0"),
            ("Gap-filling", "all 58 builds", "MPn: aerobic lactate + Pi, then Pi-free lactate 1 + MPn 1000; betaine: "
             "betaine medium; methanogen: methylamine + methanol medium", "MPn, betaine: ≤ 1000",
             "bio1 ≥ 0.01 or 0.02 · penalised-flux LP · ATP tests"),
            ("ATP correction and QC", "all", "54 ModelSEED ATP media (one 1-mmol substrate ± acceptor); 3 carbon-free "
             "media: water, salts + O₂, salts + NO₃⁻", "only in the O₂ media",
             "max ATPM ≤ threshold; carbon-free max ATPM ≤ 10⁻⁶")]
    y = grid(s, ("SIMULATION", "MODELS", "MEDIUM (WHAT IS SUPPLIED)", "O₂", "FIXED FLUX · OBJECTIVE · EXTRA"), rows,
             (2.15, 1.0, 4.55, 1.05, 3.38), y=BODY_TOP - 0.12, row_h=[0.62, 0.42, 0.42, 0.42, 0.62, 0.62, 0.62, 0.62],
             size=10.3, head_size=10.5, colors=[INK, MUTED, INK, AMBER_TXT, MUTED])
    band(s, y + 0.05, "NOT REPRESENTED",
         "salinity and ionic strength (ions at 1000), pH (5.9–7.6 measured), temperature (22–27 °C), redox and "
         "concentrations; O₂ is offered to the MPn and betaine models although the sediment is largely anoxic, and the "
         "betaine models cannot grow without it", h=0.62)
    footer(s, "simulations/simulate_guilds.py (cell-5 MEDIA) · per_gram_yields.py · pipeline/build_model.py, "
              "curate_methanogen.py · workflow_pathways_media_constraints.json")
    notes(s, "The community protocols (MPn and betaine) copy the original notebook: the 'cell-5' medium is aerobic, with "
             "L-lactate as the only usable carbon and electron donor, phosphate (100) and MPn (1000) as P sources, ammonia "
             "and sulfate, salts, trace metals and thiamin; the lactate bound is reset to 1000 with export closed. The "
             "betaine medium drops MPn and adds glycine betaine at 0.1. Because biomass is fixed (bio1 = the core's "
             "abundance or 1e-3) and the objective is the least lactate uptake, the 100 and 1000 bounds do not bind; "
             "what sets the answer is bio1, the MPn:Pi ratio, the betaine bound and the objective. The methanogen is "
             "simulated on its own anaerobic media: a single methylamine (100), CO2 and H2S, without sulfate or any "
             "electron acceptor; methanol is offered in the mixed medium but cannot be used. Gap-filling used the "
             "original two-stage MPn protocol (aerobic lactate + Pi, then Pi-free lactate with MPn as the only P source), "
             "the betaine medium and the methyl medium, always with the ATP tests from ATP correction, which ran on the 54 "
             "ModelSEED ATP media. Not represented anywhere: salinity (ions are simply available), pH, temperature, "
             "redox potential and concentrations; and O2 is available at 1000 to the MPn and betaine models (both need "
             "it to grow as built) although the 0-15 cm porewater is expected to be largely anoxic. Each guild model is "
             "simulated alone; there is no community model or cross-feeding.")


CONS_BUILD = [
    ("Steady state", "S · v = 0", "intracellular pools do not accumulate on the time scale of growth; H⁺ and Na⁺ rows "
                                  "carry ion translocation"),
    ("Bounds, reversibility", "lb_j ≤ v_j ≤ ub_j: '>' 0…1000, '<' −1000…0, '=' ±1000",
     "ModelSEED direction from the estimated ΔrG′; the curated templates fix directions that leaked energy"),
    ("Medium", "−c_i ≤ v_EX,i ≤ 1000 for supplied i; 0 ≤ v_EX ≤ 1000 otherwise",
     "what the environment supplies (uptake ≤ c_i); every product may leave"),
    ("Biomass bio1", "Σ b_i·X_i + 40 ATP → 1 g biomass + 40 ADP + 40 Pi; P_bio = 0.661 / 0.761 / 1.169 mmol g⁻¹",
     "template composition (GramNeg / Archaea / GramPos), not species-specific; 40 mmol ATP g⁻¹ growth-associated"),
    ("ATP maintenance", "ATPM: 0 ≤ v ≤ 1000 (no NGAM)",
     "no maintenance cost (osmotic work ignored): biomass yields are upper bounds, so the methanogen's k is a lower bound"),
    ("ATP correction", "for each test medium m: max v_ATPM < τ_m = c_m·ATP_m (c = 1.2; 2 for Pyr, Glc); empty: 10⁻⁵",
     "a substrate may not yield more ATP than core central metabolism allows: removes infeasible ATP loops"),
    ("Gap-filling", "min Σ_j∈C (p_j⁺v_j⁺ + p_j⁻v_j⁻) s.t. S·v = 0, v_bio1 ≥ 0.01–0.02, ATP tests",
     "the cheapest template reactions (penalty-weighted flux; an LP) that let the organism grow and act as its guild"),
    ("Drains", "SK_ / DM_: 0 ≤ v ≤ 1000 (export only)",
     "removes dead-end by-products, e.g. 5'-deoxyadenosine from the radical-SAM C–P lyase"),
    ("MPn module and blocks", "rxs00001 + C–P lyase added; 4 reactions v = 0, 20 made irreversible (v ≥ 0)",
     "the 2020 protocol: 1 CH₄ + 1 Pi per MPn; the blocks remove free-ATP loops found by maximising ATPM"),
    ("Betaine reductase", "rxn17220: betaine + Trx_red + Pi → TMA + acetyl-P + Trx_ox (0…1000); TMA export added",
     "GrdHI Stickland reduction: betaine accepts the electrons, acetyl-P gives ATP; 1 TMA per betaine"),
    ("Repair blocks", "NH₃-oxidising reactions closed; every CH₄-consuming direction ub = 0",
     "none of these organisms nitrifies or oxidises CH₄; otherwise NH₃ fed respiration and gap-filling ate the CH₄"),
    ("PrmA block", "rxn00844: v = 0 (2 Roseovarius models)",
     "the RAST 'methane monooxygenase' is propane 2-monooxygenase (KOfam 1016 vs threshold 744; prmABCD operon)"),
    ("QC keep rule", "keep ⇔ max v_bio1 ≥ 10⁻⁶ on the guild medium and max v_ATPM ≤ 10⁻⁶ on 3 carbon-free media",
     "a model must grow on its guild medium and make no ATP from nothing (57 of 58 kept)"),
    ("Ion coupling (Methanolobus)", "Fpo 2 H⁺, HdrDE 2 H⁺, Mtr 2 Na⁺, Rnf 3 Na⁺, A₁A₀ 4 H⁺ per ATP",
     "chemiosmotic energy conservation of a cytochrome-containing methylotroph; k = 119.5–159.1 across couplings"),
]

CONS_SIM = [
    ("Fixed biomass", "v_bio1 = μ, with μ = a(core) or 10⁻³ h⁻¹",
     "asks for the cheapest metabolism that makes this much biomass, not the fastest growth"),
    ("Lactate objective", "max v_EX,lac (−1000 ≤ v ≤ 0) ⇔ min u_lac",
     "parsimony: the highest yield on the only carbon and electron donor"),
    ("MPn:Pi ratio", "r·v_EX,Pi − v_EX,MPn ≥ 0 ⇔ u_MPn ≥ r·u_Pi; binds, so u_MPn = r·u_Pi",
     "a P-limited cell takes a fixed share of its P from MPn; r = 0.07 (the draft's best fit) or 0.33"),
    ("MPn the only P source", "u_Pi = 0 ⇒ u_MPn = P_bio · v_bio1",
     "extreme P limitation: every P atom is scavenged from MPn (the upper limit)"),
    ("Betaine uptake", "u_bet ≤ 0.1 (≤ 1000 'unbounded')",
     "the manuscript's bound, from betaine transport in Methanohalophilus (Lai et al. 2000); k uses the unbounded case"),
    ("Methanolobus yield", "v_bio1 = 10⁻³; min Σ_s w_s·u_s, w = methyl groups (MMA 1, DMA 2, TMA 3)",
     "the least substrate per gram formed is the maximal growth yield"),
    ("FVA", "min / max v_EX,TMA subject to v_EX,lac ≥ Z* (fraction 1.0)",
     "the range of betaine reduction compatible with the optimum (TMA is often not unique)"),
    ("Yield k", "k = v_CH₄ / v_bio1 (mmol CH₄ per g biomass formed)",
     "CH₄ released per gram of new cells; with no NGAM it does not depend on μ"),
    ("Ratio-bound k", "k_MPn = r/(1+r) · P_bio = 0.043 (r 0.07), 0.164 (0.33), 0.661 (only P)",
     "CH₄ from MPn is a by-product of P acquisition, one CH₄ per P atom"),
    ("Betaine → CH₄", "k_CH₄ = f · k_TMA, f = 0.06 or 2.25",
     "0.06 = CH₄ recovered per TMA in the anaerobic microcosms; 2.25 = 4 TMA → 9 CH₄"),
    ("Standing biomass", "B = Σ_d rel·DNA_d·h_d·ρ_b·10⁴ / f_DNA / 10⁶ g m⁻²; h 5, 10 cm; ρ_b 0.7; f_DNA 0.1",
     "biomass per area from relative abundance and extracted DNA (DNA = 10 % of dry mass)"),
    ("Required growth", "μ_req = CH₄ / Σ k·B; t_d = ln 2 / μ_req; ranking by exact Spearman (720 permutations)",
     "the growth rate at which the measured biomass would supply the measured CH₄"),
    ("Attribution", "share_g = k_g·B_g / Σ k·B; methanogens split by mcrA reads (0.907 / 0.090 / < 0.01)",
     "if all guilds grow at one rate, each makes CH₄ in proportion to k × biomass"),
    ("Pool turnover", "τ = Σ_s C_s·y_s·φ·h·10 / CH₄; φ = 1 − 0.7/2.65 = 0.736",
     "how often a porewater pool must be replaced to supply the flux alone (y: TMA 2.25, DMA 1.5, MMA 0.75)"),
]


def s_constraints(prs, *, part):
    s = blank(prs)
    background(s, PAPER)
    rows = CONS_BUILD if part == 1 else CONS_SIM
    head = ("Constraints 1 · building the models" if part == 1 else "Constraints 2 · simulating and converting")
    sub = ("What every model must satisfy before it is used: v in mmol gDW⁻¹ h⁻¹, v_bio1 in h⁻¹" if part == 1 else
           "How each simulation is posed, and how fluxes become yields, growth rates and shares")
    title(s, head, sub=sub)
    grid(s, ("CONSTRAINT", "MATHEMATICS", "BIOLOGY"), rows, (2.05, 4.75, 5.33), y=BODY_TOP - 0.14, row_h=0.355,
         size=10, head_size=10.5, colors=[INK, TEAL, MUTED])
    footer(s, ("pipeline/build_model.py, repair_model.py, finalize.py, curate_methanogen.py · ModelSEEDpy "
               "MSATPCorrection, MSGapfill" if part == 1 else
               "simulations/simulate_guilds.py, per_gram_yields.py, specific_rates.py · synthesis/pathway_summary.py") +
           " · workflow_pathways_media_constraints.json")
    notes(s, ("Model building. Every flux-balance problem rests on steady state (S·v = 0) and on bounds: ModelSEED's "
              "reaction directions from estimated free energies, the medium's uptake bounds, and export-only drains. The "
              "biomass reaction is the template's (not species-specific); its phosphorus content (0.661 mmol per g for "
              "Gram-negatives) later sets the MPn methane yield. There is no non-growth maintenance, so biomass yields "
              "are upper bounds; for the methanogen, any maintenance would raise the CH4 made per gram formed, so its k is "
              "a lower bound and the growth rates it needs are upper bounds (the MPn k is fixed by P content and does not "
              "change). This matters at hypersalinity, where osmotic work is costly. The bound holds for the transport "
              f"as modelled: if TMA and ammonia cross the membrane as neutral molecules, k is {K_NEU:.1f} "
              f"({K_NEU_PCT:.0f} % lower). ATP correction caps the ATP each "
              "model can make on its selected test media (2-16 of the 54) at c times the model's own yield, with c = 1.2 "
              "(2 for pyruvate and glucose fermentation), after filtering the genome-scale directions against the core "
              "network, and gap-filling is a penalty-weighted flux LP that must pass those ATP tests. Then the "
              "guild modules: the 2020 MPn protocol (hand-built transporter and lyase, plus 24 bound changes that remove "
              "free-ATP loops), the hand-added betaine reductase, and three repairs (no ammonia oxidation, no methane "
              "consumption, the PrmA block). A model is kept only if it grows on its guild medium and makes no ATP from "
              "nothing; 57 of 58 passed. The curated Methanolobus model has explicit ion stoichiometries, and k varies "
              "from 119.5 to 159.1 mmol per g across published couplings." if part == 1 else
              "Simulation and conversion. The community protocols fix biomass and minimise lactate uptake, so the "
              "solution is the most efficient metabolism making that biomass. The MPn:Pi ratio constraint is a linear "
              "inequality on the two uptake fluxes; it always binds, so with the phosphorus balance the MPn uptake, and "
              "hence the methane, equals r/(1+r) times the biomass P content per gram formed. The betaine bound caps TMA, "
              "and FVA gives its range. The methanogen's yield comes from the least methyl-substrate uptake at fixed "
              "biomass. Fluxes become results through k (methane per gram formed), the standing biomass from relative "
              "abundance and soil DNA, the growth rate each guild would need (and its doubling time), the equal-growth "
              "attribution, and the porewater pool turnover; the constants (layer thickness, bulk density 0.7 g cm-3, "
              "DNA = 10 % of dry mass, porosity 0.736) are the manuscript's."))


def s_pergram(prs):
    fig_slide(
        prs, head=f"Per gram, Methanolobus makes ~{MO['fold_methanogen_vs_mpn']:,.0f}× MPn consumers' CH₄",
        sub="Manuscript Figure 7: CH₄ yield of each guild model (a), and the doubling time each guild would need in each "
            "unrestored core (b)",
        fig="M_figure7.png",
        alt="Manuscript Figure 7: methane per gram of biomass formed by guild, and the doubling time needed per core",
        cards=((f"{MO['k_mpn_007']} vs {MO['k_methanogen']:.0f}", "mmol CH₄ per g biomass formed: MPn consumers "
                f"(MPn:Pi 0.07) vs curated Methanolobus; MPn as only P source {MO['k_mpn_onlyP']}", TEAL),
               (f"{r2(MO['dt_mpn_007_min'])} min", "doubling time MPn consumers would need to supply the CH₄ "
                f"({r2(MO['dt_mpn_onlyP_h'])} h if MPn were their only P source)", AMBER_TXT),
               (f"{r2(MO['dt_meth_h'])} h", f"for the methylotrophic methanogens (MAG biomass; {r2(MO['dt_meth_reads_h'])} h "
                f"read-based); no guild ranks the cores (ρ {MO['rank_range_mag'][0]:+.2f} to "
                f"{MO['rank_range_mag'][1]:+.2f})", TEAL)),
        foot="FIGURES.md: modelling_2026/simulations/per_gram_yields.py → specific_rates.py → figure7_pergram.py "
             "(specific_rates.json)",
        text=f"Panel a: methane released per gram of biomass formed. The MPn consumers release methane only as they "
             f"assimilate phosphorus from MPn, so their yield is set by the MPn:phosphate uptake ratio: "
             f"{MO['k_mpn_007']} mmol/g at 0.07, {MO['k_mpn_033']} at 0.33 and {MO['k_mpn_onlyP']} if MPn is their only "
             f"P source. Betaine reducers yield {r2(MO['k_betaine_ch4'])} mmol CH4/g via the TMA they excrete (0.06 CH4 "
             f"per TMA). The curated Methanolobus yields {MO['k_methanogen']} mmol/g on methylamines ({K_NEU_PCT:.0f} % "
             "less if the amines cross the membrane as neutral molecules), about "
             f"{MO['fold_methanogen_vs_mpn']:,.0f} times the MPn consumers at 0.07. Panel b: with each guild's biomass "
             "(relative abundance × soil DNA × layer, DNA taken as 10 % of dry biomass), the doubling time that would "
             f"supply each core's measured methane. MPn consumers would have to double every {r2(MO['dt_mpn_007_min'])} "
             f"minutes, which no sediment bacterium does; the methanogens need {r2(MO['dt_meth_h'])} h from MAG biomass "
             f"(about 1 h in the R2 cores) and {r2(MO['dt_meth_reads_h'])} h with read-based biomass. Open symbols use "
             "the read survey's abundances; counting members never recovered as MAGs roughly halves every requirement "
             "but leaves the MPn consumers in minutes. None of these rates ranks the six cores "
             f"(ρ {MO['rank_range_mag'][0]} to {MO['rank_range_mag'][1]}; read-based methanogens "
             f"{MO['rank_meth_reads'][0]}, p {MO['rank_meth_reads'][1]}).")


def s_fig10(prs):
    s = blank(prs)
    background(s, PAPER)
    title(s, "Seven routes to methane, compared on one page",
          sub=f"Manuscript Figure 10 · alone, methylamine pools would turn over every {r2(TO['methylamines'])} d; betaine "
              f"holds {hu(TO['betaine'][0])}–{hu(TO['betaine'][1])} d of CH₄; MPn pool unquantified")
    from PIL import Image
    wpx, hpx = Image.open(os.path.join(HERE, "M_figure10.png")).size
    ph = 5.35
    pw = ph * wpx / hpx
    picture(s, "M_figure10.png", (W - pw) / 2, BODY_TOP - 0.05, h=ph,
            alt="Manuscript Figure 10: pathways from methylphosphonate, glycine betaine, choline, methylamines, methanol, "
                "H2/CO2 and acetate to methane, with abundance, organisms and turnover needed")
    footer(s, "FIGURES.md: modelling_2026/synthesis/pathway_summary.py → figure10_pathways.py "
              "(pathway_summary.json, pathway_turnover.tsv)")
    notes(s, "Figure 10 sets the hypothesised routes side by side. a: the pathway and its key enzyme. b: abundance in "
             "copies per 100 genome equivalents, reads (open) and MAGs (filled), median and range over the 12 unrestored "
             "samples: C-P lyase is the most abundant pathway gene, but methanogens are rare. c: the organisms carrying "
             "each route in the reads and the MAGs. d: what each route alone would need to supply the measured methane: "
             f"the methylamine pools (TMA, DMA, MMA) would have to turn over every {r2(TO['methylamines'])} days, the "
             f"methanol pool every {r2(TO['methanol'])} days; the glycine betaine pool holds {hu(TO['betaine'][0])} to "
             f"{hu(TO['betaine'][1])} days of methane via TMA, so betaine and choline breakdown can resupply the "
             "methylamines without fast growth of the betaine reducers; acetate would need "
             f"{hu(TO['acetate'][0])}-{hu(TO['acetate'][1])} days but there are almost no acetoclasts. Squares give the "
             "organism doubling times of the previous slide. The MPn pool was detected but not quantified, so its "
             "turnover cannot be checked the same way.")


def s_attribution(prs):
    fig_slide(
        prs, head="Methylotrophic methanogens supply most of the methane",
        sub="MPn is secondary · equal-growth attribution: each guild's share ∝ its CH₄ yield × read-based biomass; "
            "methanogens split by their mcrA reads",
        fig="F_attribution.png",
        alt="Stacked bars of the share of measured methane from MPn degradation, methylotrophic, hydrogenotrophic and "
            "acetoclastic methanogens under five phosphorus and growth scenarios",
        cards=((f"{r2(A07['methylotrophic'])} %", "from methylotrophic methanogens at the draft's best-fit MPn:Pi uptake "
                "ratio (0.07)", TEAL),
               (f"{r2(A07['MPn'])} %", f"from MPn degradation at 0.07; {r2(AP['MPn'])} % only if MPn is the consumers' "
                "sole P source", AMBER_TXT),
               (f"{r2(AP10['MPn'])} %", "MPn's share only if it is the sole P source and its consumers also grow 10× "
                "faster than the methanogens", TEAL)),
        foot="modelling_2026/synthesis/attribution.tsv (pathway_summary.py) · read survey v2 · "
             "ranges are across the six unrestored cores",
        text="If all guilds grow at the same specific rate, each guild's methane is proportional to its yield (per gram) "
             "times its biomass, here read-based; the methanogens' share is split by their mcrA reads into "
             f"methylotrophic (91 %), hydrogenotrophic and acetoclastic. At MPn:Pi 0.07 methylotrophic methanogens supply "
             f"{r2(A07['methylotrophic'])} % of the methane, hydrogenotrophic {r2(A07['hydrogenotrophic'])} %, MPn "
             f"degradation {r2(A07['MPn'])} % and acetoclasts under 1 %. MPn rises to {r2(A033['MPn'])} % at a ratio of "
             f"0.33, to {r2(AP['MPn'])} % if MPn is the consumers' only phosphorus source, to {r2(A10['MPn'])} % if they "
             f"grow ten times faster at 0.07, and becomes the majority ({r2(AP10['MPn'])} %) only if both hold. Equal "
             "growth is an assumption; the 10× rows show how the shares rescale. In the microcosms (unchanged), TMA "
             "addition produced methane under anoxia, while MPn did not raise methane significantly above the controls "
             "under oxia. The revision therefore proposes methylotrophic methanogens fed by compatible-solute turnover as "
             "the main source, and C-P lyase as a secondary, phosphorus-limited one.")


def s_magreads(prs):
    fig_slide(
        prs, head="Half the methane sits in organisms never reconstructed",
        sub="Equal-growth attribution at MPn:Pi 0.07, split by the share of each guild's read-based biomass its MAGs carry",
        fig="F_magreads.png",
        alt="Stacked bars per unrestored core: the share of methane carried by the Methanolobus MAG and MPn-consumer "
            "MAGs, and by organisms seen only in the reads; MAG share from 20 to 80 percent",
        cards=((pct(MR["all_mags"]), f"carried by MAGs (flux-weighted): Methanolobus.1 {pct(MR['lobus_mag'])}, MPn MAGs "
                f"{pct(MR['mpn_mags'])}", TEAL),
               (f"{r2(MR['per_core_mag'])} %", "MAG share per core, following how much of the core's mcrA the "
                "Methanolobus MAG captures", TEAL),
               (f"{100 * min(MR['by_scenario'].values()):.0f}–{100 * max(MR['by_scenario'].values()):.0f} %",
                "MAG share in every phosphorus scenario; only the mix of MAGs changes", MINT)),
        foot="modelling_2026/synthesis/attribution_mag_vs_reads.py → attribution_mag_vs_reads.tsv, mcrA_genus_placement.tsv",
        text=f"Weighted by each core's flux, reconstructed MAGs carry {pct(MR['all_mags'])} of the attributable methane "
             f"and organisms seen only in the reads {pct(MR['reads_only'])}. Almost all of the MAG part is Methanolobus.1 "
             f"({pct(MR['lobus_mag'])}); MPn-consumer MAGs carry {pct(MR['mpn_mags'])}. The read-only part is mainly "
             "Methanohalophilus, Methanococcoides and the hydrogenotrophic Methanogenium, plus Methanolobus in samples "
             "and genome regions its MAG does not cover. Per core the MAG share runs from 20 % (R2_A, where the "
             "Methanolobus MAG is scarce) to 80 % (R1_C). The split holds whatever the phosphorus scenario. Method: each "
             "guild's share from the equal-growth attribution is split by the fraction of its read-based biomass that "
             "its MAGs carry: the Methanolobus MAG against all methanogen mcrA, and the MPn-consumer MAGs against phnJ.")


def s_thermo(prs):
    t, pc = TH["tma"], TH["per_ch4"]
    st = TH["steps"]
    b = TH["balance"]["TMA"]
    assert TH["all_balanced"] and b["reactants"] == b["products"]
    side = ", ".join(f"{el} {n}" for el, n in b["reactants"].items() if el != "charge") + f", charge +{b['reactants']['charge']}"
    fig_slide(
        prs, head=f"TMA to methane releases {-t['canonical']['kJ_per_substrate']:.0f} kJ per TMA, enough for ~2 ATP",
        sub=f"4 (CH₃)₃NH⁺ + 6 H₂O → 9 CH₄ + 3 CO₂ + 4 NH₄⁺, balanced ({side} per side) · ΔG'° from ModelSEED "
            f"(pH 7, 25 °C, 1 M) · at the unrestored cores' pH {r2(SPC['un_ph'])}, {SPC['tma_min']:.0f} % or more of "
            "the TMA is (CH₃)₃NH⁺ (pKa 9.8)",
        fig="F_thermo.png",
        alt="Horizontal bars of the standard Gibbs energy per methane for trimethylamine, dimethylamine, methylamine and "
            "methanol, about -57, -57, -61 and -88 kJ, with eQuilibrator, group-contribution and dGPredictor estimates",
        cards=((f"{mn(t['canonical']['kJ_per_reaction'])} kJ",
                f"per 4 TMA (ModelSEED deltag); eQuilibrator {mn(t['eQuilibrator']['kJ_per_reaction'])}, group "
                f"contribution {mn(t['Group contribution']['kJ_per_reaction'])}, dGPredictor "
                f"{mn(t['dGPredictor']['kJ_per_reaction'])}", TEAL),
               (f"{mn(pc['TMA']['canonical'])} kJ / CH₄",
                f"the same per CH₄ from dimethylamine ({mn(pc['DMA']['canonical'])}) and methylamine "
                f"({mn(pc['MMA']['canonical'])}); methanol gives {mn(pc['methanol']['canonical'])}", TEAL),
               (f"{t['canonical']['kJ_per_ATP']:.0f} kJ / ATP",
                f"of free energy behind each of the {TH['atp_per_tma']:.2f} ATP per TMA the model makes "
                f"({r2(TH['kj_per_atp_range'])} kJ across the three sources)", AMBER_TXT)),
        foot=f"ModelSEEDDatabase {TH['ref']} @ {TH['commit']} ({TH['commit_date']}), compound formation energies · "
             "modelling_2026/synthesis/tma_thermodynamics.py → tma_thermodynamics.json",
        text="The net reaction of methanogenesis from trimethylamine: three of every four methyl groups are reduced to "
             "methane and one is oxidised to CO2 to supply the electrons, so 4 TMA give 9 CH4, 3 CO2 and 4 NH4+. The "
             "energy is evaluated for this full net reaction, with water, CO2 and ammonium included, written with the "
             f"database's own species ({TH['equation']['TMA'].replace('->', '→')}); the script checks that it balances "
             f"in every element and in charge ({side} on each side), as do the DMA, MMA and methanol reactions. Its "
             "standard transformed Gibbs energy is summed from the ModelSEED database's compound formation energies "
             f"(dev branch, commit {TH['commit']}): {mn(t['canonical']['kJ_per_reaction'], 1)} kJ per 4 TMA from the "
             f"database's deltag field, {mn(t['canonical']['kJ_per_substrate'], 1)} kJ per TMA and "
             f"{mn(t['canonical']['kJ_per_CH4'], 1)} kJ per CH4. The database also keeps three per-source estimates for "
             f"every compound: eQuilibrator {mn(t['eQuilibrator']['kJ_per_reaction'], 1)}, group contribution "
             f"{mn(t['Group contribution']['kJ_per_reaction'], 1)} and dGPredictor {mn(t['dGPredictor']['kJ_per_reaction'], 1)} "
             "kJ per reaction; sources are never mixed within a reaction. Conditions: 1 M dissolved species, pH 7, 25 °C "
             "(eQuilibrator also ionic strength 0.25 M, pMg 3). The balance matters: the group-contribution energies "
             "use the database's other proton convention and sit 9.7-10.2 kcal/mol per H atom below the eQuilibrator "
             "values, an offset whose uniform part cancels only because the reaction balances H and charge with no "
             "free H+; one unbalanced H would move that estimate by about 40 kJ. What remains is a real difference of "
             f"method: of the {TH['gc_vs_eq']['TMA_reaction_gap_kJ']:.0f} kJ between the group-contribution and "
             f"eQuilibrator values, {TH['gc_vs_eq']['TMA_reaction_gap_from_TMA_species_kJ']:.0f} kJ comes from the "
             "group-contribution energy of TMA itself, which is why that marker sits apart in the chart. The pathway steps quoted below are all marked "
             "balanced (status OK) in the database. Why the protonated form: the pKa of (CH3)3NH+ is 9.8, and "
             f"the unrestored sediments measure pH {r2(SPC['un_ph'])} (water {SPC['un_water_ph_max']} at most), so "
             f"{SPC['tma_min']:.1f} % or more of the TMA is the cation ({SPC['tma_min_water']:.1f} % at the highest "
             "water pH); the database stores TMA as this species. Writing the neutral amine instead (4 (CH3)3N + 4 H+) "
             "makes the reaction's standard value "
             f"{TH['speciation']['neutral_TMA_standard_shift_kJ_per_TMA_at_pH7']} kJ per TMA more negative (about "
             f"{mn(t['canonical']['kJ_per_reaction'] - 4 * TH['speciation']['neutral_TMA_standard_shift_kJ_per_TMA_at_pH7'])} "
             "kJ per 4 TMA), because 1 M of the neutral amine is a higher-energy reference, but in solution the neutral form is ~600 times "
             "rarer than the cation at pH 7 (10^(9.8 - pH) in general), which cancels that shift exactly: the energy available does not depend on the species "
             "written, only on counting its protons. In the porewater most of the CO2 becomes bicarbonate, so the net "
             "reaction there is 4 (CH3)3NH+ + 9 H2O → 9 CH4 + 3 HCO3- + 4 NH4+ + 3 H+ (also balanced): methanogenesis "
             "from TMA releases 3 H+ per 4 TMA, from carbonic acid, and needs no proton donor. Its ΔG'° is "
             f"{mn(TH['insitu']['eQuilibrator'], 1)} (eQuilibrator), {mn(TH['insitu']['canonical'], 1)} (deltag) and "
             f"{mn(TH['insitu']['Group contribution'], 1)} kJ (group contribution), close to the CO2 form; the spread "
             "partly reflects how each source values the free H+ (+1.35, 0 and -9.5 kcal/mol), which is why the "
             "slide uses the form without one. Per methane, dimethylamine and methylamine release about the "
             f"same as TMA ({mn(pc['DMA']['canonical'], 1)}, {mn(pc['MMA']['canonical'], 1)} kJ) and methanol more "
             f"({mn(pc['methanol']['canonical'], 1)} kJ; Methanolobus cannot use methanol in the model). The curated "
             f"Methanolobus model makes {TH['atp_per_tma']} ATP per TMA (zero growth, ATP maximised), so each ATP is "
             f"backed by {t['canonical']['kJ_per_ATP']} kJ ({r2(TH['kj_per_atp_range'])} kJ across the three sources). "
             "For comparison, ATP synthesis in growing cells is commonly put at about 60-70 kJ per mol (attributed to "
             "Thauer et al. 1977 Bacteriol Rev 41:100 and Schink 1997 MMBR 61:262; quoted from memory, not re-checked "
             "against either paper). The standard energy of ATP hydrolysis in the same database is "
             f"{mn(st['rxn00062']['eQ'][0], 1)} kJ (eQuilibrator). Steps the database covers: Mcr (CH3-S-CoM + CoB-SH to "
             f"CH4 + CoM-S-S-CoB) {mn(st['rxn03127']['eQ'][0], 1)} kJ; Mtr {mn(st['rxn03020']['eQ'][0], 1)} kJ in the "
             f"methanogenic direction, so running it in reverse to oxidise a methyl group costs +{-st['rxn03020']['eQ'][0]:.1f} "
             "kJ, paid by letting 2 Na+ back in. The four corrinoid methyltransferases (MttB, MtbA, MtbB, MtmB) have no "
             f"estimate from any source; the legacy deltag field gives each the same +{st['rxn24612']['canonical']} kJ, a "
             "placeholder rather than an estimate. Caveat: these are standard-state values (1 M of every dissolved "
             "species, methane included); the in-situ energy depends on the porewater TMA, NH4+, CH4 and CO2 "
             "concentrations and was not computed here.")


def s_protons(prs):
    z, h, na = LG["zero"], LG["h_out"], LG["na_out"]
    s = blank(prs)
    background(s, PAPER)
    title(s, "Fpo and HdrDE pump the protons; the ammonium needs none",
          sub="Curated Methanolobus model on TMA · one methyl group in four is oxidised to CO₂ to supply the electrons "
              "that reduce the other three to CH₄")
    stages = (("1 in 4", "Methyl → CO₂", "reverse Mtr, Mer, Mtd, Mch, Ftr, Fmd",
               "2 Na⁺ in per methyl; gives 2 F₄₂₀H₂ + 1 Fd(red)"),
              ("Rnf", "Fd(red) → methanophenazine", "Rnf / MmcA",
               f"3 Na⁺ out per Fd ({z['Rnf_Na']:g} per TMA)"),
              ("Fpo", "F₄₂₀H₂ → methanophenazine", "F₄₂₀H₂ dehydrogenase",
               f"2 H⁺ out per F₄₂₀H₂ ({z['Fpo']:g} per TMA)"),
              ("HdrDE", "MPH₂ → CoM-S-S-CoB", "the disulfide Mcr makes",
               f"2 H⁺ out per CH₄ ({z['HdrDE']:g} per TMA)"),
              (f"{-z['ATPsynthase']:g} H⁺", "A₁A₀ ATP synthase",
               f"{z['Fpo']:g} + {z['HdrDE']:g} + {z['antiporter']:g} (Na⁺/H⁺ antiporter) per TMA",
               f"→ {z['ATP']:.2f} ATP at 4 H⁺ per ATP"))
    stage_cards(s, stages, y=BODY_TOP - 0.05, h=1.95, num_size=22)
    rows = (("Fpo", "F₄₂₀H₂ → methanophenazine", f"{z['Fpo']:g} out", f"{h['Fpo']:.1f} out"),
            ("HdrDE", "methanophenazine → CoM-S-S-CoB", f"{z['HdrDE']:g} out", f"{h['HdrDE']:.1f} out"),
            ("Na⁺/H⁺ antiporter", "balances Rnf (Na⁺ out) against reverse Mtr (Na⁺ in)", f"{z['antiporter']:g} out",
             f"{-h['antiporter']:.1f} in"),
            ("ATP synthase", "4 H⁺ in per ATP", f"{-z['ATPsynthase']:g} in → {z['ATP']:.2f} ATP",
             f"{-h['ATPsynthase']:.1f} in → {LG['atp_synthase_flux']:.1f} ATP"),
            ("net H⁺ export", "the H⁺ freed as N goes into biomass", f"{z['h_exchange']:g}",
             f"{h['exported']:.1f} (N kept: {LG['to_biomass']:.1f})"),
            ("if neutral amines", "TMA in and NH₃ out as neutral molecules, not cations",
             f"{VA['both neutral']['atp']:.2f} ATP, unchanged",
             f"{VA['both neutral']['h_transporters']:.1f} via amines; CH₄/g "
             f"{mn(100 * (VA['both neutral']['k'] / VA['cations (as modelled)']['k'] - 1))} %"))
    table_rows(s, ("STEP", "ROLE", "H⁺ PER TMA, NO GROWTH", "H⁺ PER g BIOMASS, GROWING"), rows, y=3.52,
               widths=(2.3, 4.6, 2.55, 2.68), row_h=0.355, size=12, head_size=11.5)
    band(s, 6.06, "NH₄⁺'s protons are not pumped.",
         f"At the cores' pH ≥ {SPC['tma_min']:.0f} % of TMA is (CH₃)₃NH⁺. Each methyltransferase (MttB, MtbB, MtmB) "
         "takes up an H⁺ as it removes CH₃⁺ and MtbA returns it: acid–base, no redox. In the porewater the net "
         "reaction even releases 3 H⁺ per 4 TMA, as the CO₂ becomes HCO₃⁻.",
         h=0.74)
    footer(s, "modelling_2026/synthesis/methanogen_n_proton_ledger.py → methanogen_n_proton_ledger.json · "
              "models/methanogen/R1_A_D1__concoct.bin.007__curated.json")
    notes(s, "Where the proton gradient comes from in the curated Methanolobus model. To make methane from a methyl "
             "group, Mcr reduces CH3-S-CoM with CoB-SH to CH4 and the heterodisulfide CoM-S-S-CoB. The electrons to "
             "regenerate CoM-SH and CoB-SH come from oxidising one methyl group in four to CO2: reverse Mtr (driven by "
             "2 Na+ flowing in), then Mer and Mtd (each giving F420H2), Mch, Ftr and Fmd (giving reduced ferredoxin). "
             "Three membrane complexes pass these electrons to the heterodisulfide through methanophenazine and pump "
             f"ions: Fpo (F420H2 dehydrogenase, 2 H+ per F420H2, {z['Fpo']:g} per TMA), Rnf / MmcA (reduced ferredoxin, "
             f"3 Na+ per Fd, {z['Rnf_Na']:g} per TMA) and HdrDE (reduced methanophenazine to the heterodisulfide, 2 H+ "
             f"per CH4, {z['HdrDE']:g} per TMA). Reverse Mtr lets {-z['Mtr_Na']:g} Na+ back in per TMA, and the Na+/H+ "
             f"antiporter turns the remaining {z['antiporter']:g} Na+ into H+, so {-z['ATPsynthase']:g} H+ per TMA return "
             f"through the A1AO ATP synthase at 4 H+ per ATP: {z['ATP']} ATP per TMA without growth. During growth (per g "
             f"biomass formed) Fpo pumps {h['Fpo']} and HdrDE {h['HdrDE']} H+ out; {-h['ATPsynthase']} come back through the "
             f"ATP synthase ({LG['atp_synthase_flux']:.1f} ATP) and {-h['antiporter']} through the antiporter, which now "
             f"runs the other way because reverse Mtr takes in more Na+ ({-na['rxn03020_c0']}) than Rnf pumps out "
             f"({na['rxa45615_c0']}): ferredoxin also feeds biosynthesis. The {h['exported']} H+ the cell exports match "
             f"the {LG['to_biomass']} mmol N it keeps in biomass: TMA enters as a cation, N is built into neutral amino "
             "groups, and each one leaves its proton behind. Flux variability analysis at the yield optimum fixes all of "
             "these pump fluxes, so they are not a choice of the solver. The ammonium itself needs no electron transport: "
             "each methylamine methyltransferase (MttB, MtbB, MtmB) transfers the methyl group as CH3+ to the Co(I) of "
             "its corrinoid protein, and the demethylated amine re-takes a proton from the cytoplasm (pKa near 10); "
             "MtbA then moves the methyl to coenzyme M, whose thiol gives up its proton, returning the H+ the amine "
             "took. The ModelSEED reactions write the same: rxn24612 (MttB) takes up one H+ and rxn24613 (MtbA) "
             "releases one. Three rounds turn (CH3)3NH+ into NH4+ without any redox step. The substrate is the cation: "
             f"at the unrestored sediments' pH ({r2(SPC['un_ph'])}) {SPC['tma_min']:.1f} % or more of the TMA is "
             "(CH3)3NH+ (pKa 9.8). Crossing the membrane is where the neutral form matters, because lipid membranes "
             "pass neutral amines, not cations. The model moves TMA in as the cation (a diffusion reaction with no "
             "gene) and NH4+ out through Amt. Re-run with both crossing as neutral molecules (TMA in, NH3 out, each "
             f"leaving one H+ on the other side): {VA['both neutral']['atp']} ATP per TMA, unchanged, and during growth "
             f"the {VA['both neutral']['h_transporters']:.1f} H+ per g from the N kept in biomass leave through the "
             "amine shuttle instead of the pumps, so the methane yield per gram falls "
             f"{-100 * (VA['both neutral']['k'] / VA['cations (as modelled)']['k'] - 1):.0f} % "
             f"({VA['cations (as modelled)']['k']:.1f} to {VA['both neutral']['k']:.1f} mmol/g). Changing only one of the "
             f"two gives {VA['TMA in as neutral amine']['atp']} or {VA['NH3 out by diffusion']['atp']} ATP per TMA "
             "(one H+ per TMA either way), but the model has no membrane potential, so it cannot charge a cation for "
             "crossing; those one-sided cases are not reliable. A TMA permease in the MAG was not looked for.")


def s_ammonium(prs):
    yrs = LG["years"]
    share = f"{hu(100 * LG['excreted'] / LG['tma_N'])} %"
    fig_slide(
        prs, head=f"Methanolobus excretes {share} of the TMA nitrogen as ammonium",
        sub="Curated Methanolobus model growing on TMA (a); the sediment NH₄⁺ pool against methanogen release if all "
            "of a core's CH₄ came from TMA (b)",
        fig="F_nitrogen.png",
        alt="Left: of 66.2 mmol TMA nitrogen per gram of biomass, 52.0 is excreted as ammonium, 13.0 assimilated by "
            "glutamate dehydrogenase and 1.2 otherwise. Right: years of methanogen ammonium output held in the sediment "
            "pool, 20 to 44 years in R1 cores and 2.5 to 2.7 in R2 cores",
        cards=((share, f"of TMA-N leaves as ammonium: {LG['excreted']:.1f} of {LG['tma_N']:.1f} mmol per g biomass "
                f"formed ({hu(100 * VAN['NH4_excreted'] / VAN['TMA'])} % if TMA and NH₃ cross as neutral molecules)",
                TEAL),
               (f"{LG['to_biomass']:.1f} mmol", "kept in biomass, via glutamate dehydrogenase in this solution; "
                "glutamine synthetase at 0 is a model artefact", AMBER_TXT),
               (f"{min(yrs.values()):.1f}–{max(yrs.values()):.0f} y", "of methanogen NH₄⁺ output in the 0–15 cm pool; "
                f"within the unrestored cores NH₄⁺ does not track CH₄ (ρ {mn(LG['rho_nh4']['6_unrestored'][0], 2)})",
                TEAL)),
        foot="modelling_2026/synthesis/methanogen_n_proton_ledger.py → methanogen_n_proton_ledger.json · "
             "data/Cliff_Sample_Metadata_BGC_NMR.csv (NH₄-N, mg kg⁻¹; bulk density 0.7 g cm⁻³)",
        text="What happens to the ammonium. Each TMA carries one nitrogen; after the three methyl groups are removed it is "
             f"NH4+. Growing on TMA, the model takes in {LG['tma_N']} mmol TMA-N per g biomass formed, exports "
             f"{LG['excreted']} as NH4+ through the Amt transporter ({100 * LG['excreted'] / LG['tma_N']:.1f} %) and keeps "
             f"{LG['to_biomass']} in biomass, so methanogens on TMA are net ammonium sources ({LG['nh4_per_ch4']} NH4+ per "
             "CH4). The route into biomass is a choice of the solver: flux variability lets glutamate dehydrogenase carry "
             "it, and glutamine synthetase carries zero only because the model's GOGAT is reversible, so it makes "
             f"glutamine from glutamate without ATP (reverse GOGAT costs +{TH['steps']['rxn00085']['eQ'][0]:.1f} kJ "
             "by eQuilibrator); this is a model flaw to fix, and it does not change the excreted amount. At the "
             f"sediment pH of the unrestored cores ({r2(SPC['un_ph'])}), {SPC['nh4_min']:.1f} % or more of the ammonium "
             "is NH4+ (pKa 9.25). The model moves TMA in and NH4+ out as cations, but lipid membranes pass the neutral "
             "amines; re-run with both crossing as neutral molecules (TMA in, NH3 out, each leaving its proton on the "
             f"other side), the model makes the same {VA['both neutral']['atp']} ATP per TMA and the yield changes by "
             f"{mn(100 * (VA['both neutral']['k'] / VA['cations (as modelled)']['k'] - 1))} % "
             f"({VA['both neutral']['k']:.1f} mmol CH4 per g), because the {VA['both neutral']['h_transporters']:.1f} H+ per g "
             "freed by the N kept in biomass then leave through the amine shuttle instead of being pumped. Changing "
             f"only one of the two moves ATP to {VA['TMA in as neutral amine']['atp']} or "
             f"{VA['NH3 out by diffusion']['atp']} per TMA, but those one-sided cases rest on the model having no "
             "membrane potential, so a cation crossing is free in it. Panel b: the "
             "bulk NH4-N of 0-15 cm (bulk density 0.7 g/cm3) divided by the NH4+ the methanogens would release if all of "
             f"the core's measured CH4 came from TMA: {yrs['R1_A']} years in R1 A, {yrs['R1_B']} and {yrs['R1_C']} in R1 B "
             f"and C, {yrs['R2_A']}-{yrs['R2_C']} in the R2 cores. Across all 12 cores NH4+ follows CH4 "
             f"(ρ {LG['rho_nh4']['12_cores'][0]}), but within the six unrestored cores it does not "
             f"(ρ {mn(LG['rho_nh4']['6_unrestored'][0], 2)}, p {LG['rho_nh4']['6_unrestored'][1]:.2f}): the R1 cores hold "
             "far more ammonium per unit of methane, so other sources and sinks (decomposition, plant uptake, "
             "nitrification, adsorption) set the pool, not methanogenesis alone.")


def s_dotprod(prs):
    k = DP["k"]
    fig_slide(
        prs, head="Abundance × yield separates the sites, not the cores",
        sub=f"Measured CH₄ against Σ read abundance × CH₄ yield per gram (k, mmol g⁻¹): mcrA × {k['mcrA']:.0f}, "
            f"phnJ × {k['phnJ_0.07']} (MPn:Pi 0.07), grdI × {k['grdI']:.0f} (betaine via TMA)",
        fig="F_dotprod.png",
        alt="Two scatter plots on log axes of measured methane flux against the summed abundance times yield, for 12 "
            "cores, with the flux axis linear within plus or minus 10 so the reference cores' uptake stays on it; "
            "unrestored cores are high on both axes, restored and reference low; within the unrestored cores the "
            "relation is negative; least-squares lines fitted on the log axes (solid over the 12 cores, dashed over "
            "the 6 unrestored) with their R²",
        cards=((f"{DP['term12'][0]:.2f} vs {mn(DP['term6'][0], 2)}",
                f"Spearman ρ for the 12 cores (p {DP['term12'][1]:.3f}) and the 6 unrestored (p {DP['term6'][1]:.2f}): "
                "the site contrast, not the cores' ranking", TEAL),
               (f"{r2(DP['share_mcrA_terminal'])} %", f"of the sum is mcrA × k; phnJ adds {r2(DP['share_phnJ_terminal'])}\u00a0% "
                f"({r2(DP['share_phnJ_terminal_onlyP'])}\u00a0% if MPn were the only P source)", TEAL),
               (f"{DP['ko_ge_term']} of {DP['ko_n']}", f"read-survey genes rank the 12 cores as well or better "
                f"({DP['ko_top'][0][0]} {DP['ko_top'][0][1]:.2f}); sulfate alone gives {DP['so4']:.2f}", AMBER_TXT)),
        foot="modelling_2026/synthesis/dot_product_correlation.py → dot_product_correlation.tsv, .json · read survey v2 · "
             "Spearman with permutation p · lines: least-squares on the plotted log scales, with R²",
        text="For each core, D = Σ abundance × k over the hypothesised functions: the read abundance of each marker "
             "(copies per genome equivalent; mcrA counted only in methanogen lineages, ANME excluded) times the methane "
             f"its guild's model releases per gram of biomass formed: mcrA × {k['mcrA']} (curated Methanolobus), phnJ × "
             f"{k['phnJ_0.07']} at MPn:Pi 0.07 ({k['phnJ_0.33']} at 0.33, {k['phnJ_onlyP']} if MPn is the only P source), "
             f"and in panel b grdI × {k['grdI']} for betaine reduction through TMA. Because mcrA carries "
             f"{r2(DP['share_mcrA_terminal'])} % of D, D ranks the cores as mcrA abundance alone does; any single term "
             "correlates exactly as its abundance does. Across the 12 cores D follows methane "
             f"(ρ {DP['term12'][0]}, p {DP['term12'][1]}), because the unrestored cores have the methanogens and the "
             "restored and reference sediments do not (R2A has no methanogen mcrA reads). Within the six unrestored "
             f"cores the relation is negative and not significant (ρ {mn(DP['term6'][0], 2)}, p {DP['term6'][1]:.2f}; "
             f"{mn(DP['sens_term6'][0], 2)} to {mn(DP['sens_term6'][1], 2)} with other ways of merging the two depths): "
             f"R1 A has the most mcrA ({DP['mcrA_per100GE_R1A']} copies per 100 genomes against "
             f"{r2(DP['mcrA_per100GE_other_unrestored'])}) but the second-lowest methane. On an areal basis (× soil DNA × layer) "
             f"ρ is {DP['areal_term12'][0]} and {mn(DP['areal_term6'][0], 2)}. Adding betaine through TMA gives "
             f"{DP['bet12'][0]} and {mn(DP['bet6'][0], 2)}, with grdI then {r2(DP['share_grdI_betaine'])} % of D; that "
             "yield comes from betaine models simulated on an aerobic medium, and it counts methane the methanogens "
             "themselves make from TMA, so panel b double-counts mcrA's term and is shown only as a bound. The test is "
             f"not specific: {DP['ko_ge_term']} of the {DP['ko_n']} read-survey genes that vary across the 12 cores rank "
             f"them at least as well (top {DP['ko_top'][0][0]} {DP['ko_top'][0][1]}, {DP['ko_top'][1][0]} "
             f"{DP['ko_top'][1][1]}), and sulfate ({DP['so4']}), NH4+ ({DP['nh4']}) and salinity ({DP['salinity']}) do too. "
             "This is the same yield × abundance product as the attribution slides: it sets the shares among guilds, "
             "but it does not explain which unrestored core emits more. A Methanolobus k "
             f"{K_NEU_PCT:.0f} % lower (amines crossing the membrane as neutral molecules) leaves every rank and ρ "
             "unchanged, on both bases and in every phosphorus scenario. Both axes are logarithmic; the flux axis is "
             f"linear within ±10 µmol m⁻² d⁻¹ (shaded) so the R2A cores' net uptake ({', '.join(mn(v, 1) for v in DP['r2a_ch4'])}) "
             "stays on it, and ρ does not depend on the scale. The lines are least-squares fits on the plotted scales, "
             "so they are straight on the figure: solid over the 12 cores, dashed over the 6 unrestored. In a, R² is "
             f"{DP['r2']['D_terminal_0.07'][0]} over the 12 cores and {DP['r2']['D_terminal_0.07'][1]} within the "
             f"unrestored cores; in b, {DP['r2']['D_with_betaine_0.07'][0]} and {DP['r2']['D_with_betaine_0.07'][1]}. "
             "R² on these scales depends on where the flux axis turns linear "
             f"({min(DP['r2_thresh']['D_terminal_0.07'])}–{max(DP['r2_thresh']['D_terminal_0.07'])} for a with the turn "
             "at 1–30 µmol m⁻² d⁻¹), so ρ, which uses only ranks, remains the test. A fit in linear units would give a "
             f"only {DP['r2_linear']['D_terminal_0.07']}: the six unrestored cores then carry almost all the variance, "
             "and R1 A, with the most mcrA, has the second-lowest methane. The next slide splits D "
             "into each gene alone and adds mcrA + grdI; panel b here differs from that sum only by the phnJ term, "
             "which changes no rank.")


def s_dotprod_all(prs):
    a = DP["all"]

    def rp(key, i):                                    # 'ρ 0.75 (p 0.007)'
        return f"ρ {mn(a[key][i], 2)} (p {a[key][i + 1]:.3f})" if i == 0 else f"ρ {mn(a[key][i], 2)} (p {a[key][i + 1]:.2f})"

    def fr(i):                                         # R² of the six panels' fits, 12 cores (i = 0) or 6 unrestored (1)
        names = (("term_mcrA", "mcrA"), ("term_phnJ_0.07", "phnJ"), ("term_grdI", "grdI"),
                 ("D_terminal_0.07", "mcrA + phnJ"), ("D_mcrA_grdI", "mcrA + grdI"), ("D_with_betaine_0.07", "all three"))
        return ", ".join(f"{lab} {DP['r2'][k][i]:.2f}" for k, lab in names)

    def rg(k):                                         # R² of the 12 cores over the three turn points of the flux axis
        return f"{min(DP['r2_thresh'][k]):.2f}–{max(DP['r2_thresh'][k]):.2f}"
    assert round(a["term_mcrA"][0], 2) == round(a["term_phnJ_0.07"][0], 2) == 0.75    # 'gives both 0.75' 
    s = blank(prs)
    background(s, PAPER)
    title(s, "Gene by gene, the sites separate but the cores do not",
          sub="Slide 29's test for each gene alone (a–c) and each sum with mcrA (d–f) · lines: least-squares fits on "
              "these log scales (solid 12 cores, dashed 6 unrestored) · x log · y log beyond ±10 µmol m⁻² d⁻¹, linear "
              "inside (shaded) · in a, x = 0 for R2A (no methanogen mcrA reads)")
    from PIL import Image
    wpx, hpx = Image.open(os.path.join(HERE, "F_dotprod_all.png")).size
    ph = 5.3
    pw = ph * wpx / hpx
    picture(s, "F_dotprod_all.png", (W - pw) / 2, BODY_TOP + 0.02, h=ph,
            alt="Six scatter plots of measured methane flux against abundance times yield: mcrA, phnJ and grdI alone, "
                "then mcrA plus phnJ, mcrA plus grdI and all three; in each the unrestored cores are high on both axes "
                "and the restored and reference cores low, and within the unrestored cores no panel shows a "
                "significant relation; each panel has least-squares lines fitted on the log axes over the 12 cores "
                "(solid) and the 6 unrestored cores (dashed) with their R²; mcrA fits best and phnJ worst")
    footer(s, "modelling_2026/synthesis/dot_product_correlation.py (mcrA + grdI added 4 Dec) → .tsv, .json · "
              "read survey v2 · Spearman, permutation p · lines: least-squares on the log scales, with R²")
    notes(s, "Each panel is slide 29's test: measured CH₄ of the 12 cores against Σ abundance × k, Spearman ρ with a "
             "permutation p (exact for the six unrestored cores). A single term ranks the cores exactly as the gene's "
             "abundance does, because k is a constant. Across the 12 cores every comparison follows methane: mcrA "
             f"{rp('term_mcrA', 0)}, phnJ {rp('term_phnJ_0.07', 0)}, grdI {rp('term_grdI', 0)}. That is the site "
             "contrast: the unrestored cores are high on both axes, the restored and reference cores low. Within the "
             f"six unrestored cores none is significant: mcrA {rp('term_mcrA', 2)}, phnJ {rp('term_phnJ_0.07', 2)} "
             f"(the only positive one), grdI {rp('term_grdI', 2)}. Each sum follows its largest term: mcrA + phnJ "
             f"ranks the cores as mcrA does (mcrA is {r2(DP['share_mcrA_terminal'])} % of it; phnJ only splits the "
             f"three R2A cores, which have no mcrA), and mcrA + grdI as grdI does (grdI is {r2(DP['share_grdI_mg'])} % "
             "of it in the unrestored cores), so d repeats a and e repeats c; adding phnJ to e (panel f, slide 29 b) "
             "changes no rank. Panels e and f are bounds, not estimates: the betaine term is methane the methanogens "
             "make from TMA, so it double-counts mcrA's, and grdI's k comes from betaine models simulated on an "
             "aerobic medium. Choline and carnitine (cutC, cntA) have no model and no k, so they have no panel; their "
             f"abundance runs against methane across the 12 cores (ρ {mn(DP['cutC12'][0], 2)}, p {DP['cutC12'][1]}). "
             "Axes: x is logarithmic, and in a the R2A cores sit at 0 on a short linear stretch below 0.005. The flux "
             "axis is logarithmic beyond ±10 µmol m⁻² d⁻¹ and linear inside (shaded), so the R2A cores' net uptake "
             f"({', '.join(mn(v, 1) for v in DP['r2a_ch4'])}) stays on it; the scale changes no ρ. The six unrestored "
             f"cores ({r2(DP['unres_ch4'])} µmol m⁻² d⁻¹) lie within half a decade, so their labels sit in a row above "
             "them, joined by leader lines. The lines are least-squares fits on the plotted scales (log x; y "
             "logarithmic beyond ±10 and linear inside), so they are straight on the figure and R² is that line's: "
             f"solid over the 12 cores, dashed over the 6 unrestored. Over the 12 cores R² is {fr(0)}; within the six "
             f"unrestored it is {fr(1)}. An mcrA panel (a or d) fits best and phnJ worst wherever the flux axis turns "
             f"linear (at 1, 10 or 30 µmol m⁻² d⁻¹: mcrA {rg('term_mcrA')}, phnJ {rg('term_phnJ_0.07')}). phnJ ranks "
             f"the six restored and reference cores backwards (ρ {mn(DP['rho_low6']['term_phnJ_0.07'], 2)}): the R2A "
             "cores, which take up methane, carry more phnJ than the SF2 cores, while mcrA ranks them mostly in order "
             f"(ρ {mn(DP['rho_low6']['term_mcrA'], 2)}). A fit in linear units reverses the two (phnJ "
             f"{DP['r2_linear']['term_phnJ_0.07']}, mcrA {DP['r2_linear']['term_mcrA']}) because the six unrestored "
             "cores then hold almost all the variance, and within them phnJ rises with methane while mcrA falls (R1 A "
             "has the most mcrA and the second-lowest methane); that reversal comes from the scale, not from MPn. ρ, "
             "which uses only ranks, gives both 0.75 and remains the test.")
    return s


def s_panel(prs):
    s = blank(prs)
    background(s, PAPER)
    title(s, "The methylated-compound genes separate the three site types",
          sub=f"Manuscript Figure 1: {PA['module_genes']} genes of the read survey summed into {PA['modules']} pathway "
              "modules, 24 sediment samples, Ward clustering")
    ph = 5.25
    from PIL import Image
    wpx, hpx = Image.open(os.path.join(HERE, "M_figure1.png")).size
    pw = ph * wpx / hpx
    picture(s, "M_figure1.png", M + 0.2, BODY_TOP, h=ph,
            alt="Manuscript Figure 1: heatmap of 31 methylated-compound pathway modules in 24 sediment samples, "
                "clustered by site type")
    gm = PA["gene_meta"]
    cx = M + 0.2 + pw + 0.45
    cw = W - M - cx
    cards = ((f"{PA['modules_q05']} of {PA['modules']}", "modules differ among unrestored, restored and reference "
              "sediments (Kruskal–Wallis, BH q < 0.05)", TEAL),
             ("exact", f"Ward clustering separates the three site types; {gm['n_q05']} of {gm['n_detected']} genes "
                       "differ (gene-level Figure S12)", TEAL),
             ("39 → 138 KOs", "the old panel had no mcr, phn or grd genes and 5 misassigned KOs; the new one counts reads",
              MINT),
             ("3–8 %", "of the restored saltern's mtaB, mtbB, mtmB reads are methanogen (21–52 % in the unrestored "
                       "cores)", AMBER_TXT))
    for i, (v, lab, col) in enumerate(cards):
        stat(s, cx, BODY_TOP + 0.05 + i * 1.28, cw, v, lab, color=col, h=1.15, vsize=22, label_size=12)
    footer(s, "FIGURES.md: community_ko/panel_stats.py → figure1.py (Figure S12) → figure1_modules.py · "
              "community_ko/results/figure1_modules_stats.tsv · community_ko/README.md")
    notes(s, f"Figure 1 was rebuilt on the read survey. The panel's genes were summed into {PA['modules']} pathway "
             "modules (TMAO to TMA, choline to TMA, betaine reduction, C-P lyase, methylamine and methanol "
             "methyltransferases, methanogenesis core, and so on; five generic genes are left out), shown as copies per "
             f"100 genome equivalents. {PA['modules_q05']} of {PA['modules']} modules differ among the three site types; "
             f"the reference marsh is highest in {PA['highest']['reference']}, the restored saltern in "
             f"{PA['highest']['restored']} and the unrestored salterns in {PA['highest']['unrestored']}, among them C-P "
             "lyase, betaine reductase and mcrA. Ward clustering of the samples recovers the three site types exactly. "
             "The gene-level heatmap (107 detected genes) is now Figure S12. Figure S4 adds the metabolite-gene "
             "correlations: mcrA correlates with methylamine, acetate and TMA, but C-P lyase shares those correlates, so "
             "the correlations alone cannot tell the routes apart. Nuance: in the restored saltern only 3-8 % of the "
             "methylamine and methanol methyltransferase reads (mtaB, mtbB, mtmB) are methanogen, mostly Desulfobacterota "
             "and Chloroflexota otherwise, against 21-52 % in the unrestored cores; there they mark bacterial methyl "
             "metabolism.")


def s_compare(prs):
    s = blank(prs)
    background(s, PAPER)
    title(s, "What changed: the draft's claims against the 2026 evidence")
    rows = (("Models reproduce the CH₄", f"R² = {OF['steps'][0][1]:.3f} (n = 6)",
             f"ρ = {OF['steps'][-1][2]:+.2f}: the fit came from ÷ DNA, three artefact models and a hidden 1 h⁻¹"),
            ("MPn consumers track CH₄", "R² = 0.974 (abundance vs CH₄, 12 cores)",
             f"{pct(NEW_DNA[1])} of random species sets match ({pct(OLD_DNA[1], 1)} on the 310 MAGs); no guild is specific"),
            ("Who degrades MPn in situ", "Halomonas (the isolates)",
             f"Roseovarius and Marivita ({G['mepn_species']} phnJ species); neither Halomonadaceae MAG has C–P lyase"),
            ("Methanogens", "one Methanolobus MAG, modelled as minor",
             f"{pct(MC['group_share']['methylotrophic'])} of mcrA methylotrophic, half read-only; ~"
             f"{MO['fold_methanogen_vs_mpn']:,.0f}× more CH₄ per gram"),
            ("Main CH₄ source", "MPn C–P lyase (primary)",
             f"methylotrophic methanogens on methylamines {r2(A07['methylotrophic'])} %; MPn {r2(A07['MPn'])} %, P-limited"),
            ("Sample processing", "24 metagenomes, MEGAHIT (as written)",
             "39 metagenomes; the MAGs came from Tadpole + SPAdes, as the second pass now does"))
    table_rows(s, ("CLAIM", "IN THE DRAFT", "NOW (2026)"), rows, y=BODY_TOP - 0.15, widths=(2.75, 3.6, 5.78),
               row_h=0.8, size=13.5)
    footer(s, "Draft values: clauded_insights/numbers_to_reconcile.md · 2026 values: this deck's figure_data.json "
              "(read survey v2)")
    notes(s, "A one-page summary of how the evidence moved. No single change did it: the MAGs, the curated models and "
             "the read survey each removed one support for MPn, and the read survey and the porewater pools added "
             "positive support for methanogens that use methyl groups. What survives from the draft: the microcosm "
             "results, the Halomonas cultures as a demonstration that halotolerant bacteria can make methane from MPn, "
             "the strong differences among site types, and modelling as a test of magnitude and sufficiency. What does "
             "not: the model fit, the specificity of the MPn-consumer correlation, and MPn as the primary source.")


# ------------------------------------------- unassembled reads placed on the MAGs (GPU campaign, 2026-12-04)
UA, LB, MG = FD["unasm"], FD["lobus"], FD["magp"]
UR, HS = UA["unrestored"], UA["r2a_sf2_sed"]
SUB = UA["sub_check"]
SUB50 = [round(100 * x["share_longest_ge50"]) for x in SUB]
SUBMED = round(SUB[0]["longest_columns_q10_q50_q90"][1])


def rr(lo_hi, unit=" %"):
    return f"{lo_hi[0]:.0f}–{lo_hi[1]:.0f}{unit}"


def s_unasm_pipeline(prs):
    s = blank(prs)
    background(s, PAPER)
    title(s, "New pipeline 5 · placing the reads that did not assemble",
          sub=f"{UA['n']} metagenomes, {UA['pairs_B']:.2f} billion read pairs, {UA['unasm_B']:.2f} billion of them "
              "unassembled · GPU alignment (gpuSW) on poplar's two H100s, TF and FM · finished 3 December")
    stage_cards(s, (("0", "Assembly test", "each pair against its own sample's contigs ≥ 1 kb",
                     "unassembled: no mate covered ≥ 90 % at ≥ 90 % identity"),
                    ("1", "Own MAGs", "the sample's own bins; for sediments also its site's sediment co-assembly MAGs",
                     "leaf: ≥ 95 % identity over ≥ 80 % of the read; 80–95 % → genus or family"),
                    ("2", "All salterns MAGs", "1,455 MAGs, folded into the 585 species",
                     "same gates; ties between species → their common ancestor"),
                    ("3", "External genomes", "public genomes chosen per sample",
                     "not run: design decisions pending (TIER3.md)")),
                y=BODY_TOP + 0.05, h=2.45, num_size=26)
    band(s, BODY_TOP + 2.75, "Checks",
         f"all {UA['n']} samples complete (FM {UA['hosts']['FM']}, TF {UA['hosts']['TF']}, poplar "
         f"{UA['hosts']['poplar']}); R1_A_D1/D2, run on both TF and poplar, give identical calls; every final table "
         "has one row per unassembled pair; all 39 used the same 1,455-genome database.", h=1.0)
    band(s, BODY_TOP + 3.9, "Scope",
         "only salterns MAGs are searched, so tiers 1–2 place reads on organisms already binned; they cannot count new "
         "ones. U = no MAG passes 80 % identity over 80 % of the read.", h=1.0)
    footer(s, "~/Documents/prFBA/unassembled_campaign/ (README, TIER3.md) · results on FM: "
              "~/Documents/unassembled_nt_lca/salterns/runs/ · summary: reassembly_2026/unassembled_gpu/")
    notes(s, "The prFBA session's GPU campaign took every read pair of the 39 salterns metagenomes and first asked "
             "whether it assembled: a pair counts as unassembled when neither mate is covered over at least 90 % of its "
             "length at at least 90 % identity by a contig of 1 kb or more from its own sample's assembly. The "
             "unassembled pairs then go through a cascade and stop at the first tier that places them on a species: "
             "first the sample's own MAGs (for a sediment, also the MAGs of its site's sediment co-assembly), then all 1,455 salterns MAGs "
             "grouped into the 585 final species. A leaf call needs the best mate at 95 % identity or more over at least "
             "80 % of its length; 80-95 % gives a genus or family call; ties go to the common ancestor; anything below "
             "80 % identity or 80 % coverage is U. Alignment runs on the GPU (warp-cooperative Smith-Waterman); the "
             f"work was split over FM ({UA['hosts']['FM']} samples), TF ({UA['hosts']['TF']}) and poplar's H100s "
             f"({UA['hosts']['poplar']}), and the last sample finished at 11:45 PM CST on 3 December. Two samples ran "
             "on two machines and gave identical calls. A third tier against public genomes is designed but not run. "
             "Because only salterns MAGs are searched, this places reads on organisms already binned; it does not "
             "discover new ones.")


def s_unasm_where(prs):
    fig_slide(
        prs, head="Most unassembled reads have no MAG hit at 80 %/80 %",
        sub="Share of all read pairs by fate, pooled per site and habitat (samples in brackets) · U = no salterns MAG "
            "hit passing 80 % identity over 80 % of the read",
        fig="F_unasm.png",
        alt="Horizontal stacked bars for ten site and habitat groups: assembled share, unassembled pairs on a MAG "
            "species, near a MAG, and with no MAG hit. U is 27 and 35 percent in R1 and R2 sediments and 70 and 75 "
            "percent in R2A and SF2 sediments",
        cards=((rr(UR["U_total"]), f"of all read pairs are U in the 12 unrestored-core samples, where the 585 species "
                f"MAGs recruit {rr(UR['mag_reads'])} of reads", TEAL),
               (rr(HS["U_total"]), f"are U in the R2A and SF2 sediments; the MAGs recruit only {rr(HS['mag_reads'])} "
                "there", AMBER_TXT),
               (f"{SUBMED} bases", f"median longest match of a U pair that touches a MAG ({rr(UA['U_subthreshold'])} of "
                f"U): little more than one 19-base seed; only {SUB50[0]} % align over ≥ 50 bases", TEAL)),
        foot="reassembly_2026/unassembled_gpu/summarize_unassembled_gpu.py → results/tiers_by_sample.tsv · CoverM "
             "recruitment: abundance_final/final585_relabund.tsv",
        text=f"Of the {UA['pairs_B']:.2f} billion read pairs, {UA['unasm_B']:.2f} billion did not assemble. In the R1 "
             f"and R2 sediments ({rr(UR['unasm'])} unassembled per sample), {rr(UR['leaf_unasm'])} of the unassembled "
             f"pairs land on a salterns MAG species at 95 % identity or more, {rr(UR['U_unasm'])} are U, and the rest "
             "get genus or family calls (80-95 %). In R2A and SF2 sediments {rr(HS['unasm'])} of pairs did not assemble and "
             f"{rr(HS['U_unasm'])} of those are U, so U is {rr(HS['U_total'])} of all pairs. U is a conservative "
             "measure of what the MAGs miss: assembled pairs also include unbinned contigs, and U plus the share of "
             f"reads CoverM recruits to the MAGs stays at or below {UA['max_U_plus_mag']:.2f} in every sample. U does "
             f"pairs either touch no MAG at all ({rr(UA['U_nohit'])}) or touch one below the gate ({rr(UA['U_subthreshold'])}); "
             "but those touches are mostly a single seed: in a random 200,000 of R2_A_D1's below-gate pairs the longest "
             f"stored match has a median of {SUBMED} bases (seeds are 19), and only {SUB50[0]} % align over 50 bases or "
             f"more ({SUB50[1]} % in SF2_A_D1). So U is, nearly all, sequence with no relative among the MAGs at the "
             "nucleotide level. The placed pairs follow the MAG "
             f"community: in the R1 and R2 sediments {UA['fam_unrestored_sed'][0][0]} lead "
             f"({UA['fam_unrestored_sed'][0][1]} % of unassembled pairs), then {UA['fam_unrestored_sed'][1][0]} and "
             f"{UA['fam_unrestored_sed'][2][0]}; in the R2 waters {UA['fam_r2_water'][0][0]} "
             f"({UA['fam_r2_water'][0][1]} %) and {UA['fam_r2_water'][1][0]} ({UA['fam_r2_water'][1][1]} %); in R2A and "
             f"SF2 sediments no family exceeds {UA['fam_r2a_sf2_sed'][0][1]} %.")


def s_lobus(prs):
    fig_slide(
        prs, head="Unassembled Methanolobus reads are already counted",
        sub="Unassembled pairs called Methanolobus against the reads CoverM maps to its MAG, per sample (39) · orange: "
            "as called; teal: after removing one (AAT)n repeat",
        fig="F_lobus.png",
        alt="Log-log scatter of unassembled Methanolobus pairs against CoverM Methanolobus pairs for 39 samples; points "
            "lie on the 1:1 line except R1_A_D1/D2, far below, and rare samples above it until a repeat is removed",
        cards=((f"{LB['full_ratio'][0]:.2f}–{LB['full_ratio'][1]:.2f}", "unassembled ÷ CoverM in R2_A, R2_B_D2, R2_C_D2 "
                "and the R1 waters: nearly every Methanolobus read there is unassembled; in R2 they land on the "
                "co-assembly MAG", TEAL),
               (f"{LB['join_in_rep']:.0f} %", f"of R2_A_D1's {LB['join_leaf']:,} unassembled Methanolobus pairs are reads "
                f"that map to the MAG at CoverM's thresholds (read-ID join; {LB['join_unasm']:.0f} % of those are "
                "unassembled)", TEAL),
               (f"{LB['repeat_pairs']:,} pairs", f"on one (AAT)n microsatellite inflated rare samples up to "
                f"{LB['raw_ratio_max']:.0f}×; without them they sit at {LB['clean_ratio_low'][0]}–"
                f"{LB['clean_ratio_low'][1]}× CoverM", AMBER_TXT)),
        foot="unassembled_gpu/methanolobus_readjoin.py, methanolobus_positions.py → results/ · CoverM: "
             "abundance_final/final585_read_count.tsv (reads ÷ 2)",
        text="CoverM maps every read to the 585 species representatives, assembled or not, so the question is whether "
             "the unassembled Methanolobus reads are extra or already counted. They are already counted. In R2_A_D1, "
             f"R2_A_D2, R2_B_D2, R2_C_D2 and the R1 waters the ratio is {LB['full_ratio'][0]:.2f}-"
             f"{LB['full_ratio'][1]:.2f}: nearly every read that maps to the Methanolobus MAG is unassembled there. In the R2 "
             "sediments these reads land, through the own tier, on the R2 co-assembly MAG (R2_sediment__concoct.bin.079, "
             "the same species as Methanolobus.1); in the R1 waters, which have no co-assembly MAGs, on the dataset "
             "tier. In R2_B_D1 and R2_C_D1 the ratio is about 0.4, so most of their Methanolobus did assemble. In "
             f"R1_A_D1/D2, where the MAG was binned, the ratio is {LB['home_ratio']:.3f}. A read-level join in R2_A_D1 "
             "(its reads mapped with minimap2 to the Methanolobus representative at CoverM's thresholds, one sample "
             f"against one genome) confirms it: {LB['join_in_rep']} % of the {LB['join_leaf']:,} GPU Methanolobus pairs "
             f"are among the {LB['join_rep_pairs']:,} pairs that map to the MAG, and {LB['join_unasm']} % of those pairs "
             "are unassembled. Where Methanolobus is nearly absent (SF2, R2A, waters) the GPU called tens to hundreds of "
             f"pairs, up to {LB['raw_ratio_max']}× CoverM. Located on the genome, they pile onto one ~120 bp (AAT)n "
             "simple-sequence repeat carried by two of the four Methanolobus MAGs; reads from any organism with such a "
             f"repeat hit it at 95 % identity. Removing those {LB['repeat_pairs']:,} of {LB['leaf_pairs']:,} pairs puts "
             f"every rare sample at {LB['clean_ratio_low'][0]}-{LB['clean_ratio_low'][1]}× CoverM, while in the abundant "
             "samples the pairs spread over nearly every 10 kb window of the genome. The same repeat class may inflate "
             "other rare taxa; masking it is for the prFBA session.")


def s_extra_methanogens(prs):
    s = blank(prs)
    background(s, PAPER)
    title(s, "The other methanogens have no MAG to land on",
          sub="12 unrestored-core samples · nucleotide placements of the unassembled pairs, next to the protein-level "
              "read survey")
    rows = (("mcrA reads ÷ Methanolobus MAG", f"{RD['methanogen']['fold_median']:.1f}× (median, read survey v2)",
             "methanogens other than Methanolobus: Methanohalophilus, Methanococcoides, Methanogenium"),
            ("Unassembled pairs ≥ 95 % to Methanolobus", f"{LB['leaf12']:,}",
             f"{LB['pooled12']:.2f}× its CoverM pairs: the same organism, already counted"),
            ("Unassembled pairs 80–95 % to Methanosarcinaceae", f"{LB['fam12']:,}",
             "far too few to hold the other methanogens; their reads most likely fall below 80 % and into U "
             "(inferred from counts)"),
            ("MPn consumers · betaine reducers", f"{LB['mpn12']:.2f}× · {LB['bet12']:.2f}× of CoverM",
             "unassembled pairs on the guild's species ÷ its CoverM pairs; same reads checked only for Methanolobus"),
            ("How to place the rest", "tier 3 or a protein search of U",
             "public Methanohalophilus and Methanococcoides genomes, or a Kaiju-style protein search"))
    table_rows(s, ("QUANTITY", "VALUE", "WHAT IT MEANS"), rows, y=BODY_TOP - 0.1, widths=(3.55, 2.9, 5.68),
               row_h=0.82, size=13.5)
    band(s, BODY_TOP + 4.45, "So",
         "the read survey's extra methanogens have no MAG, and the family-level calls are far too few to hold them; "
         "their reads are most likely in U (a count argument, not a read-ID join), where only tier 3 or a protein "
         "search can place them.", h=0.8)
    footer(s, "unassembled_gpu/results/guilds_by_sample.tsv · read survey v2 (read_markers_v2/results/) · "
              "unassembled_campaign/TIER3.md")
    notes(s, "The read survey finds about "
             f"{RD['methanogen']['fold_median']:.1f} times more mcrA (median over the 12 samples) than the Methanolobus "
             "MAG accounts for, and at the protein level classifies the excess as Methanohalophilus, Methanococcoides "
             "and the hydrogenotrophic Methanogenium. The nucleotide cascade does not appear to see them. Over the 12 "
             f"unrestored-core samples it places {LB['leaf12']:,} unassembled pairs on Methanolobus at 95 % identity or "
             f"more, {LB['pooled12']:.2f} times the Methanolobus pairs CoverM already counts, so these are the same "
             f"organism. Only {LB['fam12']:,} pairs fall at 80-95 % identity to Methanosarcinaceae; methanogens at "
             f"roughly {RD['methanogen']['fold_median'] - 1:.1f} times Methanolobus's abundance would leave tens of "
             "thousands. At genus distance "
             "(roughly 70-80 % average nucleotide identity) most of their reads fall below 80 % identity or align over "
             "less than 80 % of the read, and so most likely sit in U; the few family-level calls are most likely "
             "conserved genes. This is inferred from the counts: the survey's mcrA reads were not joined to the U reads "
             "by read ID. "
             f"For the MPn consumers and betaine reducers the unassembled pairs on their species come to {LB['mpn12']:.2f} "
             f"and {LB['bet12']:.2f} of their CoverM pairs; whether they are the same reads was checked by read ID only "
             "for Methanolobus, and these guilds span several MAGs per species, so take it as a ratio. Placing the other methanogens needs tier 3 (public "
             "Methanohalophilus and Methanococcoides genomes) or a protein-level search of the U reads, as the Kaiju "
             "pilot did.")


def s_unasm_mags(prs):
    s = blank(prs)
    background(s, PAPER)
    title(s, "What the unassembled reads mean for the salterns MAGs")
    nv = LB["novel"]
    items = (("HOLDS", "Guild abundances from the MAGs",
              "CoverM maps every read, assembled or not: the unassembled Methanolobus reads are already in its "
              f"abundance (read-ID check). For MPn consumers and betaine reducers the ratio is {LB['mpn12']:.2f} and "
              f"{LB['bet12']:.2f} of CoverM, not yet checked by read. What the MAGs miss are organisms with no MAG "
              "(slide 28).", True, MINT),
             ("HOLDS", "Co-assembly recovered what single samples lost",
              "In four of the six R2 sediment samples nearly all Methanolobus reads are unassembled, and they land on "
              "the R2 co-assembly MAG. Pooling samples rescued it; more binning of those assemblies would not have.",
              True, MINT),
             ("LIMIT", "How much of each community the MAGs describe",
              f"The 585 species MAGs recruit {rr(UR['mag_reads'])} of reads in the unrestored cores, but only "
              f"{rr(HS['mag_reads'])} in R2A and SF2 sediments, where {rr(HS['U_total'])} of read pairs have no MAG hit "
              "at 80 % identity over 80 % of the read. Models there cover a minority.", False, AMBER_TXT),
             ("NOVELTY", "The binned set is already mostly new",
              f"{nv['no_species']} of the {nv['species']} species MAGs have no GTDB species name, {nv['no_genus']} no "
              f"genus and {nv['no_family']} no family. The cascade cannot add to this: it only places reads on these "
              "MAGs.", False, TEAL))
    gap = 0.3
    cw = (W - 2 * M - gap) / 2
    ch = 2.45
    for i, (tag, head, body, dark, tagc) in enumerate(items):
        x = M + (i % 2) * (cw + gap)
        y = BODY_TOP + 0.05 + (i // 2) * (ch + gap)
        card = rect(s, x, y, cw, ch, DEEP if dark else LIGHT)
        tf = card.text_frame
        tf.margin_left = tf.margin_right = Inches(0.3)
        tf.margin_top = Inches(0.22)
        para(tf, tag, size=12, bold=True, color=tagc, first=True, space_after=4)
        para(tf, head, size=21, bold=True, color=WHITE if dark else INK, font=HEAD, space_after=6)
        para(tf, body, size=14, color=PALE_MINT if dark else MUTED, space_after=0, line=0.98)
    footer(s, "unassembled_gpu/README.md · abundance_final/final585_relabund.tsv · correlational/final585/"
              "guilds_final585.csv (GTDB names of the 585 representatives)")
    notes(s, "Four consequences for the MAG set. First, the guild abundances the attribution uses come from CoverM, "
             "which maps every read whether it assembled or not. For Methanolobus a read-ID join shows the unassembled "
             "reads are already in its abundance; for the MPn consumers and betaine reducers only the ratio is known "
             f"({LB['mpn12']:.2f} and {LB['bet12']:.2f}). What the MAGs "
             "miss are organisms that have no MAG at all, such as the other methanogens of slide 28 and the "
             "previous slide. "
             "Second, the R2 samples show what failed and what worked: four of the six R2 sediment assemblies lost nearly "
             "all their Methanolobus reads, and the co-assembly of the R2 sediments recovered it as a MAG. Third, the MAGs "
             f"describe the R1 and R2 cores reasonably ({rr(UR['mag_reads'])} of reads) but not R2A and SF2 "
             f"({rr(HS['mag_reads'])}), where most read pairs have no MAG hit passing 80 % identity over 80 % of the "
             "read; any model of those "
             f"sites is of a minority. Fourth, novelty: {nv['no_species']} of the {nv['species']} species "
             f"representatives have no GTDB species name, {nv['no_genus']} no genus and {nv['no_family']} no family; "
             "this is the novelty of what was binned, not a count of organisms in the unbinned reads, which the next "
             "slide covers.")


def s_new_organisms(prs):
    s = blank(prs)
    background(s, PAPER)
    title(s, "Steps 7–9 have run on the pilot: genomes, not yet organisms",
          sub="prFBA mag_pipeline: probabilistic genomes for MAGs, unbinned contigs, fragments and read clusters · "
              f"pilot {MG['sample']} (an R2A water), steps 1–9 done 4 Dec")
    k, sm, rd, A = MG["keep_hq"], MG["sim"], MG["reads"], FD["magp_audit"]["recruit"]
    g, s7, s8, s9 = MG["gate"], MG["s7"], MG["s8"], MG["s9"]
    mr, pool = s9["mag_ref"], MG["pool"]
    assert pool["clusters"] == len(pool["pooled"]) == 1 and pool["flagged_pooled"] == 0   # the wording below
    pc = pool["pooled"][0]
    nog = pool["mags_no_genome"]
    assert set(nog) == set(MG["abstain_hq"]), (nog, MG["abstain_hq"])   # the same 3 novel HQ MAGs (notes below)
    if pc["taxon_shared"]:   # the alignment numbers in the notes were measured for this cluster and reference only
        assert pc["name"] == "cluster.0027" and pc["refs"] == ["1899355.102"], pc
    sim_day = f"{int(sm['date'][8:10])} Dec"
    gt = MG["abstain_hq_gtdbtk"]
    assert not any(v["species"] for v in gt.values())          # GTDB-Tk R232 agrees: genus, no species
    assert A["contigs_accepted"] == g["recruited_kept"] and not s9["tier_certified"]
    nohit = s8["pairs_no_hit"] / s8["pairs"] * 100
    stage_cards(s, (("1–5", "Probabilistic MAG genomes", "references from GTDB and BV-BRC; contaminant contigs removed "
                     "until none is suspected", f"pilot: {MG['mags']} MAGs; KEEP {k[0]} → {k[1]}, HQ {k[2]} → {k[3]}"),
                    ("6", "Recruit unbinned contigs", f"{MG['unbinned']:,} unbinned contigs ({MG['unbinned_mbp']} Mbp) "
                     f"against the {rd['db_genomes']} genomes of the MAGs and their references",
                     f"{MG['recruited']} recruited, {A['contigs_accepted']} kept by the gate; {MG['gated']:,} "
                     f"({MG['gated_mbp']} Mbp) fail a gate; {MG['unclassified']:,} ({MG['unclassified_mbp']} Mbp) "
                     "no hit"),
                    ("7", "Genomes for long fragments", f"fragments above the length floor ({s7['l_e1']} bp, "
                     f"{s7['l_e2'] // 1000} kb): one genome per matched reference set",
                     f"{s7['own_genome']:,} of {s7['pool_contigs']:,} contigs → {s7['genomes']} genomes "
                     f"({s7['mbp']} Mbp)"),
                    ("8–9", "Genomes from read clusters", "the rest and the reads, clustered by top hits",
                     f"{s8['pairs'] / 1e6:.0f} M read pairs + {s8['contigs']:,} contigs → {s9['clusters']:,} "
                     f"clusters, {s9['built']:,} genomes; {nohit:.0f}\u00a0% of pairs no hit")),
                y=BODY_TOP + 0.15, h=2.55, num_size=26)
    band(s, BODY_TOP + 2.95, "Count",
         f"none yet. Under the MAG filters, 1 of the {s9['built']:,} cluster genomes passes "
         f"({pc['tier']} tier, {pc['compl']:g}\u00a0% complete, {pc['contam']:g}\u00a0% contaminated); {pool['failed']:,} "
         f"fail, {pool['not_assessable']:,} hold only reads. Pool: {pool['mags']} MAGs ({len(nog)} without a "
         f"probabilistic genome) + 1 cluster genome; step 7's {s7['genomes']} genomes are not assessed.", h=0.9)
    band(s, BODY_TOP + 4.0, "A cluster is not an organism",
         f"in the simulation {sm['sources']} genomes gave {sm['eligible']:,} genome-sized clusters "
         f"({sm['eligible_merged']:,} after merging identical ones), and {sm['c4_separated']} of {sm['c4_groups']} "
         f"groups of close relatives were kept apart. On the pilot, {mr['genomes']} of its {s9['built']:,} cluster "
         f"genomes "
         f"({mr['pairs'] / mr['pairs_built'] * 100:.0f}\u00a0% of their read pairs) are built on references of "
         f"{mr['mags']} of its own MAGs; none passes the MAG filters.", h=1.05)
    footer(s, "prFBA/mag_pipeline/runs/R2A_B_H2O.v2/: recruit/, fragments/, clusters/, pool/ (manifest.json, "
              "cluster_qc.tsv) · validation/cluster_sim")
    notes(s, "Andrew asked how many new organisms are suspected from the probabilistic genomes built from the "
             "unassembled and unbinned reads. That number does not exist yet, even though all nine steps have now run "
             "on the pilot. The pipeline turns each MAG into a synthetic probabilistic genome and cleans contaminating "
             "contigs (steps 1-5), recruits the sample's unbinned contigs and reads to the MAGs (step 6), gives "
             "fragments that are long enough their own genome (step 7), and clusters the remaining fragments and reads "
             "by their top hits into one genome per cluster (steps 8-9). "
             f"Only one sample, {MG['sample']}, has run steps 7-9 (step 9 finished on 4 December at "
             f"{int(s9['finished'][11:13]) - 12}:{s9['finished'][14:16]} PM CST). Step 6 searches a small database: "
             f"the sample's {MG['mags']} MAGs and {MG['refs']} reference and competitor genomes ({rd['db_genomes']} in "
             f"all). Of its {MG['unbinned']:,} unbinned contigs ({MG['unbinned_mbp']} Mbp), {MG['recruited']} "
             f"({MG['recruited_mbp']} Mbp) were recruited to {MG['recruited_mags']} MAGs. The recruit gate, re-applied "
             f"on 4 December at 10:54 AM CST, kept {A['contigs_accepted']} of them in the {A['bins_accepted']} MAGs that "
             f"passed and returned the {g['reverted_contigs']} contigs of the {g['mags_reverted']} reverted MAGs to the "
             f"pool. {MG['gated']:,} ({MG['gated_mbp']} Mbp) hit a genome but failed a recruitment gate "
             f"({MG['low_identity']:,} below the identity gate, {MG['decoy']:,} whose best hit is a reference that is no "
             f"MAG's own species, the rest on coverage or ambiguity), and {MG['unclassified']:,} "
             f"({MG['unclassified_mbp']} Mbp) had no reliable hit to any of the {rd['db_genomes']}. Of the sample's "
             f"{rd['unbinned']:,} unbinned read pairs (unassembled, or assembled only into unbinned contigs), "
             f"{rd['unclassified']:,} ({rd['unclassified'] / rd['unbinned'] * 100:.1f} % of unbinned pairs, "
             f"{rd['unclassified'] / rd['pairs'] * 100:.1f} % of all pairs) had none either. These are lacks of hits in "
             "a 113-genome database, not novelty counts, and the read percentage is not the same quantity as the GPU "
             "cascade's U share (different denominator and database). "
             f"Step 7 took the {s7['pool_contigs']:,} contigs left after step 6: {s7['own_genome']:,} were above the "
             f"length floor from the length study ({s7['l_e1']} bp against the reference set, {s7['l_e2']:,} bp against "
             f"GTDB) and gave {s7['genomes']} synthetic genomes ({s7['mbp']} Mbp), one per set of matched reference "
             f"genomes (fragments that select the same references share one genome, DESIGN.md 8.3); the other {s7['to_step8']:,} "
             f"({s8['contig_mbp']} Mbp) went to step 8"
             + (f" (that step 7 built {s7['genomes']} genomes and step 6 recruited {MG['recruited']} contigs is a "
                "coincidence: one counts reference sets, the other contigs; both were checked against the run files)" if s7['genomes'] == MG['recruited'] else "")
             + f". Step 8 took a uniform random {s8['pairs']:,} of the "
             f"{s8['pairs_uncredited']:,} read pairs step 6 did not credit (seed {s8['seed']}) plus those contigs and "
             f"searched them against {s8['ref_genomes']:,} reference genomes: {s8['pairs_clustered']:,} pairs and "
             f"{s8['contigs_clustered']:,} contigs were clustered, {s8['pairs_no_hit']:,} pairs ({nohit:.0f} %) and "
             f"{s8['contigs_no_hit']:,} contigs had no hit, and {s8['pairs_uninformative']:,} pairs and "
             f"{s8['contigs_uninformative']} contigs were uninformative. Step 9 ({s9['rule']}) formed "
             f"{s9['clusters']:,} clusters and built a genome for {s9['built']:,} of them ({s9['too_small']} were too "
             f"small), labelled at species level for {s9['tiers']['species']:,} and genus level for "
             f"{s9['tiers']['genus']:,}; the simulation scores gene capture, not these labels, so they are not "
             "certified. "
             f"{mr['genomes']} of the {s9['built']:,} cluster genomes, holding {mr['pairs']:,} of the "
             f"{mr['pairs_built']:,} read pairs in cluster genomes ({mr['pairs'] / mr['pairs_built'] * 100:.0f} %), are "
             f"built on a reference that step 6 uses to credit one of {mr['mags']} pilot MAGs (recruit/plan.json "
             "groups): reads of those MAGs' species or close kin that step 6 did not credit, not new organisms. The "
             "prFBA session found this in its read-flow check; clusters.tsv and fragment_clusters.parquet give the "
             "same counts here. "
             "Decision 8 (Andrew, 5 Dec) holds the cluster genomes to the MAG filters (CheckM2 completeness at least 50 "
             "and contamination below 10 with a GUNC pass; HQ at least 90 and below 5). A cluster genome has no "
             "sequence of its own, so the filters score each cluster's member contigs as one bin (prFBA cluster-pool "
             f"stage, {pool['created']}"
             + (", run from an uncommitted prFBA working tree" if pool["code_dirty"] else "") + "). "
             f"{pc['name']} passes ({pc['tier']} tier, {pc['n_contigs']} contigs, {pc['mbp']} Mbp, {pc['compl']:g} % "
             f"complete, {pc['contam']:g} % contaminated: medium quality, not HQ); {pool['failed']:,} fail, and "
             f"{pool['not_assessable']:,} have only read members and cannot be scored. Of the {mr['genomes']} on MAG "
             f"references, {pool['flagged_failed']} fail and {pool['flagged_not_assessable']} cannot be scored; none "
             f"passes. The pilot's pool is therefore {pool['mags']} KEEP MAGs ({pool['mags_hq']} HQ) plus 1 cluster "
             f"genome: genomes that pass the MAG filters, not a count of organisms. {len(nog)} of the pooled MAGs "
             f"({', '.join(nog)}) have no probabilistic genome: step 1 abstained because no reference genome is close "
             "enough, so they stay as their binned FASTAs; they are the same HQ MAGs with no GTDB genome within 83 % ANI "
             "(below). The other pooled MAGs and the cluster genome are probabilistic genomes from the same builder "
             "(Andrew confirmed on 5 Dec that unflagged cluster genomes that pass join the pool). Step 7's {s7['genomes']} fragment "
             "genomes were not assessed, and a cluster bin holds unbinned contigs whose top hits clustered, not a "
             "binned genome. "
             + (f"The flag compares reference genome IDs only: {pc['name']}'s reference ({', '.join(pc['refs'])}) "
                f"and {', '.join(f'{m} ({g})' for m, g in pc['taxon_shared'])} share NCBI taxon "
                f"{pc['refs'][0].split('.')[0]} ({pc['taxon_name']}), but it is not that MAG's species: its contigs "
                "align to the MAG at about 84 % identity over under 5 % of their length (83.9 % over 4.5 %; 84.0 % "
                "over 4.1 % against the MAG's reference), no closer than to its own reference (84.1 % over 9.3 %; "
                "minimap2 -c -x asm20, prFBA session 5 Dec 8:47 PM CST, reproduced here). A distant relative within "
                "the family is not excluded. skani cannot decide it (it reports no ANI even between the cluster and "
                "its own reference)"
                + (". Step 6 listed the cluster's reference as a decoy (an audit-panel competitor), not as one of the "
                   "MAG's references" if pc["refs_step6_decoy"] else "")
                + ". "
                if pc["taxon_shared"] else "")
             + "The read flow through all the steps is on the next slide. "
             f"The step-8 clustering rule ({sm['rule']}) was re-chosen on 3 December and passed its simulation on "
             f"4 December at 8:02 AM CST (purity {sm['purity']:.2f}, adjusted Rand index {sm['ari']:.2f}, both over the "
             "read pairs it clustered, 44 % of them). It passed the criterion as amended on 3 December, before the full "
             "run; under the criterion as first declared, the gene-capture test fails. The simulation shows why no raw "
             f"count can stand in for organisms: {sm['sources']} simulated genomes, each a species absent from the "
             f"references, gave {sm['eligible']:,} genome-sized clusters, {sm['eligible_merged']:,} after merging "
             f"clusters with identical consensus references; {sm['leading']} genomes lead them (median "
             f"{sm['per_source_median']:g} each, up to {sm['per_source_max']}), and none of {sm['c4_groups']} groups of "
             "close relatives was separated. In an exploratory check by the prFBA session, grouping the clusters by "
             "genus still gave 737 groups for 85 genera present, and by family 416 for 74. Step-7 genomes can overcount "
             "too, and steps 7-9 can rebuild organisms the MAGs already hold, because nothing compares their genomes "
             "with the MAGs. A step that collapses clusters and step-7 genomes into organisms, de-duplicates them "
             "against the MAGs and across samples, and is validated on the simulation does not exist yet. The all-samples run "
             "covers only the start of steps 1-5 so far (set-up, step 1 and the iteration-0 QC): the 21 samples whose "
             "reads are on the workstation finished it on 4 December, and the 18 R1 and SF2 samples, whose reads stay "
             "on poplar, started it on 5 December. On 6 December Andrew chose the audit rule combined:031, first for the "
             "18 and then for all 39 samples (for an equitable comparison); their pruning, audit and recruitment "
             "(steps 2-6) began that morning, in two lanes. Andrew then set one read-calling backend for all 39: the GPU "
             "(the GPU route credits about 3.6 % more read pairs than the CPU route on the pilot), so the 21 samples "
             "whose reads are on the workstation get GPU read calls too, replacing the CPU calls their lanes make, "
             "before steps 7-8. "
             "For the 18, step 6's read calls run on poplar's GPUs (on the pilot the GPU route sent no pair to a "
             "different MAG). Andrew also chose (6 December) to run step 8 on all of each sample's uncredited read "
             "pairs rather than the 2 M random subsample the pilot used (the pilot's step 8 would be re-run to match). "
             "Cluster counts grow with depth under the current rule (a reference needs 10 best hits to seed a cluster), "
             "so a depth-relative seed rule (simulated by the prFBA session) may be needed. For the 18, their 105 GB of reads "
             "are being copied from poplar to the workstation (approved 6 December) so step 8 can run there. "
             "Steps 7-9 have since run on most samples (the next two slides). The pilot's MAG-level novelty "
             f"signal: {len(gt)} high-quality MAGs of the salterns set ("
             + ", ".join(f"{m}, GTDB-Tk genus {v['genus']}" for m, v in gt.items())
             + ") have no GTDB r226 genome within 83 % ANI, so they fall outside every GTDB species; GTDB-Tk R232 "
             "also gives them no species name. Their species are among the unnamed ones counted on the previous slide."
             )


# ------------------------------------------- steps 7-9 in production (prFBA taxfold session, 15 Dec)
GREEDY_PROD = "/home/freiburger/Documents/prFBA-taxfold/mag_pipeline/analysis/cpg_pool/production"


def _greedy_prod():
    gp = json.load(open(os.path.join(GREEDY_PROD, "summary.json")))
    lm = json.load(open(os.path.join(GREEDY_PROD, "large_greedy_match.json")))
    P, t = gp["per_sample"], gp["totals"]
    done = [k for k, v in P.items() if v["clearinghouse"]["contig_calls"] and not v["clearinghouse"]["contigs_pending"]]
    calls = {}
    for k in done:
        for a, b in P[k]["clearinghouse"]["contig_calls"].items():
            calls[a] = calls.get(a, 0) + b
    rp = [(P[k]["clearinghouse"]["read_pairs"], P[k]["clearinghouse"]["read_share_pct"]) for k in P
          if P[k]["clearinghouse"]["read_pairs"]]
    nohit = sum(a for a, _ in rp)
    expl = sum(a * b / 100 for a, b in rp) / nohit * 100
    pairs = sum(P[k]["fragments"]["read_pairs"] for k in P)
    return gp, lm, P, t, done, calls, nohit, expl, pairs


def s_greedy_production(prs):
    gp, lm, P, t, done, calls, nohit, expl, pairs = _greedy_prod()
    n, o = len(P), t["outcomes"]
    pooled = o["POOLED_HQ"] + o["POOLED_MQ"]
    s = blank(prs)
    background(s, PAPER)
    title(s, f"Steps 7–9 on {n} of 39 samples: {pooled} genomes pass QC",
          sub="prFBA greedy build (G1m cover, then the genus fold) and pool QC · production chains 11–15 Dec · "
              "interim: the lane is still running")
    cw = (W - 2 * M - 3 * 0.25) / 4
    for i, (v, lab, col) in enumerate((
            (f"{t['greedy_genomes']:,}", f"greedy genomes from {t['read_pairs_in_genomes'] / 1e6:.0f} M read pairs "
                                         "and the unbinned contigs", TEAL),
            (f"{t['genomes_folding']:,}", "fold into a MAG of the same genus", TEAL),
            (f"{pooled}", f"pass the MAG filters ({o['POOLED_HQ']} high quality)", AMBER_TXT),
            (f"{expl:.1f} %", "of no-hit read pairs from a detected GTDB species (sylph)", TEAL))):
        stat(s, M + i * (cw + 0.25), BODY_TOP + 0.15, cw, v, lab, color=col, h=1.55, vsize=30, label_size=12.5)
    band(s, BODY_TOP + 2.0, "Pool",
         f"{t['pool_mags']:,} KEEP MAGs ({t['pool_mags_hq']} HQ) + {pooled} greedy genomes. "
         f"{o['NOT_ASSESSABLE']:,} greedy genomes hold only reads and cannot be scored.", h=0.8)
    band(s, BODY_TOP + 2.95, "Next",
         f"objects and taxonomy for the {lm['large_genomes']:,} genomes above 1,000 read pairs, flagged not "
         "QC-passing; every QC-passing MAG stays its own organism (Andrew, 15 Dec).", h=0.8)
    band(s, BODY_TOP + 3.9, "Closest QC-passing MAG",
         f"same species for {lm['match_any_sample']['species']['pair_share'] * 100:.0f} % of their reads; no shared "
         f"family {lm['match_any_sample']['none_labelled']['pair_share'] * 100:.0f} %; no GTDB name "
         f"{lm['match_any_sample']['none_no_gtdb_family']['pair_share'] * 100:.0f} %.", h=0.8)
    footer(s, "prFBA-taxfold mag_pipeline/analysis/cpg_pool/production/ (summary.json, greedy_qc.tsv, "
              "large_greedy_match.json)")
    sp = sorted(P[k]["iterations"] for k in P)
    notes(s, f"Steps 7-9 have now run on {n} of the 39 salterns samples through the taxfold session's production "
             "chain (cpg_prod map and hits, cpg_algos G1m greedy cover with the genus fold, then pool QC and the "
             "clearinghouse). The pipeline's own greedy stage gives byte-identical outputs on R2_C_D2; which code "
             "runs the remaining samples is Andrew's switch-over choice. "
             f"Step 8 left {pairs / 1e6:.0f} M read pairs and {sum(P[k]['fragments']['contigs'] for k in P):,} contigs "
             f"in the pools; the greedy cover built {t['greedy_genomes']:,} genomes holding "
             f"{t['read_pairs_in_genomes'] / 1e6:.1f} M read pairs. The genus fold moves {t['genomes_folding']:,} of "
             "them onto a MAG of the same GTDB genus (production folds onto every MAG with step-1 references, "
             "QC-passing or not; whether to limit it to QC-passing MAGs is open). "
             f"Each build alternates assignment and reference rounds; {t['converged']} of {n} reached an exact fixed "
             f"point (rounds {sp[0]}-{sp[-1]}), the rest stopped at the 30-round limit. A stop rule that ends the "
             "loop once a round moves under 0.1 % of the fragments (amendment 11) is verified on R2_C_D2 and waits "
             "for Andrew. "
             "Pool QC holds a greedy genome to the MAG filters (CheckM2 completeness at least 50 and contamination "
             "below 10 with a GUNC pass; HQ 90 and 5), scored on its member contigs because the genome itself is "
             f"defined by its references: {o['POOLED_MQ']} pass (all medium quality), {o['FAILED_QC']:,} fail and "
             f"{o['NOT_ASSESSABLE']:,} have only read members. The next slide shows why they fail. "
             f"The clearinghouse searched the remaining no-hit fragments: in {len(done)} samples with contig results, "
             f"{calls.get('species', 0):,} of {sum(calls.values()):,} no-hit contigs got a species call and "
             f"{calls.get('genus', 0):,} a genus call (skani against GTDB r232 and the 78,132 novel representatives); "
             f"sylph's sequence abundance, summed over the GTDB r232 species it detects, is {expl:.1f} % of {nohit / 1e6:.0f} M no-hit read pairs. A sylph "
             "database of the novel representatives is being built (15 Dec) so the reads can be searched there too. "
             f"Andrew's decision (15 Dec): build probabilistic genome objects and taxonomy only for greedy genomes "
             f"with more than 1,000 read pairs ({lm['large_genomes']:,} genomes, "
             f"{lm['large_share_of_greedy_pairs'] * 100:.0f} % of greedy read pairs), flag them as not QC-passing, "
             "and keep every QC-passing MAG unique for now. Against the 1,054 QC-passing MAGs of all 39 samples, "
             f"the closest shares a species in the same sample for "
             f"{lm['match_same_sample']['species']['pair_share'] * 100:.1f} % of their read pairs and in any sample for "
             f"{lm['match_any_sample']['species']['pair_share'] * 100:.0f} % ({len(lm['species_matches_any_sample'])} "
             f"genomes, {len({x['gtdb_species'] for x in lm['species_matches_any_sample']})} species): those are the "
             "candidates if organisms are merged later. This is a match by GTDB name (the top reference's name cut to "
             "the genome's tier, against every name known for the MAG), not by sequence; "
             f"{lm['match_any_sample']['none_no_gtdb_family']['genomes']:,} of the genomes "
             f"({lm['match_any_sample']['none_no_gtdb_family']['pair_share'] * 100:.0f} % of their read pairs) have no "
             "GTDB family on their top reference and so cannot match. The genome objects themselves are not built yet "
             "(they will be built in the pipeline's greedy stage); 'above 1,000 reads' is read as read pairs. "
             "All of this ran on CPU (minimap2 top hits, the build, CheckM2, "
             "GUNC, skani, sylph): none of these steps has a GPU path in the stack.")


def s_greedy_qc(prs):
    gp, *_ = _greedy_prod()
    t, n = gp["totals"], len(gp["per_sample"])
    o = t["outcomes"]
    fig_slide(prs, head="Greedy genomes fail on completeness, not contamination",
              sub=f"CheckM2 of every assessable greedy genome, {n} samples · dashed: KEEP cut-offs · dotted: HQ",
              fig="F_greedy_qc.png",
              alt="Histograms of CheckM2 completeness and contamination for greedy genomes, log counts, with the "
                  "KEEP cut-offs at 50 % completeness and 10 % contamination dashed",
              cards=((f"{t['completeness_ge_50']} of {t['assessable']:,}", "reach 50 % completeness "
                      f"(median {t['median_completeness']:g} %)", AMBER_TXT),
                     (f"{t['contamination_lt_10']:,}", "are below 10 % contamination", TEAL),
                     (f"{o['POOLED_HQ'] + o['POOLED_MQ']} pooled", f"pass all three filters; {o['NOT_ASSESSABLE']:,} "
                      "hold only reads", TEAL)),
              foot="prFBA-taxfold mag_pipeline/analysis/cpg_pool/greedy_qc_figure.py · production/greedy_qc.tsv",
              text=f"Every greedy genome with member contigs was scored as one bin of those contigs (CheckM2, GUNC): "
                   f"{t['assessable']:,} in {n} samples have scores, CheckM2 returned none for "
                   f"{o['FAILED_QC'] + o['POOLED_MQ'] + o['POOLED_HQ'] - t['assessable']} more (one or two short contigs "
                   f"each; they fail), and {o['NOT_ASSESSABLE']:,} more have only read members and "
                   "cannot be scored. Completeness is the barrier: the median is "
                   f"{t['median_completeness']:g} % and only {t['completeness_ge_50']} reach the KEEP cut-off of 50 %, "
                   f"while {t['contamination_lt_10']:,} are already below 10 % contamination. Of the "
                   f"{t['completeness_ge_50']} that reach 50 %, {t['keep_scores']} also pass contamination and "
                   f"{t['keep_scores_and_gunc']} also pass GUNC; those are the pooled genomes (orange markers), all "
                   "medium quality. A greedy genome's member contigs are the unbinned contigs its reads and contigs "
                   "came from, so low completeness says the sample's unbinned contigs hold little of that organism's "
                   "genome, not that the probabilistic genome to be built from its references would be incomplete. "
                   "Counts are on a log scale.")


# ------------------------------------------- the pilot's read flow (prFBA mag_pipeline; added by the prFBA session, 4 Dec)
RF_PATH = os.path.expanduser("~/Documents/prFBA/mag_pipeline/analysis/read_flow/read_flow.json")


def s_readflow(prs):
    """Sankey of the pilot's read pairs: binned, recruited (step 6), clustered (step 8) and cluster genomes
    (step 9). Numbers come from read_flow.json (prFBA/mag_pipeline/analysis/read_flow/read_flow.py compute),
    the figure from read_flow.py plot (F_readflow.png)."""
    rf = json.load(open(RF_PATH))
    T, b6, s8, s9 = rf["totals"], rf["step6"]["by_origin"], rf["step8"], rf["step9"]
    assert not s8.get("pending"), "read_flow.json predates step 8"
    N = T["pairs"]
    st = ("RECRUITED", "OTHER_SPECIES", "GENUS_FAMILY", "NO_HIT")
    s6 = {k: sum(b6[o][k] for o in b6) for k in st}
    est = {f: sum(s8["est"][o][k][f] for o in s8["est"] for k in st[1:])
           for f in ("clustered", "unclustered", "uninformative", "no_hit")}
    pc = s9["pairs_by_cluster_status"]
    built_share = pc.get("built", 0) / sum(pc.values())
    pool, sub = s8["pool"], s8["subsample"]
    mag = T["binned"] + s6["RECRUITED"]
    clu = est["clustered"] + est["unclustered"]
    gen = est["clustered"] * built_share
    p = lambda v: 100 * v / N                                                   # noqa: E731
    M_ = lambda v: f"{v / 1e6:.2f} million"                                     # noqa: E731
    c = rf.get("contigs", {})
    rs = rf["step6"]["raw_status"]
    assert sum(rs.values()) == sum(s6.values()), "step-6 raw statuses do not add up to the cross-tab"
    rev_mags = rf["step6"].get("gate_reverted_mags") or []
    rev = rf["step6"].get("recruited_pairs_in_gate_reverted_mags", 0)
    cs = s9["cluster_status"]
    cf = s8.get("contig_fates", {})
    cf_clu = sum(v for k, v in cf.items() if k.startswith("clustered"))
    clu_run = s8["sub_fate"]["clustered"] + s8["sub_fate"]["unclustered"]      # clustered in this (2 M) run
    built_run = pc.get("built", 0)                                             # pairs in this run's genomes
    mr = s9.get("mag_ref") or {}
    mr_big = ", ".join(m["mags"][0].split("__")[-1] for m in (mr.get("largest") or [])[:3] if m.get("mags"))
    no_genome = [f"{cs.get('too_small', 0):,} were too small"]
    if cs.get("abstained"):
        no_genome.append(f"{cs['abstained']:,} were too distant from any reference (below 80 % identity)")
    if cs.get("build_failed"):
        no_genome.append(f"{cs['build_failed']:,} failed to build")
    s = blank(prs)
    background(s, PAPER)
    title(s, f"The pilot's reads: {p(mag):.0f} % end in a MAG, ≈ {p(clu):.0f} % in clusters",
          sub=f"{rf['sample']} (an R2A water), {N / 1e6:.2f} million read pairs · band width ∝ read pairs · ≈: scaled "
              f"from a random {sub / 1e6:.0f} million of the {pool / 1e6:.2f} million pairs that reached step 8")
    picture(s, "F_readflow.png", M, BODY_TOP - 0.08, w=W - 2 * M,
            alt=f"Sankey diagram of {N:,} read pairs: {p(T['binned']):.1f} percent on binned contigs, "
                f"{p(T['unbinned_contig']):.1f} percent only on unbinned contigs and {p(T['unassembled']):.1f} percent "
                f"unassembled; step 6 recruits {p(s6['RECRUITED']):.1f} percent to MAGs; step 8 clusters about "
                f"{p(clu):.1f} percent and about {p(est['no_hit']):.1f} percent have no hit in "
                f"{s8['refdb_genomes']:,} reference genomes; about {p(gen):.1f} percent would fall in clusters large enough "
                f"for a genome")
    footer(s, "prFBA/mag_pipeline/analysis/read_flow/ (read_flow.py → read_flow.json) · runs/R2A_B_H2O.v2: recruit/, "
              "clusters/ · prFBA session, 4 Dec")
    notes(s, f"Every QC-passed read pair of the pilot sample {rf['sample']} ({N:,} pairs after adapter and quality "
             "trimming), followed through the prFBA mag_pipeline. "
             f"Assembly and binning: {T['binned']:,} pairs ({p(T['binned']):.1f} %) assembled (by the test below) and have a mate "
             f"aligned to a contig of the "
             f"{rf['mags']} final MAGs; {T['unbinned_contig']:,} ({p(T['unbinned_contig']):.1f} %) assembled only into "
             f"unbinned contigs; {T['unassembled']:,} ({p(T['unassembled']):.1f} %) did not assemble (the GPU campaign's "
             "test: no mate aligned over at least 90 % of its length, at 90 % identity or more, to a contig of at least "
             "1 kb). "
             f"Step 6 aligns the {T['unbinned_contig'] + T['unassembled']:,} unbinned pairs to the {rf['db_genomes']} "
             f"genomes of the MAGs and their references and credits a pair to a MAG only on a species call at "
             f"{rf['step6']['t_species']} identity: {s6['RECRUITED']:,} pairs ({p(s6['RECRUITED']):.1f} %), "
             f"{b6['unbinned_contig']['RECRUITED']:,} of them from unbinned contigs"
             + (f" and {rs['CLUSTER_CREDIT']:,} credited jointly to conspecific MAGs" if rs.get("CLUSTER_CREDIT") else "")
             + f". Not credited: {rs.get('DECOY', 0):,} pairs called at species level to a reference that credits no "
             f"MAG, {rs.get('AMBIGUOUS', 0):,} tied between species, {rs.get('LOW_IDENTITY', 0):,} called only to a "
             f"genus or family, and {s6['NO_HIT']:,} ({p(s6['NO_HIT']):.1f} %) with no reliable hit to the "
             f"{rf['db_genomes']} genomes. A read pair is counted by its own call. Contigs follow their own path"
             + (f" (step 6 recruited {c['recruited_pregate']} unbinned contigs and its QC gate kept "
                f"{c['recruited_postgate']}; step 7 gave {c['step7_own_genome']:,} contigs their own genomes, "
                f"{c['step7_genomes']} distinct ones, {c['step7_bp_own_genome'] / 1e6:.1f} Mbp; the other "
                f"{c['step7_pooled']:,} joined step 8)" if c.get("recruited_postgate") is not None else "")
             + f", and the reads on them are not moved by those calls. The {rev:,} pairs credited to the "
             f"{len(rev_mags)} MAGs whose contig recruits the gate reverted keep their read credit, because read credit "
             "never changes a MAG's sequence. "
             f"Step 8 maps the {pool:,} pairs step 6 did not credit against REFDB ({s8['refdb_genomes']:,} genomes); in "
             f"this run a uniform random {sub:,} of them (seed {s8['seed']}). A pair's top hits depend only on the pair "
             "and the references, so the subsample's shares of the three step-8 fates are applied to every pair (marked ≈): "
             f"about {p(clu):.1f} % of all pairs have an informative set of top hits and would be clustered "
             f"({clu_run:,} were clustered in this run), {p(est['uninformative']):.1f} % hit too many genomes to place "
             f"(for nearly all of them a mate reached minimap2's limit of 50 alignments, so their top hits may be "
             f"incomplete), and about "
             f"{p(est['no_hit']):.1f} % have no usable alignment in the "
             f"{s8['refdb_genomes']:,} genomes. "
             f"Step 8's k-means (rule {s9['rule']}, k = {s9['k']:,} chosen by silhouette) left {s9['n_clusters']:,} "
             f"non-empty clusters. Step 9 gave a genome to {s9['n_built']:,} of them, each with at least 20 members or "
             f"5 kb; they hold {100 * built_share:.0f} % of the clustered pairs. Of the other clusters, "
             + "; ".join(no_genome) + ". "
             "The split between clusters with and without a genome is the 2 M run's own and depends on pool depth. "
             + (f"{mr['n_clusters']} of the {s9['n_built']:,} genomes are built on a reference that already credits one "
                f"of the pilot's MAGs (the three largest clusters: {mr_big}); they hold {mr['pairs']:,} of the "
                f"{built_run:,} pairs in genomes ({100 * mr['pairs'] / built_run:.0f} %): reads of the MAGs' species or "
                "close kin that step 6 did not credit, not new organisms. " if mr.get("n_clusters") else "")
             + "These counts are the subsample's own: a deeper pool makes more and larger clusters, and in the "
             "simulation 120 organisms gave 1,913 genome-eligible clusters, so clusters are not organisms. "
             + (f"The clusters also hold {cf_clu:,} of the {s8['pool_contigs']:,} contigs step 7 pooled; "
                f"{cf.get('no_hit', 0):,} of those contigs have no hit in REFDB. " if cf else "")
             + f"Together, {p(mag):.1f} % of the pilot's read pairs end in a MAG ({M_(mag)}), about {p(gen):.1f} % "
             f"would fall in clusters large enough for a genome (an estimate; {built_run:,} pairs are in this run's "
             f"{s9['n_built']:,} genomes), and about {p(est['no_hit']):.1f} % have no alignment to the "
             f"{s8['refdb_genomes']:,} references. Some of those lie on contigs that did get a genome, because a read "
             f"pair is counted by its own call. Cluster rule calibration: {s9.get('label')}.")


# ------------------------------------------------ read routes: logic tree and Sankey (prFBA taxfold session,
# 2026-12-09). Figures and numbers come from prFBA-taxfold/mag_pipeline/analysis/read_routes/ (logic_tree.py,
# read_routes.py); this folder holds copies (F_logictree.png, F_readroutes.png, read_routes.json), so the
# deck never reads the uncommitted worktree. Either slide is skipped when its copy is missing.
RR_PATH = os.path.join(HERE, "read_routes.json")


def s_logictree(prs):
    """The decision tree a read pair and a contig follow (mag_pipeline steps 1-9, then taxfold and the
    `_c` cluster genomes). Thresholds are those in code on 2026-12-09; their sources are in the notes."""
    if not os.path.isfile(os.path.join(HERE, "F_logictree.png")):
        return
    s = blank(prs)
    background(s, PAPER)
    title(s, "Every read pair and contig takes one route")
    picture(s, "F_logictree.png", M, 1.12, w=W - 2 * M,
            alt="Decision tree. Read pairs: assembled onto a MAG contig (binned) or, else, step 6 credits a pair at "
                "identity 0.96 or more on one MAG's leaf (tier P from 0.98, tier L from 0.96); other pairs skip step 7 "
                "and go to step 8. Contigs: kept in a final MAG, else recruited in step 6, else given their own "
                "genome in step 7, else step 8. Step 8 sorts fragments into no hit, too many hits, or clustered; "
                "step 9 builds a cluster genome for clusters with 20 members or 5 kb at identity 0.80 or more; pool "
                "QC pools those whose contigs are 50 % complete and under 10 % contaminated. The rest go to taxfold, "
                "which folds a cluster onto a QC-passed MAG, else a failed-QC MAG, of the same lineage; the "
                "remainder become _c genomes when S(top) is at least 0.01 and the tier is family or finer, else "
                "stay unassigned.")
    footer(s, "prFBA-taxfold: mag_pipeline/analysis/read_routes/logic_tree.py · thresholds from code, sources in the "
              "notes · prFBA taxfold session, 9 Dec")
    notes(s, "How one read pair, or one assembled contig, moves through the mag_pipeline and the two analysis steps "
             "after it. Teal ends are MAGs, violet a MAG that failed the pool QC, orange a genome built from "
             "reference genomes, grey not placed. "
             "Read pairs. Steps 1 to 5: a pair is assembled when a mate is covered over at least 90 % of its length "
             "at 90 % identity or more by a contig of at least 1 kb (the GPU campaign's test); an assembled pair with "
             "a mapping row on a final-MAG contig is binned. Step 6 aligns the other pairs to the MAGs and their "
             "references (short-read preset, 80 % of a mate covered) and credits a pair whose best and tied hits sit "
             "on one target MAG's leaf at identity 0.96 or more: tier P from 0.98, tier L from 0.96 to 0.98 "
             "(adopted 8 Dec; recruit.py). Reads never enter step 7 (pipeline.py passes --skip-reads). "
             "Contigs. Steps 2 to 5 prune a bin's contigs that align better to a competitor, fail GUNC's taxonomy "
             "test, or are composition and coverage outliers (audit rule 'combined'), and keep a pruned version only "
             "if contamination rises by at most 1 point and completeness falls by at most 2 (up to 5 iterations). "
             "Step 6 recruits an unbinned contig on a species call (0.95) to a MAG's leaf with 50 % of it aligned, "
             "no close runner-up, no composition or coverage outlier, and only if the MAG still passes the same QC "
             "gate. Step 7 gives a leftover contig its own genome when its own reference set resolves (minimap2 "
             "map-ont below 2 kb, skani at 2 kb and above). "
             "Step 8 maps every leftover fragment against REFDB's 12,424 genomes; its top-hit set is the genomes "
             "scoring at least 0.9 × the best. No score: no hit (the clearinghouse records it against GTDB). More "
             "than 50 genomes: too many hits to place. Otherwise it is clustered. In the pilot step 8 used a random "
             "2 M of the uncredited pairs; production runs all of them (decided 6 Dec), so no scaling there. "
             "Step 9 builds a consensus genome for a cluster with 20 members or 5 kb, from up to 5 references within "
             "half the top support, when members average 0.80 identity or more to the top genome (otherwise "
             "abstained, not placed). Pool QC pools a cluster genome whose member contigs, as a bin, are at least "
             "50 % complete, under 10 % contaminated and pass GUNC (HQ at 90 % and 5 %); a reads-only cluster is "
             "not assessable. "
             "The analysis branch (not in pipeline.py yet). taxfold folds a too-small, failed-QC or not-assessable "
             "cluster onto the QC-passed MAGs whose references share its top hit's GTDB species, genus or family "
             "(no finer than the cluster's own tier); when none matches, onto a failed-QC MAG that matches "
             "(amendment 6, 8 Dec). A cluster that matches nothing, or whose top hit has no GTDB lineage, becomes a "
             "_c genome: its references are scored by the length-weighted alignment of all its reads and contigs, "
             "S = matched bases / member bases, and the genome merges up to 5 references within half the top score. "
             "It stays unassigned when S(top) is below 0.01 or its tier is below family. The 0.01 floor was set "
             "after looking at the pilot and is provisional.")


def s_readroutes(prs):
    """Sankey of the pilot's read pairs by route, the step-9 outcomes and destinations magnified at right
    (read_routes.py compute -> read_routes.json; plot -> F_readroutes.png). A preview: v2 MAGs and clusters
    with the production step-6 credit tiers."""
    if not (os.path.isfile(RR_PATH) and os.path.isfile(os.path.join(HERE, "F_readroutes.png"))):
        return
    d = json.load(open(RR_PATH))
    assert all(d["checks"].values()), f"read_routes.json checks failed: {d['checks']}"
    T, t6, s8, D, ms = d["totals"], d["step6"]["totals"], d["step8"], d["destination"], d["mag_split"]
    N = T["pairs"]
    c3, o4, cg = s8["col3"], d["step9"]["outcomes_pairs"], d["contigs"]
    p = lambda v: 100 * v / N                                                   # noqa: E731
    mp = {c: ms["binned"][c] + ms["credP"].get(c, 0) + ms["credL"].get(c, 0) for c in ("pass", "fail")}
    clu = c3["clustered"] + c3["unclustered"]
    cs = cg["clustered_by_outcome_dest"]
    c_dest = {k: sum(v for kk, v in cs.items() if kk.endswith("|" + k)) for k in
              ("fold_pass", "fold_fail", "cgenome", "unassigned", "pooled")}
    s = blank(prs)
    background(s, PAPER)
    title(s, f"The pilot's reads: {p(mp['pass']):.0f} % in QC-passed MAGs, ≈ {p(clu):.0f} % clustered",
          sub=f"Preview: v2 MAGs and clusters, production step-6 tiers · {d['sample']}, {N / 1e6:.2f} M read pairs · "
              f"≈ scaled × {s8['scale']:.2f} from step 8's random {s8['subsample'] / 1e6:.0f} M pairs")
    picture(s, "F_readroutes.png", M, BODY_TOP - 0.08, w=W - 2 * M,
            alt=f"Two-panel Sankey of {N:,} read pairs. Left: {p(T['binned']):.1f} % on binned contigs, "
                f"{p(T['unbinned_contig']):.1f} % only on unbinned contigs, {p(T['unassembled']):.1f} % unassembled; "
                f"step 6 credits {p(t6['credP']):.1f} % at tier P and {p(t6['credL']):.1f} % at tier L; in the end "
                f"{p(mp['pass']):.1f} % are in QC-passed MAGs, {p(mp['fail']):.1f} % in failed-QC MAGs, about "
                f"{p(clu):.1f} % clustered, {p(c3['uninformative']):.1f} % with too many hits and {p(c3['no_hit']):.1f} % "
                f"with no hit. Right, the clustered pairs: about {p(D['fold_pass']):.1f} % of all pairs fold onto a "
                f"QC-passed MAG, {p(D['fold_fail']):.1f} % onto a failed-QC MAG, {p(D['pooled']):.2f} % are in a "
                f"pooled cluster genome, {p(D['cgenome']):.1f} % in _c genomes and {p(D['unassigned']):.1f} % stay "
                "unassigned.")
    footer(s, "prFBA-taxfold: mag_pipeline/analysis/read_routes/ (read_routes.py → read_routes.json) · runs/R2A_B_H2O.v2, "
              "salterns_all/R2A_B_H2O.combined_031 · prFBA taxfold session, 9 Dec")
    xt = d["step6"]["crosstab"]
    notes(s, f"Every QC-passed read pair of the pilot sample {d['sample']} ({N:,} pairs), by route. This is a preview "
             "that joins two runs on the same raw read pairs: the MAGs, assembly, step 8 and step 9 are the v2 run's "
             f"({d['mags']} MAGs), and step-6 credit is the production table's (combined_031, tiers P from 0.98 and L "
             "from 0.96), the table the taxfold and _c pilots used. Production's MAG set differs from v2's, so a "
             "credited pair counts for production's MAG and its QC. A pair is counted once, by precedence: binned, "
             "then credited, then step 8. "
             f"Binned: {T['binned']:,} pairs ({p(T['binned']):.1f} %). Step 6 credits {t6['credP']:,} at tier P "
             f"({xt['credP_from']['v2_and_prod']:,} credited by both runs, {xt['credP_from']['prod_P_only']:,} by "
             f"production only, {xt['credP_from']['v2_only']:,} by v2 only) and {t6['credL']:,} at tier L. "
             f"In MAGs: {mp['pass']:,.0f} pairs ({p(mp['pass']):.1f} %) in the {ms['n_mags']['v2_pass']} QC-passed "
             f"v2 MAGs (binned {ms['binned']['pass']:,.0f}, P {ms['credP'].get('pass', 0):,}, L "
             f"{ms['credL'].get('pass', 0):,}) and {mp['fail']:,.0f} ({p(mp['fail']):.1f} %) in failed-QC MAGs "
             f"(binned {ms['binned']['fail']:,.0f}, P {ms['credP'].get('fail', 0):,}, L {ms['credL'].get('fail', 0):,}). "
             f"QC-passed means the final bin is at least 50 % complete, under 10 % contaminated and passes GUNC. "
             f"Step 8 maps the {s8['pool']:,} pairs v2 did not credit; the pilot used a random {s8['subsample']:,} "
             f"of them, so its counts are scaled by {s8['scale']:.3f} (marked ≈). Clustered: about {clu:,.0f} "
             f"({p(clu):.1f} %; the earlier read-flow slide had about 11 % because production now credits more pairs "
             f"in step 6). Too many hits: about {p(c3['uninformative']):.1f} %. No hit in REFDB's "
             f"{s8['refdb_genomes']:,} genomes: about {p(c3['no_hit']):.1f} %, by far the largest route. "
             f"Step 9 outcome of the clustered pairs' clusters: pooled MQ about {o4['POOLED_MQ']:,.0f}, failed QC "
             f"{o4['FAILED_QC']:,.0f}, not assessable (reads only) {o4['NOT_ASSESSABLE']:,.0f}, too small "
             f"{o4['too_small']:,.0f}. Destinations: folded onto a QC-passed MAG about {D['fold_pass']:,.0f} "
             f"({p(D['fold_pass']):.1f} %; {d['fold_onto_pooled_cluster_genomes']:,.0f} of them onto the pooled cluster "
             f"genome, the only non-MAG pool member), onto a failed-QC MAG "
             f"{D['fold_fail']:,.0f} ({p(D['fold_fail']):.1f} %), in a _c genome {D['cgenome']:,.0f} "
             f"({p(D['cgenome']):.1f} %), unassigned {D['unassigned']:,.0f} ({p(D['unassigned']):.1f} %: score below "
             "the 0.01 floor, or a top hit below family). "
             f"Contigs follow the same tree: of {cg['step7']['assembly_contigs']:,} contigs of at least 1 kb, "
             f"{cg['step7']['binned'] - cg['step7']['recruited_postgate']:,} are in final MAGs, step 6 recruited "
             f"{cg['step7']['recruited_postgate']:,} (its gate reverted {cg['step7']['gate_reverted']:,} more), step 7 "
             f"gave {cg['step7']['own_genome']:,} their own genomes ({cg['step7']['genomes_built']:,} distinct), and "
             f"{cg['step7']['to_step8']:,} reached step 8: {cg['step8_fates'].get('no_hit', 0):,} with no hit, "
             f"{cg['step8_fates'].get('uninformative', 0):,} with too many hits, {cg['step8_fates'].get('clustered', 0):,} "
             f"clustered; of those, {c_dest['fold_pass']:,} fold onto QC-passed MAGs, {c_dest['fold_fail']:,} onto "
             f"failed-QC MAGs, {c_dest['pooled']:,} are in the pooled cluster genome, {c_dest['cgenome']:,} in _c "
             f"genomes and {c_dest['unassigned']:,} unassigned. Contigs are not subsampled. Every column of the "
             "figure sums to the sample's pairs, and the fold, failed-QC fold and unassigned totals equal the pilots' "
             "own summaries.")


def s_magp_validation(prs):
    s = blank(prs)
    background(s, PAPER)
    V = FD["magp_validation"]
    pl, c1, ho, ln, cl, sm = V["planted"], V["checkm1"], V["holdout"], V["length"], V["cluster"], MG["sim"]
    au = FD["magp_audit"]["refine"]
    title(s, "How each mag_pipeline step is validated",
          sub="prFBA validation arms, criteria written before the full runs · the simulations use real genomes "
              "whose own species is removed from the references")
    crit = pl["criterion"]
    fmt_n = lambda x: f"{x / 1e6:g}\u00a0million" if x >= 1e6 else f"{x:,}"  # noqa: E731
    rows = (("2–5 contig audit",
             "planted contaminants: contigs of another HQ bin added at 5–30 % to real HQ MAGs "
             f"({pl['full_samples']} samples, {pl['full_chimeras']:,} chimeras), plus a clean-truth arm",
             f"best bp-recall with bp-precision ≥ {crit['pooled_min_bp_precision']:.2f} pooled and "
             f"≥ {crit['class_min_bp_precision']:.2f} per relation class",
             (f"full run, bp-precision / recall: {pl['full_default']['bp_precision']:.3f} / "
              f"{pl['full_default']['bp_recall']:.2f} for the rule in use ({pl['default_rule']}); the criterion "
              f"picks {pl['full']['rule']} ({pl['full']['bp_precision']:.2f} / {pl['full']['bp_recall']:.2f}), "
              "adopted 6 Dec for all 39"
              if pl["full_scored"] else
              f"pilot only ({pl['pilot_chimeras']} chimeras): precision {pl['pilot_default']['bp_precision']:.2f}, "
              f"recall {pl['pilot_default']['bp_recall']:.2f} for the rule in use; full run not yet scored")),
            ("4–5 QC",
             "every pruning round re-scored by CheckM2 and GUNC; CheckM1 with fixed marker sets checks "
             "the result outside the loop",
             "accept a round only if contamination rises ≤ 1 point, GUNC does not turn to fail, and completeness "
             "drops ≤ 2 points or quality does not fall",
             f"pilot: {au['flagged_kept']} removals refused; CheckM1 contamination {c1['median_d_contamination']:+.1f} "
             f"(median), {c1['better']} better and {c1['worse']} worse of {c1['n']}"),
            ("6 recruitment",
             f"{ho['frac'] * 100:.0f} % of each passing MAG's contigs held out and recruited back; each MAG "
             "removed in turn as a control",
             "descriptive: recall and precision, no pass mark",
             f"pilot: {ho['back']} of {ho['n']} back, none to a wrong MAG (recall {ho['recall_grouped']:.2f} with a "
             f"species reference, {ho['recall_noref']:.0f} without); control {ho['absent_false']} of "
             f"{ho['absent_n']:,} wrong"),
            ("7 fragment genomes",
             f"{ln['n_genomes']:,} genomes × {ln['windows']} windows per length ({ln['ladder'][0]} bp–"
             f"{ln['ladder'][1] // 1000} kb): genome from one fragment vs from its V4 16S",
             "gene-capture F1 non-inferior to V4 (95 % CI above −0.02, ≥ 20 genomes)",
             f"floor {ln['l_star_e1']} bp (minimap2), {ln['l_star_e2']:,} bp (skani); but only "
             f"{ln['e1_resolve'] * 100:.0f} % of {ln['l_star_e1']}-bp fragments resolve, vs "
             f"{ln['v4_answer'] * 100:.0f} % for V4"),
            ("8–9 read clusters",
             f"{cl['sources']} genomes over {cl['phyla']} phyla against {cl['targets']:,} references; "
             f"{fmt_n(cl['pairs'])} simulated pairs and {cl['fragments']:,} fragments",
             "gene capture vs V4; purity ≥ 0.80; ARI ≥ 0.50 (amended 3 Dec, before the run)",
             f"pass {int(sm['date'][8:10])} Dec: purity {sm['purity']:.2f}, ARI {sm['ari']:.2f} over the "
             f"{cl['clustered_pairs'] * 100:.0f} % of pairs clustered; {sm['c4_separated']} of {sm['c4_groups']} "
             "close-relative groups split"))
    table_rows(s, ("STEP", "TEST", "CRITERION", "RESULT"), rows, y=BODY_TOP - 0.1,
               widths=(1.75, 3.95, 2.95, 3.48), row_h=0.86, size=11.5, head_size=11.5)
    band(s, BODY_TOP + 4.72, "Not tested",
         "any count of organisms: no step turns clusters into organisms, and tier labels are not certified. "
         "Only the pilot has run steps 7–9.", h=0.62)
    footer(s, "~/Documents/prFBA/mag_pipeline/validation/ (planted, recruit_holdout, length_study, cluster_sim) · "
              "DESIGN.md sections 6-8 · runs/R2A_B_H2O.v2/final/REPORT.md")
    notes(s, "How the prFBA mag_pipeline checks each step, with criteria fixed in DESIGN.md before the full runs. "
             "Steps 2-5 (contig audit): a planted-contaminant benchmark. Whole contigs of another high-quality bin of "
             "the same sample are added to a real high-quality MAG at 5, 10, 20 and 30 % of its length, with a dose-0 "
             "copy of each pair so that flags on the recipient alone are not counted as errors; the audit then runs "
             "with the pipeline's own code, and every rule and parameter point is replayed on the stored evidence. "
             f"The criterion picks, among the competitive and combined rules, the one with the highest pooled bp-recall "
             f"with pooled bp-precision at least {crit['pooled_min_bp_precision']:.2f} and at least "
             f"{crit['class_min_bp_precision']:.2f} in every relation class (same genus, same family, same phylum, "
             f"different phylum) with {crit['class_min_planted_contigs']} or more planted contigs. A panel arm plants "
             "contaminants into reference genomes, with and without the donor's species among the references, as a "
             f"clean-truth check. In the pilot ({pl['pilot_chimeras']} chimeras of one sample, two "
             f"relation classes) the rule in production ({pl['default_rule']}) removed planted contigs with "
             f"bp-precision {pl['pilot_default']['bp_precision']:.2f} but recovered {pl['pilot_default']['bp_recall']:.2f} "
             "of their bp; it misses most contaminants from distant phyla, whose organism has no reference to compete. "
             + (f"The full run ({pl['full']['samples']} samples, {pl['full']['chimeras']:,} chimeras; bp-precision / "
                f"bp-recall below) was scored on 4 December in the deciding per-sample scope: the rule in production "
                f"({pl['default_rule']}, default point) reaches {pl['full_default']['bp_precision']:.3f} / "
                f"{pl['full_default']['bp_recall']:.2f}, and the criterion picks {pl['full']['rule']} "
                f"({pl['full']['grid']}: {pl['full']['bp_precision']:.3f} / {pl['full']['bp_recall']:.3f}; "
                f"{pl['full']['n_qualifying']} grid points qualify), with the same choice when the pilot sample is "
                f"left out ({pl['full_wo_pilot']['rule']}, {pl['full_wo_pilot']['bp_precision']:.3f} / "
                f"{pl['full_wo_pilot']['bp_recall']:.3f}). So the full benchmark would roughly double the contaminant "
                "bp removed at a small cost in precision. "
                + ("The benchmark chain has finished. " if pl["chain_done"] else
                   "On 4 December the chain was still running its CheckM2 gate check and panel arm, and the "
                   "prFBA session had not yet switched the production rule, so every run so far (the pilot "
                   "included) used the competitive rule. ")
                if pl["full_scored"] else
                f"The full run ({pl['full_samples']} samples, {pl['full_chimeras']:,} chimeras) was running on FM on "
                "4 December and has not been scored, so the production rule is not yet confirmed by its criterion. ")
             + "Steps "
             "4-5: every pruning round is re-scored by CheckM2 and GUNC (the same CheckM2 model on both sides) and "
             "accepted only if contamination rises by at most 1 point, GUNC does not turn from pass to fail, and "
             "completeness falls by at most 2 points or quality (completeness - 5 x contamination) does not fall. "
             "Because "
             "CheckM2 and GUNC drive the gate, their improvement is partly by construction; the independent check is "
             "CheckM1 run on both versions of each changed MAG with one fixed marker set: contamination "
             f"{c1['median_d_contamination']:+.2f} points (median), {c1['better']} better and {c1['worse']} worse of "
             f"{c1['n']} changed MAGs. Step 6 (recruitment): {ho['frac'] * 100:.0f} % of the contigs of each of the "
             f"{ho['n_mags']} passing MAGs are held out and classified as unbinned contigs: {ho['back']} of {ho['n']} "
             f"came back to their own MAG and {ho['wrong']} went to another (precision {ho['precision']:.2f}); recall "
             f"is {ho['recall_grouped']:.2f} for MAGs with a species-level reference and {ho['recall_noref']:.0f} for "
             "those without. In the control, each MAG and its references are removed in turn and all its contigs "
             f"queried: {ho['absent_false']} of {ho['absent_n']:,} were recruited to another MAG. Neither arm can show "
             "that a recruited contig is the MAG's strain rather than a relative of the same species. Step 7 (own "
             f"genomes for long fragments): {ln['n_genomes']:,} genomes, {ln['windows']} windows per length from "
             f"{ln['ladder'][0]} bp to {ln['ladder'][1] // 1000} kb, each with its own species removed from the "
             "references; a genome built from one fragment must capture genes at least as well as one built from the "
             f"organism's V4 16S. The floor is {ln['l_star_e1']} bp for minimap2 (the shortest length tested: "
             f"{ln['e1_diff']:+.3f} F1, CI lower bound {ln['e1_ci_lo']:+.3f}, {ln['common']} genomes) and "
             f"{ln['l_star_e2']:,} bp for skani. Length does not bind; resolving does: only "
             f"{ln['e1_resolve'] * 100:.0f} % of {ln['l_star_e1']}-bp fragments resolve, against "
             f"{ln['v4_answer'] * 100:.0f} % for V4, and counting unresolved fragments as failures fragments are "
             f"below V4 ({ln['e1_pop_diff']:+.2f}). A read arm found 2 x 150 read pairs non-inferior too "
             f"({ln['read_diff']:+.3f}, CI lower bound {ln['read_ci_lo']:+.3f}) when they resolve "
             f"({ln['read_resolve'] * 100:.0f} % do). Steps 8-9 (clusters): {cl['sources']} real genomes over "
             f"{cl['phyla']} phyla, each with its own species removed from {cl['targets']:,} references, give "
             f"{cl['pairs']:,} simulated read pairs and {cl['fragments']:,} fragments. Criteria: gene capture against "
             f"V4 in the {cl['c1_related']} genomes that keep a relative ({cl['c1']:+.3f}, CI lower bound "
             f"{cl['c1_lo']:+.3f}, {cl['c1_n']} genomes; not like for like, because V4's exclusion removes most of "
             f"those relatives, and over all genomes with non-answers scored 0 it is {cl['c1_pop_all']:+.3f}), purity "
             f"{sm['purity']:.2f} (at least 0.80) and adjusted Rand index {sm['ari']:.2f} (at least 0.50), both over "
             f"the {cl['clustered_pairs'] * 100:.0f} % of pairs that were clustered. It passed on "
             f"{int(sm['date'][8:10])} December under the criterion as amended on 3 December, before the run; under "
             "the criterion as first written the gene-capture test fails. Close relatives were not split "
             f"({sm['c4_separated']} of {sm['c4_groups']} groups; reported, not gating). Not tested anywhere: a count "
             "of organisms (no step collapses clusters and fragment genomes into organisms), the tier labels (not "
             "certified), and any real sample other than the pilot R2A_B_H2O.")


# ------------------------------------------- decision 1: the refine rule (prFBA mag_pipeline; added by the prFBA session, 5 Dec)
D1_PATH = os.path.expanduser("~/Documents/prFBA/mag_pipeline/analysis/decision1/decision1.json")
D1_FIG = "F_decision1_planted.png"   # copied from prFBA/mag_pipeline/analysis/decision1/ (decision1.py plot)


def _d1():
    d = json.load(open(D1_PATH))
    assert d["criterion"]["chosen"] == "combined:031", d["criterion"]["chosen"]
    assert d["pilot"]["competitive"]["rule"] == "competitive" and d["pilot"]["combined"]["rule"] == "combined"
    assert not d["pilot"]["combined"]["params"], "the pilot's combined run was expected at default parameters (019)"
    return d


def _recolor(s, x, colors, *, y_min, bold=True):
    """Recolour the table cells (below y_min inches, i.e. not the header) whose text box starts at x inches (+ the
    0.15 in pad): {text: RGBColor}, or one colour."""
    for sh in s.shapes:
        if (not sh.has_text_frame or abs(sh.left / 914400 - (x + 0.15)) > 0.01
                or sh.top / 914400 < y_min):
            continue
        for para_ in sh.text_frame.paragraphs:
            for run in para_.runs:
                c = colors.get(run.text) if isinstance(colors, dict) else colors
                if c is not None:
                    run.font.color.rgb = c
                    run.font.bold = bold


def _rule_card(s, x, y, w, h, color, name, stance, lines):
    card = rect(s, x, y, w, h, WHITE, line=RGBColor(0xCF, 0xE0, 0xE1))
    bar = rect(s, x, y, w, 0.12, color, shape=MSO_SHAPE.RECTANGLE)
    tf = card.text_frame
    tf.margin_left = tf.margin_right = Inches(0.28)
    tf.margin_top = Inches(0.3)
    para(tf, name, size=22, bold=True, color=color, font=HEAD, first=True, space_after=4)
    para(tf, stance, size=17, bold=True, color=INK, space_after=12)
    for head, text in lines:
        p = para(tf, head + "  ", size=13.5, bold=True, color=MUTED, space_after=10, line=1.0)
        r = p.add_run()
        r.text = text
        r.font.size, r.font.name, r.font.color.rgb = Pt(15), BODY, INK
    return bar


def s_decision1_rules(prs):
    """Decision 1, slide 1: the two rules and the logic behind each."""
    d = _d1()
    c = d["criterion"]
    s = blank(prs)
    background(s, PAPER)
    title(s, "Decision 1: which rule prunes contigs from the MAGs?",
          sub="mag_pipeline steps 2–5 · the rule decides when a binned contig is called a contaminant and removed")
    cw = (W - 2 * M - 0.35) / 2
    y, h = BODY_TOP + 0.1, 3.75
    _rule_card(s, M, y, cw, h, TEAL, "competitive  ·  the default so far",
               "No better explanation, no removal",
               (("Removes", "a contig only when another organism's reference aligns to ≥ 30 % of it and beats the "
                            "MAG's own reference"),
                ("Catches", "contaminants whose species, or a close relative, is in the references"),
                ("Misses", "contaminants with no relative in the references: nothing competes for them")))
    _rule_card(s, M + cw + 0.35, y, cw, h, AMBER, "combined:031  ·  chosen 6 Dec",
               "Novel contaminants leave traces too",
               (("Removes", "what competitive removes, plus contigs that do not align to the MAG's reference and "
                            "either belong to another clade by GUNC or sit ≥ 3 SD off the MAG in composition and depth"),
                ("Catches", "contaminants with no reference, by taxonomy or composition"),
                ("Risks", "noisier signals; GUNC both drives the taxonomy removals and judges the result")))
    band(s, BODY_TOP + 4.07, "Chosen in advance",
         f"the rule with the highest bp-recall at bp-precision ≥ {c['pooled_min_bp_precision']:.2f} pooled and "
         f"≥ {c['class_min_bp_precision']:.2f} in every relation class → {c['chosen']}. "
         "Andrew chose it on 6 Dec for all 39 samples, for an equitable comparison.", h=0.8)
    footer(s, "prFBA/mag_pipeline/DESIGN.md 4.4 · validation/planted/ · analysis/decision1/ · prFBA session, 5 Dec")
    notes(s, "Steps 2-5 of the mag_pipeline audit every binned contig against the MAG's own reference genome and "
             "against competitor references: other MAGs' references and the genomes in the MAG's skani hit list. "
             "The rule decides which flagged contigs are removed. Competitive, in production: REMOVE_COMPETITOR when "
             "a competitor aligns over at least 30 % of the contig and, if the contig also aligns to its own reference "
             "(at least 10 % of it), the competitor's identity is at least 0.03 higher and its matched bases at least "
             "10 % of the contig more; a contig with no own alignment is removed if the competitor is outside the "
             "anchor's family or its identity is within 0.02 of the MAG's median own identity; abstained MAGs need "
             "identity at least 0.95 over half the contig. Combined is competitive plus two channels that need no "
             "reference for the contaminant. REMOVE_TAXONOMY: the MAG fails GUNC, the MAG's own clade holds at most a "
             "third of its genes, the contig's own plurality clade differs and holds at least half of its genes, and "
             "the contig does not align to the MAG's reference (under 10 %). REMOVE_COMP_COV: tetranucleotide z at "
             "least 3 and coverage z or coverage-profile z at least 3, contig at least 2.5 kb, no own alignment. Both "
             "rules share the overrides: a same-species competitor keeps the contig (KEEP_AMBIGUOUS); a contig "
             "aligned over half its length at near-best identity to its own reference is kept (KEEP_OWN); removals "
             "are capped at 25 % of a MAG per round; and if flagged contigs reach half of a MAG nothing is removed "
             "and the MAG is frozen as IDENTITY_CONFLICT (its reference probably describes the contaminant). The "
             "logic of competitive is that a removal needs positive evidence that the contig belongs to someone else, "
             "so its errors are misses. The logic of combined is that a contaminant from an unsequenced organism has "
             "no reference to compete, but still differs from the MAG in gene taxonomy, tetranucleotide composition "
             "and read depth, so these signals recover what competitive cannot see, at the price of signals that "
             "also fire on genuine but atypical sequence (genomic islands, phage, plasmids). The planted benchmark's "
             f"criterion was fixed before the full run: among the competitive and combined grid points, the highest "
             f"pooled bp-recall with pooled bp-precision at least {c['pooled_min_bp_precision']:.2f} and at least "
             f"{c['class_min_bp_precision']:.2f} in every relation class with {c['class_min_planted_contigs']} or more "
             f"planted contigs. {c['n_qualifying']} grid points qualify; it picks {c['chosen']}. Production still "
             "runs competitive:003, the default, until Andrew decides (REPORT_2026-12-03, decision 1).")


def s_decision1_planted(prs):
    """Decision 1, slide 2: the planted benchmark, rule effect vs tuning effect, arms kept apart."""
    d = _d1()
    r, p = d["real"], d["panel"]
    c3, c6, b19, b31 = (r[g] for g in ("competitive:003", "competitive:006", "combined:019", "combined:031"))
    P = lambda g, k: p[g][k]                                                          # noqa: E731
    ea = "exclude.donor_absent"
    # equal-parameter pairs: the rule changes recall; false removals on clean genomes follow the parameters
    for k in ("all", ea, "exclude.donor_present", "include.donor_absent", "include.donor_present"):
        assert P("competitive:003", k)["dose0_fp"] == P("combined:019", k)["dose0_fp"], k
        assert P("competitive:006", k)["dose0_fp"] == P("combined:031", k)["dose0_fp"], k
    d0_def, d0_tun = P("competitive:003", "all")["dose0_fp"], P("combined:031", "all")["dose0_fp"]
    d0_units = P("combined:031", "all")["dose0_units"]
    rec_bp = d["real_recipient_bp"]
    s = blank(prs)
    background(s, PAPER)
    title(s, f"Planted contaminants: combined finds {b31['bp_recall'] / c3['bp_recall']:.1f}× as much",
          sub=f"at bp-precision {b31['bp_precision']:.3f} against {c3['bp_precision']:.3f} on real chimeras · three "
              "tests, kept apart · open: default parameters, filled: tuned")
    picture(s, D1_FIG, M, BODY_TOP - 0.1, w=W - 2 * M,
            alt=(f"Three scatter panels of bp-precision against bp-recall. Real chimeras: competitive "
                 f"{c3['bp_precision']:.3f} precision, {c3['bp_recall']:.3f} recall (tuned {c6['bp_precision']:.3f}, "
                 f"{c6['bp_recall']:.3f}); combined {b19['bp_precision']:.3f}, {b19['bp_recall']:.3f} (tuned "
                 f"{b31['bp_precision']:.3f}, {b31['bp_recall']:.3f}). Clean panel, all regimes: competitive "
                 f"{P('competitive:003', 'all')['bp_precision']:.3f}, {P('competitive:003', 'all')['bp_recall']:.3f}; "
                 f"combined tuned {P('combined:031', 'all')['bp_precision']:.3f}, "
                 f"{P('combined:031', 'all')['bp_recall']:.3f}. Clean panel with neither species in the references: "
                 f"competitive {P('competitive:003', ea)['bp_precision']:.3f}, {P('competitive:003', ea)['bp_recall']:.3f}; "
                 f"combined tuned {P('combined:031', ea)['bp_precision']:.3f}, {P('combined:031', ea)['bp_recall']:.3f}."))
    band(s, BODY_TOP + 4.45,
         "Rule vs tuning",
         f"changing the rule moves recall ({c3['bp_recall']:.2f} → {b19['bp_recall']:.2f} on real chimeras; "
         f"{P('competitive:003', ea)['bp_recall']:.2f} → {P('combined:019', ea)['bp_recall']:.2f} with no reference). "
         f"False removals from clean genomes follow the parameters, not the rule: {d0_def} contigs at default "
         f"parameters, {d0_tun} tuned, under either rule.", h=0.78)
    footer(s, "prFBA/mag_pipeline/validation/planted/work/panel/run/beside/ (pooled.tsv, criterion.json) · "
              "analysis/decision1/decision1.py · prFBA session, 5 Dec")
    notes(s, "The planted-contaminant benchmark, three ways. Points are grid points of the rules: competitive:003 and "
             "combined:019 are the defaults; combined:031 is the criterion's pick; competitive:006 carries "
             "combined:031's competitive-branch parameters (matched-bases margin 0.2 instead of 0.1, no-own-alignment "
             "slack 0.05 instead of 0.02), so the grey arrows change only the rule. "
             f"Real chimeras (left): whole contigs of another high-quality bin of the same sample added at 5-30 % to "
             f"real high-quality MAGs, {len(d['criterion']['samples'])} samples, {c3['n_chimeras']:,} dosed MAGs (dose > 0), "
             "scored by bp with the recipient's own dose-0 removals excluded. Competitive:003 removes "
             f"{c3['bp_recall']:.3f} of the planted bp at precision {c3['bp_precision']:.3f}; combined:019 "
             f"{b19['bp_recall']:.3f} at {b19['bp_precision']:.3f}; combined:031 {b31['bp_recall']:.3f} at "
             f"{b31['bp_precision']:.3f}. In bp: combined:031 removes {b31['tp_bp'] / 1e6:.0f} Mbp of contaminant against "
             f"{c3['tp_bp'] / 1e6:.0f} Mbp, and {b31['fp_bp'] / 1e6:.1f} Mbp of genuine sequence against "
             f"{c3['fp_bp'] / 1e6:.1f} Mbp, out of {rec_bp / 1e9:.1f} Gbp of recipient sequence "
             f"({100 * b31['fp_bp'] / rec_bp:.2f} % against {100 * c3['fp_bp'] / rec_bp:.2f} %). No competitive grid point "
             f"exceeds bp-recall {d['best_competitive_recall']:.3f} ({d['n_competitive_points']} points), so tuning "
             "cannot close the recall gap. "
             "Clean panel (middle and right): contaminants planted into GTDB species-representative genomes, so every "
             "source contig is known to be genuine; four regimes cross whether the source's own species and the "
             f"donor's species are in the references ({d['panel_n_units']:,} units). The right panel is the regime with "
             "neither in the references, the situation of a novel organism with a novel contaminant: competitive:003 "
             f"{P('competitive:003', ea)['bp_recall']:.3f} recall at {P('competitive:003', ea)['bp_precision']:.3f} "
             f"precision, competitive:006 {P('competitive:006', ea)['bp_recall']:.3f} at "
             f"{P('competitive:006', ea)['bp_precision']:.3f}, combined:019 {P('combined:019', ea)['bp_recall']:.3f} at "
             f"{P('combined:019', ea)['bp_precision']:.3f}, combined:031 {P('combined:031', ea)['bp_recall']:.3f} at "
             f"{P('combined:031', ea)['bp_precision']:.3f}. With the donor's species absent but the source's present, "
             f"competitive recovers {P('competitive:003', 'include.donor_absent')['bp_recall']:.3f} and combined "
             f"{P('combined:031', 'include.donor_absent')['bp_recall']:.3f}, both at precision 1.0. The panel has no "
             "read depths, so the composition-and-coverage channel cannot fire there: combined's panel gain is the "
             "taxonomy channel alone. On the panel's uncontaminated (dose-0) genomes, audited once per class and "
             f"regime ({d0_units} audits), false removals are {d0_def} contigs "
             f"({P('competitive:003', 'all')['dose0_fp_bp'] / 1e6:.2f} Mbp) for both rules at default parameters and "
             f"{d0_tun} ({P('combined:031', 'all')['dose0_fp_bp'] / 1e6:.2f} Mbp) for both when tuned: the reduction is the "
             "tuning, and the added channels removed nothing from clean genomes. "
             f"A third arm, the QC gate, is rule-independent: given a perfect removal it accepted {d['gate']['accepted']} "
             f"of {d['gate']['n']}; the 13 refusals were completeness drops where the planted contigs carried marker genes.")


def s_decision1_pilot(prs):
    """Decision 1, slide 3: the pilot sample under each rule (one sample, CheckM/GUNC as the judge)."""
    d = _d1()
    a, b = d["pilot"]["competitive"], d["pilot"]["combined"]
    ca, cb = a["checkm1_fixed"], b["checkm1_fixed"]
    g = d["keep_gained_only_under_combined"]
    gn = [x["mag"].split(".", 1)[1] for x in g]
    assert all("GUNC fail -> pass" in x["why"] for x in g), g
    b55a, b55b = a["mags"]["maxbin2.Bin.055"], b["mags"]["maxbin2.Bin.055"]
    assert b55b["status"] == "IDENTITY_CONFLICT" and b55b["bp_removed"] == 0, b55b
    b5 = b["mags"]["maxbin2.Bin.005"]
    assert "Bin.005" in gn and b5["keep_f"] == 1 and b5["c2_comp_f"] < 50, b5
    s = blank(prs)
    background(s, PAPER)
    title(s, "The pilot sample: competitive cleaned more",
          sub="R2A_B_H2O run end to end under each rule (combined at its default parameters, 019) · one sample, judged "
              "by CheckM and GUNC, not by truth")
    rows = (("MAGs passing (KEEP) · HQ", f"{a['keep']} · HQ {a['hq']}", f"{b['keep']} · HQ {b['hq']}",
             f"combined's {len(g)} extra passes ({', '.join(gn)}) all came from GUNC turning fail → pass, the tool its "
             "taxonomy channel acts on"),
            ("CheckM1, fixed markers: contamination change (median)",
             f"{ca['median_d_contamination']:+.2f} · {ca['better']} better, {ca['worse']} worse of {ca['n']}",
             f"{cb['median_d_contamination']:+.2f} · {cb['better']} better, {cb['worse']} worse of {cb['n']}",
             "the check outside the loop: same markers before and after"),
            ("Bin.055 (contamination 12.8 %)",
             f"{b55a['bp_removed'] / 1e6:.2f} Mbp removed → {b55a['c2_cont_f']:.1f} %",
             "untouched",
             "combined flagged ≥ half of it, so the majority guard froze it"),
            ("Step 6: held-out contigs recruited back",
             f"{a['holdout']['back']} of {a['holdout']['n']}, {a['holdout']['wrong']} wrong",
             f"{b['holdout']['back']} of {b['holdout']['n']}, {b['holdout']['wrong']} wrong", "equal"),
            ("Step 6: leave-MAG-out control, sent to another MAG",
             f"{a['absent']['false']} of {a['absent']['n']:,}", f"{b['absent']['false']} of {b['absent']['n']:,}",
             "2 contigs, 3 kb: small"))
    table_rows(s, ("MEASURE", "COMPETITIVE:003", "COMBINED:019", "READING"), rows, y=BODY_TOP - 0.05,
               widths=(3.35, 2.45, 2.45, 3.88), row_h=0.78, size=12.5, head_size=12)
    _recolor(s, M + 3.35, INK, y_min=BODY_TOP + 0.3, bold=False)                 # competitive column in ink
    _recolor(s, M + 3.35 + 2.45 + 2.45, MUTED, y_min=BODY_TOP + 0.3, bold=False)  # the reading column secondary
    band(s, BODY_TOP + 4.45, "Caveat",
         "one sample. The combined run used default parameters, not 031, and the planted benchmark is the only test "
         "with known truth.", h=0.7)
    footer(s, "prFBA/mag_pipeline/runs/R2A_B_H2O.v2 and .v2.combined · runs/COMPARE_prefix_vs_v2.md · "
              "validation/recruit_holdout/work/prod_gate_2026-12-04/ · prFBA session, 5 Dec")
    notes(s, "The pilot sample R2A_B_H2O was refined (steps 2-5) under both rules with the same code and inputs: "
             f"{a['run']} (competitive:003) and {b['run']} (combined at its default parameters, combined:019; "
             "combined:031 was never run on a real sample). "
             f"MAGs passing the medium-quality filter (CheckM2 completeness at least 50, contamination under 10, GUNC "
             f"pass): {a['keep']} under competitive and {b['keep']} under combined; high quality {a['hq']} and {b['hq']}. "
             f"The {len(g)} MAGs that pass only under combined ({', '.join(gn)}) all passed because GUNC turned from "
             "fail to pass after combined removed contigs, and combined's taxonomy channel removes exactly the contigs "
             "GUNC assigns to a minority clade, so the flip is partly by construction. "
             f"Bin.005 also passed only because CheckM2 switched from its specific to its general model "
             f"(specific-model completeness {b5['c2_comp_0']:.1f} → {b5['c2_comp_f']:.1f} %, general model 51.4 %; "
             "iteration QC tables of the .v2.combined run). "
             "Read the other way, these MAGs did lose the contigs GUNC called foreign, which is what combined is for. "
             "The independent check is CheckM1 with one fixed marker set on both versions of each changed MAG, "
             f"outside the QC gate: contamination fell by a median {abs(ca['median_d_contamination']):.2f} points under "
             f"competitive ({ca['better']} MAGs better by 2 points or more, {ca['worse']} worse, of {ca['n']}) and "
             f"{abs(cb['median_d_contamination']):.2f} under combined ({cb['better']} better, {cb['worse']} worse, of "
             f"{cb['n']}). Bin.055 (CheckM2 contamination {b55a['c2_cont_0']:.1f} %): competitive removed "
             f"{b55a['bp_removed'] / 1e6:.2f} Mbp and brought it to {b55a['c2_cont_f']:.1f} % (completeness "
             f"{b55a['c2_comp_0']:.1f} → {b55a['c2_comp_f']:.1f} %, still below the filter); combined flagged at least "
             "half of its sequence, so the majority guard removed nothing and froze it as IDENTITY_CONFLICT. "
             f"Step 6, held-out test: 10 % of each passing MAG's contigs were withheld and recruited again: "
             f"{a['holdout']['back']} of {a['holdout']['n']} came back under competitive ({a['holdout']['n_eligible']} "
             f"MAGs) and {b['holdout']['back']} of {b['holdout']['n']} under combined ({b['holdout']['n_eligible']} MAGs), "
             "none to a wrong MAG. Leave-MAG-out control (each MAG and its references removed in turn, its contigs "
             f"recruited): {a['absent']['false']} of {a['absent']['n']:,} contigs went to another MAG under competitive, "
             f"{b['absent']['false']} of {b['absent']['n']:,} (3,051 bp, maxbin2.Bin.072_sub to metabat2.bin.045) under "
             "combined. All of this is one sample, judged by CheckM and GUNC rather than known truth.")


def s_decision1_scorecard(prs):
    """Decision 1, slide 4: which result supports which side, and the options."""
    d = _d1()
    r, p = d["real"], d["panel"]
    c3, b31 = r["competitive:003"], r["combined:031"]
    ea = "exclude.donor_absent"
    pa, pb = d["pilot"]["competitive"], d["pilot"]["combined"]
    s = blank(prs)
    background(s, PAPER)
    title(s, "Which results support which side",
          sub="numbers are competitive vs combined: competitive:003 (the default so far) vs combined:031 (chosen "
              "6 Dec); the pilot ran combined:019")
    C, B, N = "competitive", "combined", "neither"
    rows = (("Real chimeras: recall", B, f"{c3['bp_recall']:.2f} vs {b31['bp_recall']:.2f}; no competitive "
                                         f"setting exceeds {d['best_competitive_recall']:.2f}"),
            ("Real chimeras: precision", C, f"{c3['bp_precision']:.3f} vs {b31['bp_precision']:.3f}: genuine sequence "
                                            f"lost {100 * c3['fp_bp'] / d['real_recipient_bp']:.2f} % vs "
                                            f"{100 * b31['fp_bp'] / d['real_recipient_bp']:.2f} %"),
            ("Clean panel, neither species referenced", B,
             f"recall {p['competitive:003'][ea]['bp_recall']:.2f} vs {p['combined:031'][ea]['bp_recall']:.2f}; precision "
             f"{p['competitive:003'][ea]['bp_precision']:.2f} vs {p['combined:031'][ea]['bp_precision']:.2f}"),
            ("Clean genomes, false removals", N, "equal under both rules at equal parameters; tuning lowers them"),
            ("QC gate arm", N, f"rule-independent: {d['gate']['accepted']} of {d['gate']['n']} perfect removals accepted"),
            ("Pilot: CheckM1 fixed markers", C, f"{pa['checkm1_fixed']['median_d_contamination']:+.2f} vs "
                                                f"{pb['checkm1_fixed']['median_d_contamination']:+.2f} (combined:019): median "
                                                "change in contamination"),
            ("Pilot: MAGs passing", "disputed", f"{pa['keep']} vs {pb['keep']} (combined:019), but each extra pass is a "
                                                "GUNC flip"),
            ("Pilot: Bin.055, leave-MAG-out", C, f"cleaned vs frozen; {pa['absent']['false']} vs "
                                                 f"{pb['absent']['false']} misrecruited contigs (combined:019)"),
            ("Read-depth channel", "untested", "no depths in the panel; only real chimeras and the pilot use it"))
    table_rows(s, ("EVIDENCE", "SUPPORTS", "WHY"), rows, y=BODY_TOP - 0.1,
               widths=(3.6, 1.7, 6.83), row_h=0.44, size=12, head_size=11.5)
    _recolor(s, M + 3.6, {C: TEAL, B: AMBER_TXT, N: MUTED, "disputed": INK, "untested": INK}, y_min=BODY_TOP + 0.2)
    band(s, BODY_TOP + 4.3, "Chosen",
         "combined:031, by Andrew on 6 Dec, for all 39 samples (for an equitable comparison). "
         "No real sample has run 031 yet: the pilot rows above are combined:019. The other options were "
         "competitive:003 and competitive:006.", h=0.85)
    footer(s, "prFBA/mag_pipeline/analysis/decision1/decision1.json · REPORT_2026-12-03.md, decision 1 · prFBA session, 5 Dec")
    notes(s, "A scorecard of the evidence. For combined: on real chimeras it removes "
             f"{b31['bp_recall']:.3f} of the planted sequence against {c3['bp_recall']:.3f}, and no competitive grid point "
             f"reaches more than {d['best_competitive_recall']:.3f}, so the gap is the rule, not its parameters; on the "
             "clean panel with neither the source's nor the donor's species in the references (a novel organism with a "
             f"novel contaminant) it recovers {p['combined:031'][ea]['bp_recall']:.3f} against "
             f"{p['competitive:003'][ea]['bp_recall']:.3f}, at higher precision ({p['combined:031'][ea]['bp_precision']:.3f} "
             f"against {p['competitive:003'][ea]['bp_precision']:.3f}). For competitive: on real chimeras it is more "
             f"precise ({c3['bp_precision']:.3f} against {b31['bp_precision']:.3f}), losing "
             f"{c3['fp_bp'] / 1e6:.1f} Mbp of genuine sequence against {b31['fp_bp'] / 1e6:.1f} Mbp; on the pilot "
             "sample the fixed-marker CheckM1 check, the one measure outside the QC loop, improved more under "
             f"competitive ({pa['checkm1_fixed']['median_d_contamination']:+.2f} against "
             f"{pb['checkm1_fixed']['median_d_contamination']:+.2f} median contamination), Bin.055 was cleaned rather than "
             f"frozen, and its leave-MAG-out control sent {pa['absent']['false']} contigs to another MAG against "
             f"{pb['absent']['false']}. Neither: false removals from uncontaminated genomes are identical for the two "
             "rules at equal parameters, so the lower count for combined:031 is its tuning, and the same tuning is "
             "available to competitive as competitive:006 (real chimeras "
             f"{r['competitive:006']['bp_precision']:.3f} precision, {r['competitive:006']['bp_recall']:.3f} recall); the "
             "QC gate arm does not depend on the rule. Disputed: combined passes more pilot MAGs, but each extra pass "
             "came from GUNC turning to pass after combined removed what GUNC itself called foreign, so it is partly by "
             "construction. Untested: the composition-and-coverage channel cannot fire on the panel (no read depths), so "
             "only the real chimeras, whose truth excludes the recipient's own dose-0 removals, and the pilot exercise "
             "it. The options were: keep competitive:003 (the default); competitive:006 (the tuning without the "
             "added channels; scored on the benchmark only); combined:031 (the pre-declared criterion's pick). Andrew "
             "chose combined:031 on 6 December at about 9:20 AM CST for the 18 R1 and SF2 samples, and at about 10 AM "
             "for all 39 (\"for equitable comparison\"), the pilot sample included; their refine phase started that "
             "morning from iteration 0. The pilot rows compare competitive:003 with "
             "combined:019 (default parameters); no real sample had run combined:031 when this slide was made.")


def s_audit_impact(prs):
    s = blank(prs)
    background(s, PAPER)
    A = FD["magp_audit"]
    rf, rc, sl, rs = A["refine"], A["recruit"], A["salterns"], A["rescued"]
    mv = A["moved"]
    b15, b17 = mv["maxbin2.Bin.015"], mv["maxbin2.Bin.017"]
    ani = sorted(r["nearest_salterns"]["ani"] for r in rs)
    dirty = A["still_contaminated_ge10"]
    assert not any(r["new_species"] for r in rs) and set(mv) == {"maxbin2.Bin.015", "maxbin2.Bin.017"}
    title(s, "Contig audit on the pilot: the salterns MAGs change little",
          sub=f"prFBA mag_pipeline steps 1–6 on {MG['sample']}'s {rf['bins']} DAS Tool bins, {sl['n']} of them in the "
              "salterns set · CheckM2 and GUNC before and after each step")
    rows = (("Contig audit (steps 1–5)",
             f"{rf['contigs_removed']:,} contigs ({rf['bp_removed'] / 1e6:.2f} Mbp) removed from {rf['bins_changed']} "
             f"of {rf['bins']} bins",
             f"{rf['reasons']['no_own_alignment']:,} aligned not to the bin's own reference but to another genome; "
             f"{rf['reasons']['beats_own']} matched another better; {rf['flagged_kept']} more flagged, kept by the gate"),
            (f"The {rf['bins_changed']} audited bins",
             f"contamination {rf['median_d_contamination']:+.2f}, completeness {rf['median_d_completeness']:+.2f} "
             "(median points)",
             f"{rf['n_completeness_drop_gt2']} lost more than 2 points of completeness; worst "
             f"{rf['worst_completeness'][2].split('.', 1)[1]}, {rf['worst_completeness'][0]:.1f} → "
             f"{rf['worst_completeness'][1]:.1f} %"),
            ("Recruitment (step 6)",
             f"{rc['contigs_offered']} unbinned contigs ({rc['bp_offered'] / 1e6:.1f} Mbp) offered to "
             f"{rc['bins_offered']} bins; {rc['contigs_accepted']} ({rc['bp_accepted'] / 1e6:.1f} Mbp) kept in "
             f"{rc['bins_accepted']}",
             f"{rc['bins_reverted']} bins reverted: their contamination would have risen "
             f"{rc['reverted_d_contamination'][0]:.2f}–{rc['reverted_d_contamination'][-1]:.2f} points"),
            (f"The {sl['n']} bins in the salterns set",
             f"{sl['contigs_removed']} contigs ({sl['bp_removed'] / 1e6:.2f} Mbp) out of {sl['bins_pruned']}, "
             f"{sl['contigs_recruited']} ({sl['bp_recruited'] / 1e6:.2f} Mbp) into {len(sl['recruits_accepted'])}",
             f"Bin.017 lost {b17['bp_removed'] / b17['bp_0'] * 100:.0f} % of its length, contamination "
             f"{b17['contamination'][0]:.1f} → {b17['contamination'][2]:.1f} % (HQ now); Bin.015 "
             f"{b15['completeness'][0]:.1f} → {b15['completeness'][2]:.1f} % complete; {sl['n'] - len(mv)} within ±2"),
            ("Bins outside the set",
             f"{len(rs)} newly pass KEEP; {len(dirty)} still ≥ 10 % contaminated",
             f"{' and '.join(r['bin'].split('.', 1)[1] for r in rs)} are {ani[0]:.1f}–{ani[-1]:.1f} % ANI to salterns "
             "MAGs of the SF2 waters: no new species"))
    table_rows(s, ("QUANTITY", f"PILOT {MG['sample']}", "WHAT IT MEANS"), rows, y=BODY_TOP - 0.1,
               widths=(3.0, 3.75, 5.38), row_h=0.82, size=13.5)
    band(s, BODY_TOP + 4.45, "So",
         f"{sl['contigs_removed']} of the {rf['contigs_removed']:,} removed contigs came from salterns MAGs, and KEEP "
         f"{rf['keep'][0]} → {rc['keep'][1]}, HQ {rf['hq'][0]} → {rc['hq'][1]} add no species to the 585. "
         f"{sl['n']} of {sl['n_set']:,} MAGs, one sample, all already < 10 % contaminated: no basis to generalise. "
         "The edits exist only in the prFBA run.", h=0.8)
    footer(s, "reassembly_2026/mag_pipeline_pilot/pilot_audit_impact.py → results/pilot_audit_impact.json · prFBA "
              "runs/R2A_B_H2O.v2/final/REPORT.md, recruit/qc/before_after.tsv")
    nb = len(dirty)
    notes(s, "What the contig-level steps of the prFBA mag_pipeline did to existing MAGs, on its one pilot sample, "
             f"{MG['sample']} (an R2A water; the 2026 rollout's {rf['bins']} DAS Tool bins, of which the {sl['n']} that "
             "passed KEEP are in the salterns 1,455-MAG set). Steps 1-5 audit every contig of a bin against reference "
             "genomes chosen for it (GTDB and BV-BRC) and, under the competitive rule, remove a contig that aligns to "
             f"another genome but not to the bin's own reference ({rf['reasons']['no_own_alignment']:,}; the other "
             "genome lies outside the bin's family or is as close as the bin's own contigs are to its reference), one "
             f"that another reference matches clearly better ({rf['reasons']['beats_own']}), or, in bins without an own "
             f"reference, one that another genome matches at 95 % or more ({rf['reasons']['no_own_reference']}), "
             f"iterating until nothing more is flagged: {rf['contigs_removed']:,} contigs "
             f"({rf['bp_removed'] / 1e6:.2f} Mbp) left {rf['bins_changed']} of the {rf['bins']} bins. Every round is "
             "checked with CheckM2 and GUNC and refused if contamination rises more than 1 point, if GUNC turns to "
             "fail, or if completeness falls more than 2 points while Q = completeness - 5 x contamination falls; "
             f"{rf['flagged_kept']} flagged "
             "contigs stayed for that reason. Over "
             f"the {rf['bins_changed']} changed bins the median change is {rf['median_d_contamination']:+.2f} points of "
             f"contamination and {rf['median_d_completeness']:+.2f} of completeness (Q {rf['median_d_q']:+.2f}); "
             f"{rf['n_completeness_drop_gt2']} lost more than 2 points of completeness, worst "
             f"{rf['worst_completeness'][2]} ({rf['worst_completeness'][0]:.1f} to {rf['worst_completeness'][1]:.1f} %), "
             "so the audit can prune hard. Step 6 offers the sample's unbinned contigs to the bins and keeps them only "
             f"where CheckM2 agrees: {rc['contigs_offered']} contigs ({rc['bp_offered'] / 1e6:.1f} Mbp) to "
             f"{rc['bins_offered']} bins, of which {rc['bins_accepted']} kept theirs ({rc['contigs_accepted']} contigs, "
             f"{rc['bp_accepted'] / 1e6:.1f} Mbp) and {rc['bins_reverted']} were reverted because contamination rose "
             f"{rc['reverted_d_contamination'][0]:.2f}-{rc['reverted_d_contamination'][-1]:.2f} points. For the "
             f"{sl['n']} salterns MAGs of this sample: the audit removed {sl['contigs_removed']} contigs "
             f"({sl['bp_removed'] / 1e6:.2f} Mbp) from {sl['bins_pruned']} of them, "
             f"{sl['contigs_removed'] / rf['contigs_removed'] * 100:.1f} % of all removals, and recruitment added "
             f"{sl['contigs_recruited']} ({sl['bp_recruited'] / 1e6:.2f} Mbp) to {len(sl['recruits_accepted'])}. "
             f"maxbin2.Bin.017 lost {mv['maxbin2.Bin.017']['contigs_removed']} contigs "
             f"({b17['bp_removed'] / b17['bp_0'] * 100:.0f} % of its length) and with them contamination ("
             f"{b17['contamination'][0]:.1f} to {b17['contamination'][2]:.1f} %) and became high quality; "
             f"maxbin2.Bin.015 gained completeness from recruited contigs ({b15['completeness'][0]:.1f} to "
             f"{b15['completeness'][2]:.1f} %); the other {sl['n'] - len(mv)} moved by less than CheckM2's ~2-point "
             f"error, and the recruits offered to {' and '.join(sl['recruits_reverted'])} were refused. Outside the set, "
             f"{' and '.join(r['bin'] for r in rs)} now pass KEEP, but skani puts them at "
             f"{ani[0]:.1f}-{ani[-1]:.1f} % ANI to MAGs of the SF2 waters already in the set "
             f"({', '.join(r['nearest_salterns']['mag'] for r in rs)}), so they add no species. {nb} bins stay at 10 % "
             f"contamination or more ({', '.join(f'{b} {c:.0f} %' for b, c in dirty)}); the audit stopped with that "
             "contamination in place (metabat2.bin.023_sub was not audited at all: status MINORITY_ANCHOR). Caveats: one sample, an R2A water where the MAGs recruit few reads; CheckM2 "
             "estimates carry about 2 points of error; none of these edits has been applied to the salterns MAG set, "
             "and its abundances were not recomputed.")


def s_status(prs):
    s = blank(prs)
    background(s, PAPER)
    title(s, "Where the manuscript stands, and what is open")
    items = (("DONE", "Revision in the Google Doc",
              "The whole review as suggestions from Andrew's account: 25 Nov (text, Figures 7–10, S6, S8, S10, S11), "
              "26 Nov (metagenome sections, Figures 1, S4), 30 Nov (Figure 1 as modules, Figure S12, refs 103–126).",
              True, MINT),
             ("DONE", "Data and code public",
              f"Zenodo {DOIS[0]}, …{DOIS[1][-2:]}, …{DOIS[2][-2:]} (29 Nov); KBase narrative 275645 public (30 Nov); "
              "github.com/freiburgermsu/salterns with FIGURES.md mapping every figure to its script.", True, MINT),
             ("TO DECIDE", "Author decisions",
              "Abstract and Intro P24 still say MPn is primary; Data availability (P130) DOIs and links; ref 48 "
              "(DESeq2) now uncited; reject the old suggestions inside P57; hand list (Tables 3–5, S6, S7, 4 equations, "
              "~23 comments).", False, AMBER_TXT),
             ("LIMITS", "What the attribution assumes",
              "Equal growth rates; biomass from DNA (10 % of dry mass) and the two 0.16 µg/g values; the MPn pool is "
              "unquantified; at a one-day doubling, growth supplies only 8–19 % of the R2 cores' CH₄.", False, TEAL))
    gap = 0.3
    cw = (W - 2 * M - gap) / 2
    ch = 2.45
    for i, (tag, head, body, dark, tagc) in enumerate(items):
        x = M + (i % 2) * (cw + gap)
        y = BODY_TOP + 0.05 + (i // 2) * (ch + gap)
        card = rect(s, x, y, cw, ch, DEEP if dark else LIGHT)
        tf = card.text_frame
        tf.margin_left = tf.margin_right = Inches(0.3)
        tf.margin_top = Inches(0.22)
        para(tf, tag, size=12, bold=True, color=tagc, first=True, space_after=4)
        para(tf, head, size=21, bold=True, color=WHITE if dark else INK, font=HEAD, space_after=6)
        para(tf, body, size=14, color=PALE_MINT if dark else MUTED, space_after=0, line=0.98)
    footer(s, "clauded_insights/gdoc_sync/ (batch records, hand_list_2026-11-25.md) · zenodo/zenodo_state.json · "
              "modelling_2026/synthesis/README.md")
    notes(s, "Done: the master is Susannah Tringe's Google Doc, where Andrew's account can only suggest; the full review "
             "went in as suggestions in three batches (25 Nov 7:07-7:21 AM CST; 26 Nov 2:33-2:51 AM CST; 30 Nov about 11 "
             "PM CST), each verified on a fresh read of the Doc. The data are on Zenodo (three records published 29 Nov), "
             "the KBase narrative of the re-assembly is public, and the code is in freiburgermsu/salterns. Open author "
             "decisions: the Abstract and Introduction paragraph 24 still call MPn the primary substrate (left as "
             "comments); the Data availability paragraph still points to old paths; reference 48 is no longer cited; "
             "co-author suggestions inside the replaced P57 need rejecting; tables, inline equations and about 23 "
             "comments must be placed by hand; the Zenodo records still need co-authors and the final title. Limits of "
             "the attribution: shares assume equal growth rates; biomass comes from soil DNA, including two identical "
             "0.16 µg/g values in the highest-methane cores; the MPn pool was not quantified; and growth-coupled "
             "methanogenesis at a one-day doubling supplies only 8-19 % of the R2 cores' methane, so activity beyond "
             "growth or more methanogen biomass than DNA suggests is needed there. The betaine models were simulated on "
             "an aerobic medium (the text is corrected, the simulation is not). Read placement and the MAG audit "
             "(slides 33-45): the GPU cascade's assembly test and its two MAG tiers are complete for all 39 samples; "
             "its tier 3 (external genomes) has not run. The probabilistic genomes (mag_pipeline) have run all nine "
             "steps on the pilot only, and no step yet turns their clusters into a count of organisms. The all-samples "
             "run's set-up, step 1 and first QC finished on 4 December for the 21 samples whose reads are on the "
             "workstation and started on 5 December for the 18 R1 and SF2 samples (their read steps will run on "
             "poplar). Steps 2-6 began on 6 December for all 39 under the audit rule Andrew chose (combined:031), and "
             "all 39 get GPU read calls.")


def s_summary(prs):
    s = blank(prs)
    background(s, DEEP)
    title(s, "What the 2026 analysis says", dark=True)
    rows = ((f"{MS['final_mags']:,} MAGs", f"in {MS['final_species']} species from re-assembling all 39 metagenomes; "
             f"{MS['second_hq']} high-quality per-sample MAGs against {MS['orig_hq']} before", MINT),
            (f"{r2(A07['methylotrophic'])} %", "of the unrestored cores' CH₄ from methylotrophic methanogens at equal "
             f"growth; MPn degradation {r2(A07['MPn'])} %", MINT),
            (f"~{MO['fold_methanogen_vs_mpn']:,.0f}×", "more CH₄ per gram from Methanolobus than from MPn consumers, "
             f"which would have to double every {r2(MO['dt_mpn_007_min'])} min", MINT),
            (f"{CE['n_p05']} of {CE['n_inputs']}", "inputs rank the six cores; the draft's R² 0.978 and its "
             "MPn-specific correlation are withdrawn", AMBER))
    for i, (v, lab, col) in enumerate(rows):
        y = BODY_TOP + 0.1 + i * 1.22
        rect(s, M, y, W - 2 * M, 1.0, CARD_DARK)
        tf = textbox(s, M + 0.3, y + 0.08, 3.3, 0.85, anchor=MSO_ANCHOR.MIDDLE)
        para(tf, v, size=32, bold=True, color=col, font=HEAD, first=True, space_after=0)
        tf = textbox(s, M + 3.8, y + 0.08, W - 2 * M - 4.1, 0.85, anchor=MSO_ANCHOR.MIDDLE)
        para(tf, lab, size=19, color=WHITE, first=True, space_after=0)
    footer(s, "github.com/freiburgermsu/salterns  ·  charts and numbers: presentation/brief_2026-12/make_brief_figures.py",
           dark=True)
    notes(s, "Four things to take away. First, re-assembling the 39 metagenomes with the original read preparation "
             f"gave a much larger and better MAG set ({MS['final_mags']:,} MAGs, {MS['final_species']} species), though "
             "half or more of each guild still sits in reads that never assembled. Second, at equal growth rates "
             f"methylotrophic methanogens supply {r2(A07['methylotrophic'])} % of the methane and MPn degradation "
             f"{r2(A07['MPn'])} %; MPn dominates only if it is the consumers' sole phosphorus source and they outgrow the "
             "methanogens tenfold. Third, per gram of biomass the methanogens make thousands of times more methane, so "
             "MPn consumers could match the emissions only by doubling every few minutes. Fourth, nothing measured or "
             "modelled ranks the six unrestored cores, so the draft's model fit and its MPn-specific correlation are "
             "withdrawn; the models support magnitude and sufficiency, not between-core patterns.")


def main():
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(W), Inches(H)
    for fn in (s_cover, s_system, s_draft, s_layers, s_pipeline, s_magsets, s_guilds, s_reads, s_kopanel, s_readlen, s_mcra,
               s_abundance, s_corr,
               s_ceiling, s_oldfit, s_models, s_pathways, s_concentrations, s_environments,
               lambda p: s_constraints(p, part=1), lambda p: s_constraints(p, part=2), s_pergram,
               s_thermo, s_protons, s_ammonium, s_fig10, s_attribution, s_magreads, s_dotprod, s_dotprod_all, s_panel, s_compare,
               s_unasm_pipeline, s_unasm_where, s_lobus, s_extra_methanogens, s_unasm_mags, s_new_organisms, s_greedy_production, s_greedy_qc, s_logictree, s_readroutes,
               s_magp_validation, s_decision1_rules, s_decision1_planted, s_decision1_pilot,
               s_decision1_scorecard, s_audit_impact, s_status, s_summary):
        fn(prs)
    prs.core_properties.title = "Saltern methane: the 2026 re-analysis (status, 3 December 2026)"
    prs.core_properties.author = "Andrew Freiburger"
    prs.save(OUT)
    print(f"{len(prs.slides._sldIdLst)} slides -> {OUT}")


if __name__ == "__main__":
    main()
