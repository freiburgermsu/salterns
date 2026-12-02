#!/bin/bash
# Download a large S3 object in N parallel byte ranges with resume and retries, then join it and check the S3
# multipart ETag (md5 of the part md5s; part size given). Usage: fetch_s3_ranges.sh <url> <out> <etag> <part_MiB> [N]
set -uo pipefail
U=$1; OUT=$2; ETAG=$3; PMB=$4; N=${5:-12}
T=$(curl -sI "$U" | tr -d '\r' | awk -F': ' 'tolower($1)=="content-length"{print $2}')
C=$(( (T + N - 1) / N ))
fetch() {  # i start end
  local f=$OUT.part_$(printf %02d $1) want=$(( $3 - $2 + 1 )) tries=0
  while :; do
    local have=$(stat -c %s $f 2>/dev/null || echo 0)
    [ "$have" -ge "$want" ] && return 0
    [ $tries -ge 30 ] && { echo "part $1 gave up" >&2; return 1; }
    curl -sS -L --retry 5 --retry-delay 10 -r $(( $2 + have ))-$3 "$U" >> $f || true
    tries=$((tries + 1))
  done
}
pids=()
for i in $(seq 0 $((N - 1))); do
  s=$((i * C)); e=$((s + C - 1)); [ $e -ge $T ] && e=$((T - 1))
  fetch $i $s $e & pids+=($!)
done
rc=0; for p in "${pids[@]}"; do wait $p || rc=1; done
[ $rc -eq 0 ] || { echo FAILED_DOWNLOAD; exit 1; }
cat $(ls $OUT.part_* | sort) > $OUT && rm -f $OUT.part_*
[ "$(stat -c %s $OUT)" -eq "$T" ] || { echo FAILED_SIZE; exit 1; }
n=$(( ($(stat -c %s $OUT) + PMB*1048576 - 1) / (PMB*1048576) ))
got=$(for k in $(seq 0 $((n - 1))); do dd if=$OUT bs=1M skip=$((k * PMB)) count=$PMB status=none | md5sum | cut -c1-32; done \
      | tr -d '\n' | xxd -r -p | md5sum | cut -c1-32)-$n
[ "$got" = "$ETAG" ] && echo ETAG_OK || echo "ETAG_MISMATCH $got vs $ETAG"
