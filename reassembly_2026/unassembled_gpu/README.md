# Unassembled reads placed on the salterns MAGs (GPU campaign, 2026-12-04)

The prFBA GPU campaign (`~/Documents/prFBA/unassembled_campaign/`) took every read pair of the 39 salterns metagenomes that does not assemble and asked which salterns MAG it came from. A pair is unassembled when neither mate is covered over ≥ 90 % of its length at ≥ 90 % identity by a contig ≥ 1 kb of its own sample's assembly. Each pair then goes through two tiers:

- **own:** the sample's own MAGs.
- **dataset:** all 1,455 salterns MAGs, folded into the 585 final585 species.

A pair stops at the first tier that gives it a leaf (species) call. The call levels are:

| Call | Best hit |
|---|---|
| Leaf | ≥ 95 % identity |
| Family | 80–95 % identity |
| Higher | ties resolved to their common ancestor (LCA) |
| U (unplaced) | none of the above |

Tier 3 (external genomes, `TIER3.md`) has **not** run.

**Where the data are:**
- The results are on FM only, in `~/Documents/unassembled_nt_lca/salterns/runs/<sample>/` (not in this repository).
- Work was split across machines; the copies on FM are the ones listed here:
  - FM ran 15 samples: R2A and R2 sediments, plus some waters.
  - TF ran 10: R1_A_D1/D2, R2_A_D1/D2, R2_B_D2, SF2_A_D1/D2, R2A_A_H2O, R2A_C_H2O and R2_restored_D_shore.
  - poplar's H100s ran 14: the other R1 and SF2 samples.
- R1_A_D1 and R1_A_D2 also ran on poplar and gave identical final counts. FM keeps TF's copy.

**Checks (2026-12-04):**
- For all 39 samples, the rows in `final.parquet` equal the unassembled pairs, which equal the sum of the manifest's final counts.
- All 39 used the same dataset-tier genome list.
- The poplar folders match FM file for file.

`summarize_unassembled_gpu.py` (≈ 1 min, 1.7 GB RAM) counts only `final.parquet`; the per-tier tables overlap between tiers, so it does not add them. It writes to `results/`:

| File | Content |
|---|---|
| `tiers_by_sample.tsv` | per sample: pairs, unassembled share, own/dataset leaf/clade and U (counts, fractions of unassembled and of total) |
| `taxa_by_sample.tsv` | per sample × tier × node: lineage, call depth, pairs |
| `families_by_sample.tsv` | per sample × family (calls at family level or deeper) |
| `guilds_by_sample.tsv` | per sample × guild (final585 flags): unassembled pairs with a leaf call on the guild's species, against the guild's CoverM pairs (`abundance_final/final585_read_count.tsv`, reads ÷ 2); plus lineage rows (column `scope`) |
| `summary.json` | ranges by group |

Two follow-up checks on *Methanolobus* (2026-12-04):

| Script | Output |
|---|---|
| `methanolobus_readjoin.py` | `methanolobus_readjoin_R2_A_D1.json`: R2_A_D1's reads mapped with minimap2 to the *Methanolobus* representative (`R2_A_D1.methanolobus_rep.paf.gz`, CoverM thresholds), joined by read ID to the GPU leaf calls |
| `subthreshold_check.py` | `subthreshold_<sample>.json`: the longest stored match of 200,000 random subthreshold U pairs (R2_A_D1, SF2_A_D1) |
| `methanolobus_positions.py` | `methanolobus_positions.tsv`: for each sample and *Methanolobus* MAG, where the leaf pairs land (10 kb windows hit against the number expected if spread evenly) and how many sit on an (AAT)n repeat |

## What the results say (2026-12-04, checked with the prFBA session prfba-8e)

**1. Most unassembled pairs have no MAG hit that passes the 0.8/0.8 gate.** U means the best mate has no hit to any salterns MAG at ≥ 80 % identity over ≥ 80 % of its length (and ≥ 50 columns). U also holds reads with only partial hits, so "no MAG relative at ≥ 80 % nucleotide identity" would overstate it slightly.

| Group | Unassembled share of all pairs | U share of unassembled | U share of all pairs |
|---|---|---|---|
| 12 unrestored cores (R1, R2; D1 and D2) | 35–62 % | 65–75 % | 24–43 % |
| R2A sediments | 60–92 % | 87 % (pooled) | 53–78 % |
| SF2 sediments | 72–88 % | 90 % (pooled) | 64–81 % |
| Waters | 9–74 % | 62–94 % (by site) | 6–67 % |

- By the dataset tier's `by_reason`, 16–35 % of U pairs touch no MAG (`no_hit`) and 65–84 % touch one below the gate (`subthreshold`).
- Those touches are mostly a single seed (`subthreshold_check.py`). In a random 200,000 of R2_A_D1's subthreshold pairs, the longest stored match has a median of 21 bases (seeds are 19), and only 12.3 % align over ≥ 50 bases (10.9 % in SF2_A_D1).
- So nearly all of U has no relative among the MAGs at the nucleotide level.
- The bound is conservative: assembled pairs also include unbinned contigs.
- U plus the share of reads CoverM recruits to the 585 species (`abundance_final/final585_relabund.tsv`) is at most 0.88 in every sample, so the two measures are consistent.
- The final585 MAGs recruit 37–54 % of reads in the 12 unrestored cores but only 6–25 % in R2A and SF2 sediments. There, 53–81 % of all reads are U. The MAG-based models describe a minority of the R2A and SF2 communities.

