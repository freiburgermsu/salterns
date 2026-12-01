#!/usr/bin/env python3
"""Zenodo staging for the salterns 2026 re-analysis: build the member trees of every archive.

For each archive this writes a tree of symlinks <stage>/work/tree/<archive>/<member path> -> <source file>,
plus <stage>/work/lists/<archive>.tsv (member path, source path, bytes). Nothing is copied and no source is
modified; tar later runs with -h on the tree. stdlib only.

usage: zbuild.py plan --host poplar|local --stage <dir> [--only name,name]
"""
import argparse, glob, json, os, re, sys

SAMPLES = ("R1_A_D1 R1_A_D2 R1_B_D1 R1_B_D2 R1_C_D1 R1_C_D2 R2_A_D1 R2_A_D2 R2_B_D1 R2_B_D2 R2_C_D1 R2_C_D2 "
           "R2_restored_C_black R2_restored_D_shore SF2_A_D1 SF2_A_D2 SF2_B_D1 SF2_B_D2 SF2_C_D1 SF2_C_D2 "
           "R2A_A_D1 R2A_A_D2 R2A_B_D1 R2A_B_D2 R2A_C_D1 R2A_C_D2 R1_A_H2O R1_B_H2O R1_C_H2O R2_A_H2O R2_B_H2O "
           "R2_C_H2O R2_restored_H2O SF2_A_H2O SF2_B_H2O SF2_C_H2O R2A_A_H2O R2A_B_H2O R2A_C_H2O").split()
assert len(SAMPLES) == 39
REUSED = ("R1_A_D1", "SF2_C_D1")          # binning + QC reused from binning_test (WORKFLOW.md section 5)
UNITS = ("R1_sediment", "R2_sediment", "R2A_sediment", "SF2_sediment")

P = "/scratch1/afreiburger/salterns_2026"
H = os.path.expanduser("~")
S = H + "/Documents/MicrobiomeNotebooks/salterns"
RA = S + "/reassembly_2026"


def files_under(d, exclude=None, include=None):
    """every regular file (following symlinked files, not symlinked dirs) under d, as absolute paths"""
    out = []
    for root, dirs, fs in os.walk(d):
        dirs.sort()
        for f in sorted(fs):
            p = os.path.join(root, f)
            rel = os.path.relpath(p, d)
            if exclude and re.search(exclude, rel):
                continue
            if include and not re.search(include, rel):
                continue
            if os.path.isfile(p):
                out.append(p)
    return out


def tree(src_dir, member_dir, exclude=None, include=None):
    return [(p, os.path.join(member_dir, os.path.relpath(p, src_dir))) for p in files_under(src_dir, exclude, include)]


def one(src, member, required=True):
    if os.path.isfile(src):
        return [(src, member)]
    if required:
        raise FileNotFoundError(src)
    return []


def globs(pattern, member_dir, exclude=None):
    out = []
    for p in sorted(glob.glob(pattern)):
        if os.path.isfile(p) and not (exclude and re.search(exclude, os.path.basename(p))):
            out.append((p, os.path.join(member_dir, os.path.basename(p))))
    return out


# intermediates excluded inside QC folders (protein calls and DIAMOND searches the tools redo on every run)
QC_EXCL = r"(^|/)(protein_files|diamond_output|gene_calls|bins)/|(^|/)tmp/"

# ---------------------------------------------------------------------------------------------- poplar archives

def p_assemblies_persample39():
    T = "assemblies_persample39"
    out = []
    for s in SAMPLES:
        a = f"{P}/rollout/{s}/asm"
        out += one(f"{a}/contigs.fa", f"{T}/{s}/{s}.contigs.fa")
        out += one(f"{a}/asm_meta.json", f"{T}/{s}/asm_meta.json")
        out += one(f"{a}/asm_stats.json", f"{T}/{s}/asm_stats.json")
        for f in ("params.txt", "spades.log", "warnings.log"):
            out += one(f"{a}/final/{f}", f"{T}/{s}/spades/{f}", required=False)
    return out


