#!/usr/bin/env bash
# Oracle and no-op (NOP) gates for Harbor-format tasks, after a fix. No LLM token needed.
# A fixed task must still pass both: the reference solution (oracle) reaches its threshold and an
# untouched submission (nop) scores 0.
#
#   GATES_FILE=gates.txt PARALLEL=2 bash run_gates.sh
#
# gates.txt, one line per task:  <path-to-task-dir> [oracle|nop|both]
# Settings: HARBOR (harbor binary, default "harbor"), OUT (default ./gates), BUILD_MULT (image build
# timeout multiplier, default 3), PARALLEL (default 2).
# Results: $OUT/<task>/<agent>/<timestamp>/..., one line per run in $OUT/progress.txt.
# Summarise with: bash gate_table.sh $OUT
set -uo pipefail
OUT="${OUT:-$PWD/gates}"; PARALLEL="${PARALLEL:-2}"
export OUT HARBOR="${HARBOR:-harbor}" BUILD_MULT="${BUILD_MULT:-3}"
mkdir -p "$OUT/logs"

gate_one() {
  d=$1; which=${2:-both}; s=$(basename "$d"); P="$OUT/progress.txt"
  for a in oracle nop; do
    [ "$which" = both ] || [ "$which" = "$a" ] || continue
    echo "$(date -u +%FT%TZ) START $s $a" >> "$P"
    "$HARBOR" run -p "$d" -a "$a" -o "$OUT/$s/$a" -n 1 --delete -q \
      --environment-build-timeout-multiplier "$BUILD_MULT" > "$OUT/logs/$s.$a.log" 2>&1
    rc=$?
    ld=$(ls -td "$OUT/$s/$a"/*/ 2>/dev/null | head -1)
    r=$(cat "$ld"*/verifier/reward.txt 2>/dev/null | head -1)
    [ -n "$r" ] || r=$(grep -hoE '"reward": *[0-9.]+' "$ld"*/verifier/reward.json 2>/dev/null | head -1)
    [ -n "$r" ] || r="none($(tail -n 1 "$ld"*/exception.txt 2>/dev/null | cut -c1-80))"
    echo "$(date -u +%FT%TZ) END $s $a rc=$rc reward=$r" >> "$P"
  done
}
export -f gate_one

grep -v '^\s*$' "${GATES_FILE:-gates.txt}" | xargs -P "$PARALLEL" -L 1 bash -c 'gate_one "$@"' _
echo "$(date -u +%FT%TZ) ALL GATES DONE" >> "$OUT/progress.txt"
