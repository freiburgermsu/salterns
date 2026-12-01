"""Mapping TSVs (one row per FASTA) for the three MAG archives of the Zenodo deposit."""
import csv, hashlib, os, sys, openpyxl
S = os.path.expanduser("~/Documents/MicrobiomeNotebooks/salterns"); RA = S + "/reassembly_2026"
OUT = S + "/zenodo_staging_local/work/tables"; os.makedirs(OUT, exist_ok=True)
def md5(p):
    h = hashlib.md5()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()
def write(name, header, rows):
    with open(f"{OUT}/{name}", "w", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n"); w.writerow(header); w.writerows(rows)
    print(name, len(rows))
three = list(csv.DictReader(open(RA + "/comparison_rollout/mags_three_way.tsv"), delimiter="\t"))
# 1. final 1,455 = Table S8
wb = openpyxl.load_workbook(S + "/Table S8 - re-assembled MAG set taxonomy, quality and guilds (GTDB R232).xlsx", read_only=True)
rows = list(wb.worksheets[0].iter_rows(values_only=True)); hdr = list(rows[0]); out = []
for r in rows[1:]:
    mag = r[0]; sub = "coassembly" if "_sediment__" in mag else "rollout_per_sample"
    p = f"{RA}/work/{'coasm' if sub == 'coassembly' else 'rollout'}_mags_kept/{mag}.fa"
    out.append([f"MAGs_final_1455/{sub}/{mag}.fa", md5(p)] + ["" if v is None else v for v in r])
assert len(out) == 1455
write("MAGs_final_1455.tsv", ["fasta", "fasta_md5"] + hdr, out)
# 2. first pass 1,324
files = {}
for u in os.listdir(RA + "/work/checkm"):
    d = f"{RA}/work/checkm/{u}/fasta"
    if os.path.isdir(d):
        for f in os.listdir(d): files[f[:-4]] = (u, f, f"{d}/{f}")
cols = ["sample", "site", "classification", "kbase_completeness", "kbase_contamination", "checkm2_completeness",
        "checkm2_contamination", "gunc_pass", "n_contigs", "size_bp", "n50", "quality", "mimag", "keep_rule",
        "species_cluster", "final_species_rep"]
out = []
for r in three:
    if r["set"] != "first_pass": continue
    g = r["genome"].split("|", 1)[1]
    u, f, p = files.pop(g)
    out.append([f"MAGs_firstpass_1324/{u}/{f}", md5(p), g] + [r[c] for c in cols])
assert len(out) == 1324 and not files, (len(out), list(files)[:3])
write("MAGs_firstpass_1324.tsv", ["fasta", "fasta_md5", "genome"] + cols, out)
# 3. originals 450
idx = list(csv.DictReader(open(S + "/MAG_contigs/index.tsv"), delimiter="\t"))
t3 = {r["genome"].split("|", 1)[1]: r for r in three if r["set"] == "original"}
V = OUT + "/vs2020"; c2 = {}
for f in ("checkm2_quality_report.tsv", "checkm2_rest_quality_report.tsv"):
    for r in csv.DictReader(open(f"{V}/{f}"), delimiter="\t"): c2[r["Name"]] = r
gu = {}
for f in ("gunc_GUNC.progenomes_2.1.maxCSS_level.tsv", "gunc_rest_GUNC.progenomes_2.1.maxCSS_level.tsv"):
    for r in csv.DictReader(open(f"{V}/{f}"), delimiter="\t"): gu[r["genome"]] = r
tax = {}
for f in ("gtdbtk.bac120.summary.tsv", "gtdbtk.ar53.summary.tsv"):
    for r in csv.DictReader(open(f"{S}/MAG_QC/gtdbtk_local_r232/{f}"), delimiter="\t"): tax[r["user_genome"]] = r["classification"]
out = []; miss = {"c2": 0, "gunc": 0, "tax": 0}
for r in idx:
    m = r["mag"]; p = f"{S}/MAG_contigs/{r['file']}"
    assert md5(p) == r["md5"], m
    q = c2.get(m); g = gu.get(m.split(".fa")[0]) or gu.get(m); t = t3.get(m, {})
    miss["c2"] += q is None; miss["gunc"] += g is None; miss["tax"] += m not in tax
    out.append([f"MAGs_original_450/fasta/{r['file']}", r["md5"], m, r["population"], r["assembly_ref"], r["num_contigs"], r["dna_size"],
                tax.get(m, ""), q["Completeness"] if q else "", q["Contamination"] if q else "", g["pass.GUNC"] if g else "",
                t.get("sample", ""), t.get("site", ""), t.get("species_cluster", ""), t.get("recovered_by_final", "")])
print("missing", miss)
write("MAGs_original_450.tsv", ["fasta", "fasta_md5", "mag", "population", "kbase_assembly_ref", "num_contigs", "dna_size",
      "gtdb_r232_classification (310 dereplicated only)", "checkm2_completeness", "checkm2_contamination", "gunc_pass",
      "sample", "site", "species_cluster (310 only)", "recovered_by_final_set (310 only)"], out)
