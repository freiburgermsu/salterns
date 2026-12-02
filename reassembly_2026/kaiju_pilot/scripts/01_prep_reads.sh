#!/bin/bash
# Kaiju pilot, step 1: subsample 1 M read pairs of a sample's BBDuk-trimmed reads (map_*.fq.gz, the reads the binning
# and the read survey mapped), map them with Bowtie2 (default end-to-end, as rollout/scripts/driver.py) to the sample's
# own second-pass assembly (contigs >= 1 kb), and write the primary alignments as name/flag/contig.
# Usage: 01_prep_reads.sh <sample> [threads]
set -euo pipefail
S=$1; TH=${2:-16}
RO=$HOME/Documents/salterns_rollout_local/rollout
ENV=$HOME/Documents/salterns_rollout_local/envs
W=/mnt/hot/kaiju/pilot/$S
mkdir -p $W && cd $W
if [ ! -s sub_2.fq.gz ]; then
  $ENV/bbtools/bin/reformat.sh in1=$RO/reads/$S/map_1.fq.gz in2=$RO/reads/$S/map_2.fq.gz \
    out1=sub_1.fq.gz out2=sub_2.fq.gz samplereadstarget=1000000 sampleseed=7 ow=t > reformat.log 2>&1
fi
if [ ! -s bt2/contigs.rev.2.bt2 ]; then
  mkdir -p bt2
  $ENV/bt_map/bin/bowtie2-build --threads $TH --seed 1 $RO/$S/asm/contigs.fa bt2/contigs > bt2/build.log 2>&1
fi
$ENV/bt_map/bin/bowtie2 -x bt2/contigs -1 sub_1.fq.gz -2 sub_2.fq.gz --threads $TH 2> bowtie2.log \
  | $ENV/bt_map/bin/samtools view -F 2304 - | cut -f1,2,3 | gzip > aln.tsv.gz
echo done > PREP_DONE