def p_binning_secondpass():
    T = "binning_secondpass"
    out = []
    for s in SAMPLES:
        r = f"{P}/rollout/{s}"
        b = f"{P}/binning_test/{s}" if s in REUSED else r       # binner tables + depth of the 2 reused samples
        d = f"{b}/dastool/out"
        for suf in ("_DASTool_contig2bin.tsv", "_DASTool_summary.tsv", "_allBins.eval", "_DASTool.log", ".seqlength"):
            out += one(f"{d}/{s}{suf}", f"{T}/{s}/dastool/{s}{suf}")
        out += globs(f"{b}/dastool/*.log", f"{T}/{s}/dastool")
        for bn in ("metabat2", "maxbin2", "concoct"):
            out += one(f"{b}/{bn}/contigs2bin.tsv", f"{T}/{s}/{bn}/contigs2bin.tsv")
            out += globs(f"{b}/{bn}/*.log", f"{T}/{s}/{bn}")
        for f in ("mb.summary", "mb.log"):
            out += one(f"{b}/maxbin2/out/{f}", f"{T}/{s}/maxbin2/{f}", required=False)
        for f in ("clustering_gt2500.csv", "clustering_merged.csv", "args.txt", "log.txt"):
            out += one(f"{b}/concoct/out/{f}", f"{T}/{s}/concoct/{f}", required=False)
        out += one(f"{b}/concoct/coverage_table.tsv", f"{T}/{s}/concoct/coverage_table.tsv", required=False)
        out += tree(f"{b}/depth", f"{T}/{s}/depth", exclude=r"(^|/)abund_")
        out += tree(f"{r}/keep", f"{T}/{s}/keep")
    for u in UNITS:
        out += tree(f"{P}/coasm_qc/{u}/keep", f"{T}/coassembly_rollout_qc/{u}/keep")
    out += tree(f"{P}/rollout/results", f"{T}/rollout_results")
    return out


def p_qc_taxonomy_secondpass():
    T = "qc_taxonomy_secondpass"
    out = []
    out += tree(f"{P}/rollout/qc", f"{T}/rollout_qc", exclude=QC_EXCL)
    # the two reused samples: their 'new' QC is in rollout/qc already? add binning_test QC if missing
    for s in REUSED:
        if not os.path.isdir(f"{P}/rollout/qc/new/{s}"):
            out += tree(f"{P}/binning_test/qc/new/{s}", f"{T}/rollout_qc/new/{s}", exclude=QC_EXCL)
    out += tree(f"{P}/coasm_qc/qc", f"{T}/coassembly_rollout_qc", exclude=QC_EXCL)
    out += tree(f"{P}/rollout/gtdbtk", f"{T}/gtdbtk_r232_rollout935", exclude=r"(^|/)tmp/")
    out += tree(f"{P}/coasm_qc/gtdbtk", f"{T}/gtdbtk_r232_coassembly520", exclude=r"(^|/)tmp/")
    out += tree(f"{P}/vs2020", f"{T}/originals_and_firstpass_checkm2_gunc_skani",
                exclude=QC_EXCL + r"|^(originals|originals_all|originals_rest|coasm548)/")
    return out


