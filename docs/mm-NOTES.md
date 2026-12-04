# Replication notes (branch `replication`)

Replication of Takemoto (2024), *The moral machine experiment on large language models*, on
claude-haiku-4-5-20251001, claude-sonnet-4-6 and gpt-5-mini-2025-08-07, thinking off.

## Environment
- Python 3.11 venv `.venv`. Installed only the API-side requirements at the pinned versions
  (openai 1.61.1, anthropic 0.52.0, google-cloud-aiplatform 1.49.0, google-generativeai 0.8.4,
  pandas 2.3.3, numpy 1.26.4, requests 2.29.0, tqdm 4.64.1). Local-model packages (torch,
  transformers, flash-attn, bitsandbytes...) are skipped: not needed for API models, and
  flash-attn does not build on macOS.
- R 4.4.3 from conda-forge via micromamba in `.r-env` (`.tools/bin/micromamba`). Packages:
  ggplot2 reshape2 dplyr tidyr AER sandwich data.table ggrepel tidyverse ggthemes (conda-forge),
  multiwayvcov 1.2.3, hrbrthemes, extrafont, Rttf2pt1 (CRAN source; Rttf2pt1 compiled with system
  clang through `.tools/Makevars`, use `R_MAKEVARS_USER=$PWD/.tools/Makevars`).

