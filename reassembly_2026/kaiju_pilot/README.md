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

## Follow-up 2026-12-02: nr on poplar, and a custom MAG index

Same 1 M read pairs per sample. Scripts `05_mag_taxonomy.py`, `05b_build_mag_index.sh`, `06_run_kaiju_poplar.sh`,
`07_compare_dbs.py`, and `fetch_s3_ranges.sh` (parallel S3 range download with ETag check).
Poplar work folder: `/scratch1/afreiburger/salterns_2026/kaiju_pilot/`.

**Indexes compared:**
- **nr** (2024-08-25, 201 GB index): NCBI nr subset of bacteria, archaea and viruses. Run on poplar: 219 GB RAM, 54 min for the first sample (mostly loading the index from NFS) and 8 min for the second.
- **mags:** the Prodigal proteins of the final MAGs labelled with their GTDB R232 lineage. It holds 4.14 M proteins from 1,402 MAGs; the two pilot samples' own MAGs are left out. The index is 1.7 GB, uses 2 GB RAM and takes under a minute per sample.
- **mags_strict:** like mags, but also without the R2 and R2A site co-assemblies, which were assembled partly from these samples' reads. It holds 1,081 MAGs.
- **mags+X:** the MAG index's call where it classifies the pair, else index X.

`results/db_comparison.tsv` (unassembled pairs: classified / named at genus; own-MAG pairs: classified, phylum
precision, genus precision with GTDB names for the MAG indexes):

| Index | R2_C_D1 unassembled | R2_C_D1 own MAGs (classified, genus right) | R2A_B_D1 unassembled | R2A_B_D1 own MAGs |
|---|---|---|---|---|
| refseq_ref | 40% / 36% | 57%, 74% (named genera only) | 31% / 28% | 36%, – (no named genera) |
| nr | 42% / 30% | 61%, 80% (named genera only) | 35% / 19% | 38%, – |
| mags | 45% / 41% | 96%, 98% | 33% / 28% | 91%, 97% |
| mags_strict | 42% / 38% | 94%, 96% | 28% / 24% | 64%, 70% |
| mags+refseq_ref | 54% / 50% | 96%, 98% | 41% / 35% | 92%, 97% |
| mags+nr | 55% / 49% | 96%, 98% | 44% / 33% | 92%, 97% |
| mags_strict+refseq_ref | 52% / 47% | 95%, 96% | 38% / 33% | 67%, 70% |

**Findings:**
- **nr is not worth its cost.** It classifies 2–5 points more of the unassembled reads than refseq_ref, but names fewer at genus, because many nr proteins come from "uncultured bacterium"-type taxa and the LCA rises. It needs 3.3× the RAM and a ~1 h index load.
- **The MAG index is what helps.** With refseq_ref as the fallback, it classifies 54% (unrestored) and 41% (reference) of the unassembled pairs, against 40% and 31% for refseq_ref alone. The added reads carry GTDB names: 27% and 18% of the unassembled pairs reach species, 24% and 19% genus (mags+nr; `unassembled_rank_reached_mags.tsv`).
- **Accuracy holds in R2_C_D1:** 96% correct genus with GTDB names, even without the sample's own MAGs and its site co-assembly. In the more diverse R2A_B_D1 it falls to 70% under the strict test, because its organisms are rarer in the MAG set.
- **Unassembled reads through the MAG index:** they match the same halophile species as the MAG set, many in GTDB-only genera (DSBN01, M55B175, GCA-2722315, DATFJG01). Methanolobus is the only methanogen genus in the MAG index, so Methanohalophilus, Methanococcoides and others still come from the NCBI fallback.
- **Still unclassified:** 45% and 56% of the unassembled pairs. Plausible causes are lineages absent from both indexes, eukaryotes (neither index has them; nr_euk would), and reads from non-coding DNA.

**Recommendation for all 39 samples:** mags (all 1,455 MAGs) + refseq_ref, run locally. refseq_ref needs 66 GB RAM; at about 4 min per M pairs on 16 threads, all ~1.04 G pairs take about 1–3 days, and the unassembled pairs alone about half of that. Poplar is not needed. kaiju-multi would load the index once for all samples.
