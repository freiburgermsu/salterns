#!/usr/bin/env bash
# Stage the non-read mag_pipeline inputs of the 18 R1 + SF2 samples from poplar's rollout to FM (2026-12-04 CST).
# FM's salterns_rollout_local/rollout holds only the 21 R2A, R2 and R2_restored samples; the R1 and SF2 rollout
# lives on poplar. Copies go to a SEPARATE root (never into rollout/, DESIGN.md section 11), in the layout of
# prFBA mag_pipeline runs.salterns_inputs(), and are passed to `init` with --input KEY=PATH (run_all.sh).
# R1_A_D1 and SF2_C_D1 were imported into the rollout from the binning test: their contig2bin and depth come from
# binning_test/<S>, their scaffolds from tadpole_pilot/<S>/armC/spades (IMPORTED.json).
# Symlinked reads are copied as files (rsync -L). Re-running skips what is already complete (rsync).
# 6 R2/R2A samples were binned on poplar but FM's rollout holds their reads (and contigs only): R2_A_D1 R2_A_D2
# R2_B_D2 R2_restored_D_shore R2A_A_H2O R2A_C_H2O (found 12-04 11:20 AM CST). Their reads are md5-checked against
# poplar and symlinked from $LOCAL/reads instead of copied (run with SAMPLES="..." for them).
# The R1/SF2 reads are NOT copied (Andrew, 12-04 ~11:10 AM CST: "run the salterns reads jobs on whatever machine
# currently has those reads"): only their md5, size and poplar path go to <S>/READS_ON_POPLAR; the read sub-step of
# step 6 runs on poplar for them. STAGED = every non-read input is here and the bin md5s match poplar's.
set -euo pipefail
DST=${DST:-$HOME/Documents/salterns_rollout_local/rollout_poplar}
P=/scratch1/afreiburger/salterns_2026
LOCAL=$HOME/Documents/salterns_rollout_local/rollout
SAMPLES=${SAMPLES:-"R1_A_D1 R1_A_D2 R1_A_H2O R1_B_D1 R1_B_D2 R1_B_H2O R1_C_D1 R1_C_D2 R1_C_H2O
SF2_A_D1 SF2_A_D2 SF2_A_H2O SF2_B_D1 SF2_B_D2 SF2_B_H2O SF2_C_D1 SF2_C_D2 SF2_C_H2O"}
log() { echo "[stage $(date '+%F %T %Z')] $*"; }
r() { rsync -aL --partial --mkpath "poplar:$1" "$2"; }

for s in $SAMPLES; do
  d=$DST/$s
  log "$s"
  r "$P/rollout/$s/dastool/out/${s}_DASTool_bins/" "$d/dastool/out/${s}_DASTool_bins/"
  r "$P/rollout/$s/asm/contigs.fa" "$d/asm/contigs.fa"
  r "$P/rollout/$s/keep/" "$d/keep/"
  r "$P/rollout/qc/new/$s/" "$DST/qc/new/$s/"
  rm -f "$d/READS_ON_POPLAR.tmp"
  for m in map_1 map_2; do
    loc=$LOCAL/reads/$s/$m.fq.gz
    if [ -e "$loc" ]; then   # binned on poplar, but FM's rollout already holds the reads: link them once md5 matches
      a=$(ssh poplar "md5sum < $P/rollout/reads/$s/$m.fq.gz" | awk '{print $1}'); b=$(md5sum < "$loc" | awk '{print $1}')
      [ -n "$a" ] && [ "$a" = "$b" ] || { log "$s: $m md5 differs from FM's rollout copy ($a vs $b)"; exit 2; }
      mkdir -p "$DST/reads/$s"; ln -sfn "$loc" "$DST/reads/$s/$m.fq.gz"; log "$s: $m linked to FM's rollout copy (md5 $a)"
    else   # Andrew 12-04 ~11:10 AM CST: run the reads jobs on whichever machine has the reads -> they stay on poplar
      ssh poplar "md5sum < $P/rollout/reads/$s/$m.fq.gz; stat -L -c %s $P/rollout/reads/$s/$m.fq.gz" \
        | awk -v f="$P/rollout/reads/$s/$m.fq.gz" 'NR==1{m=$1} NR==2{print m "  " $1 "  poplar:" f}' >> "$d/READS_ON_POPLAR.tmp"
    fi
  done
  [ -e "$d/READS_ON_POPLAR.tmp" ] && mv "$d/READS_ON_POPLAR.tmp" "$d/READS_ON_POPLAR"   # md5, bytes, path of each mate
  if ssh poplar "test -e $P/rollout/$s/IMPORTED.json"; then
    r "$P/rollout/$s/IMPORTED.json" "$d/IMPORTED.json"
    r "$P/binning_test/$s/dastool/out/${s}_DASTool_contig2bin.tsv" "$d/dastool/out/${s}_DASTool_contig2bin.tsv"
    r "$P/binning_test/$s/depth/" "$d/depth/"
    r "$P/tadpole_pilot/$s/armC/spades/scaffolds.fasta" "$d/asm/spades/scaffolds.fasta"
    # rollout/qc/new/<S>/checkm1 of an imported sample holds qa.tsv only; its baseline lineage.ms (needed by
    # checkm1-fixed) is the binning test's, whose qa.tsv is the same file (12-06: R1_A_D1 failed without it)
    r "$P/binning_test/qc/new/$s/checkm1/out/lineage.ms" "$DST/qc/new/$s/checkm1/out/lineage.ms"
  else
    r "$P/rollout/$s/dastool/out/${s}_DASTool_contig2bin.tsv" "$d/dastool/out/${s}_DASTool_contig2bin.tsv"
    r "$P/rollout/$s/depth/" "$d/depth/"
    r "$P/rollout/$s/asm/spades/scaffolds.fasta" "$d/asm/spades/scaffolds.fasta"
  fi
  # local md5 of every staged file (kept beside the sample); the bin FASTAs are also checked against poplar's
  ( cd "$DST" && find -L "$s" $( [ -e "reads/$s" ] && echo "reads/$s" ) -type f \( -name '*.fa' -o -name '*.fasta' -o -name '*.tsv' -o -name '*.txt' \
      -o -name '*.fq.gz' \) -print0 | sort -z | xargs -0 md5sum ) > "$d.md5.local"
  ssh poplar "cd $P && { for f in \$(cd $P/rollout && find -L $s/dastool/out/${s}_DASTool_bins -type f -name '*.fa' | sort); do
      md5sum rollout/\$f; done; }" | awk '{print $1}' | LC_ALL=C sort > "$d.md5.bins.poplar"
  grep "_DASTool_bins/" "$d.md5.local" | awk '{print $1}' | LC_ALL=C sort > "$d.md5.bins.local"
  cmp -s "$d.md5.bins.poplar" "$d.md5.bins.local" || { log "$s: bin md5 mismatch"; exit 2; }
  touch "$d/STAGED"
  log "$s staged ($(du -shL "$d" $( [ -e "$DST/reads/$s" ] && echo "$DST/reads/$s" ) | awk '{print $1}' | paste -sd+))"
done
log "all staged"
