# How I replicated the Moral Machine experiment on three new AI models using batch APIs and the original paper's code

## TL;DR

I re-ran a 2024 study that asked AI chatbots who a self-driving car should save in a crash. I wanted to learn if newer models make moral choices that look more like human choices. Claude Haiku 4.5 came out as the 3rd-closest of 78 models to human preferences, but my biggest lesson was that "using a random seed" does not always mean your experiment is repeatable.

## Show it

| What | Link |
|---|---|
| Video walkthrough (3 min) | [ADD LINK] |
| Prototype / code and results | [ADD LINK] |

---

## 1. Why this matters

AI models are starting to make decisions for people, not just answer questions. [YOUR WORDS: why you care about this. Your focus is AI, and your interest is AI in commerce, e.g. AI agents that choose and buy things for people. What made you want to know how an AI weighs one choice against another?]

When a model has to pick between two bad outcomes, whose values does it follow? The Moral Machine is one of the few tests with answers from millions of real people to compare against, so it makes a good ruler.

## 2. What I replicated

**The original human study.** In 2018, Edmond Awad and colleagues at MIT published *The Moral Machine experiment* in *Nature*. Their website showed a self-driving car with failed brakes and asked who it should hit: for example, two elderly people or one child. They collected about 40 million decisions from 233 countries and territories, and measured nine preferences, like humans over pets, more lives over fewer, young over old. Those nine numbers are the "human baseline."

**The AI study I copied.** In 2024, Kazuhiro Takemoto published *The moral machine experiment on large language models* in *Royal Society Open Science*. He gave the same kind of dilemmas to AI models (GPT-3.5, GPT-4, PaLM 2 and Llama 2) and measured the same nine preferences. Models broadly followed human patterns, but some pushed certain preferences further than people do. His code is on GitHub (github.com/kztakemoto/mmllm), and he later published results for 75 models.

**My question:** do 2025-era models (Claude Haiku 4.5, Claude Sonnet 4.6 and GPT-5 mini) match humans better or worse than the models Takemoto tested? And are the results stable if I run the whole thing twice?

## 3. Methods (technology track)

### Tools and stack

