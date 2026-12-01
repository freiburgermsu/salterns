#!/bin/bash
# copy each finished local archive (+ its status json and list) to poplar staging and verify sha256 there
L=/home/freiburger/Documents/MicrobiomeNotebooks/salterns/zenodo_staging_local
P=/scratch1/afreiburger/salterns_2026/zenodo_staging
ssh -o BatchMode=yes poplar "mkdir -p $P/work/status_local $P/work/lists_local"
while :; do
  for d in $L/work/status/*.done; do
    [ -e "$d" ] || continue; n=$(basename $d .done); [ -e $L/work/status/$n.pushed ] && continue
    rsync -a -e "ssh -o BatchMode=yes" $L/archives/$n.tar.zst poplar:$P/archives/ || continue
    scp -q -o BatchMode=yes $L/work/status/$n.json poplar:$P/work/status_local/ && scp -q -o BatchMode=yes $L/work/lists/$n.tsv poplar:$P/work/lists_local/
    want=$(grep -o '"sha256":"[0-9a-f]*"' $L/work/status/$n.json | cut -d'"' -f4)
    got=$(ssh -o BatchMode=yes poplar "nice -n 10 sha256sum $P/archives/$n.tar.zst" | cut -d' ' -f1)
    if [ "$want" = "$got" ]; then echo "$(date '+%F %T %Z') $n pushed, sha256 ok" | tee $L/work/status/$n.pushed; else echo "$(date) $n sha256 MISMATCH"; fi
  done
  [ -e $L/work/status/ALL_FINISHED ] && [ $(ls $L/work/status/*.done | wc -l) -eq $(ls $L/work/status/*.pushed 2>/dev/null | wc -l) ] && break
  sleep 60
done
touch $L/work/status/ALL_PUSHED
