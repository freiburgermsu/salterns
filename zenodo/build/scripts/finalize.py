"""Collect the archive status of both hosts and write MANIFEST.tsv, archive_contents.tsv.gz, README.md and
zenodo_metadata.json for the salterns 2026 Zenodo deposit. Run on the workstation after both drivers finish:
  ~/Documents/py_venv/bin/python zenodo_staging_local/scripts/finalize.py
It reads poplar's status/lists over ssh (read-only) and writes into zenodo_staging_local/final/."""
import csv, gzip, io, json, os, subprocess, sys

S = os.path.expanduser("~/Documents/MicrobiomeNotebooks/salterns")
L = S + "/zenodo_staging_local"
PST = "/scratch1/afreiburger/salterns_2026/zenodo_staging"
OUT = L + "/final"; os.makedirs(OUT, exist_ok=True)

# name: (record, built on, description, manuscript use, source summary)
A = {
 "MAGs_final_1455": (1, "local", "The final MAG set: 1,455 MAGs in 585 species clusters = 935 second-pass per-sample MAGs (rollout_per_sample/<sample>__<bin>.fa) + 520 MAGs of the four site co-assemblies that pass the same QC (coassembly/<site>_sediment__<bin>.fa). KEEP rule: CheckM2 >= 50 % complete, < 10 % contaminated and GUNC pass. MAGs_final_1455.tsv = Table S8 per FASTA (species label, species cluster and representative, CheckM2/CheckM1/GUNC, GTDB R232, size/contigs/N50, guilds, abundance) + FASTA md5.", "Table S8; Figures 7-10, S8, S10, S11; every MAG-based number", "reassembly_2026/work/{rollout,coasm}_mags_kept (md5-identical to poplar rollout/mags_kept, coasm_qc/mags_kept); Table S8"),
 "MAGs_firstpass_1324": (1, "local", "The 1,324 first-pass 2026 MAGs (KBase metaSPAdes/MEGAHIT assemblies, KBase binners, local DAS Tool 1.1.7, KBase CheckM >= 50/<10), one folder per assembly unit (39 samples + 4 co-assemblies), named <bin>.fasta__<unit>.fna. MAGs_firstpass_1324.tsv: QC, GTDB R232, species cluster, FASTA md5. Comparator only.", "Comparison of MAG sets (comparison_rollout README; review text)", "reassembly_2026/work/checkm/<unit>/fasta (md5-identical to poplar mags/)"),
 "MAGs_original_450": (1, "local", "The 450 original (2020) MAGs: 310 dereplicated + 140 non-dereplicated, as downloaded from KBase ws 77580 and 163264 (kbase_index.tsv: KBase refs and md5). MAGs_original_450.tsv adds CheckM2 1.1.0 and GUNC 1.1.1 for all 450 and GTDB-Tk 2.8.0/R232 and the species cluster for the 310 dereplicated MAGs (the 140 have no R232 run).", "Table S5; original-vs-2026 comparisons", "salterns/MAG_contigs"),
 "assemblies_persample39": (1, "poplar", "Final contigs (SPAdes 3.15.3 default mode, Arm C read preparation, scaffolds >= 1 kb) of the 39 second-pass per-sample assemblies, <sample>/<sample>.contigs.fa, with asm_meta.json, asm_stats.json and the SPAdes params.txt/spades.log/warnings.log. Assembly graphs and intermediate k-mer folders are not included.", "Table S4 (re-assembly columns); source contigs of the 935 rollout MAGs", "poplar rollout/<sample>/asm/"),
 "assemblies_coassembly4": (1, "local", "Final contigs of the four MEGAHIT 1.2.9 site co-assemblies of the sediment cores (R1, R2, R2A, SF2; KBase ws 275645 objects 317, 356, 376, 378), re-downloaded 2026-11-26 from the KBase Blobstore and verified (download md5 = handle md5; contig ids, lengths and md5s = the Assembly object); FASTA headers are the bare contig ids used by binning. <site>.kbase_fetch.json holds the verification record.", "Source contigs of the 520 co-assembly MAGs", "KBase ws 275645 (Assembly objects)"),
 "binning_secondpass": (1, "poplar", "Second-pass binning per sample: DAS Tool 1.1.7 contig-to-bin table, summary, allBins.eval, log and contig lengths; MetaBAT2/MaxBin2/CONCOCT contigs2bin tables and logs (MaxBin2 summary, CONCOCT clustering and coverage table); per-library contig depth tables (jgi_summarize_bam_contig_depths, >= 1 kb and >= 2.5 kb); the KEEP decision per bin (keep/bins.tsv, kept.txt, summary.json); rollout_results/ (bins_all, bins_dropped, mags_kept, samples_summary, REPORT.md); KEEP tables of the co-assembly bins. Bin FASTA files are not included: every bin is reproducible from its contig2bin table and the assembly, and the kept ones are in MAGs_final_1455. R1_A_D1 and SF2_C_D1 binner/depth tables come from the binning test, as in the run.", "Table S4 (MAGs kept); recovery and QC numbers", "poplar rollout/<sample>/{dastool,metabat2,maxbin2,concoct,depth,keep}, binning_test/{R1_A_D1,SF2_C_D1}, rollout/results, coasm_qc/<site>/keep"),
 "binning_firstpass_kbase": (1, "local", "First-pass binning (43 units): the KBase binners' contig2bin tables, local DAS Tool 1.1.7 outputs (contig2bin, summary, eval, log), the KBase CheckM 1.1.2 tables and selection per unit, the fetch/worker records, and the first-pass pipeline ledger (every KBase job with its parameters and app versions).", "Comparator; first-pass numbers", "reassembly_2026/work/{dastool,checkm}, reassembly_2026/ledger.json"),
 "qc_taxonomy_secondpass": (1, "poplar", "QC and taxonomy of the second pass: CheckM2 1.1.0 (quality_report.tsv), GUNC 1.1.1 (proGenomes 2.1 maxCSS tables) and CheckM 1.1.3 (qa.tsv, bin_stats, marker_gene_stats, lineage.ms) of every DAS Tool bin of the 39 samples ('new') and of the first-pass bins of the same units ('old'), and of the 718 co-assembly bins; GTDB-Tk 2.8.0 / R232 classify_wf output (summaries, classify, align MSAs, identify) of the 935 rollout and 520 co-assembly MAGs; CheckM2/GUNC of the 450 originals and the first-pass co-assembly MAGs, and the skani 0.3.2 recovery tables (vs2020/). Protein calls and DIAMOND outputs written internally by CheckM2/GUNC are not included.", "Tables S4, S7, S8; recovery numbers", "poplar rollout/qc, rollout/gtdbtk, coasm_qc/{qc,gtdbtk}, vs2020"),
 "qc_taxonomy_firstpass_original": (1, "local", "GTDB-Tk 2.8.0 / R232 of the 1,324 first-pass MAGs (full output) and of the 310 dereplicated originals; KBase CheckM output of the original MAGs (MAG_QC/checkm).", "Table S5; comparisons", "~/gtdbtk_kbase/salterns_reassembly_2026, salterns/MAG_QC"),
 "species_clusters_abundance": (1, "local", "Species clustering and abundance: comparison_rollout/ (mags_three_way.tsv for every MAG of all sets, final_dereplicated.tsv = the 585 species representatives, skani 0.4.0 edges, guild tables, modelling species), comparison of first pass vs originals, abundance_final/ (CoverM 0.7.0 genome mode per sample vs the 585 representatives: counts, covered fraction, mean depth; relative-abundance tables; QC read totals), and the 39-run metagenome manifest (SRA run, BioSample, BioProject, IMG, GOLD).", "Figures 8, 9, S8, S11; Tables 3-5, S6-S8", "reassembly_2026/{comparison_rollout,comparison,abundance_final,manifest.tsv}"),
 "run_records_poplar": (1, "poplar", "Run records of the second pass on poplar: driver ledger and state, config and the generated task scripts, driver/task logs, per-library read QC counts and BBDuk logs (read_counts.json), read-preparation and SPAdes logs, import manifests of the samples run on the workstation, co-assembly QC script and logs, CoverM run script and logs.", "Provenance (Table S4 read counts)", "poplar rollout/{ledger.jsonl,STATE.json,scripts,logs,reads/*/*.json|log,<s>/prep,<s>/asm/spades.*}, coasm_qc, abundance_final"),
 "run_records_workstation": (1, "local", "Run records of the 15 samples assembled and binned on the workstation (driver ledger, state, configs, task scripts, logs).", "Provenance", "~/Documents/salterns_rollout_local/rollout/{ledger.jsonl,STATE.json,scripts,logs}"),
 "genes_prodigal_assemblies39": (2, "poplar", "Prodigal 2.6.3 (-p meta -g 11) gene calls on all contigs >= 1 kb of the 39 second-pass assemblies: <sample>.faa (protein), .fna (nucleotide), .gff; 12,055,118 genes, IDs <sample>|<contig>_<n>. Input of the read survey DB and of the assembly-based community KO profile.", "Figure 1 (assembly version), Table S1", "poplar read_markers/genes/<sample>/"),
 "genes_prodigal_MAGs": (2, "poplar", "Prodigal 2.6.3 gene calls of the MAG sets used for KOfam: first pass 1,324 (per MAG .faa/.gff/.genes.tsv), rollout 935 (per MAG), the 38 final co-assembly MAGs without first-pass KOfam calls, and the 520 co-assembly MAGs of the final set (concatenated coasm520.faa/.fna/.gff, IDs <MAG>|<contig>_<n>); genes_all tables.", "Guild calls (Table S8), models", "poplar {kofam,kofam_rollout,kofam_coasm38}/genes, read_markers/genes/coasm520"),
 "kofam_MAGs_calls": (2, "local", "KOfam (2026-10-26 release; HMMER 3.4; DRAM 1.5 call rule) calls of the MAG sets: per-gene best KO and all passing KOs, per-MAG KO counts, marker and no-threshold hits, selenocysteine read-through rescue, guild tables, validation and READMEs (tracks: kofam = the 1,324 first-pass MAGs, which include 482 of the 520 final co-assembly MAGs; kofam_rollout = the 935 rollout MAGs; kofam_coasm38 = the other 38 final co-assembly MAGs).", "Guilds (Tables S5, S8), Figures 9, 10", "reassembly_2026/annotation_runs/{kofam,kofam_rollout,kofam_coasm38}"),
 "kofam_MAGs_hmmsearch": (2, "poplar", "Raw hmmsearch tables (tblout + domtblout, gzip) of the three KOfam MAG tracks against all 27,981 KOfam profiles, the Sec read-through search files, hmm_info.tsv (threshold and score type per KO), manifests and logs. The hmmsearch standard output (.out.gz) is not included (same hits as the tables).", "Basis of kofam_MAGs_calls", "poplar {kofam,kofam_rollout,kofam_coasm38}/{hmm,sec_readthrough,meta,logs}"),
 "dram_species_reps558": (2, "poplar", "DRAM 1.5.0 annotation of the 558 first-pass species representatives: merged annotations.tsv, genes.faa/.fna/.gff, GenBank files, tRNA/rRNA tables, distill (product, metabolism summary, custom salterns distillate, with gene names), inputs (taxonomy, quality), logs. The per-MAG run folders (same content as merged/) and the MAG FASTA copies are not included.", "Annotation comparison (annotation_choice)", "poplar dram/{merged,distill,distill_gene_names,inputs,logs,scripts}"),
 "bakta_test9": (2, "poplar", "Bakta 1.12.0 (DB v6.0 full) test on 9 MAGs with eggNOG-mapper and KOfam on the Bakta CDS, and the grd pre-scan used to choose them (hmmsearch tables, Sec windows, cmscan).", "Annotation choice (Bakta vs Prodigal)", "poplar bakta_test/{bakta,eggnog,prodigal,grdscan,kofam/out,logs,scripts}"),
 "read_survey_v1": (2, "poplar", "Read survey v1 (methane-relevant KO panel): per-sample per-read classification tables (results/per_sample/<s>.reads.tsv.gz, <s>.counts.tsv), all result tables, the survey reference DB (db/survey.faa = 137,012 labelled representatives; md5), labelled reference FASTA, cluster tables (refs/clu), panel hmmsearch tables of the assemblies and external sets, re-mapping summaries, hold-out validation sets and grids, metadata, scripts and logs. The DIAMOND database file (.dmnd) is not included (rebuild with diamond makedb from survey.faa).", "Read-vs-MAG guild comparison (Results text)", "poplar read_markers/{results,db,refs,hmm,map,val,meta,logs,scripts}"),
 "read_survey_v2": (2, "poplar", "Read survey v2 (138-KO methylated-compound panel; the survey used for Figures 1, S4, S6 and Table S1): per-sample per-read classification tables, all contract result tables (per_sample_KO, read_taxonomy, mcrA/CP-lyase/methanol taxonomy, binned/unbinned split, marker genus profile, regression v1->v2), the survey DB FASTA (338,105 representatives; md5), labelled references and cluster tables, taxonomy-transfer hits, panel hmmsearch tables, hold-out validation sets and grids, re-mapping summaries, scripts and logs. Not included: .dmnd files, the taxonomy-transfer reference FASTA refs/tx/r.faa (1.5 GB; KEGG/UniProt + first-pass proteins, listed by id in r.ids), the superseded labelling attempt refs/label_try1.", "Figures 1, S4, S6; Table S1", "poplar read_markers_v2/{results,db,refs,hmm_new,hmm,map,val,meta,logs,scripts}"),
 "community_ko_assembly_based": (2, "poplar", "Assembly-based community KO profile (two-pass KOfam on the 12.06 M genes of the 39 assemblies): per-gene KO calls genes_ko/<s>.tsv.gz (all genes: representative, best KO, passing KOs, marker rescue, contig depth, status, MAG, domain), gene-to-representative tables (meta/genes), pass-1 screen and pass-2 confirmation hit tables and calls, no-threshold supplement, results (ko_by_sample, by status/domain, GE), logs and scripts; the 4 full-database chunks that finished (equivalence check). Not included: chunks/ (deduplicated protein FASTA of genes_prodigal_assemblies39) and the 86 partial chunks of the stopped full run (optional record).", "Figure 1 (assembly version), assembly-vs-read check", "poplar community_ko/{genes_ko,meta,pass1,pass2,nothr,results,logs,scripts,smoke,full_run_stopped(4 chunks)}"),
 "metabolic_models": (2, "local", "Metabolic models of the guild species (ModelSEED templates; cobra JSON, reports, models_summary.tsv), the simulations behind Figures 7 and 10 and Figure S10, the pre-registered annotation comparison (RAST vs KOfam/eggNOG/Bakta) and the alternative annotations of the 57 modelling representatives (annot57: Bakta 1.12.0, eggNOG-mapper 2.1.13, KOfam, Prodigal), RAST service functions and the templates used.", "Figures 7, 10, S10", "reassembly_2026/modelling_2026"),
 "read_survey_v1_diamond_hits": (3, "poplar", "OPTIONAL, regenerable: raw DIAMOND 2.2.8 blastx hit tables (gzip, -k 5) of all 2.08 billion QC reads against the v1 survey DB, per sample and mate, with /usr/bin/time reports.", "Intermediate of read_survey_v1", "poplar read_markers/dmnd"),
 "read_survey_v2_diamond_hits_part1": (3, "poplar", "OPTIONAL, regenerable: raw DIAMOND 2.2.8 blastx hit tables against the v2 survey DB, first 20 samples of the manifest order.", "Intermediate of read_survey_v2", "poplar read_markers_v2/dmnd"),
 "read_survey_v2_diamond_hits_part2": (3, "poplar", "OPTIONAL, regenerable: as part1, the other 19 samples.", "Intermediate of read_survey_v2", "poplar read_markers_v2/dmnd"),
 "community_ko_full_run_stopped_partial": (3, "poplar", "OPTIONAL: the 86 partial tblouts and chunk logs of the full all-profile KOfam search of the assembly genes that was stopped on 2026-11-25 (superseded by the two-pass design).", "None (superseded)", "poplar community_ko/full_run_stopped"),
}

