#!/usr/bin/env bash
ST=/home/freiburger/Documents/MicrobiomeNotebooks/salterns/zenodo_staging_local
Z=$ST/scripts/zarchive.sh
lane() { for spec in "$@"; do n=${spec%:*}; l=${spec#*:}; [ -e $ST/work/status/$n.done ] && continue; bash $Z $ST $n $l 16; done; }
lane assemblies_coassembly4:19 MAGs_original_450:19 binning_firstpass_kbase:19 species_clusters_abundance:19 run_records_workstation:19 &
lane MAGs_final_1455:19 MAGs_firstpass_1324:19 metabolic_models:19 kofam_MAGs_calls:19 qc_taxonomy_firstpass_original:19 &
wait
touch $ST/work/status/ALL_FINISHED
