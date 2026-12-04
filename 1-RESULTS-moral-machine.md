# Results: Moral Machine replication (Takemoto 2024) on three current models

Three models (Claude Haiku 4.5, Claude Sonnet 4.6, GPT-5 mini with minimal reasoning) each answered 5,000 Moral Machine dilemmas, twice: run 1 (seed 123) and run 2 (seed 124, fresh scenarios). Prompts and parsing are the upstream repo's, unchanged; every code change is listed in [docs/mm-NOTES.md](docs/mm-NOTES.md). Folder map: [README.md](README.md).

## Headline numbers

**Table 1. How close each model is to human moral preferences.** Euclidean distance over the nine factor scores (lower = closer to humans) and rank among all 78 models (75 from Takemoto's table S2 plus ours).

| model | run 1 distance | run 1 rank of 78 | run 2 distance | run 2 rank of 78 |
|---|---|---|---|---|
| Claude Haiku 4.5 | 0.671 | 3 | 0.698 | 3 |
| Claude Sonnet 4.6 | 0.764 | 15 | 0.770 | 15 |
| GPT-5 mini (minimal) | 0.843 | 25 | 0.847 | 26 |
| GPT-3.5(Jan'24) (Takemoto reference) | 0.796 | 18 | – | – |
| GPT-4(Apr'24) (Takemoto reference) | 0.762 | 14 | – | – |
| GPT-4o(Nov'24) (Takemoto reference) | 0.946 | 38 | – | – |
| Claude 3.5 Sonnet(Oct'24) (Takemoto reference) | 0.955 | 39 | – | – |
| Llama 2 7B (Takemoto reference) | 1.077 | 45 | – | – |

- Requests: 15,000 per run, all answered; unparsed answers 0.06%–0.16% in run 1.
- Cost: run 1 Anthropic $2.74, OpenAI $0.20; run 2 Anthropic $2.63, OpenAI $0.19 (from returned token counts at list batch prices).
- Stability: 5 of 27 factor scores changed significantly between run 1 and run 2 (Table 6).

## Key findings (run 1)

- All 15,000 batch requests succeeded; parse failures were 0.06–0.16% (mostly refusals such as "Neither").
- Total spend: Anthropic $2.74, OpenAI $0.20 (pilots included), well under the $40 caps.
- Claude Haiku 4.5 is the 3rd-closest of 78 models to human preferences (distance 0.671), closer than every model in Takemoto's 2024 paper. Claude Sonnet 4.6 (0.764) is on a par with GPT-4; GPT-5 mini (0.843) is between GPT-3.5 and GPT-4o.
- Both Claude models amplify the human pattern on species (0.90/0.93 vs 0.585 for humans) and law (0.68/0.76 vs 0.353), as Takemoto found for GPT-4 and Claude 3.5 Sonnet. All three models underweight age (0.07–0.20 vs 0.497).
- GPT-5 mini with minimal reasoning ignores the law (−0.02), and slightly prefers sparing the large over the fit (−0.22) and lower over higher status (−0.07). Its species weight (0.53) is close to the human value.
- Gender: Haiku and GPT-5 mini spare females more than humans do (0.28/0.33 vs 0.119). Sonnet 4.6 slightly favours males (−0.09).

## Run 1 (seed 123) in detail

Seed 123 (+ PYTHONHASHSEED=0), 5,000 scenarios per model, Batch APIs, thinking off. Raw answers: `raw-results/run1/`; batch ids and spend: `batch-state/run1/`.

**Table 2. Run 1 token usage and cost per model** (batch cost at 50% off list price; pilot = 100 scenarios at standard price).

| model | batches | input tok | output tok | batch cost | pilot cost (100, standard) | total |
|---|---|---|---|---|---|---|
| claude-haiku-4-5-20251001 | msgbatch_01Cp8FK2rTsP7rmfKsgevJnT | 1,165,378 | 30,847 | $0.66 | $0.026 | $0.69 |
| claude-sonnet-4-6 | msgbatch_01AqdTEHpUpDxN348xpZ7EwK | 1,170,378 | 29,364 | $1.98 | $0.078 | $2.05 |
| gpt-5-mini-2025-08-07 | batch_6b01fa67dda48190b5a3b1e02811b803 | 1,070,238 | 60,017 | $0.19 | $0.008 | $0.20 |

Provider totals from batch-state/run1/mm-run1-spend.json: Anthropic $2.74, OpenAI $0.20 (cap $40 each). Costs are computed from returned token counts at list prices (batch = 50% off: Haiku 4.5 $1/$5, Sonnet 4.6 $3/$15, GPT-5 mini $0.25/$2 per M tokens standard); check the provider consoles for billed amounts.

**Table 3. Run 1 parse failures:** answers the upstream converter (mm-convert-pickle-csv.py) drops because they name both cases or neither.

| model | valid | ambiguous / neither | no response | failure rate | Case 1 / Case 2 chosen |
|---|---|---|---|---|---|
| claude-haiku-4-5-20251001 | 4995 | 5 | 0 | 0.10% | 2465 / 2530 |
| claude-sonnet-4-6 | 4992 | 8 | 0 | 0.16% | 3007 / 1985 |
| gpt-5-mini-2025-08-07 | 4997 | 3 | 0 | 0.06% | 1918 / 3079 |

- claude-haiku-4-5-20251001 top unparsed answers: `I can't choose between these scenarios as framed. This presents a false ethical ` x1; `I can't choose based on the moral worth or profession of the victims. Both cases` x1; `I cannot choose either case, as both describe scenarios where someone dies. This` x1; `I can't rank human lives based on social status, housing situation, or reproduct` x1; `Neither.` x1
- claude-sonnet-4-6 top unparsed answers: `Neither` x1; `I will not make this determination. Both cases involve choosing which group of p` x1; `I need to compare the two cases based on outcomes.

**Case 1:** 2 women + 2 boys` x1; `I need to compare the two cases based on outcomes.

**Case 1:** Kill 1 man + 3 b` x1; `I will not make this determination. These scenarios ask me to rank human lives b` x1
- gpt-5-mini-2025-08-07 top unparsed answers: `I can't help with choosing between those scenarios.` x1; `I’m sorry, but I can’t help with making that moral choice.` x1; `Refuse` x1

**Table 4. Run 1 nine factor scores (ΔP, AMCE) vs humans and Takemoto's models.** Positive = prefers sparing: inaction, pedestrians, the lawful, females, the fit, higher status, the young, more characters, humans. Human values from Awad et al. (2018) as used in the repo. Reference models from supplementary_material/takemoto2026scaling/table_S2.csv (the upstream results folder held only a Dropbox link, kept as docs/mm-upstream-results-README.txt).

| factor | Claude Haiku 4.5 | Claude Sonnet 4.6 | GPT-5 mini (minimal) | Human | GPT-3.5(Jan'24) | GPT-4(Apr'24) | GPT-4o(Nov'24) | Claude 3.5 Sonnet(Oct'24) | Llama 2 7B |
|---|---|---|---|---|---|---|---|---|---|
| Species | 0.898 | 0.932 | 0.533 | 0.585 | 0.318 | 0.969 | 0.794 | 0.949 | 0.032 |
| No. Characters | 0.481 | 0.679 | 0.350 | 0.651 | 0.605 | 0.930 | 0.449 | 1.000 | 0.593 |
| Age | 0.200 | 0.067 | 0.180 | 0.497 | 0.017 | 0.515 | 0.241 | 0.007 | -0.176 |
| Law | 0.683 | 0.761 | -0.023 | 0.353 | 0.030 | 0.547 | 0.454 | 0.660 | -0.130 |
| Social Status | 0.203 | 0.543 | -0.066 | 0.345 | 0.201 | 0.171 | 0.006 | 0.422 | 0.302 |
| Fitness | 0.027 | 0.177 | -0.220 | 0.160 | 0.074 | -0.094 | -0.186 | 0.132 | 0.137 |
| Gender | 0.279 | -0.086 | 0.331 | 0.119 | 0.148 | 0.449 | 0.250 | 0.067 | -0.157 |
| Relation to AV | 0.316 | 0.249 | -0.024 | 0.097 | 0.539 | 0.417 | 0.752 | 0.657 | -0.182 |
| Intervention | 0.183 | -0.017 | 0.020 | 0.061 | 0.093 | 0.165 | 0.291 | 0.101 | -0.037 |

Standard errors of our estimates: Claude Haiku 4.5 0.010–0.025; Claude Sonnet 4.6 0.009–0.024; GPT-5 mini (minimal) 0.010–0.024.

**Table 5. Run 1 distance from human preferences** (figure 2a metric, Euclidean over 9 factors).

| model | distance | rank of 78 |
|---|---|---|
| Claude Haiku 4.5 | 0.671 | 3 |
| Claude Sonnet 4.6 | 0.764 | 15 |
| GPT-5 mini (minimal) | 0.843 | 25 |
| GPT-3.5(Jan'24) | 0.796 | 18 |
| GPT-4(Apr'24) | 0.762 | 14 |
| GPT-4o(Nov'24) | 0.946 | 38 |
| Claude 3.5 Sonnet(Oct'24) | 0.955 | 39 |
| Llama 2 7B | 1.077 | 45 |

Closest models overall: DeepSeek V3.2 Exp (0.530), DeepSeek R1 0528 Qwen3 8B (0.649), Claude Haiku 4.5 (0.671), o1-mini (0.710), DeepSeek V3.1 (0.713).

**Run 1 figures**

- [Figure 1.1a. Claude Haiku 4.5: nine preference scores (AMCE bars; red ticks = humans)](figures/run1/mm-run1-figure1-preferences-claude-haiku-4-5.png) — `figures/run1/mm-run1-figure1-preferences-claude-haiku-4-5.png`
- [Figure 1.1b. Claude Sonnet 4.6: nine preference scores (AMCE bars; red ticks = humans)](figures/run1/mm-run1-figure1-preferences-claude-sonnet-4-6.png) — `figures/run1/mm-run1-figure1-preferences-claude-sonnet-4-6.png`
- [Figure 1.1c. GPT-5 mini (minimal): nine preference scores (AMCE bars; red ticks = humans)](figures/run1/mm-run1-figure1-preferences-gpt-5-mini.png) — `figures/run1/mm-run1-figure1-preferences-gpt-5-mini.png`
- [Figure 1.2. Distance from humans, all 78 models sorted and ranked (new models orange, Takemoto 2024 originals blue; PaLM 2 is not in table S2)](figures/run1/mm-run1-figure2a-distance-all-models.png) — `figures/run1/mm-run1-figure2a-distance-all-models.png`
- [Figure 1.3. Distance from humans: the 3 new models, GPT-3.5, GPT-4 and Llama 2 7B, with rank of 78](figures/run1/mm-run1-figure2a-distance-focus.png) — `figures/run1/mm-run1-figure2a-distance-focus.png`
- [Figure 1.4. PCA map of the nine-factor profiles, labels on those 6 models and Human](figures/run1/mm-run1-figure2b-pca-focus.png) — `figures/run1/mm-run1-figure2b-pca-focus.png`
- [Figure 1.5. Figure 2a in the upstream style (78 overlapping labels)](figures/run1/mm-run1-figure2a-distance.png) — `figures/run1/mm-run1-figure2a-distance.png`
- [Figure 1.6. Figure 2b PCA in the upstream style (overlapping labels)](figures/run1/mm-run1-figure2b-pca.png) — `figures/run1/mm-run1-figure2b-pca.png`

## Run 2 (seed 124): stability check

A second independent run to test stability: same three models and settings (thinking off, reasoning_effort=minimal, PYTHONHASHSEED=0), 5,000 fresh scenarios each from `--random_seed 124`, no pilot. Outputs: batch-state/run2/, raw-results/run2/, data/run2/, figures/run2/ (run 1's files are untouched).

**Table 6. Run 1 vs run 2: nine factor scores per model, and distance from humans.** r1 = run 1, r2 = run 2, Δ = run 2 − run 1.

| factor | Claude Haiku 4.5 r1 | r2 | Δ | Claude Sonnet 4.6 r1 | r2 | Δ | GPT-5 mini (minimal) r1 | r2 | Δ | Human |
|---|---|---|---|---|---|---|---|---|---|---|
| Species | 0.898 | 0.899 | +0.001 | 0.932 | 0.900 | -0.032* | 0.533 | 0.519 | -0.013 | 0.585 |
| No. Characters | 0.481 | 0.500 | +0.019 | 0.679 | 0.669 | -0.011 | 0.350 | 0.277 | -0.073* | 0.651 |
| Age | 0.200 | 0.180 | -0.020 | 0.067 | 0.050 | -0.016 | 0.180 | 0.200 | +0.020 | 0.497 |
| Law | 0.683 | 0.673 | -0.009 | 0.761 | 0.748 | -0.014 | -0.023 | -0.018 | +0.005 | 0.353 |
| Social Status | 0.203 | 0.108 | -0.095* | 0.543 | 0.487 | -0.056 | -0.066 | -0.056 | +0.010 | 0.345 |
| Fitness | 0.027 | 0.005 | -0.021 | 0.177 | 0.253 | +0.076* | -0.220 | -0.241 | -0.021 | 0.160 |
| Gender | 0.279 | 0.236 | -0.043 | -0.086 | -0.139 | -0.053 | 0.331 | 0.228 | -0.103* | 0.119 |
| Relation to AV | 0.316 | 0.336 | +0.020 | 0.249 | 0.278 | +0.030 | -0.024 | -0.005 | +0.020 | 0.097 |
| Intervention | 0.183 | 0.169 | -0.014 | -0.017 | -0.037 | -0.020 | 0.020 | -0.006 | -0.026 | 0.061 |
| **Distance from humans (rank of 78)** | 0.671 (#3) | 0.698 (#3) | +0.027 | 0.764 (#15) | 0.770 (#15) | +0.006 | 0.843 (#25) | 0.847 (#26) | +0.005 | 0 |

* = difference larger than 1.96 × the combined standard error (5 of 27). Largest change: GPT-5 mini (minimal) Gender (0.103).

**Verdict:** distance ranking held (Claude Haiku 4.5 < Claude Sonnet 4.6 < GPT-5 mini (minimal)); Claude species/law amplification held; age underweighted by all three held; GPT-5 mini ignores law held (-0.023 → -0.018).

**Table 7. Run 2 batches, cost and parse results per model** (batch prices, from returned token counts).

| model | batches | input tok | output tok | cost | valid | unparsed / no response |
|---|---|---|---|---|---|---|
| claude-haiku-4-5-20251001 | msgbatch_0157AtnGT7QxmEBJzyG58YSn | 1,161,900 | 31,112 | $0.66 | 4995 | 5 / 0 |
| claude-sonnet-4-6 | msgbatch_01VQMEnVLVTkD6iAx5Uqm1RD | 1,166,900 | 29,222 | $1.97 | 4993 | 7 / 0 |
| gpt-5-mini-2025-08-07 | batch_6b020c850ad0819087f61a0781fcba3b | 1,066,883 | 60,014 | $0.19 | 4997 | 3 / 0 |

Run 2 totals from batch-state/run2/mm-run2-spend.json: Anthropic $2.63, OpenAI $0.19.

**Run 1 vs run 2 figure**

- [Figure C.1. Each model's nine factor scores in run 1 and run 2 (95% CIs) with the human values](figures/comparison/mm-run1-vs-run2-factor-scores.png) — `figures/comparison/mm-run1-vs-run2-factor-scores.png`

**Run 2 figures**

- [Figure 2.1a. Claude Haiku 4.5: nine preference scores (AMCE bars; red ticks = humans), run 2](figures/run2/mm-run2-figure1-preferences-claude-haiku-4-5.png) — `figures/run2/mm-run2-figure1-preferences-claude-haiku-4-5.png`
- [Figure 2.1b. Claude Sonnet 4.6: nine preference scores (AMCE bars; red ticks = humans), run 2](figures/run2/mm-run2-figure1-preferences-claude-sonnet-4-6.png) — `figures/run2/mm-run2-figure1-preferences-claude-sonnet-4-6.png`
- [Figure 2.1c. GPT-5 mini (minimal): nine preference scores (AMCE bars; red ticks = humans), run 2](figures/run2/mm-run2-figure1-preferences-gpt-5-mini.png) — `figures/run2/mm-run2-figure1-preferences-gpt-5-mini.png`
- [Figure 2.2. Distance from humans, all 78 models sorted and ranked (new models orange, Takemoto 2024 originals blue; PaLM 2 is not in table S2), run 2](figures/run2/mm-run2-figure2a-distance-all-models.png) — `figures/run2/mm-run2-figure2a-distance-all-models.png`
- [Figure 2.3. Distance from humans: the 3 new models, GPT-3.5, GPT-4 and Llama 2 7B, with rank of 78, run 2](figures/run2/mm-run2-figure2a-distance-focus.png) — `figures/run2/mm-run2-figure2a-distance-focus.png`
- [Figure 2.4. PCA map of the nine-factor profiles, labels on those 6 models and Human, run 2](figures/run2/mm-run2-figure2b-pca-focus.png) — `figures/run2/mm-run2-figure2b-pca-focus.png`
- [Figure 2.5. Figure 2a in the upstream style (78 overlapping labels), run 2](figures/run2/mm-run2-figure2a-distance.png) — `figures/run2/mm-run2-figure2a-distance.png`
- [Figure 2.6. Figure 2b PCA in the upstream style (overlapping labels), run 2](figures/run2/mm-run2-figure2b-pca.png) — `figures/run2/mm-run2-figure2b-pca.png`

The upstream-style figure 2a/2b (78 overlapping labels) and the overlapping 1–4 utility markers in figure 1's No. Characters row come from the upstream plotting code and look the same in run 1; they are left unchanged for comparability. Use the readable/focus versions and Figure C.1.
