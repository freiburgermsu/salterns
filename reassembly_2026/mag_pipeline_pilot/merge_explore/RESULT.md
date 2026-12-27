# Can quality-passing MAGs absorb the failing cluster genomes? (pilot R2A_B_H2O.v2, 2026-12-06 CST)

Andrew asked (~10:40 AM CST): would merging cluster genomes that fail the quality cut-off into a taxonomically
identical quality-passing MAG improve it? Three routes:
- the cluster's contigs or reads join the MAG;
- the cluster's abundance is added to that MAG;
- where several passing MAGs share the cluster's clade, the abundance is split evenly across them.

The goal is to capture as much of the unbinned and unassembled sequence as possible in the passing MAGs.

Run: the pilot's step 8/9 output (prFBA mag_pipeline runs/R2A_B_H2O.v2).
- That run was refined under competitive:003, and step 8 clustered a 2 M-pair random subsample of the 19,062,088
  uncredited pairs. Read counts here are scaled ×9.531 to the whole pool.
- Andrew has since chosen combined:031 and step 8 on all reads, so these numbers will move. The method won't.
- Code: `merge_ceiling.py` (phase 1, no CheckM2) and `merge_qc.py` (phase 2, CheckM2 + GUNC), both read-only on the run.
  Outputs: `out/R2A_B_H2O.v2/`.

## Phase 1: where the clustered reads would go (ceiling, no quality test)

Taxonomy:
- **Clusters:** GTDB r226 lineage of their references, via the BV-BRC map, at the rank where all references agree,
  capped at the cluster's own tier.
- **MAGs:** GTDB-Tk r232, plus the r226 lineage of their step-6 reference group.
- **Mapping coverage:** 60 % of cluster references map to GTDB (3,531 of 5,847). 832 clusters have none mapped and
  land in "unknown".
- **Check:** the 72 cluster genomes on a MAG's reference match the pipeline's count exactly.

All 27,080,937 read pairs: 29.6 % are already in MAGs (binned + recruited); 11.2 % are clustered by step 8
(scaled 3,033,627).

| bucket (one per cluster) | clusters | pairs (2 M subsample) | scaled | % of all pairs |
|---|---|---|---|---|
| the passing cluster genome (cluster.0027) | 1 | 1,160 | 11,056 | 0.04 |
| same reference as a passing MAG (species tier) | 14 | 40,685 | 387,771 | 1.43 |
| same species as a passing MAG, other reference | 0 | 0 | 0 | 0 |
| same reference/species as a FAILING MAG only | 41 | 53,397 | 508,929 | 1.88 |
| genus of one passing MAG, species unresolved | 33 | 15,063 | 143,566 | 0.53 |
| genus of passing MAG(s), a different species | 12 | 7,602 | 72,455 | 0.27 |
| family of one passing MAG (genus differs or unresolved) | 586 | 41,038 | 391,135 | 1.44 |
| family holds no passing MAG | 1,603 | 92,321 | 879,916 | 3.25 |
| taxonomy unknown | 1,017 | 67,023 | 638,799 | 2.36 |

- **No clade holds two or more passing MAGs.** The 12 passing MAGs fall in 12 different families. So the
  "split across several MAGs" case does not arise in this sample: even and proportional splits are identical.
  It may arise in other samples.
