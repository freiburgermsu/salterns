#!/usr/bin/env bash
# One lane of the all-samples prFBA mag_pipeline run (steps 1-6, as the R2A_B_H2O pilot), 2026-12-04 CST.
# Andrew asked for the pilot to be applied to all samples. Agreed with the mag_pipeline session (prFBA MAG
# contamination pipeline, 12-04 ~10:40 AM and 11:05 AM CST): code snapshot prod_gate_2026-12-04 (steps 1-5 code
# byte-identical to prod_2026-12-04; recruit-qc gates the contig table), one lane while its fragments unit and the
# planted chain run, a new sample only while MemAvailable >= 110 GiB. The refine rule is not frozen yet, so the run
# has two phases:
#   PHASE=iter0   init + step 1 + iteration-0 QC (CheckM2 + GUNC) in $ROOT/<S>; rule-independent.
#   PHASE=refine  RULE=<rule>: clone-run $ROOT/<S> -> $ROOT/<S>.<rule> (hard-links iteration 0), then
#                 pipeline run --until recruit-qc there, then pipeline gate-check (must be state 'applied').
# Lanes of a phase share $ROOT/queue.<phase>.txt (flock; queue.refine.<rule>.txt for refine). Touch $ROOT/PAUSE to
# stop lanes taking new samples (a running one finishes). Status per sample: $ROOT/status/<S>.<phase>
# (RUNNING / DONE / FAILED), log $ROOT/logs/<S>.<phase>.log. R1/SF2 samples (staged from poplar by
# stage_poplar.sh into $STAGE, never into rollout/) are taken only once $STAGE/<S>/STAGED exists; so are the 6 R2/R2A
# samples binned on poplar (FM's rollout holds only their contigs and reads: no dastool/).
set -uo pipefail
ROOT=${ROOT:-$HOME/Documents/prFBA/mag_pipeline/runs/salterns_all}
SNAP=${SNAP:-$HOME/Documents/prFBA/mag_pipeline/runs/code_snapshots/prod_gate_2026-12-04/prFBA}
STAGE=${STAGE:-$HOME/Documents/salterns_rollout_local/rollout_poplar}
LOCAL=$HOME/Documents/salterns_rollout_local/rollout
PHASE=${PHASE:-iter0}
RULE=${RULE:-}
THREADS=${THREADS:-8}
MIN_AVAIL_GIB=${MIN_AVAIL_GIB:-110}
LANE=${LANE:-1}
PY=$HOME/Documents/py_venv/bin/python
export MAGP_GTDB_SKANI_DB=$HOME/Documents/prFBA/skani_db/skani_gtdb_r226-v0.3 GIT_OPTIONAL_LOCKS=0
case $PHASE in
  iter0) TAG=iter0 ;;
  refine) [ -n "$RULE" ] || { echo "PHASE=refine needs RULE"; exit 1; }
          # Andrew chose combined:031 (12-06 ~9:20 AM CST); RULE=combined here would run its DEFAULT parameters
          # (combined:019). combined:031 runs from prFBA mag_pipeline/tools/refine_lane.sh (the prFBA session's lane).
          [ "$RULE" = combined ] && { echo "RULE=combined = combined:019 (defaults); use prFBA tools/refine_lane.sh for combined:031"; exit 1; }
          TAG=refine.$RULE ;;
  *) echo "PHASE must be iter0 or refine"; exit 1 ;;
esac
Q=$ROOT/queue.$TAG.txt
mkdir -p "$ROOT/status" "$ROOT/logs"
log() { echo "[lane$LANE $TAG $(date '+%F %T %Z')] $*"; }
avail_gib() { awk '/MemAvailable/ {printf "%d", $2 / 1048576}' /proc/meminfo; }
ready() {   # inputs on FM: the local rollout, or a finished staging copy; for refine also a finished iteration 0
  { [ -d "$LOCAL/$1/dastool" ] || [ -e "$STAGE/$1/STAGED" ]; } || return 1
  [ "$PHASE" = iter0 ] || grep -q '^DONE' "$ROOT/status/$1.iter0" 2>/dev/null
}

