# Kaiju on the unassembled reads: pilot (2026-12-01)

Question: can Kaiju (protein-level read classification) identify the reads that never assembled? In the read survey's
ribosomal-marker reads, 38–46% are unassembled in the unrestored sediments and about 80% in the restored and
reference sediments (`read_markers_v2/results/binned_unbinned_split.tsv`).

## Setup

| | |
|---|---|
| Kaiju | 1.10.4, built from source in `/mnt/hot/kaiju/src` against a static zlib 1.3.1 (no conda env) |
| Database | `refseq_ref` 2026-09-17 (RefSeq representative genomes of bacteria and archaea, plus viruses); `/mnt/hot/kaiju/db/refseq_ref/`, 62 GB index, 66 GB RAM; archive verified against the S3 multipart ETag. `nr` (219 GB RAM) did not fit the free RAM here or on TF |
| Samples | R2_C_D1 (unrestored sediment) and R2A_B_D1 (reference sediment), whose 2026 assemblies, MAGs and BBDuk-trimmed reads are on this workstation |
| Reads | 1 M pairs per sample (`reformat.sh`, seed 7); mapped with Bowtie2 (defaults, as the rollout) to the sample's own assembly (contigs ≥ 1 kb). The subsample's alignment rates equal the full sample's (48.7% vs 48.7%; 7.9% vs 7.8%) |
| Kaiju settings | greedy mode, defaults (`-e 3 -s 65 -m 11`), paired-end; NCBI lineage added with `kaiju-addTaxonNames` (rank `domain`, NCBI's 2025 name for superkingdom) |
| Run time | 3.7 min per 1 M pairs on 16 threads |

Scripts: `scripts/01_prep_reads.sh` (subsample, map), `02_run_kaiju.sh`, `03_analyze.py` (rates, accuracy, composition),
`04_per_mag.py` (per-MAG accuracy, harmonized phylum precision). Large intermediates stay in `/mnt/hot/kaiju/pilot/`.

## Results

**Classification rate** (`results/classification_rate.tsv`): share of read pairs that Kaiju classifies / names at genus.

| Placement | R2_C_D1 | R2A_B_D1 |
|---|---|---|
| unassembled (50% / 92% of pairs) | 40% / 36% | 31% / 28% |
| kept MAG (31% / 2%) | 57% / 52% | 36% / 32% |
| other DAS Tool bin | 63% / 59% | 53% / 47% |
| unbinned contig | 47% / 42% | 41% / 36% |

**Accuracy**, on the pairs from each sample's own kept MAGs, against the MAG's GTDB R232 lineage (`results/per_MAG.tsv`,
`accuracy_vs_MAG_GTDB.tsv`):
- **Phylum:** correct for 95% (R2_C_D1) and 78% (R2A_B_D1) of the pairs Kaiju names. This counts NCBI renames as matches, e.g. Desulfobacterota = Thermodesulfobacteriota, and GTDB Bacteroidota = NCBI Bacteroidota, Balneolota or Rhodothermota.
- **Named genera:** where the MAG's genus has a published name that RefSeq covers (20 of 48 MAGs in R2_C_D1), Kaiju classifies a median of 83% of the pairs and names the right genus for a median of 76%. Examples: Marinobacter 92–99%, Roseovarius 89%, Salinivirga 97%. Some genera fail because GTDB and NCBI define them differently: Psychroflexus → Mesohalobacter, Roseibacterium → Roseicyclus, Sva-07 → Ilumatobacter.
- **GTDB-only genera:** 63% of the MAG pairs in R2_C_D1, and all of them in R2A_B_D1, belong to genera that GTDB names only with a placeholder (GCA-2722315, SW132, JASJAR01, …). Kaiju classifies a median of 42–45% of these pairs and then gives them the nearest named genus. Examples: GCA-2722315 is called *Wenzhouxiangella* (45–49% of its reads), and SW132 is called *Rhodohalobacter*. Three novel lineages are mostly put in the wrong phylum: JAJRXK01 0%, UBA4427 5% and CAZLBJ01 9% correct.
- **Family** names disagree mostly because of nomenclature (e.g. NCBI Roseobacteraceae vs GTDB Rhodobacteraceae). **Species** never agree with GTDB placeholder species.

**What the unassembled reads are** (`results/summary.json`, `unassembled_top_genera.tsv`, `methanogen_genera.tsv`):
- R2_C_D1: 35% Bacteria, 5.0% Archaea, 0.06% viruses, 60% unclassified. R2A_B_D1: 30% Bacteria, 0.5% Archaea, < 0.01% viruses, 69% unclassified.
- The most common genera are the same halophiles as the MAG set: Roseovarius, Halanaerobium, Marinobacter, Rhodohalobacter, Salinivirga, Fodinibius, and the haloarchaea Haloarcula, Halorubrum and Halohasta. In R2A_B_D1 they are Woeseia, Ilumatobacter and Nitrosopumilus.
- 65% (R2_C_D1) and 87% (R2A_B_D1) of the unassembled genus calls fall in genera with no MAG in the 1,455-MAG set. Because of the nearest-named-genus effect above, this overstates how many unassembled reads come from organisms absent from the MAGs.
- Methanogens: 1,334 pairs per million in R2_C_D1, 65% of them unassembled. Methanolobus (525) and Methanohalophilus (227) lead, then Methanosarcina, Methanococcoides and Methanobacterium. This matches the read survey's mcrA taxonomy: Methanolobus first, then Methanohalophilus. The long tail of 1–12 pairs per genus includes hyperthermophiles (Methanocaldococcus, Methanopyrus, Methanothermobacter), which is noise from conserved genes.
- Agreement with the read survey's marker-gene genus profile (GTDB names): Spearman ρ = 0.55 across about 1,000 shared genera in each sample. Kaiju finds 16 and 7 of the profile's 30 top genera; most of the rest are GTDB placeholders.

## Assessment

- Kaiju runs easily here: 4 min per million pairs, so all 39 samples (~1 billion pairs, or only the unassembled half) would take about 1–3 days on 16–48 threads.
- With RefSeq it names only 30–40% of the unassembled reads.
- Its names are reliable at phylum, and at genus only for genera with published names. Most of this community belongs to GTDB-only genera, which Kaiju relabels as their nearest named neighbour.
- So with a stock NCBI database it can give a phylum- or class-level census of the unassembled reads, and flag known genera that have no MAG, such as Methanohalophilus, Methanococcoides and the haloarchaea. It cannot reliably say which genus the rest belong to.
- The read survey's marker profile already does that genus-level job with GTDB names, for the eight ribosomal-protein markers.

**What would make it useful:** a custom Kaiju index that adds the proteins of the 1,455 final MAGs, with GTDB R232 names, to refseq_ref (or a GTDB R232 protein index). That should:
- raise the classification rate of unassembled reads that come from relatives of the MAGs;
- replace the nearest-named-genus labels with the GTDB genera the rest of the study uses.

`kaiju-mkbwt`/`kaiju-mkfmi` are built, and the MAG proteins exist (Zenodo `genes_prodigal_MAGs`). It is not done here.
