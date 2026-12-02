#!/bin/bash
# Kaiju pilot, step 5b (poplar): Kaiju index of the final MAGs' Prodigal proteins, labelled with the GTDB taxon ids of
# 05_mag_taxonomy.py (mag_taxid.tsv; MAGs not in it, i.e. the excluded samples' own MAGs, are skipped).
# Sources: rollout per-MAG proteins (kofam_rollout/genes/<MAG>.faa, headers '<MAG>|<contig>_<n>') and the co-assembly
# MAGs (read_markers/genes/coasm520/coasm520.faa, headers 'coasm|<MAG>|<contig>_<n>'). Stop codons ('*') are removed.
# Usage: 05b_build_mag_index.sh <dir with mag_taxid.tsv nodes.dmp names.dmp> [threads]
set -euo pipefail
D=$1; TH=${2:-16}
S=/scratch1/afreiburger/salterns_2026
K=$S/kaiju_pilot/src/kaiju-1.10.4/bin
cd $D
awk -F'\t' 'NR==FNR { if (FNR > 1) tax[$1] = $2; next }
  /^>/ { h = substr($1, 2); n = split(h, a, "|"); mag = (a[1] == "coasm") ? a[2] : a[1];
         keep = (mag in tax); if (keep) { i++; print ">" i "_" tax[mag]; used[mag] = 1 }; next }
  keep { gsub(/\*/, ""); print }
  END { m = 0; for (k in used) m++; print i " proteins from " m " MAGs" > "mag_proteins.count" }' \
  mag_taxid.tsv $S/kofam_rollout/genes/*.faa $S/read_markers/genes/coasm520/coasm520.faa > mags.faa
cat mag_proteins.count
$K/kaiju-mkbwt -n $TH -a ACDEFGHIKLMNPQRSTVWY -o mags mags.faa > mkbwt.log 2>&1
$K/kaiju-mkfmi mags > mkfmi.log 2>&1
rm -f mags.bwt mags.sa
ls -la mags.fmi
echo done > INDEX_DONE
