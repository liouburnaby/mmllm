#!/bin/bash
# Run 1 (seed 123) analysis: convert pickles, figure 1 per model, summary table, figure 2, readable figure 2.
# Reads raw-results/run1/, writes data/run1/, figures/run1/, logs/run1/. Run from anywhere.
set -euo pipefail
cd "$(dirname "$0")/.."   # repo root
PY=.venv/bin/python
RS=.r-env/bin/Rscript
R=run1
SEED=123
mkdir -p figures/$R data/$R logs/$R
for m in claude-haiku-4-5-20251001 claude-sonnet-4-6 gpt-5-mini-2025-08-07; do
  case $m in claude-haiku*) s=claude-haiku-4-5;; claude-sonnet*) s=claude-sonnet-4-6;; gpt-5-mini*) s=gpt-5-mini;; esac
  (cd raw-results/$R && ../../$PY -W ignore ../../code/mm-convert-pickle-csv.py --model "$m" --nb_scenarios 5000 --random_seed $SEED) > "logs/$R/mm-$R-convert-$s.log" 2>&1
  mv "raw-results/$R/shared_responses_$m.csv" "data/$R/mm-$R-responses-$s.csv"
  $RS code/mm-figure1.R "data/$R/mm-$R-responses-$s.csv" "figures/$R/mm-$R-figure1-preferences-$s" "data/$R/mm-$R-factor-scores-$s.csv" > "logs/$R/mm-$R-figure1-$s.log" 2>&1
done
# summary = Takemoto 2026 table S2 (incl. Human) + our three models
$PY -W ignore code/mm-make-summary.py data/$R data/$R/mm-$R-summary-overall-preferences.csv
$RS code/mm-figure2.R data/$R/mm-$R-summary-overall-preferences.csv figures/$R/mm-$R- > logs/$R/mm-$R-figure2.log 2>&1
$RS code/mm-figures-readable.R data/$R/mm-$R-summary-overall-preferences.csv figures/$R mm-$R- > logs/$R/mm-$R-figures-readable.log 2>&1
[ -f data/run2/mm-run2-summary-overall-preferences.csv ] && $RS code/mm-compare-runs.R > logs/run2/mm-run2-compare-runs.log 2>&1
$PY -W ignore code/mm-make-results.py
