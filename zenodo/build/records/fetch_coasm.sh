#!/bin/bash
cd /home/freiburger/Documents/MicrobiomeNotebooks/salterns/reassembly_2026/local
O=/home/freiburger/Documents/MicrobiomeNotebooks/salterns/zenodo_staging_local/work/coasm_contigs
for p in R1_sediment:275645/317/1 R2_sediment:275645/356/1 R2A_sediment:275645/376/1 SF2_sediment:275645/378/1; do
  u=${p%%:*}; r=${p#*:}
  [ -e $O/$u.done ] && continue
  ~/Documents/py_venv/bin/python -I fetch_assembly.py "$r" $O/${u}.MEGAHIT.coassembly.contigs.fa > $O/$u.fetch.json 2> $O/$u.fetch.err && touch $O/$u.done || touch $O/$u.failed
done
touch $O/ALL_FETCHED