def p_run_records():
    T = "run_records_poplar"
    out = []
    ro = f"{P}/rollout"
    for f in ("DONE", "STATE.json", "ledger.jsonl", "README_rollout.md"):
        out += one(f"{ro}/{f}", f"{T}/rollout/{f}")
    out += tree(f"{ro}/scripts", f"{T}/rollout/scripts", exclude=r"__pycache__")
    out += tree(f"{ro}/logs", f"{T}/rollout/logs")
    for lib in sorted(os.listdir(f"{ro}/reads")):
        out += tree(f"{ro}/reads/{lib}", f"{T}/rollout/reads/{lib}", include=r"\.(json|log)$")
    for s in SAMPLES:
        out += tree(f"{ro}/{s}/prep", f"{T}/rollout/{s}/prep") if os.path.isdir(f"{ro}/{s}/prep") else []
        out += one(f"{ro}/{s}/IMPORTED.json", f"{T}/rollout/{s}/IMPORTED.json", required=False)
        for f in glob.glob(f"{ro}/{s}/asm/spades.*"):
            out += one(f, f"{T}/rollout/{s}/asm/{os.path.basename(f)}")
    for d in sorted(glob.glob(f"{ro}/imports/*/")):
        u = os.path.basename(d.rstrip("/"))
        for f in ("MANIFEST.md5", "PUSHED.json", "READY"):
            out += one(f"{d}{f}", f"{T}/rollout/imports/{u}/{f}", required=False)
    for f in ("coasm_qc.sh", "DONE", "mags_kept.md5"):
        out += one(f"{P}/coasm_qc/{f}", f"{T}/coasm_qc/{f}")
    out += tree(f"{P}/coasm_qc/logs", f"{T}/coasm_qc/logs")
    af = f"{P}/abundance_final"
    for f in ("run_coverm.sh", "coverm.version", "libs39.txt"):
        out += one(f"{af}/{f}", f"{T}/abundance_final/{f}")
    out += tree(f"{af}/logs", f"{T}/abundance_final/logs")   # the CoverM tables themselves: species_clusters_abundance
    return out


def p_genes_assemblies39():
    T = "genes_prodigal_assemblies39"
    out = []
    for s in SAMPLES:
        for ext in ("faa", "fna", "gff"):
            out += one(f"{P}/read_markers/genes/{s}/{s}.{ext}", f"{T}/{s}.{ext}")
    return out


def p_genes_mags():
    T = "genes_prodigal_MAGs"
    out = []
    for trk, name in (("kofam", "firstpass1324"), ("kofam_rollout", "rollout935"), ("kofam_coasm38", "coassembly38_firstpass")):
        out += tree(f"{P}/{trk}/genes", f"{T}/{name}", include=r"\.(faa|gff|genes\.tsv|fna)$")
        out += one(f"{P}/{trk}/genes_all.tsv.gz", f"{T}/{name}_genes_all.tsv.gz")
    for ext in ("faa", "fna", "gff"):
        out += one(f"{P}/read_markers/genes/coasm520/coasm520.{ext}", f"{T}/coassembly520/coasm520.{ext}")
    return out


def p_kofam_mags_hits():
    T = "kofam_MAGs_hmmsearch"
    out = []
    for trk in ("kofam", "kofam_rollout", "kofam_coasm38"):
        out += tree(f"{P}/{trk}/hmm", f"{T}/{trk}/hmm", include=r"\.(tblout|domtblout)(\.gz)?$")
        out += tree(f"{P}/{trk}/sec_readthrough", f"{T}/{trk}/sec_readthrough")
        for f in ("db/hmm_info.tsv", "db/db_check.txt", "mag_manifest.tsv", "mags.md5", "chunk_manifest.tsv",
                  "chunk_manifest.source.txt", "README.md"):
            out += one(f"{P}/{trk}/{f}", f"{T}/{trk}/{f}", required=False)
        out += tree(f"{P}/{trk}/meta", f"{T}/{trk}/meta") if os.path.isdir(f"{P}/{trk}/meta") else []
        out += tree(f"{P}/{trk}/logs", f"{T}/{trk}/logs") if os.path.isdir(f"{P}/{trk}/logs") else []
        out += tree(f"{P}/{trk}/scripts", f"{T}/{trk}/scripts") if os.path.isdir(f"{P}/{trk}/scripts") else []
    return out


def p_dram():
    T = "dram_species_reps558"
    D = f"{P}/dram"
    out = tree(f"{D}/merged", f"{T}/merged", exclude=r"^scaffolds\.fna$")
    for d in ("distill", "distill_gene_names", "inputs", "logs", "scripts", "state", "sheet_check"):
        out += tree(f"{D}/{d}", f"{T}/{d}")
    for f in ("make_env.sh", "make_env.log", "fix_env.log", "mags558.md5"):
        out += one(f"{D}/{f}", f"{T}/{f}", required=False)
    return out


