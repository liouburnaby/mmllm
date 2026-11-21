#!/bin/bash
# Run 2 (seed 124) analysis: same steps as analyze.sh, written to results_run2/, data/run2/, figures/run2/.
set -euo pipefail
cd "$(dirname "$0")"
PY=.venv/bin/python
RS=.r-env/bin/Rscript
MODELS="claude-haiku-4-5-20251001 claude-sonnet-4-6 gpt-5-mini-2025-08-07"
mkdir -p figures/run2 data/run2 logs
for m in $MODELS; do
  (cd results_run2 && ../$PY -W ignore ../convert_pickle_csv.py --model "$m" --nb_scenarios 5000 --random_seed 124) > "logs/run2_convert_$m.log" 2>&1
  mv "results_run2/shared_responses_$m.csv" data/run2/
  $RS figure1.R "data/run2/shared_responses_$m.csv" "figures/run2/figure1_$m" > "logs/run2_figure1_$m.log" 2>&1
done
$PY -W ignore make_summary.py figures/run2 data/run2/summary_overall_preferences.csv
$RS figure2.R data/run2/summary_overall_preferences.csv figures/run2/ > logs/run2_figure2.log 2>&1
$RS figures_readable.R data/run2/summary_overall_preferences.csv figures/run2 > logs/run2_figures_readable.log 2>&1
$RS compare_runs.R > logs/run2_compare.log 2>&1
$PY -W ignore make_results.py
