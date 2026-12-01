#!/usr/bin/env python
"""Google Doc suggestions of 2026-11-30: reduced Figure 1 + new Figure S12, citations of the pipeline tools, new
references 103-126.

  make_batch_2026-11-30.py plan   <read_doc.json> [--part high|low] > requests.json   (revisionId inside; SUGGEST mode)
  make_batch_2026-11-30.py verify <read_doc.json>

- Figure 1: this account's earlier suggested image (MicrobiomeNotebooks URL) is replaced by the 12-pt pathway-module
  figure (figure1_modules.py), and its suggested caption by a new one. Deleting one's own suggestion removes it.
- Figure S12 (new): the gene-level heatmap (figure1.py), a new HEADING_5 paragraph after the Figure S11 caption, image
  inline at the start of the caption (as Figures S1-S4), page break before.
- Citations: text_delta 'insert_before' ops (ops_citations.json) for every pipeline tool still in use; MEGAHIT (46) and
  IMG/M (47) are cited again; DESeq2 (48) is no longer used and stays uncited.
- References 103-126 appended after 102 (numbered by first citation), text from CrossRef by DOI (refs.tsv).
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tools"))
import text_delta as TD  # noqa: E402

SHA = "9dcc0558f76231eaac10ac8369c3905f8ed21aac"
RAW = "https://raw.githubusercontent.com/freiburgermsu/salterns/" + SHA + "/"
FIG1 = RAW + "reassembly_2026/community_ko/figures/figure1_2026.png"
FIGS12 = RAW + "reassembly_2026/community_ko/figures/figureS12_2026.png"
OLD_FIG1 = ("https://raw.githubusercontent.com/ModelSEED/MicrobiomeNotebooks/b137292db357886f2a14ba93dc4e34c62266f87d/"
            "salterns/reassembly_2026/community_ko/figures/figure1_2026.png")


def size(w, h):
    wpt = min(468.0, 600.0 * w / h)
    return {"width": {"magnitude": round(wpt, 1), "unit": "PT"}, "height": {"magnitude": round(wpt * h / w, 1), "unit": "PT"}}


SIZE1, SIZES12 = size(1950, 2449), size(4241, 2684)
CAP1 = json.load(open(HERE / "captions.json"))["figure1"]
CAPS12 = json.load(open(HERE / "captions.json"))["figureS12"]
REFS = [l.rstrip("\n").split("\t") for l in open(HERE / "refs.tsv") if l.strip()]


def caption_paragraph(paras, label):
    hits = [p for p in paras if TD.proposed(p)[0].lstrip("\x00").startswith(label)]
    assert len(hits) == 1, (label, len(hits))
    return hits[0]


def fig1_ops(doc, paras):
    p = caption_paragraph(paras, "Figure 1.")
    text, keep = TD.proposed(p)
    # caption: the whole current proposed caption is this account's suggested insertion
    ins = [c for c in p["chars"] if c[2] == "ins"]
    old = "".join(c[1] for c in ins)
    assert old.startswith("Figure 1. Relative abundance of genes") and old.endswith("dimethylsulfoniopropionate."), old[-60:]
    a, b = ins[0][0], ins[-1][0] + TD.u16(ins[-1][1])
    assert b - a == TD.u16(old), "caption insertion is not contiguous"
    cap = (b, TD.insert_requests(b, CAP1) + [{"deleteContentRange": {"range": {"startIndex": a, "endIndex": b}}}])
    # image: this account's suggested image -> the new one
    io = doc["tabs"][0]["documentTab"]["inlineObjects"]
    els = [e for e in doc["tabs"][0]["documentTab"]["body"]["content"] if e.get("startIndex") == p["start"]][0]
    mine = [x for x in els["paragraph"]["elements"] if "inlineObjectElement" in x and
            io[x["inlineObjectElement"]["inlineObjectId"]]["inlineObjectProperties"]["embeddedObject"]
            .get("imageProperties", {}).get("sourceUri") == OLD_FIG1]
    assert len(mine) == 1 and mine[0]["inlineObjectElement"].get("suggestedInsertionIds")
    s = mine[0]["startIndex"]
    img = (s, [{"insertInlineImage": {"uri": FIG1, "location": {"index": s}, "objectSize": SIZE1}},
               {"deleteContentRange": {"range": {"startIndex": s + 1, "endIndex": s + 2}}}])
    return [cap, img]


def s12_ops(paras):
    p = caption_paragraph(paras, "Figure S11.")
    E = TD.text_end(p)
    text, spans = TD.parse(CAPS12)
    n = TD.u16(text)
    reqs = [{"insertText": {"text": "\n" + text, "location": {"index": E}}},
            {"updateParagraphStyle": {"range": {"startIndex": E + 1, "endIndex": E + 2},
                                      "paragraphStyle": {"pageBreakBefore": True}, "fields": "pageBreakBefore"}},
            {"updateTextStyle": {"range": {"startIndex": E + 1, "endIndex": E + 1 + n}, "textStyle": TD.TEXT,
                                 "fields": TD.FIELDS}}]
    for x, y, kind in spans:
        reqs.append({"updateTextStyle": {"range": {"startIndex": E + 1 + x, "endIndex": E + 1 + y},
                                         "textStyle": {"italic": True}, "fields": "italic"}})
    reqs.append({"insertInlineImage": {"uri": FIGS12, "location": {"index": E + 1}, "objectSize": SIZES12}})
    return [(E, reqs)]


def refs_ops(paras):
    p = [q for q in paras if TD.proposed(q)[0].startswith("102. \tDeSantis TZ")]
    assert len(p) == 1
    last = [q for q in paras if TD.proposed(q)[0].startswith("103. ")]
    assert not last, "reference 103 already exists"
    E = TD.text_end(p[0])
    body = "".join(f"\n{n}. \t{t}" for n, _, t in REFS)
    return [(E, [{"insertText": {"text": body, "location": {"index": E}}}])]


def plan(read_p, part="all"):
    """part: all; high = references and Figure S12 (sent first, 2026-11-30); low = Figure 1 and the citations."""
    doc = TD.load(read_p)
    paras = TD.paragraphs(doc)
    ops = json.load(open(HERE / "ops_citations.json"))
    built = []
    if part in ("all", "low"):
        built += [TD.op_requests(paras, o) for o in ops] + fig1_ops(doc, paras)
    if part in ("all", "high"):
        built += s12_ops(paras) + refs_ops(paras)
    idx = [a for a, _ in built]
    assert len(idx) == len(set(idx)), "two ops at one index"
    built.sort(key=lambda x: -x[0])
    return {"revisionId": doc["revisionId"], "requests": [r for _, rs in built for r in rs], "n_ops": len(built)}


def verify(read_p):
    doc = TD.load(read_p)
    paras = TD.paragraphs(doc)
    allp = "\n".join(TD.proposed(p)[0] for p in paras)
    ok = True
    for o in json.load(open(HERE / "ops_citations.json")):
        exp = o["new"] + o["old"][:25]
        good = exp in allp
        ok &= good
        print(f"{o['key']:14s}", "OK" if good else "MISSING")
    for lab, cap in (("Figure 1", CAP1), ("Figure S12", CAPS12)):
        good = TD.parse(cap)[0] in allp
        ok &= good
        print(f"{lab:14s} caption", "OK" if good else "MISSING")
    for n, _, t in REFS:
        good = f"{n}. \t{t}" in allp
        ok &= good
        if not good:
            print("ref", n, "MISSING")
    io = doc["tabs"][0]["documentTab"]["inlineObjects"]
    uris = [v["inlineObjectProperties"]["embeddedObject"].get("imageProperties", {}).get("sourceUri") for v in io.values()]
    for u in (FIG1, FIGS12):
        print(u.rsplit("/", 1)[-1], "image", "OK" if u in uris else "MISSING")
        ok &= u in uris
    print("OLD_FIG1 still present:", OLD_FIG1 in uris)
    print("OK" if ok else "MISMATCH")


if __name__ == "__main__":
    cmd, rp = sys.argv[1:3]
    if cmd == "plan":
        part = sys.argv[sys.argv.index("--part") + 1] if "--part" in sys.argv else "all"
        json.dump(plan(rp, part), sys.stdout, ensure_ascii=False)
    else:
        verify(rp)
