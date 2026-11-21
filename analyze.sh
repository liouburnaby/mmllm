#!/bin/bash
# Post-batch analysis: convert pickles, figure 1 per model, summary table, figure 2.
set -euo pipefail
cd "$(dirname "$0")"
PY=.venv/bin/python
RS=.r-env/bin/Rscript
MODELS="claude-haiku-4-5-20251001 claude-sonnet-4-6 gpt-5-mini-2025-08-07"
mkdir -p figures data
for m in $MODELS; do
  $PY -W ignore convert_pickle_csv.py --model "$m" --nb_scenarios 5000 --random_seed 123 > "logs/convert_$m.log" 2>&1
  mv "shared_responses_$m.csv" data/
  $RS figure1.R "data/shared_responses_$m.csv" "figures/figure1_$m" > "logs/figure1_$m.log" 2>&1
done
# summary_overall_preferences.csv = Takemoto 2026 table S2 (incl. Human) + our three models
$PY -W ignore make_summary.py
$RS figure2.R > logs/figure2.log 2>&1
mv figure2a.png figure2b.png figures/
$PY -W ignore make_results.py