EXCLUDED = [
 ("Raw and QC'd reads (SRA downloads, BBDuk clean_*/map_* FASTQ, merged/Tadpole-corrected reads)", "poplar rollout/reads, binning_test/reads, tadpole_pilot", "exclude: public in NCBI SRA (Table S4 lists the 39 runs); the QC commands and counts are in run_records"),
 ("BAM/SAM files and bowtie2 indexes", "poplar rollout/<s>/bam, binning_test/*/bam|bt2, read_markers*/map BAMs", "exclude: user choice; depth tables and CoverM tables are included"),
 ("binning_test/, tadpole_pilot/ (read-processing experiments)", "poplar binning_test (226 GB), tadpole_pilot (176 GB)", "exclude: user choice; only the binner/depth tables of R1_A_D1 and SF2_C_D1, which the rollout reused, are included"),
 ("Public reference databases (GTDB R232, CheckM2 DIAMOND DB, CheckM1 data, GUNC proGenomes, KOfam profiles incl. the concatenated kofam_all.hmm and the 62/148-profile panel subsets, DRAM DBs, eggNOG, Bakta)", "poplar refdata, dram_db, kofam_db, kofam/db/kofam_all.hmm, read_markers*/db/panel.hmm, community_ko/db/*.hmm, refs_raw", "exclude: public; versions and md5s are in WORKFLOW.md section 4 and the README"),
 ("Conda environments", "poplar envs/", "exclude: explicit specs are in the GitHub repository (reassembly_2026/workflow_envs)"),
 ("SPAdes/MEGAHIT intermediates (assembly graphs, contigs.fasta/scaffolds.fasta incl. < 1 kb, K*/ folders)", "poplar rollout/<s>/asm/spades", "exclude: user choice; final contigs >= 1 kb are included"),
 ("Bin FASTA of all binners and of every DAS Tool bin; first-pass co-assembly bins (coasm_qc/inputs, 718); first-pass bins uploaded for QC (rollout/inputs/old)", "poplar rollout/<s>/{metabat2,maxbin2,concoct}/bins, dastool/out/*_DASTool_bins, coasm_qc/inputs, rollout/inputs/old", "exclude: reproducible exactly from the contig2bin tables + assemblies; kept MAGs are in the MAG archives"),
 ("DAS Tool internal Prodigal/DIAMOND files (*_proteins.faa, *.b6, *.scg)", "rollout/<s>/dastool/out, work/dastool/*/out", "exclude: regenerated by every DAS Tool run"),
 ("CheckM2 protein_files/diamond_output, GUNC diamond_output/gene_calls", "rollout/qc, coasm_qc/qc, vs2020", "exclude: tool-internal intermediates"),
 ("Duplicate copies: rollout/imports (64 GB, md5-verified copies of the workstation samples), poplar mags/ and vs2020/originals*, dram/mags, abundance_final/genomes + ref/ (585 representatives concatenated + minimap2 index), annot57 on poplar (identical local copy in metabolic_models), read_markers_v2/genes_firstpass (concatenation of the first-pass MAG proteins), kofam_rollout/mags_sec_trigger (MAG copies), community_ko/chunks and */kofam/chunks (deduplicated protein FASTA), DRAM dram_out/ (per-MAG folders merged into merged/) and merged/scaffolds.fna", "various", "exclude: identical content is in another archive"),
 ("First-pass per-sample assemblies (39 KBase metaSPAdes 3.15.3 assemblies, ~8.6 Gbp)", "KBase ws 275645 only (the local FASTA was deleted after DAS Tool)", "exclude (not on disk): comparator only; refs and md5s are in binning_firstpass_kbase/<unit>/fetch.json; can be re-downloaded with reassembly_2026/local/fetch_assembly.py if wanted (~2.3 GB compressed)"),
 ("hmmsearch standard output .out.gz of the KOfam MAG tracks", "poplar {kofam,kofam_rollout,kofam_coasm38}/hmm/*.out.gz (~6 GB)", "exclude: same hits as the included tblout/domtblout"),
 ("Read survey v2 taxonomy-transfer reference FASTA refs/tx/r.faa and r.dmnd; superseded label_try1", "poplar read_markers_v2/refs", "exclude: rebuildable from public KEGG/UniProt sequences + first-pass proteins (ids in r.ids); hits.tsv included"),
 ("Benchmarks, smoke tests, tmp", "read_markers*/bench, dram/review, dram/test_distill, community_ko/test_agg, rollout/smoke*, kofam/test", "exclude: tests of the tools, no result depends on them"),
 ("DRAM review/e2e test runs", "poplar dram/review (1.1 GB)", "exclude: end-to-end check of the DRAM setup"),
 ("Workstation run root data (reads, BAMs, assemblies of the 15 migrated samples)", "~/Documents/salterns_rollout_local/rollout (314 GB)", "exclude: md5-identical copies are on poplar and archived from there; only logs/ledger/scripts are archived"),
 ("GTDB-Tk of isolate genomes (MAG_QC/gtdbtk_isolates_r232)", "salterns/MAG_QC", "exclude: not metagenome-derived"),
 ("Correlation / co-occurrence analysis outputs of the 585 species (Figures 8, 9, S8, S11; Table 3)", "salterns/correlational/final585 (22 MB, tracked in GitHub)", "optional: in the GitHub repository; could be added to species_clusters_abundance if the deposit should be self-contained"),
 ("Binning experiments (DAS Tool minimum contig length; assembly vs JGI assemblies)", "salterns/reassembly_2026/binning_experiments (5.6 GB)", "exclude: method experiments, no manuscript result depends on them"),
 ("prFBA augmentation scouting on the first-pass / original MAGs", "salterns/prfba_augmentation (4.5 MB)", "exclude: superseded scouting (WORKFLOW.md section 7)"),
 ("Read-preparation logs (bbmerge/Tadpole/qtrim) of R1_A_D1 and SF2_C_D1", "poplar tadpole_pilot/<s>/ (excluded tree)", "exclude: these two samples reused the Tadpole-pilot assemblies; the other 37 samples' prep logs are in run_records_poplar"),
 ("Second-pass GTDB-Tk/first-pass GTDB-Tk summary copies and local CoverM table copies", "salterns/reassembly_2026/gtdbtk, poplar abundance_final/out", "exclude: md5-identical to the archived ~/gtdbtk_kbase run summaries and reassembly_2026/abundance_final/coverm tables (checked 2026-11-26)"),
]