**2. What the placed unassembled pairs are** (share of the group's unassembled pairs, calls at family level or deeper):

| Group | Leading families | Leading classes |
|---|---|---|
| R1 and R2 sediments | Rhodobacteraceae 5 %, then Haloferacaceae, Balneolaceae, Pirellulaceae | Alphaproteobacteria, Bacteroidia and Halobacteria, 3.5–5.6 % each |
| R2 waters | Haloferacaceae 13 %, Haloarculaceae 5 % | Halobacteria 19 % |
| R2A waters | Balneatricaceae 6 % | — |
| R2_restored water | S36-B12 (Actinomycetes) 36 % | — |
| R2A and SF2 | ≤ 1.1 % each (Rhodobacteraceae, Flavobacteriaceae, Desulfobacteria lineages) | — |

**3. *Methanolobus*: unassembled in the single-sample assemblies, assembled in the co-assemblies.**
- All four *Methanolobus* MAGs are one species: *Methanolobus* sp020055655, R1_A_D1__concoct.bin.007 and three others.
- **R2 samples:** their only own-tier *Methanolobus* is the R2 co-assembly MAG `R2_sediment__concoct.bin.079`. Its reads fail the 90 %/90 % test against the sample's own contigs ≥ 1 kb, yet get leaf calls on the co-assembly MAG.
- **Ratio of *Methanolobus* unassembled leaf pairs to the MAG's CoverM pairs (reads ÷ 2):**
  - 0.93–1.06 in R2_A_D1, R2_A_D2, R2_B_D2, R2_C_D2 and the R1 waters. In those samples nearly every *Methanolobus* read is unassembled (90.5 % by read ID in R2_A_D1).
  - About 0.4 in R2_B_D1 and R2_C_D1, where most of it assembled.
  - The R1 waters have no co-assembly MAGs in their own lists, so their calls come from the dataset tier.
  - 0.008 in R1_A_D1/D2, the samples the MAG was binned from.
- **What that ratio shows.** CoverM maps all reads to the 585 representatives, assembled or not, so the unassembled leaf pairs are reads CoverM already counts, not extra ones. MAG-based *Methanolobus* abundance is not lowered by assembly failure.
- For the MPn consumers and betaine reducers this is only a ratio (below). It has not been joined by read ID, and those guilds have several MAGs per species, while CoverM maps only to the representative.
- **Read-level check (R2_A_D1, one sample against one genome).** R2_A_D1's reads were mapped with minimap2 `-x sr` to the *Methanolobus* representative alone, at CoverM's thresholds (≥ 95 % identity, ≥ 75 % aligned):
  - 97.0 % of the GPU *Methanolobus* leaf pairs (10,379 of 10,700) are among the 11,503 pairs that map to the representative. The other 321 likely lie in regions of the co-assembly MAG absent from the representative.
  - 90.5 % of the pairs that map to the representative are unassembled. All but 33 of those carry a GPU *Methanolobus* leaf call.
  - The mapping was not competitive like CoverM's 585-genome index, so it slightly over-recruits.
- **Small ratio differences have known causes** (prFBA):
  - CoverM counts mates, halved here, while the GPU counts a pair hit by either mate.
  - The GPU coverage gate is 0.80, CoverM's 0.75.
  - A tie with a close non-grouped relative becomes a genus call, not a leaf.
- **Pooled ratios over the 12 unrestored cores:**

| Guild | Unassembled leaf pairs ÷ CoverM pairs |
|---|---|
| *Methanolobus* | 0.29 |
| MePn consumers | 0.17 |
| Betaine reducers | 0.18 |

- **Comparison with the mcrA read survey** (`read_markers/results/mcrA_taxonomy_by_sample.tsv`; only the *Methanolobus*-assigned mcrA reads):
  - **Agrees** in R2_A_D1, R2_B_D2, R2_C_D2 and the R1 waters (100 % of mcrA reads unassembled), and in R1_A_D1/D2 (0–6.5 %).
  - **Disagrees** in five samples:

| Sample | mcrA reads unassembled | Genome-wide ratio |
|---|---|---|
| R1_B_D2 | 2 % | 0.70 |
| R1_C_D1 | 0 % | 0.28 |
| R1_C_D2 | 100 % | 0.38 |
| R2_B_D1 | 100 % | 0.37 |
| R2_restored_C_black | 4 % | 0.23 |

  - mcrA is one locus of 20–55 reads per sample. A local assembly gap or contig there need not match the genome-wide picture, so the disagreements are expected noise rather than a contradiction.

**4. The extra mcrA is most likely not within 80 % nucleotide identity of any salterns MAG** (a count argument; the survey's mcrA reads were not joined to the U reads by read ID).
- The read survey puts mcrA copies at 1.74× the *Methanolobus* MAG.
- Only 4,587 unassembled pairs in the 12 unrestored cores get Methanosarcinaceae or *Methanolobus* family or genus calls (80–95 % identity), against 94,603 *Methanolobus* leaf pairs.
- The non-*Methanolobus* methanogens the survey finds at the protein level (*Methanohalophilus*, *Methanococcoides*, Methanomicrobiales) therefore most likely sit in U. Many are probably among its subthreshold alignments.
- Only tier 3 (external genomes) or a protein-level search (the Kaiju pilot) can place them.

**5. The low-count excess is one (AAT)n microsatellite.**
- Where *Methanolobus* is nearly absent (SF2, R2A, waters), it got tens to hundreds of leaf pairs, 2–12.7× the CoverM count.
- Located through the lean store (`methanolobus_positions.py`), those pairs pile onto one 10 kb window of two of the four MAGs:
  - `R1_sediment__concoct.bin.101` contig k127_836825 near 4.9 kb;
  - `R1_A_D2__concoct.bin.112` NODE_879 near 30.2 kb.
  - The pairs are short or partial (median 92–107 aligned columns).
- Both windows hold the same ~120 bp (AAT)n simple-sequence repeat (GC 0.23–0.25). Reads from any organism carrying such a repeat hit it at ≥ 95 % identity.
- Over the 39 samples, 1,020 of 116,932 *Methanolobus* leaf pairs sit on it. Removing them brings every rare sample's ratio to CoverM into 0.5–1.4.
- In the samples where *Methanolobus* is abundant, the pairs spread over 279–280 of 282–284 windows, as an even spread predicts.
- A count floor would be the wrong fix: R1_A_D1/D2, the MAG's home samples, have only 593 and 662 unassembled *Methanolobus* pairs because the MAG assembled there.
- The general fix is the prFBA session's call: low-complexity masking of the GPU index, or a positional (breadth) test per MAG. The same repeat class may inflate other rare taxa.

**Comparability.**
- All 39 runs used the same knobs: unassembled rule 1 kb / 0.90 / 0.90; tier knobs `cov_min` 0.8, `id_floor` 0.8, `t_species` 0.95, `t_family` 0.8, `max_ties` 20.
- All 39 used the same dataset-tier genome list.
- Machine is confounded with site, but the duplicate R1_A_D1/D2 runs on TF and poplar gave identical counts.

## Answers from the prFBA session (2026-12-04)
- **Unit.** Every tier works per pair: the best single-mate alignment per (pair, genome), with the gates applied to that mate. The `reads_*` columns of the per-tier tables, the manifest's `final` and `final.parquet` all count pairs.
- **Taxids are not shared across tiers.** Each tier numbers its own taxonomy: `db_own` is per sample, while `db_dataset` is shared by all 39 samples. The script joins through each tier's `nodes.tsv` lineage, which is correct.
- **Own-tier leaf calls despite the 90 %/90 % assembly test** have two sources:
  - mates aligning over 80–90 % of their length to a contig of the sample's own MAG (contig ends, untrimmed tails);
  - own lists that include co-assembly MAGs, whose contigs are not in the sample's assembly. This is the *Methanolobus* case in R2.

## Open
- Tier 3 (external genomes) waits on Andrew's decisions (`~/Documents/prFBA/unassembled_campaign/TIER3.md`). It, or a protein-level search of U, is the way to place the non-*Methanolobus* methanogens.
- Masking for the (AAT)n class of artefact (point 5).
- New organisms in the unbinned and unassembled reads are not yet counted. The prFBA `mag_pipeline` builds probabilistic genomes for unbinned fragments and read clusters (steps 7–9), but it has run steps 1–6 only, on one pilot sample (R2A_B_H2O).
  - Pilot step 6 (`runs/R2A_B_H2O.v2/recruit/summary.json`): of 50,463 unbinned contigs (130.9 Mbp), 735 (2.8 Mbp) joined 18 MAGs; 11,155 (42.9 Mbp) hit the sample's database but failed a gate (5,270 below the identity gate, 4,911 whose best hit is a panel reference that is no MAG's own species, the rest on coverage or ambiguity); 38,573 (85.2 Mbp) hit neither the 28 MAGs nor their 85 references. That is a lack of hits in one water sample, not an organism count.
  - The step-8 cluster rule (`nbhd-pre-85`) passed its simulation on 2026-12-04 at 8:02 AM CST (`validation/cluster_sim/CALIBRATION.json`; ARI 0.72, purity 0.87), under the criterion as amended on 12-03 before the full run. Under the criterion as first declared, the gene-capture test (C1) fails.
  - The same simulation shows that a cluster count is not an organism count: 120 simulated genomes gave 1,913 genome-sized clusters, led by 95 of them (median 6 clusters each, up to 374), and 0 of 8 groups of close relatives were separated (C4, reported, not gating). Clusters have to be merged into organisms, and genomes de-duplicated across samples, before counting.