pop() {   # next ready sample; the others stay in the queue in order
  exec 9>"$Q.lock"; flock 9
  local s="" rest=()
  while read -r q; do
    [ -z "$q" ] && continue
    if [ -z "$s" ] && ready "$q"; then s=$q; else rest+=("$q"); fi
  done < "$Q"
  if [ -n "$s" ]; then   # truncates to empty when s was the last one (printf of an empty array writes a blank line)
    if [ ${#rest[@]} -gt 0 ]; then printf '%s\n' "${rest[@]}"; fi > "$Q"
  fi
  flock -u 9; exec 9>&-
  echo "$s"
}

step() {   # step <status file> <log> <what> cmd...: run one command, record a failure
  local st=$1 lg=$2 what=$3; shift 3
  log "$what: $*" >> "$lg"
  /usr/bin/time -f "$what: wall %e s, maxrss %M KB" "$@" >> "$lg" 2>&1
  local rc=$?
  [ $rc -eq 0 ] || echo "FAILED $what rc=$rc $(date '+%F %T %Z')" > "$st"
  return $rc
}

do_iter0() {
  local s=$1 run=$ROOT/$1 st=$2 lg=$3 extra=()
  if [ ! -e "$run/run.json" ]; then
    if [ ! -d "$LOCAL/$s/dastool" ]; then   # staged copy of poplar's rollout: every input of runs.salterns_inputs()
      mapfile -t extra < <($PY -c "
import sys; sys.path.insert(0, '.')
from mag_pipeline import runs
for k, v in runs.salterns_inputs('$s', rollout='$STAGE').items():
    if k not in ('sample', 'own_library', 'read_platform', 'campaign_dir'):
        print('--input'); print(f'{k}={v}')")
    fi
    step "$st" "$lg" init $PY -m mag_pipeline init --run-dir "$run" --salterns-sample "$s" "${extra[@]}" || return 1
  fi
  step "$st" "$lg" step1 $PY -m mag_pipeline step1 --run-dir "$run" --iter 0 --threads "$THREADS" || return 1
  step "$st" "$lg" qc $PY -m mag_pipeline qc --run-dir "$run" --iter 0 --threads "$THREADS" || return 1
}

do_refine() {
  local s=$1 run=$ROOT/$1.$RULE st=$2 lg=$3 reads=()
  if [ ! -e "$run/run.json" ]; then
    step "$st" "$lg" clone-run $PY -m mag_pipeline clone-run --src "$ROOT/$s" --dst "$run" || return 1
  fi
  # reads on FM only for the 21 R2/R2A/R2_restored samples; the 18 R1/SF2 keep theirs on poplar (STAGE/<S>/READS_ON_POPLAR)
  # and get their contig stage here, the read sub-step of step 6 on poplar (Andrew, 12-04 ~11:10 AM CST)
  [ -e "$HOME/Documents/unassembled_nt_lca/salterns/runs/$s/$s.unassembled.mask.npy" ] \
    && [ ! -e "$STAGE/$s/READS_ON_POPLAR" ] || reads=(--no-reads)
  step "$st" "$lg" pipeline $PY -m mag_pipeline pipeline run --run-dir "$run" --rule "$RULE" \
      --threads "$THREADS" --until recruit-qc "${reads[@]}" || return 1
  step "$st" "$lg" gate-check $PY -m mag_pipeline pipeline gate-check --run-dir "$run" || return 1
  grep -Eq '"state": *"applied"' <(tail -40 "$lg") || { echo "FAILED gate-state $(date '+%F %T %Z')" > "$st"; return 1; }
}

main() {   # the whole loop is one function and the file ends with "main; exit": bash parses all of it at start,
           # so editing this file never changes a running lane (edit by writing a new file and renaming it anyway)
cd "$SNAP" || exit 1
while :; do
  [ -e "$ROOT/PAUSE" ] && { log "paused"; sleep 300; continue; }
  [ -s "$Q" ] || { log "queue empty; lane done"; break; }
  while [ "$(avail_gib)" -lt "$MIN_AVAIL_GIB" ]; do log "waiting: $(avail_gib) GiB available"; sleep 120; done
  s=$(pop)
  if [ -z "$s" ]; then log "no sample ready (waiting for staging or iteration 0)"; sleep 300; continue; fi
  st=$ROOT/status/$s.$TAG lg=$ROOT/logs/$s.$TAG.log
  echo "RUNNING lane$LANE $(date '+%F %T %Z')" > "$st"
  log "$s: start ($(avail_gib) GiB available)"
  t0=$(date +%s)
  if do_$PHASE "$s" "$st" "$lg"; then
    echo "DONE $(date '+%F %T %Z') wall=$(( $(date +%s) - t0 ))s" > "$st"; log "$s: done"
  else
    log "$s: $(cat "$st")"
  fi
done
}
main; exit $?