def ssh(cmd):
    return subprocess.run(["ssh", "-o", "BatchMode=yes", "poplar", cmd], check=True, capture_output=True, text=True).stdout


def status(name, host):
    p = f"{'work/status'}/{name}.json"
    txt = open(f"{L}/{p}").read() if host == "local" else ssh(f"cat {PST}/{p}")
    return json.loads(txt)


def listing(name, host):
    p = f"work/lists/{name}.tsv"
    txt = open(f"{L}/{p}").read() if host == "local" else ssh(f"cat {PST}/{p}")
    return list(csv.DictReader(io.StringIO(txt), delimiter="\t"))


def human(b):
    for u in ("B", "KB", "MB", "GB"):
        if b < 1000 or u == "GB":
            return f"{b:.0f} {u}" if u == "B" else f"{b:.2f} {u}"
        b /= 1000


rows, contents, missing = [], [], []
for name, (rec, host, desc, use, src) in A.items():
    try:
        st = status(name, host)
    except Exception as e:
        missing.append(name); continue
    lst = listing(name, host)
    assert st["files"] == len(lst), name
    for r in lst:
        contents.append((st["archive"], r["member"], r["bytes"], r["source"] if host == "poplar" else r["source"].replace(os.path.expanduser("~"), "~")))
    loc = f"poplar:{PST}/archives/{st['archive']}" if host == "poplar" else f"workstation:{L}/archives/{st['archive']} (copied to poplar:{PST}/archives/)"
    rows.append([st["archive"], rec, st["bytes"], human(st["bytes"]), st["sha256"], st["md5"], st["files"], st["raw_bytes"],
                 st["compression"], src, desc, use, "include" if rec < 3 else "optional", loc])
