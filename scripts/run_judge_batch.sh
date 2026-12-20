#!/usr/bin/env bash
# Run an LLM-judge CLI over many tasks: in parallel, resumable, with a hard spend cap.
#
#   TASKS_FILE=tasks.txt bash run_judge_batch.sh probe   # first task only; read its cost before going on
#   TASKS_FILE=tasks.txt bash run_judge_batch.sh         # every task not done yet, until BUDGET is reached
#
# Settings (environment variables):
#   JUDGE_CMD    command template run once per task; {task} and {out} are filled in. Required.
#                e.g. JUDGE_CMD='judge quality --task {task} --out {out}'
#   TASKS_FILE   one task id per line (default tasks.txt)
#   WS           workspace folder (default ./judge-ws); results go to $WS/results/<task>
#   DONE_FILE    file the judge writes when a task is finished (default verdict.json); used to skip done work
#   BUDGET       USD cap for the whole batch; no new task starts once logged spend reaches it (default 50)
#   COST_REGEX   grep -E pattern that finds the cost number in a judge log (default: cost_usd: <number>)
#   PARALLEL     tasks at once (default 2; keep it low so a bad token or rule fails cheaply)
#
# Credentials: the judge reads its own token from its env file (for example JUDGE_ENV_FILE=$WS/.env,
# chmod 600). This script never reads, prints or passes the token.
set -uo pipefail
: "${JUDGE_CMD:?set JUDGE_CMD, e.g. JUDGE_CMD='judge quality --task {task} --out {out}'}"
WS="${WS:-$PWD/judge-ws}"
TASKS_FILE="${TASKS_FILE:-tasks.txt}"
DONE_FILE="${DONE_FILE:-verdict.json}"
BUDGET="${BUDGET:-50}"
DEFAULT_COST_REGEX='cost_usd["'"'"']?: *[0-9.]+'
COST_REGEX="${COST_REGEX:-$DEFAULT_COST_REGEX}"
PARALLEL="${PARALLEL:-2}"
export WS DONE_FILE BUDGET COST_REGEX JUDGE_CMD

mkdir -p "$WS/results" "$WS/logs"
rm -f "$WS/logs/STOP"

run_one() {
  t=$1; P="$WS/logs/progress.txt"; now() { date -u +%FT%TZ; }
  [ -f "$WS/logs/STOP" ] && { echo "$(now) SKIP $t stop-flag" >> "$P"; return 0; }
  [ -f "$WS/results/$t/$DONE_FILE" ] && { echo "$(now) DONE-ALREADY $t" >> "$P"; return 0; }
  spent=$(cat "$WS"/logs/*.log 2>/dev/null | grep -hoE "$COST_REGEX" | grep -oE '[0-9.]+$' \
          | awk '{s+=$1} END {printf "%.2f", s+0}')
  if awk -v s="$spent" -v b="$BUDGET" 'BEGIN{exit !(s>=b)}'; then
    echo "$(now) SKIP $t budget $spent>=$BUDGET" >> "$P"; return 0
  fi
  echo "$(now) START $t spent=$spent" >> "$P"
  cmd=${JUDGE_CMD//\{task\}/$t}; cmd=${cmd//\{out\}/$WS/results/$t}
  bash -c "$cmd" >> "$WS/logs/$t.log" 2>&1
  rc=$?
  echo "$(now) END $t rc=$rc" >> "$P"
  # A dead token or a spend limit fails every task the same way: stop the rest instead of retrying.
  tail -n 20 "$WS/logs/$t.log" | grep -qiE "failed to authenticate|spend limit|rate limit exceeded" \
    && touch "$WS/logs/STOP"
  return 0
}
export -f run_one

if [ "${1:-}" = probe ]; then
  run_one "$(grep -v '^\s*$' "$TASKS_FILE" | head -1)"
  tail -n 2 "$WS/logs/progress.txt"
  echo "Probe done. Check the cost in the log above, multiply by the task count, and set BUDGET."
  exit 0
fi

grep -v '^\s*$' "$TASKS_FILE" | xargs -P "$PARALLEL" -I{} bash -c 'run_one "$@"' _ {}
echo "$(date -u +%FT%TZ) ALL DONE" >> "$WS/logs/progress.txt"
total=$(cat "$WS"/logs/*.log 2>/dev/null | grep -hoE "$COST_REGEX" | grep -oE '[0-9.]+$' | awk '{s+=$1} END {printf "%.2f", s+0}')
echo "Logged spend: \$$total (cap \$$BUDGET)"
[ -f "$WS/logs/STOP" ] && echo "Stopped early: see the last log for an auth or spend-limit error."
