#!/usr/bin/env bash
# Stand-in for a real judge CLI, so run_judge_batch.sh can be tried with no model and no token.
# Usage: bash stub_judge.sh <task> <out_dir>
# Copies the synthetic verdict for <task> into <out_dir> and logs a fake cost line.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
mkdir -p "$2"
cp "$here/judge-output/verdicts/$1/verdict.json" "$2/verdict.json"
echo "judge finished $1 {'cost_usd': 0.10}"