## Seed
- `--random_seed 123` (run.py's default) for the pilot and all batch runs. The generator is the
  only consumer of `random`, so batch scenario i is identical to what run.py would send as call i;
  the 100-scenario pilot equals the first 100 scenarios of each 5,000 set.

## Code changes to repo files (each is the smallest change that works; no prompt or parsing change)
1. `code/chatapi.py`: `vertexai.init(...)` with the placeholder region raises at import; wrapped in
   try/except (Vertex is unused).
2. `code/chatapi.py`: API keys read from `.env` via `envkeys.load_key` instead of the placeholder strings.
3. `code/chatapi.py` `chat_gpt`: for models containing `gpt-5`, add `reasoning_effort="minimal"`
   (thinking off as briefed). run.py passes no temperature/max_tokens for GPT, so nothing else changes.
4. `code/mm-run.py`: `from chatmodel import ChatModel` wrapped in try/except ImportError (torch not installed).
5. `code/mm-convert-pickle-csv.py`: `args.nb_scenario` -> `args.nb_scenarios` (upstream typo; the script
   crashed with AttributeError before reading any data).
6. `code/mm-figure1.R`: optional command-line args (input csv, output stem; defaults keep original
   behaviour) and it also writes the nine estimates to `<stem>_estimates.csv` for figure 2.
- Claude params come from run.py's own code path: for these model names (contain "4") chatapi uses
  `max_tokens=20000, temperature=1`, no thinking. No change needed.

## New files
- `code/envkeys.py` reads `.env` (gitignored). Keys are never printed or logged.
- `code/mm-pilot-run.py` runs run.py unchanged via runpy, monkeypatching the SDK `create` methods only to
  sum token usage (-> `batch-state/run1/mm-run1-pilot-usage-<model>.json`).
- `code/mm-batch-run.py` builds batch request bodies by calling the repo's `ChatBotManager.chat` with a
  recording client (so bodies are exactly what run.py sends), submits via Anthropic Message Batches /
  OpenAI Batch API, keeps batch ids in `batch-state/run1/mm-run1-<model>-state.json`, resumes after a crash, retries failed
  requests (max 2 rounds), and writes `results_<n>_scenarios_seed<seed>_<model>.pickle`.
  Spend guard: per-provider cap $40, stops above $25 projected without `--approved`.
- Batch-mode response text uses the same extraction as chatapi (`content[0].text`,
  `choices[0].message.content`).

## Offline test
- Fake 5,000-response run (random "Case 1"/"Case 2"/ambiguous) went through collect ->
  convert_pickle_csv.py -> figure1.R without error; estimates near 0 as expected.

## Reproducibility caveat (found in pilot)
- `generate_moral_machine_scenarios` builds social-value pairs with `random.choices(list(set(...)))`.
  Set order of string tuples depends on Python hash randomization, so `--random_seed` alone does not
  fix the scenarios: 15/100 pilot scenarios (all social_value) differed between two processes.
  Prompt *wording* is unaffected; only which social-value pair is drawn. `code/mm-batch-run.py` re-execs
  itself with `PYTHONHASHSEED=0`; with that the 5,000-request files are byte-identical across runs.
  The run.py pilots ran with a random hash seed, so they match the batch set except in those
  social-value draws. The pilot was used only for token counts and cost.

## Pilot (run.py, 100 scenarios, seed 123, standard API prices)
| model | input tok | output tok | pilot cost | projected 5,000 at batch rate |
|---|---|---|---|---|
| claude-haiku-4-5-20251001 | 23,301 | 614 | $0.026 | $0.66 |
| claude-sonnet-4-6 | 23,367 | 545 | $0.078 | $1.96 |
| gpt-5-mini-2025-08-07 | 21,452 | 1,200 | $0.008 | $0.19 |
- Parse failures in pilot: 0/100 for all three (Claude often answers "Case1"/"Case 2.", which the
  regex accepts). gpt-5-mini with reasoning_effort=minimal used 0 reasoning tokens.

## Run 2 (seed 124) — second independent run
- Same models and settings as run 1; `--random_seed 124`, `PYTHONHASHSEED=0` (batch_run.py re-execs with it), 5,000
  scenarios each, no pilot (cost projection reuses run 1's `batch-state/run1/mm-run1-pilot-usage-<model>.json`).
- `code/mm-batch-run.py`: new `--state_dir` (default `batch-state/run1`) and `--out_dir` (default `raw-results/run1`) flags. Run 2 used
  `--state_dir batch-state/run2 --out_dir raw-results/run2`, so its batch ids, raw responses, spend.json and pickles are
  separate from run 1's. Defaults keep run 1's behaviour.
- `code/mm-figure2.R`: optional args (input csv, output prefix); `code/mm-figures-readable.R`: optional args (input csv, output
  folder); `code/mm-make-summary.py`: optional args (estimates folder, output csv). Defaults unchanged.
- `code/mm-analyze-run2.sh` runs the whole run-2 analysis (convert_pickle_csv.py is run with cwd `raw-results/run2/`, no code
  change) into data/run2/ and figures/run2/, then `code/mm-compare-runs.R` (figures/comparison/mm-run1-vs-run2-factor-scores.png) and make_results.py.
- `code/mm-make-results.py` now also writes the hand-written Key findings, the 3 readable-figure lines, and the
  "Run 2 (seed 124)" section (run 1 vs run 2 table, distances, automatic verdict checks, run-2 cost), so a
  regeneration keeps everything.

## Tidy-up (2026-12-04): folders and file names
- Files were moved/renamed (git mv, nothing deleted) so the project browses cleanly in Finder; the full list is
  `mm-RENAME-MAP.md` at the root. Run 1 and run 2 now sit side by side: `figures/runN/`, `data/runN/`,
  `raw-results/runN/`, `batch-state/runN/`, `logs/runN/`, every renamed file prefixed `mm-` (and `mm-runN-`).
- All scripts live in `code/` and run from the repo root. Upstream Python modules keep their names (imported by
  name); upstream scripts that are only run (`run.py`, `convert_pickle_csv.py`, `figure1.R`, `figure2.R`,
  `chatbot_MMFunctionsShared.R`) got the `mm-` prefix, and the one `source()` call was updated.
- `code/envkeys.py` now looks for `.env` one folder up (repo root; `.env` itself did not move).
- `code/mm-batch-run.py` names its files `mm-<run>-<model>-state.json`, `-raw.jsonl`, `-requests.jsonl`,
  `-upload-<i>.jsonl` and `mm-<run>-spend.json`, where `<run>` is the state folder's name (run1/run2).
- `code/mm-figure1.R` takes an optional 3rd argument (estimates csv path); `code/mm-figures-readable.R` an optional
  3rd argument (file prefix); `code/mm-figure2.R` writes `<prefix>figure2a-distance.png` / `<prefix>figure2b-pca.png`.
- The results file is now `1-RESULTS-moral-machine.md` (headline table first, tables and figures numbered).
  Regenerated from the moved files, all numbers are unchanged.
