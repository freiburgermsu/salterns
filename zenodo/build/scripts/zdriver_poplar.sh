#!/usr/bin/env bash
# Two lanes x 16 zstd threads (<= 32 threads on poplar), nice 10. Each lane builds its archives in order.
ST=/scratch1/afreiburger/salterns_2026/zenodo_staging
Z=$ST/work/zarchive.sh
lane() { for spec in "$@"; do n=${spec%:*}; l=${spec#*:}; [ -e $ST/work/status/$n.done ] && continue; bash $Z $ST $n $l 16; done; }
lane genes_prodigal_assemblies39:19 qc_taxonomy_secondpass:19 read_survey_v1:19 community_ko_assembly_based:19 \
     run_records_poplar:19 kofam_MAGs_hmmsearch:3 read_survey_v2_diamond_hits_part1:3 community_ko_full_run_stopped_partial:19 &
lane assemblies_persample39:19 genes_prodigal_MAGs:19 dram_species_reps558:19 read_survey_v2:19 binning_secondpass:19 \
     bakta_test9:19 read_survey_v1_diamond_hits:3 read_survey_v2_diamond_hits_part2:3 &
wait
touch $ST/work/status/ALL_FINISHED
