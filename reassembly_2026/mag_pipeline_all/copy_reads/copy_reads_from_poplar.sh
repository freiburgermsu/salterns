#!/usr/bin/env bash
# Copy the raw reads of the 18 R1/SF2 salterns samples from poplar to FM /mnt/hot (2026-12-06, CST).
# Andrew 12-06 ~10:45 AM CST: step 8 runs on ALL uncredited read pairs, not a 2 M subsample; ~11:00 AM CST: "copy the
# files to FM as you suggested so that they are ready after the FM upgrade to run". Copies go through the existing poplar
# ControlMaster (no new ANL login). Each mate is checked against the md5 and size that stage_poplar.sh recorded from
# poplar in rollout_poplar/<S>/READS_ON_POPLAR; on success <S>/READS_ON_FM lists md5, bytes and the local path.
# READS_ON_POPLAR is left in place: it still routes step 6's read calls to poplar's GPUs (decision 2).
set -uo pipefail
STAGE=$HOME/Documents/salterns_rollout_local/rollout_poplar
DST=${DST:-/mnt/hot/salterns_reads_poplar}
log() { echo "[copy $(date '+%F %T %Z')] $*"; }
mkdir -p "$DST"
fail=0
for m in "$STAGE"/*/READS_ON_POPLAR; do
  s=$(basename "$(dirname "$m")")
  [ -e "$STAGE/$s/READS_ON_FM" ] && { log "$s: already copied"; continue; }
  ok=1; tmp=$STAGE/$s/READS_ON_FM.tmp; : > "$tmp"
  while read -r md5 bytes src; do
    f=${src#poplar:}; b=$(basename "$f"); d=$DST/$s; mkdir -p "$d"
    log "$s: $b ($bytes bytes)"
    for try in 1 2 3 4; do
      rsync -aL --partial --partial-dir=.rsync-partial "poplar:$f" "$d/$b" && break
      log "$s: rsync try $try failed; retrying in $((try*60)) s"; sleep $((try*60))
    done
    got=$(stat -c %s "$d/$b" 2>/dev/null || echo 0); h=$(md5sum < "$d/$b" | awk '{print $1}')
    if [ "$got" = "$bytes" ] && [ "$h" = "$md5" ]; then echo "$md5  $bytes  $d/$b" >> "$tmp"
    else log "$s: $b CHECK FAILED (bytes $got vs $bytes, md5 $h vs $md5)"; ok=0; fi
  done < "$m"
  if [ $ok = 1 ]; then mv "$tmp" "$STAGE/$s/READS_ON_FM"; log "$s: done, md5 ok"; else fail=1; fi
done
log "finished (fail=$fail); $(du -sh "$DST" | cut -f1) in $DST"
exit $fail
