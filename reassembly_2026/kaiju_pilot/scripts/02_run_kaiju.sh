#!/bin/bash
# Kaiju pilot, step 2: classify the 1 M subsampled read pairs of a sample with Kaiju 1.10.4 (greedy mode, defaults:
# -a greedy -e 3 -s 65 -m 11, low-complexity filter on) against the refseq_ref index (2026-09-17), then add the
# NCBI lineage (superkingdom..species).
# Usage: 02_run_kaiju.sh <sample> [threads]
set -euo pipefail
S=$1; TH=${2:-16}
K=/mnt/hot/kaiju/src/kaiju-1.10.4/bin
DB=/mnt/hot/kaiju/db/refseq_ref
W=/mnt/hot/kaiju/pilot/$S
cd $W
/usr/bin/time -v $K/kaiju -t $DB/nodes.dmp -f $DB/kaiju_db_refseq_ref.fmi -i sub_1.fq.gz -j sub_2.fq.gz -z $TH -v \
  -o kaiju.out 2> kaiju.time.log
$K/kaiju-addTaxonNames -t $DB/nodes.dmp -n $DB/names.dmp -i kaiju.out -o kaiju.names.out \
  -r superkingdom,phylum,class,order,family,genus,species
gzip -f kaiju.out kaiju.names.out
echo done > KAIJU_DONE
