# Salterns metagenomes re-analysis (2026): derived data

Derived data of the 2026 re-analysis of 39 shotgun metagenomes from South San Francisco Bay salterns and wetlands: unrestored salterns R1 and R2, restored saltern SF2, reference wetland R2A (each 3 cores × sediment layers D1 and D2 + water), and 3 additional samples of the restored pond R2 (`R2_restored_*`). It supports the manuscript "Substrates and metabolic shifts associated with increased methane emissions in unrestored hypersaline salterns" (TODO: journal, DOI). Version 2026-11.

- **Reads** are not in this deposit. They are public in NCBI SRA: 39 runs under 39 BioProjects (PRJNA365331–PRJNA365363 and PRJNA405998–PRJNA406003). Table S4 of the manuscript ("Table S4 - metagenomes, accessions and re-assembly (2026).xlsx") and `species_clusters_abundance/metagenomes_manifest.tsv` list run, BioSample, BioProject, GOLD and IMG identifiers.
- **Code** is in https://github.com/ModelSEED/MicrobiomeNotebooks, folder `salterns/`: `reassembly_2026/WORKFLOW.md` (the full workflow, environments, databases and exact commands), `reassembly_2026/README.md`, `FIGURES.md` (which script makes which figure and table), and the READMEs of `read_markers/`, `read_markers_v2/`, `community_ko/`, `community_ko/assembly_based/`, `comparison_rollout/`, `annotation_runs/*` and `modelling_2026/*`. Explicit conda environment specs are in `reassembly_2026/workflow_envs/`.
- **No data were modified for this deposit.** Every archived file is byte-identical to the file the analyses used (the co-assembly FASTA were re-downloaded from KBase and verified, with the bare contig ids the binning used); `archive_contents.tsv.gz` gives the original path of every member. Only the three MAG tables (`MAGs_*.tsv`) were written for the deposit.

## Files

__ARCHIVE_TABLE__

Also deposited as plain files: `README.md` (this file), `MANIFEST.tsv` (per archive: record, size, sha256, md5, number of files, uncompressed size, compression, source paths, description, manuscript use; plus one row per kind of data deliberately not deposited, with the reason), `archive_contents.tsv.gz` (every member of every archive with its size and source path), and the three MAG tables `MAGs_final_1455.tsv`, `MAGs_firstpass_1324.tsv` and `MAGs_original_450.tsv` (also inside the MAG archives).

Records: __RECORDS__

## How the files map to the manuscript

| Manuscript item | Archive(s) |
|---|---|
| Table S8 (final MAG set) | `MAGs_final_1455` (its TSV is Table S8 per FASTA), `qc_taxonomy_secondpass`, `species_clusters_abundance` |
| Table S5 (original MAGs, R232) | `MAGs_original_450`, `qc_taxonomy_firstpass_original` |
| Table S4 (metagenomes, re-assembly) | `species_clusters_abundance/metagenomes_manifest.tsv`, `assemblies_persample39`, `binning_secondpass/rollout_results`, `run_records_poplar` (read counts) |
| Figure 1, Table S1 (gene panel, read-based) | `read_survey_v2` (`results/per_sample_KO.tsv`, per-read tables) |
| Figure 1 assembly-based version | `community_ko_assembly_based`, `genes_prodigal_assemblies39` |
| Figure S4 (methanogen-lineage reads vs metabolites) | `read_survey_v2` (`results/methanogenesis_pathway_archaeal_share.tsv`, `per_sample_KO.tsv`) |
| Figure S6 (genus profile) | `read_survey_v2` (`results/marker_genus_profile.tsv`), `species_clusters_abundance` |
| Figures 8, 9, S8, S11; Tables 3, 4, 5, S6, S7 (species abundance, guilds, correlations) | `species_clusters_abundance` (CoverM tables, species representatives, guild tables), `kofam_MAGs_calls` |
| Figures 7, 10, S10 (metabolic models) | `metabolic_models` |
| Read-vs-MAG guild comparison (Results text) | `read_survey_v1`, `read_survey_v2` (`results/key_unrestored_cores*.tsv`, `per_guild_read_vs_MAG.tsv`) |
| Comparison of MAG sets (original / first pass / second pass) | `MAGs_firstpass_1324`, `MAGs_original_450`, `species_clusters_abundance/comparison_rollout`, `qc_taxonomy_*` |