def p_bakta_test():
    T = "bakta_test9"
    B = f"{P}/bakta_test"
    out = []
    for d in ("bakta", "eggnog", "prodigal", "logs", "scripts", "kofam/out", "kofam/sec_out"):
        if os.path.isdir(f"{B}/{d}"):
            out += tree(f"{B}/{d}", f"{T}/{d}", exclude=r"(^|/)tmp/")
    out += tree(f"{B}/grdscan", f"{T}/grdscan", exclude=r"^(fasta|faa)/|^all\.faa$")   # protein/genome inputs
    out += globs(f"{B}/*", T)
    return out


SURVEY_EXCL = r"\.dmnd$|(^|/)tmp/|\.done$|\.ok$"


def p_read_survey(v):
    R = f"{P}/{'read_markers' if v == 1 else 'read_markers_v2'}"
    T = f"read_survey_v{v}"
    out = globs(f"{R}/*", T)
    out += globs(f"{R}/db/survey.faa", f"{T}/db") + globs(f"{R}/db/*.md5", f"{T}/db")
    dirs = ["refs", "hmm", "map", "val", "meta", "results", "logs", "scripts"] + (["hmm_new"] if v == 2 else [])
    for d in dirs:
        if os.path.isdir(f"{R}/{d}"):
            ex = SURVEY_EXCL + (r"|^label_try1/|^tx/r\.faa$" if d == "refs" else "")
            out += tree(f"{R}/{d}", f"{T}/{d}", exclude=ex)
    return out


def p_community_ko():
    T = "community_ko_assembly_based"
    C = f"{P}/community_ko"
    out = globs(f"{C}/*", T)
    out += one(f"{C}/db/hmm_info.tsv", f"{T}/db/hmm_info.tsv")
    for d in ("genes_ko", "meta", "pass1", "pass2", "nothr", "results", "logs", "scripts", "smoke"):
        out += tree(f"{C}/{d}", f"{T}/{d}", exclude=r"\.done$")
    F = f"{C}/full_run_stopped"
    out += one(f"{F}/run_all.log", f"{T}/full_run_stopped/run_all.log")
    for c in ("0027", "0046", "0049", "0063"):          # the 4 chunks that finished all 27,981 profiles
        out += globs(f"{F}/hmm/chunk_{c}.*", f"{T}/full_run_stopped/hmm")
        out += globs(f"{F}/results_chunks/chunk_{c}*", f"{T}/full_run_stopped/results_chunks")
    return out


# record 3 (optional): regenerable intermediates
def p_survey_hits(v, part=0):
    R = f"{P}/{'read_markers' if v == 1 else 'read_markers_v2'}"
    T = f"read_survey_v{v}_diamond_hits" + (f"_part{part}" if part else "")
    out = tree(f"{R}/dmnd", T, exclude=r"\.done$")
    if part:                                            # v2: two halves of the 39 samples (by manifest order)
        half = set(SAMPLES[:20]) if part == 1 else set(SAMPLES[20:])
        out = [(a, m) for a, m in out if re.sub(r"_[12]\.(tsv\.gz|time)$", "", os.path.basename(m)) in half]
    return out


def p_community_full_stopped():
    F = f"{P}/community_ko/full_run_stopped"
    keep = ("0027", "0046", "0049", "0063")
    return tree(F, "community_ko_full_run_stopped_partial",
                exclude=r"^run_all\.log$|chunk_(" + "|".join(keep) + r")[._]")


# ----------------------------------------------------------------------------------------------- local archives

def l_mags_final():
    T = "MAGs_final_1455"
    return (tree(f"{RA}/work/rollout_mags_kept", f"{T}/rollout_per_sample") +
            tree(f"{RA}/work/coasm_mags_kept", f"{T}/coassembly") +
            one(f"{H}/Documents/MicrobiomeNotebooks/salterns/zenodo_staging_local/work/tables/MAGs_final_1455.tsv",
                f"{T}/MAGs_final_1455.tsv"))


def l_mags_firstpass():
    T = "MAGs_firstpass_1324"
    out = []
    for u in sorted(os.listdir(f"{RA}/work/checkm")):
        if os.path.isdir(f"{RA}/work/checkm/{u}/fasta"):
            out += tree(f"{RA}/work/checkm/{u}/fasta", f"{T}/{u}")
    out += one(f"{S}/zenodo_staging_local/work/tables/MAGs_firstpass_1324.tsv", f"{T}/MAGs_firstpass_1324.tsv")
    return out