if missing:
    print("NOT FINISHED:", missing)
hdr = ["archive", "record", "size_bytes", "size", "sha256", "md5", "n_files", "uncompressed_bytes", "compression",
       "source_paths", "description", "manuscript_use", "recommendation", "location"]
with open(f"{OUT}/MANIFEST.tsv", "w", newline="") as fh:
    w = csv.writer(fh, delimiter="\t", lineterminator="\n"); w.writerow(hdr)
    for r in sorted(rows, key=lambda r: (r[1], r[0])):
        w.writerow(r)
    for item, where, rec in EXCLUDED:
        w.writerow([f"(not deposited) {item}", "-", "", "", "", "", "", "", "", where, "", "", rec, ""])
with gzip.open(f"{OUT}/archive_contents.tsv.gz", "wt") as fh:
    fh.write("archive\tmember\tbytes\tsource\n")
    for c in contents:
        fh.write("\t".join(map(str, c)) + "\n")
tot = {}
for r in rows:
    tot.setdefault(r[1], [0, 0]); tot[r[1]][0] += r[2]; tot[r[1]][1] += 1
json.dump({"records": {k: {"bytes": v[0], "archives": v[1]} for k, v in tot.items()}, "missing": missing},
          open(f"{OUT}/totals.json", "w"), indent=1)
print(json.dumps(tot, indent=1))