## The data sets

**Second pass ("Arm C rollout"; the final per-sample workflow).** Per sample: BBDuk (BBTools 39.81) adapter/artifact/phiX removal; bbmerge + Tadpole error correction; SPAdes 3.15.3 in default (non-meta) mode, k 33–127, `--only-assembler`; scaffolds ≥ 1 kb = `contigs.fa`. Mapping of every library of the site (bowtie2 2.5.5, samtools 1.25), depth tables (MetaBAT2 2.12.1 `jgi_summarize_bam_contig_depths`), binning with MetaBAT2 2.12.1, MaxBin2 2.2.7 and CONCOCT 1.1.0, refinement with DAS Tool 1.1.7 (diamond, score 0.5, duplicate penalty 0.6, megabin penalty 0.5). QC: CheckM2 1.1.0, GUNC 1.1.1 (proGenomes 2.1), CheckM 1.1.3 (reduced tree, informational). KEEP = CheckM2 ≥ 50 % complete, < 10 % contaminated and GUNC pass. Taxonomy: GTDB-Tk 2.8.0, GTDB R232 (`classify_wf`, `--min_perc_aa 10`).

**Site co-assemblies.** The six sediment cores of each site were co-assembled in KBase (narrative 275645) with MEGAHIT 1.2.9 (meta-large) and binned with site coverage in the 2026 first pass; their 718 DAS Tool bins were re-scored with the second-pass QC, and the 520 that pass KEEP join the final set.

**Final set.** 935 + 520 = 1,455 MAGs, clustered into 585 species (skani 0.4.0, ANI ≥ 95 % and aligned fraction ≥ 50 %, greedy centroids ranked by completeness − 5 × contamination; representative = best MAG of the cluster).

**First pass (comparator).** KBase pipeline (Trimmomatic 0.39, metaSPAdes 3.15.3 / MEGAHIT 1.2.9, KBase MetaBAT2/MaxBin2/CONCOCT, local DAS Tool 1.1.7, KBase CheckM 1.1.2 ≥ 50/< 10): 1,324 MAGs in 558 species clusters.

**Original MAGs (comparator).** The 450 MAGs of the 2020 study (310 dereplicated + 140 non-dereplicated), downloaded from KBase (ws 77580 and 163264), re-scored with CheckM2 + GUNC; the 310 were classified with GTDB-Tk 2.8.0 / R232.

**Annotation.** Prodigal 2.6.3 (`-p meta -g 11`, contigs ≥ 1 kb). KOfam 2026-10-26 release (27,981 profiles; `ko_list` md5 697af5b3b22a919306a1e60f99cec1a6, `profiles.tar.gz` md5 bc68ad2a52ed48812b5496d15c215a7d), HMMER 3.4, DRAM 1.5 call rule (score > KO threshold; best KO = lowest full E-value), selenocysteine read-through rescue for grdA/B/F/H (Infernal 1.1.5 SECIS evidence). DRAM 1.5.0 (Pfam 39.0, dbCAN V11, MEROPS; no UniRef/KEGG Genes) on the 558 first-pass species representatives. Bakta 1.12.0 (DB v6.0 full) and eggNOG-mapper 2.1.13 (eggNOG DB 5.0.2) on 9 test MAGs and on the 57 modelling representatives.

**Abundance.** CoverM 0.7.0 genome mode (minimap2 2.30 `-x sr`), QC reads of each sample against the 585 species representatives, ≥ 95 % identity, ≥ 75 % aligned; counts, covered fraction and mean depth.