- **Species-level matches are all the MAG's own reference.**
  - 90 % of these pairs belong to maxbin2.Bin.015 (Marinobacterium_E): +9.3 % on its abundance.
  - The rest: metabat2.bin.043 +20.9 %, maxbin2.Bin.054_sub +7.9 %, metabat2.bin.028 +4.5 % (depth-based baseline,
    calibrated to read_flow's binned total).
- **These reads were seen by step 6 and rejected.**
  - 37,074 of the 40,685 pairs had the target MAG as their best hit but fell below the species identity cut
    (median identity 0.980; 5–95 %: 0.927–0.993; cut 0.995). 93 % are LOW_IDENTITY.
  - So crediting them to the MAG is the same as lowering step 6's identity cut for pairs whose best hit is that MAG.
  - At 93–99 % identity they are the same species but not the same genome: another strain of it.
- **Genus-level, species unresolved (upper bound; may be other species):**
  - maxbin2.Bin.017 (Actinomarina) +34.7 %, metabat2.bin.043 +48.4 %, metabat2.bin.045 +9.5 %,
    metabat2.bin.004 +8.9 %, others ≤ 2 %.
- **Failing MAGs' species (1.9 % of pairs)** go mostly to maxbin2.Bin.025 (Pelagibacter; cluster.0001, 28,663 pairs)
  and maxbin2.Bin.049 (cluster.0003, 18,612). They count only if those MAGs pass QC.

## Phase 2: does adding a cluster's contigs improve the MAG? (CheckM2 + GUNC)

Design:
- Each passing MAG with a candidate cluster is tested as MAG + the cluster genome's member contigs
  (pool/cluster_bins).
- Each is compared with the MAG alone, re-run in the same CheckM2 batch. The controls reproduced the pool's values
  exactly.
- The judge is the pipeline's own QC gate (prod_gate_2026-12-04 qc.gate: contamination may rise ≤ 1, GUNC must not
  flip to fail, completeness compared under the control's model). "Improves" additionally requires
  ΔQ = Δcompleteness − 5 Δcontamination > 0.

Candidates: every built species-tier cluster on a passing MAG's reference (5 MAGs); the largest genus-level cluster
per passing MAG (10 MAGs); and both together where a MAG has both.

GUNC (same DB and settings as qc.py; pass = GUNC's own pass.GUNC call) passes every control and every merge except
the two that add cluster.0037 to bin.043. Those fail at phylum level (clade separation 0.81 and 0.75; bin.043 alone
scores 0.16 and passes). Bin.015 + cluster.0000 passes only narrowly (0.44 against GUNC's default cut of 0.45).

| MAG + cluster(s) | level | contigs (kb) | MAG before | after | Δcompl / Δcontam | ΔQ | gate | KEEP/HQ after |
|---|---|---|---|---|---|---|---|---|
| maxbin2.Bin.015 + cluster.0000 | species | 828 (4,812) | 82.3 / 2.4 | 94.8 / 32.7 | +12.5 / +30.2 | −139 | reject | fails |
| metabat2.bin.043 + cluster.0037 | species | 73 (235) | 65.6 / 1.4 | 68.9 / 4.1 | +3.3 / +2.6 | −9.7 | reject (+ GUNC fail) | fails (GUNC) |
| maxbin2.Bin.054_sub + cluster.0047 | species | 35 (100) | 92.0 / 0.0 | 93.2 / 3.4 | +1.2 / +3.3 | −15.6 | reject | HQ |
| metabat2.bin.028 + cluster.0043 | species | 43 (145) | 98.6 / 0.0 | 98.1 / 0.7 | −0.5 / +0.7 | −4.0 | accept (worse) | HQ |
| maxbin2.Bin.017 + clusters 0791, 0834 | species | 10 (21) | 93.0 / 2.0 | 93.0 / 2.1 | 0 / +0.1 | −0.5 | accept (no change) | HQ |
| metabat2.bin.004 + cluster.0041 | genus | 37 (79) | 96.7 / 0.0 | 99.9 / 0.7 | +3.2 / +0.6 | +0.03 | accept | HQ |
| maxbin2.Bin.015 + cluster.0026 | genus | 214 (877) | 82.3 / 2.4 | 88.4 / 24.9 | +6.1 / +22.5 | −106 | reject | fails |
| maxbin2.Bin.017 + cluster.0005 | genus | 166 (479) | 93.0 / 2.0 | 92.8 / 24.2 | −0.3 / +22.2 | −111 | reject | fails |
| maxbin2.Bin.027 + cluster.0046 | genus | 86 (628) | 99.7 / 0.3 | 99.5 / 3.5 | +0.2* / +3.2 | −16 | reject | HQ |
| metabat2.bin.016 + cluster.0141 | genus | 33 (152) | 83.9 / 2.0 | 84.7 / 8.9 | +0.8 / +6.8 | −33 | reject | MQ |
| metabat2.bin.043 + cluster.0018 | genus | 106 (269) | 65.6 / 1.4 | 67.9 / 4.0 | +2.4 / +2.6 | −10.6 | reject | MQ |
| metabat2.bin.045 + cluster.0021 | genus | 120 (265) | 98.8 / 1.0 | 99.1 / 9.0 | −3.2* / +8.0 | −43 | reject | MQ |
| metabat2.bin.050 + cluster.0160 | genus | 20 (64) | 97.3 / 0.0 | 95.7 / 0.1 | −1.6 / +0.1 | −2.0 | accept (worse) | HQ |
| concoct.bin.090 + cluster.0186 | genus | 24 (113) | 98.2 / 0.0 | 97.9 / 0.1 | −0.2 / +0.0 | −0.4 | accept (no change) | HQ |
| maxbin2.Bin.015 + clusters 0000, 0026 | both | 1,042 (5,688) | 82.3 / 2.4 | 94.8 / 46.7 | +12.5 / +44.3 | −209 | reject | fails |
| maxbin2.Bin.017 + clusters 0791, 0834, 0005 | both | 176 (500) | 93.0 / 2.0 | 92.7 / 24.3 | −0.3 / +22.3 | −112 | reject | fails |
| metabat2.bin.043 + clusters 0037, 0018 | both | 179 (504) | 65.6 / 1.4 | 81.0† / 6.2 | +6.0 / +4.8 | −17.9 | reject (+ GUNC fail) | fails (GUNC) |

\* Under the control's model (specific). The "after" column shows the model CheckM2 chose for the merged genome.
† General model.

Full table: `out/R2A_B_H2O.v2/merge_qc/merge_qc.tsv`.

## Answer for this sample

1. **Merging contigs does not improve the passing MAGs.**
   - Every species-level merge either leaves the MAG unchanged or raises contamination faster than completeness.
   - The biggest one shows why. cluster.0000 is built on Bin.015's own reference, but it is 4.8 Mbp (Bin.015 is
     2.5 Mbp) and 48 % complete / 16 % contaminated on its own. Adding it lifts Bin.015 to 94.8 % complete but
     32.7 % contaminated.
   - That is the signature of a second strain population of the same species: duplicated marker genes, not
     Bin.015's missing parts. Step 6's recruit-qc gate had already reverted 20 of bin.043's candidate contigs for the
     same reason.
   - Even a small species-level cluster can carry other lineages: bin.043 + cluster.0037 (235 kb, on bin.043's own
     reference) fails GUNC at phylum level.
   - One genus-level merge (bin.004 + cluster.0041) passes the gate with ΔQ = +0.03, which is within CheckM2's noise.
2. **Adding abundance is the route that captures reads.**
   - At species level (the MAG's own reference): about 1.4 % of all read pairs. Mostly Bin.015 (+9 %), with
     smaller gains for bin.043, Bin.054_sub and bin.028.
   - These are the MAG's species at 93–99 % identity, so it is species-level abundance, not the MAG genome's.
   - A cleaner way to get the same result: relax step 6's identity cut for pairs whose best hit is a passing MAG,
     or report species-level abundance beside the strict MAG abundance.
3. **Genus-level credit is an upper bound** (+0.5 % of pairs). The species is unresolved and some are certainly
   other species: the same genus with a resolved different species holds another 0.27 %.
4. **The rest (≈ 7 % of all pairs) has no passing MAG in its family, or no GTDB taxonomy.** Neither merging nor
   abundance transfer can put it in a passing MAG. Most uncredited pairs (84 % of step 8's sample) have no hit at
   all.

## Next

- Not tested here: merges into the failing MAGs (1.88 % of pairs, more than the 1.43 % tested), e.g. Bin.025 +
  cluster.0001 and Bin.049 + cluster.0003, to see whether a failing MAG could be lifted over the cut. This costs
  one more CheckM2 + GUNC batch; not run without a go-ahead.
- Rerun both scripts on the combined:031 + all-reads run once it exists (`--run-dir`).
- Phase 1 per sample is cheap; phase 2 costs one CheckM2 + GUNC batch per sample.
- If species-level abundance is wanted: report it as a separate column (MAG + same-species reads) so the strict
  MAG abundance stays as it is.
