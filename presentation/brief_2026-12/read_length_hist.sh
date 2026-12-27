#!/usr/bin/env bash
# read_length_hist.sh -- length histogram of every QC read the read survey searched (rollout/reads/<s>/map_{1,2}.fq.gz:
# BBDuk adapter trim, artifact/phiX filter, q-trim 10, minlen 45; each mate counted as one read, 2,084,152,888 in all).
# Runs on poplar, detached and niced (16 files at a time, ~3 threads each); writes one <sample>_<mate>.tsv
# (length <TAB> reads) per file, then DONE. Copy hist/ back to presentation/brief_2026-12/read_lengths/.
#   scp read_length_hist.sh poplar:/scratch1/afreiburger/salterns_2026/read_length_hist/
#   ssh poplar 'cd /scratch1/afreiburger/salterns_2026/read_length_hist && tmux new-session -d -s rlhist "nice -n 19 bash read_length_hist.sh > run.log 2>&1"'
set -euo pipefail
R=/scratch1/afreiburger/salterns_2026/rollout/reads
W=/scratch1/afreiburger/salterns_2026/read_length_hist
mkdir -p "$W/hist"
cd "$W"
one() {
  f=$1
  s=$(basename "$(dirname "$f")")
  m=$(basename "$f" .fq.gz)
  out="$W/hist/${s}_${m#map_}.tsv"
  [ -s "$out" ] && return 0
  pigz -dc -p 2 "$f" | mawk 'NR % 4 == 2 { c[length($0)]++ } END { for (l in c) print l "\t" c[l] }' | sort -n > "$out.tmp"
  mv "$out.tmp" "$out"
  echo "$(date '+%F %T') $s $m"
}
export -f one
export W
ls "$R"/*/map_1.fq.gz "$R"/*/map_2.fq.gz | xargs -P 16 -I{} bash -c 'one {}'
n=$(ls hist/*.tsv | wc -l)
echo "files: $n"
[ "$n" -eq 78 ] && touch DONE
