#!/usr/bin/env bash
# Build, test and checksum one archive from its symlink tree (made by zbuild.py plan).
# usage: zarchive.sh <stage dir> <archive name> <zstd level> [threads]
# Writes <stage>/archives/<name>.tar.zst and <stage>/work/status/<name>.{done,failed,json}.
set -uo pipefail
ST=$1; N=$2; LV=$3; TH=${4:-16}
A=$ST/archives/$N.tar.zst; S=$ST/work/status; L=$ST/work/lists/$N.tsv
mkdir -p $ST/archives $S; rm -f $S/$N.done $S/$N.failed
fail() { echo "$(date '+%F %T %Z') $N FAILED: $1" | tee $S/$N.failed; exit 1; }
t0=$(date +%s)
echo "$(date '+%F %T %Z') $N start (zstd -$LV -T$TH)" > $S/$N.log
( cd $ST/work/tree/$N && tar --sort=name --owner=0 --group=0 --numeric-owner -h -cf - $N ) \
  | zstd -$LV -T$TH -q -o $A.part || fail "tar|zstd"
mv -f $A.part $A
zstd -t -q $A || fail "zstd -t"
n_tar=$(zstd -dc $A | tar -tf - | grep -vc '/$') || fail "tar -t"
n_list=$(($(wc -l < $L) - 1))
[ "$n_tar" -eq "$n_list" ] || fail "file count tar $n_tar != list $n_list"
raw=$(tail -n +2 $L | awk -F'\t' '{s+=$3} END{printf "%d", s}')
size=$(stat -c %s $A); sha=$(sha256sum $A | cut -d' ' -f1); md5=$(md5sum $A | cut -d' ' -f1)
t1=$(date +%s)
printf '{"archive":"%s","bytes":%s,"raw_bytes":%s,"files":%s,"sha256":"%s","md5":"%s","compression":"zstd %s -%s -T%s","seconds":%s,"finished":"%s"}\n' \
  "$N.tar.zst" $size $raw $n_tar $sha $md5 "$(zstd --version | grep -o 'v[0-9.]*')" $LV $TH $((t1-t0)) "$(date '+%F %T %Z')" > $S/$N.json
echo "$(date '+%F %T %Z') $N done: $n_tar files, $size bytes" >> $S/$N.log
touch $S/$N.done
