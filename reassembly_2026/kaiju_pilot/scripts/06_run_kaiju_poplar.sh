#!/bin/bash
# Kaiju pilot, step 6 (poplar): classify the two 1 M-pair subsamples with one index (greedy, defaults, as step 02) and
# add lineage names. Index: nr (db/nr/kaiju_db_nr.fmi, NCBI taxonomy) or mags (magdb/mags.fmi, GTDB R232 taxonomy).
# mags_strict = magdb_strict (also without the R2 and R2A site co-assemblies).
# Usage: 06_run_kaiju_poplar.sh <nr|mags|mags_strict> [threads]
set -euo pipefail
DB=$1; TH=${2:-32}
P=/scratch1/afreiburger/salterns_2026/kaiju_pilot
K=$P/src/kaiju-1.10.4/bin
case $DB in
  nr) T=$P/db/nr; F=$T/kaiju_db_nr.fmi ;;
  mags) T=$P/magdb; F=$T/mags.fmi ;;
  mags_strict) T=$P/magdb_strict; F=$T/mags.fmi ;;
  *) echo "unknown index $DB"; exit 1 ;;
esac
for s in R2_C_D1 R2A_B_D1; do
  O=$P/out/$s; mkdir -p $O
  /usr/bin/time -v nice $K/kaiju -t $T/nodes.dmp -f $F -i $P/reads/$s/sub_1.fq.gz -j $P/reads/$s/sub_2.fq.gz \
    -z $TH -v -o $O/kaiju_$DB.out 2> $O/kaiju_$DB.time.log
  $K/kaiju-addTaxonNames -t $T/nodes.dmp -n $T/names.dmp -i $O/kaiju_$DB.out -o $O/kaiju_$DB.names.out \
    -r domain,phylum,class,order,family,genus,species 2> $O/kaiju_$DB.names.log
  gzip -f $O/kaiju_$DB.out $O/kaiju_$DB.names.out
done
echo done > $P/out/RUN_${DB}_DONE