**Read surveys.** v1 and v2: DIAMOND 2.2.8 `blastx --mid-sensitive -k 5 -e 1e-3` of all 2,084,152,888 QC reads (each mate separately) against a curated, labelled protein database (KEGG GENES members of the panel KOs, UniProtKB Pfam-family members, salterns proteins of the assemblies and co-assembly MAGs, with decoys; MMseqs2 18.8cc5c clustering), best-hit classification with per-label cut-offs validated on held-out genes, normalisation to genome equivalents from eight ribosomal-protein genes. v2 (138-KO methylated-compound panel; 338,105 representatives) is the survey used in the manuscript; v1 is the earlier methane-gene survey.

**Assembly-based community KO profile.** KOfam on all 12,055,118 genes of the 39 assemblies (9,764,756 distinct proteins) with a two-pass hmmsearch (148 panel + marker profiles, then all profiles on the candidates), which gives the same calls as a full search for these 148 KOs; copies per genome equivalent from contig depth.

**Metabolic models.** ModelSEED-template models (ModelSEEDpy build and MSGapfill; templates GramNeg/GramPos V7 and Archaea V6) of the guild species, RAST annotations; simulations and pathway synthesis behind Figures 7, 10 and S10. See `metabolic_models/models/README.md` and `simulations/README.md` inside the archive.

## File naming

- Samples: `<site>_<core>_<layer>`, e.g. `R1_A_D1` (site R1, core A, sediment layer D1; D2 = deeper layer, H2O = water); restored-pond samples `R2_restored_C_black`, `R2_restored_D_shore`, `R2_restored_H2O`. Co-assemblies: `<site>_sediment`.
- Second-pass MAGs: `<sample>__<binner>.<bin>[_sub].fa` (e.g. `R1_A_D1__concoct.bin.007.fa`; `_sub` = a bin DAS Tool refined); co-assembly MAGs: `<site>_sediment__<bin>.fa`. Contig names are the SPAdes `NODE_…` names (per-sample) or MEGAHIT `k127_…` ids (co-assemblies). The MAG name is the `MAG` column of Table S8.
- First-pass MAGs: `<binner>.<bin>.fasta__<unit>.fna`; original MAGs: the KBase Assembly names (`Salt_Pond_MetaG…_DASTool_bins….fna`).
- Gene IDs: `<sample>|<contig>_<n>` (assemblies) or `<MAG>|<contig>_<n>` (MAGs).

## Formats and decompression

Archives are tar files compressed with zstd 1.5.5 (`.tar.zst`; the level of each is in MANIFEST.tsv). Each archive unpacks into one folder named like the archive.

```
zstd -dc <archive>.tar.zst | tar -xf -        # or: tar --zstd -xf <archive>.tar.zst  (GNU tar >= 1.31)
sha256sum -c <(awk -F'\t' 'NR>1 && $5!="" {print $5"  "$1}' MANIFEST.tsv)
```

FASTA (`.fa`, `.fna`, `.faa`), GFF3, tab-separated tables (`.tsv`, some gzip-compressed), JSON, HMMER `tblout`/`domtblout`, cobra JSON models. Tables with a header line unless the tool's own format has none (DAS Tool contig2bin: contig, bin).

## Not deposited (details in MANIFEST.tsv)

Raw and QC'd reads (public in SRA), BAM files, the read-processing experiments (binning test, Tadpole pilot), public reference databases (GTDB, CheckM/CheckM2, GUNC, KOfam, DRAM, eggNOG, Bakta), conda environments (specs on GitHub), assembler intermediates, bin FASTA files reproducible from the contig2bin tables, tool-internal intermediates and duplicate copies. The first-pass per-sample assemblies exist only in KBase narrative 275645.

## Contact and license

TODO: corresponding author. Data released under CC BY 4.0.
