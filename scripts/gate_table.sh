#!/usr/bin/env bash
# Newest oracle / nop result per task, read from each run's own verifier output.
#   bash gate_table.sh [gates_dir]      (default ./gates)
cd "${1:-gates}" || exit 1
for s in */; do
  s=${s%/}; [ "$s" = logs ] && continue
  line="$s"
  for a in oracle nop; do
    ld=$(ls -td "$s/$a"/*/ 2>/dev/null | head -1)
    if [ -z "$ld" ]; then r="-"; else
      r=$(cat "$ld"*/verifier/reward.txt 2>/dev/null | head -1)
      [ -n "$r" ] || r=$(grep -hoE '"reward": *[0-9.]+' "$ld"*/verifier/reward.json 2>/dev/null | head -1 | grep -oE '[0-9.]+$')
      [ -n "$r" ] || { ls "$ld"*/exception.txt >/dev/null 2>&1 \
                       && r="ERR:$(tail -n 1 "$ld"*/exception.txt | cut -c1-70)" || r="running"; }
    fi
    line="$line | $a=$r"
  done
  echo "$line"
done