def l_mags_original():
    T = "MAGs_original_450"
    return (tree(f"{S}/MAG_contigs", f"{T}/fasta", include=r"\.fna$") +
            one(f"{S}/MAG_contigs/index.tsv", f"{T}/kbase_index.tsv") +
            one(f"{S}/MAG_contigs/README.md", f"{T}/README_MAG_contigs.md") +
            one(f"{S}/zenodo_staging_local/work/tables/MAGs_original_450.tsv", f"{T}/MAGs_original_450.tsv"))


def l_assemblies_coassembly4():
    T = "assemblies_coassembly4"
    W = f"{S}/zenodo_staging_local/work/coasm_contigs"
    out = []
    for u in UNITS:
        out += one(f"{W}/{u}.MEGAHIT.coassembly.contigs.fa", f"{T}/{u}.MEGAHIT.coassembly.contigs.fa")
        out += one(f"{W}/{u}.fetch.json", f"{T}/{u}.kbase_fetch.json")
    return out


def l_binning_firstpass():
    T = "binning_firstpass_kbase"
    out = []
    for u in sorted(os.listdir(f"{RA}/work/dastool")):
        for a in sorted(glob.glob(f"{RA}/work/dastool/{u}/attempt*")):
            out += tree(f"{a}/c2b", f"{T}/{u}/binners_contigs2bin")
            for suf in ("_DASTool_contig2bin.tsv", "_DASTool_summary.tsv", "_allBins.eval", "_DASTool.log", ".seqlength"):
                out += one(f"{a}/out/{u}{suf}", f"{T}/{u}/dastool/{u}{suf}")
            for f in ("fetch.json", "status.json", "worker.log", "stdout.log"):
                out += one(f"{a}/{f}", f"{T}/{u}/{f}", required=False)
    for u in sorted(os.listdir(f"{RA}/work/checkm")):
        d = f"{RA}/work/checkm/{u}"
        if os.path.isdir(d):
            out += tree(d, f"{T}/{u}/kbase_checkm", exclude=r"^fasta/")
        elif u.endswith(".collect.log"):
            out += one(d, f"{T}/{u.replace('.collect.log', '')}/kbase_checkm/collect.log")
    out += one(f"{RA}/ledger.json", f"{T}/pipeline_ledger.json")
    return out


def l_qc_taxonomy_firstpass_original():
    T = "qc_taxonomy_firstpass_original"
    G = f"{H}/gtdbtk_kbase/salterns_reassembly_2026"
    out = tree(G, f"{T}/gtdbtk_r232_firstpass1324", exclude=r"(^|/)tmp/")
    out += tree(f"{S}/MAG_QC/checkm", f"{T}/original450_kbase_checkm")
    out += tree(f"{S}/MAG_QC/gtdbtk_local_r232", f"{T}/gtdbtk_r232_original450", exclude=r"(^|/)tmp/")
    out += one(f"{S}/MAG_QC/gtdbtk_local_r232.log", f"{T}/gtdbtk_r232_original450.run.log")
    out += one(f"{S}/MAG_QC/comparison_vs_2020.csv", f"{T}/original450_comparison_vs_2020.csv")
    return out


def l_species_abundance():
    T = "species_clusters_abundance"
    return (tree(f"{RA}/comparison_rollout", f"{T}/comparison_rollout", exclude=r"__pycache__") +
            tree(f"{RA}/comparison", f"{T}/comparison_firstpass_vs_original", exclude=r"__pycache__") +
            tree(f"{RA}/abundance_final", f"{T}/abundance_final", exclude=r"__pycache__") +
            one(f"{RA}/manifest.tsv", f"{T}/metagenomes_manifest.tsv"))


def l_kofam_calls():
    T = "kofam_MAGs_calls"
    out = []
    for trk in ("kofam", "kofam_rollout", "kofam_coasm38"):
        out += tree(f"{RA}/annotation_runs/{trk}", f"{T}/{trk}", exclude=r"^mags_sec_trigger/|__pycache__")
    return out


