# prFBA mag_pipeline pilot: what the contig audit did to existing MAGs (2026-12-04)

`pilot_audit_impact.py` reads the prFBA `mag_pipeline` pilot run (`~/Documents/prFBA/mag_pipeline/runs/R2A_B_H2O.v2`, read-only) and writes `results/pilot_audit_impact.json`. It also writes `results/rescued_vs_salterns.skani.tsv` (skani 0.3.2 `dist`, 8 threads, under nice).

## Scope

- One sample, R2A_B_H2O (an R2A water), and its 28 DAS Tool bins from the 2026 rollout.
- 11 of those bins passed KEEP and are in the salterns 1,455-MAG set.
- Steps 1–5 audit contigs (refinement); step 6 recruits unbinned contigs, then applies a CheckM2 gate.
- Steps 7–9 (genomes for unbinned fragments and read clusters) have not run.

## Results

| | Value |
|---|---|
| Contigs removed (steps 1–5, competitive rule) | 1,477 (4.17 Mbp) from 18 of 28 bins: 1,317 aligned to another genome but not to the bin's own reference, 145 matched another reference clearly better, 15 in bins without an own reference; 129 more flagged but kept by the QC gate |
| Of which from the 11 salterns MAGs | 51 contigs (0.18 Mbp, 3.5 % of removals) from 5 of them; recruitment then added 56 contigs (0.25 Mbp) to 7; 2 refused (maxbin2.Bin.036, metabat2.bin.043) |
| Median change in the 18 bins | contamination −1.07, completeness −1.26, Q +3.55 (matches prFBA's `final/REPORT.md`) |
| Bins losing more than 2 points of completeness | 7; worst maxbin2.Bin.055, 58.5 → 32.3 % |
| Recruitment (step 6) | 735 contigs (2.8 Mbp) offered to 18 bins; 284 (1.0 Mbp) kept in 13; 5 reverted (contamination +1.05 to +4.58) |
| The 11 salterns MAGs | maxbin2.Bin.017 lost 43 contigs (10 % of its length), contamination 6.1 → 2.0 % (now HQ); maxbin2.Bin.015 completeness 83.2 → 86.4 %; the other 9 move by less than 2 points |
| Bins newly passing KEEP | maxbin2.Bin.054_sub (HQ) and maxbin2.Bin.025; 99.6 % and 99.8 % ANI to SF2_A_H2O__metabat2.bin.033 and SF2_B_H2O__maxbin2.Bin.053, so neither is a new species |
| Still ≥ 10 % contaminated | 6 bins, none in the salterns set |
| KEEP / HQ | 11 → 12 → 13 / 7 → 9 → 9 (start → after refine → after recruit) |

## Caveats

- This is one sample, an R2A water, where the MAGs recruit few reads: 11 of the 1,455 salterns MAGs, all already below 10 % contamination (at most 6.1 %), so the small effect is partly selection.
- CheckM2 estimates carry about 2 points of error.
- Step-6 values use the CheckM2 model that the recruit gate chose. For two bins this differs from refine's iteration-0 model (Bin.055, Bin.060).
- None of these edits has been applied to the salterns MAG set, and abundances were not recomputed.
