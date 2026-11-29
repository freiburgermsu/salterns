# Salterns: methane sources in unrestored hypersaline salterns

Code, data tables and the review documents for the salterns manuscript. The manuscript asks which substrates and metabolisms explain the methane emitted by unrestored solar salterns in South San Francisco Bay. The sites are unrestored salterns R1 and R2, the restored saltern SF2, and the reference wetland R2A.

This repository was split from the `salterns/` folder of [ModelSEED/MicrobiomeNotebooks](https://github.com/ModelSEED/MicrobiomeNotebooks) on 2026-11-26, keeping that folder's commit history.

## Where things are

| What | Where |
|---|---|
| Which script makes each figure and table | [`FIGURES.md`](FIGURES.md) |
| Re-assembly, re-binning, MAG quality and taxonomy (GTDB R232) | `reassembly_2026/` ([README](reassembly_2026/README.md)), `MAG_QC/` |
| Read survey of the gene panel (DIAMOND over all reads) | `reassembly_2026/read_markers_v2/` (v1: `read_markers/`) |
| Methylated-compound gene panel: Figure 1, S4, S6, Tables S1, S4 | `reassembly_2026/community_ko/` |
| Metabolic models, Figure 7, Figure 10 synthesis | `reassembly_2026/modelling_2026/` |
| Abundance, guild correlations, network (Figures 8, 9, S8, S11) | `correlational/final585/` |
| Review documents, edit generators and Google Doc tools | `clauded_insights/` |
| Data deposit (Zenodo DOIs 10.5281/zenodo.24571881, .24571883, .24571885; manifest and upload script) | `zenodo/` |

The reads are public in NCBI SRA; Table S4 lists the accessions. The large derived data, including MAGs, assemblies, annotations and read-survey tables, are on Zenodo in three records: [part 1](https://doi.org/10.5281/zenodo.24571881) (MAGs, assemblies, binning, quality, taxonomy), [part 2](https://doi.org/10.5281/zenodo.24571883) (gene calls, annotations, read surveys, gene profiles, models) and [part 3](https://doi.org/10.5281/zenodo.24571885) (DIAMOND hit tables); `zenodo/MANIFEST.tsv` lists every archive. Run Python with the project's virtual environment.