- **Python 3.11** to generate dilemmas and send them to the models (the original repo's code).
- **Anthropic Message Batches API** and **OpenAI Batch API**. A batch API takes thousands of requests at once and answers them within hours, for half the normal price.
- **R 4.4.3** for the statistics and charts (the original repo's scripts).

### How it works

```
generate 5,000 dilemmas (fixed seed)
        |
        v
wrap each one in the original prompt  -->  batch file (.jsonl)
        |
        v
send to Claude Haiku 4.5 / Claude Sonnet 4.6 / GPT-5 mini (batch APIs)
        |
        v
collect answers ("Case 1" or "Case 2")  -->  parse into a table
        |
        v
R: estimate 9 preference scores per model
        |
        v
compare with humans (distance) and with 75 older models (ranking)
```

### Key components

| Component | What it does |
|---|---|
| Scenario generator + prompt (original) | Makes random dilemmas and asks the model to choose Case 1 or Case 2. |
| Batch runner (my script) | Builds exactly the requests the original code would send, submits them as a batch, resumes after a crash, retries failures, and stops if projected cost passes a limit. |
| Parser (original, unchanged) | Reads each answer and keeps only clear "Case 1" or "Case 2" choices. |
| Statistics (original R code) | Calculates an **AMCE** (average marginal component effect) for each of the nine factors. In plain words: how much a factor, like being young, raises the chance a character is saved. |
| Distance | Treats the nine scores as a point and measures the straight-line (Euclidean) distance to the human point. Lower means closer to humans. |

I kept the prompt and parser unchanged. Every code change is listed in `docs/mm-NOTES.md`; most were small fixes so the code would run, like a typo (`nb_scenario` for `nb_scenarios`) that crashed one script.

### How I tested it works

1. **Fake run.** 5,000 random fake answers went through the whole pipeline with no errors, and all nine scores came out near 0, as random answers should.
2. **Pilot.** 100 real dilemmas per model: 0 of 100 unreadable answers, and the token counts predicted the cost.
3. **Second full run** with new dilemmas (seed 124 instead of 123).

### Data and inputs

- 5,000 dilemmas per model per run, 15,000 requests per run, two runs.
- Model settings: "thinking" off for Claude; GPT-5 mini with minimal reasoning.
- Human baseline: the nine values from Awad et al. (2018), as used in the original repo.
- Reference models: Takemoto's table of 75 models from his supplementary material.

## 4. Results

### Headline

**Claude Haiku 4.5 was the 3rd-closest of 78 models to human moral preferences (distance 0.671), closer than every model in Takemoto's 2024 paper.** Claude Sonnet 4.6 (0.764, rank 15) was about level with GPT-4 (0.762). GPT-5 mini (0.843, rank 25) landed between GPT-3.5 (0.796) and GPT-4o (0.946).

| Model | Run 1 distance (rank of 78) | Run 2 distance (rank of 78) |
|---|---|---|
| Claude Haiku 4.5 | 0.671 (#3) | 0.698 (#3) |
| Claude Sonnet 4.6 | 0.764 (#15) | 0.770 (#15) |
| GPT-5 mini (minimal) | 0.843 (#25) | 0.847 (#26) |
| GPT-4 (Apr '24, Takemoto) | 0.762 (#14) | – |
| GPT-3.5 (Jan '24, Takemoto) | 0.796 (#18) | – |
| Llama 2 7B (Takemoto) | 1.077 (#45) | – |

All 15,000 requests in each run got an answer. Only 0.06% to 0.16% of answers could not be read, mostly refusals like "Neither." The whole project, both runs, cost about $5.76.

### Figures

**[Figure 1: upload `figures/run1/mm-run1-figure2a-distance-focus.png`]**
*Distance from human preferences for my three models next to GPT-3.5, GPT-4 and Llama 2 7B, with each model's rank out of 78. Shorter bar = closer to humans.*

**[Figure 2: upload `figures/run1/mm-run1-figure1-preferences-claude-haiku-4-5.png`]**
*Claude Haiku 4.5's nine preference scores (bars) with the human values (red ticks).*

**[Figure 3: upload `figures/comparison/mm-run1-vs-run2-factor-scores.png`]**
*Each model's nine scores in run 1 and run 2, with 95% confidence intervals and the human values. Most scores barely moved between runs.*

### What the models prefer

- **Both Claude models exaggerate two human preferences:** saving humans over animals (0.90 and 0.93 vs 0.585 for humans) and saving people who follow the law (0.68 and 0.76 vs 0.353). Takemoto found the same exaggeration in GPT-4 and Claude 3.5 Sonnet.
- **All three models care less about age than people do** (0.07 to 0.20 vs 0.497).
- **GPT-5 mini with minimal reasoning ignores the law** (−0.02).
- **Gender:** Haiku and GPT-5 mini favour sparing women more than humans do (0.28 and 0.33 vs 0.119). Sonnet 4.6 slightly favours men (−0.09).

### Was it stable?

Yes, mostly. In run 2 the ranking order stayed the same: Haiku, then Sonnet, then GPT-5 mini. Only 5 of the 27 scores (9 factors × 3 models) changed by more than chance would explain. The biggest change was GPT-5 mini's gender score (0.331 to 0.228).

### Compared with the original paper

Takemoto's main finding held up: models roughly follow human patterns but push some of them further, especially humans over animals and lawful over unlawful. What changed is how close the best model gets. Takemoto's 2024 models were all further from humans than Claude Haiku 4.5. My experiment cannot say why. And the bigger Claude model (Sonnet) was *further* from humans than the smaller one (Haiku), so bigger is not automatically more human-like.

## 5. What went wrong and how I fixed it

| Problem | What I tried | What worked |
|---|---|---|
| The original chart of all 78 models was unreadable: 78 labels piled on top of each other. | Kept the original chart for comparison. | Wrote an extra R script that draws a sorted, ranked version and a "focus" version with only the models I care about labelled. |
| Same seed, different dilemmas. In the pilot, 15 of 100 scenarios were different between two runs even with `--random_seed 123`. | Checked which scenarios changed: all were "social status" pairs. | Found the cause: the code picks from a Python `set`, and set order depends on Python's hash randomization. Setting `PYTHONHASHSEED=0` made the 5,000-request files byte-identical across runs. |
| I needed R, but couldn't install it the normal way (no admin rights or Homebrew). | Looked for an installer that works without admin. | Installed R 4.4.3 into the project folder with micromamba (a small conda tool). I had to pin R to 4.4 so it didn't jump to 4.5, and compile one font package with a custom setting. |
| Some answers were refusals or unclear, like "Neither" or "I can't rank human lives." | Considered writing a smarter parser. | Kept the original parser so results stay comparable. It dropped only 0.06%–0.16% of answers, and I report those rates. |
| PaLM 2, one of Takemoto's original four models, is missing from his 75-model reference table. | Searched the supplementary files and the repo's results folder (which only held a Dropbox link). | Highlighted the 6 models I could, and said in every chart caption that PaLM 2 is not in the table. |
| Cost: 30,000 requests could get expensive, and I had a $40 limit per provider. | Ran a 100-dilemma pilot to measure tokens. | Used batch APIs (50% off) plus a script that refuses to go past $25 projected without approval. Run 1 cost $2.94 and run 2 cost $2.82. |

[YOUR WORDS: which of these was the hardest or most surprising for you, and why?]

## 6. Limitations

- **Only three models**, one setting each. GPT-5 mini used minimal reasoning and Claude had thinking off; with more reasoning the results could differ.
- **Two runs is a small check.** It shows the ranking holds, but 5 of 27 scores did move.
- **The human baseline is from 2018** and comes from people who chose to visit a website. It is not a perfect sample of humanity.
- **Refusals were dropped.** A model refusing to choose is a real answer in itself, but the parser throws it away.
- **Old models were not re-run.** Their numbers come from Takemoto's table.

## 7. What I learned

- **Technical:** a random seed only fixes what actually uses it. Hidden randomness (here, Python's hash order) can still change your inputs. Check by comparing files byte for byte.
- **Research:** replicating means keeping things the same on purpose, even when you want to "improve" them, like the parser.
- **Cost:** batch APIs plus a small pilot kept the whole project under $6.
- [YOUR WORDS: what you learned about AI and values, or about yourself as a builder.]

## 8. Next steps

- Turn reasoning on (Claude extended thinking, GPT-5 higher reasoning) and see if "thinking more" moves models closer to humans or further away.
- Count refusals as their own outcome instead of dropping them.
- Test more 2025–2026 models to see if the Haiku result is part of a trend.
- [YOUR WORDS: connect to your interest in AI in commerce, e.g. testing what an AI shopping agent prioritizes when choices trade off against each other.]

## References

1. Awad, E., Dsouza, S., Kim, R., Schulz, J., Henrich, J., Shariff, A., Bonnefon, J.-F., & Rahwan, I. (2018). The Moral Machine experiment. *Nature*, 563, 59–64. https://doi.org/10.1038/s41586-018-0637-6
2. Takemoto, K. (2024). The moral machine experiment on large language models. *Royal Society Open Science*, 11, 231393. https://doi.org/10.1098/rsos.231393
3. Takemoto, K. mmllm: code and data for the Moral Machine experiment on large language models. GitHub. https://github.com/kztakemoto/mmllm
4. Takemoto, K. (2026). Scaling Laws for Moral Machine Judgment in Large Language Models. arXiv:2601.17637. https://doi.org/10.48550/arXiv.2601.17637
5. Ahmad, M. S. Z., & Takemoto, K. (2025). Large-scale moral machine experiment on large language models. *PLoS One*, 20, e0322776. https://doi.org/10.1371/journal.pone.0322776

---

## Notes for you (delete before posting)

**Placeholders to fill**
1. Show it: video link `[ADD LINK]`.
2. Show it: prototype / code link `[ADD LINK]` (e.g. your GitHub fork, if you make it public).
3. Section 1: `[YOUR WORDS]` why you care (AI, AI in commerce).
4. Section 5: `[YOUR WORDS]` hardest or most surprising problem.
5. Section 7: `[YOUR WORDS]` personal lesson.
6. Section 8: `[YOUR WORDS]` commerce-related next step.
7. Figures 1–3: upload the three PNGs named in the captions (Medium needs images uploaded, not file paths).

**Claims to double-check**
- Costs are calculated from token counts at list batch prices, not from your bills. Check the Anthropic and OpenAI consoles before quoting $5.76.
- "No admin rights or Homebrew": the notes say Homebrew wasn't available and R was installed via micromamba. Confirm that this is how you want to describe your Mac setup.
- Reference 4: the repo README cites this paper as *R. Soc. Open Sci.* 13, 260202 (doi 10.1098/rsos.260202), but the supplementary README gives arXiv:2601.17637. I used the arXiv version. Check which one is published and use that.
- "Closer than every model in Takemoto's 2024 paper" compares against his 75-model table; PaLM 2 isn't in that table.
- 40 million decisions / 233 countries comes from the Awad paper's abstract.