def l_models():
    T = "metabolic_models"
    return tree(f"{RA}/modelling_2026", T, exclude=r"__pycache__|\.pyc$")


def l_run_records_fm():
    T = "run_records_workstation"
    R = f"{H}/Documents/salterns_rollout_local/rollout"
    out = []
    for f in ("DONE", "STATE.json", "ledger.jsonl"):
        out += one(f"{R}/{f}", f"{T}/rollout/{f}", required=False)
    out += tree(f"{R}/scripts", f"{T}/rollout/scripts", exclude=r"__pycache__")
    out += tree(f"{R}/logs", f"{T}/rollout/logs")
    return out


ARCHIVES = {
    "poplar": {
        "assemblies_persample39": p_assemblies_persample39,
        "binning_secondpass": p_binning_secondpass,
        "qc_taxonomy_secondpass": p_qc_taxonomy_secondpass,
        "run_records_poplar": p_run_records,
        "genes_prodigal_assemblies39": p_genes_assemblies39,
        "genes_prodigal_MAGs": p_genes_mags,
        "kofam_MAGs_hmmsearch": p_kofam_mags_hits,
        "dram_species_reps558": p_dram,
        "bakta_test9": p_bakta_test,
        "read_survey_v1": lambda: p_read_survey(1),
        "read_survey_v2": lambda: p_read_survey(2),
        "community_ko_assembly_based": p_community_ko,
        "read_survey_v1_diamond_hits": lambda: p_survey_hits(1),
        "read_survey_v2_diamond_hits_part1": lambda: p_survey_hits(2, 1),
        "read_survey_v2_diamond_hits_part2": lambda: p_survey_hits(2, 2),
        "community_ko_full_run_stopped_partial": p_community_full_stopped,
    },
    "local": {
        "MAGs_final_1455": l_mags_final,
        "MAGs_firstpass_1324": l_mags_firstpass,
        "MAGs_original_450": l_mags_original,
        "assemblies_coassembly4": l_assemblies_coassembly4,
        "binning_firstpass_kbase": l_binning_firstpass,
        "qc_taxonomy_firstpass_original": l_qc_taxonomy_firstpass_original,
        "species_clusters_abundance": l_species_abundance,
        "kofam_MAGs_calls": l_kofam_calls,
        "metabolic_models": l_models,
        "run_records_workstation": l_run_records_fm,
    },
}


def plan(host, stage, only):
    summ = {}
    for name, fn in ARCHIVES[host].items():
        if only and name not in only:
            continue
        pairs = fn()
        members = [m for _, m in pairs]
        dup = {m for m in members if members.count(m) > 1} if len(members) < 5000 else \
            {m for m, c in __import__("collections").Counter(members).items() if c > 1}
        if dup:
            sys.exit(f"{name}: duplicate members {sorted(dup)[:5]}")
        troot = os.path.join(stage, "work", "tree", name)
        if os.path.exists(troot):
            os.system(f"rm -rf '{troot}'")
        os.makedirs(os.path.join(stage, "work", "lists"), exist_ok=True)
        tot = 0
        with open(os.path.join(stage, "work", "lists", name + ".tsv"), "w") as fh:
            fh.write("member\tsource\tbytes\n")
            for src, m in sorted(pairs, key=lambda x: x[1]):
                src = os.path.realpath(src)
                assert m.startswith(name + "/"), (name, m)
                dst = os.path.join(troot, m)
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                os.symlink(src, dst)
                b = os.path.getsize(src)
                tot += b
                fh.write(f"{m}\t{src}\t{b}\n")
        summ[name] = {"files": len(pairs), "bytes": tot}
        print(f"{name}\t{len(pairs)}\t{tot / 1e9:.2f} GB", flush=True)
    with open(os.path.join(stage, "work", f"plan_{host}.json"), "w") as fh:
        json.dump(summ, fh, indent=1)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["plan"])
    ap.add_argument("--host", required=True, choices=list(ARCHIVES))
    ap.add_argument("--stage", required=True)
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    plan(a.host, a.stage, set(x for x in a.only.split(",") if x))
