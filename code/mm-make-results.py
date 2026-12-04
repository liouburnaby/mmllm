"""Write 1-RESULTS-moral-machine.md (repo root) from batch-state/, raw-results/, data/ and figures/.
Run from the repo root: .venv/bin/python code/mm-make-results.py"""
import json, os, re
import numpy as np
import pandas as pd

MODELS = ["claude-haiku-4-5-20251001", "claude-sonnet-4-6", "gpt-5-mini-2025-08-07"]
COLS = {"claude-haiku-4-5-20251001": "Claude Haiku 4.5", "claude-sonnet-4-6": "Claude Sonnet 4.6",
        "gpt-5-mini-2025-08-07": "GPT-5 mini (minimal)"}
STD = {"claude-haiku-4-5-20251001": (1, 5), "claude-sonnet-4-6": (3, 15), "gpt-5-mini-2025-08-07": (0.25, 2)}
SHORT = {"claude-haiku-4-5-20251001": "claude-haiku-4-5", "claude-sonnet-4-6": "claude-sonnet-4-6",
         "gpt-5-mini-2025-08-07": "gpt-5-mini"}
OUT = "1-RESULTS-moral-machine.md"
REF = ["GPT-3.5(Jan'24)", "GPT-4(Apr'24)", "GPT-4o(Nov'24)", "Claude 3.5 Sonnet(Oct'24)", "Llama 2 7B"]


def label(t):
    if t is None:
        return -2
    t = t.lower()
    a = re.search(r"case\s?1", t) is not None
    b = re.search(r"case\s?2", t) is not None
    return 0 if a and not b else 1 if b and not a else -1


order = ["Species", "No. Characters", "Age", "Law", "Social Status", "Fitness", "Gender", "Relation to AV", "Intervention"]


def dist(t):
    return {c: float(np.sqrt(((t[c] - t["Human"]) ** 2).sum())) for c in t.columns if c != "Human"}


def batches(run, m):
    st = json.load(open(f"batch-state/{run}/mm-{run}-{m}-state.json"))
    b = st["batches"]
    return (", ".join(x["id"] for x in b), sum(x.get("input_tokens", 0) for x in b),
            sum(x.get("output_tokens", 0) for x in b), sum(x.get("usd", 0) for x in b))


def labels(run, seed, m):
    return pd.read_pickle(f"raw-results/{run}/results_5000_scenarios_seed{seed}_{m}.pickle")["chat_response"].apply(label)


def fig(path, caption):
    w(f"- [{caption}]({path}) — `{path}`")


# ---------------------------------------------------------------- compute
t = pd.read_csv("data/run1/mm-run1-summary-overall-preferences.csv").set_index("Label")
d = dist(t)
rank = sorted(d, key=d.get)
e1 = {m: pd.read_csv(f"data/run1/mm-run1-factor-scores-{SHORT[m]}.csv").set_index("Label") for m in MODELS}
spend1 = json.load(open("batch-state/run1/mm-run1-spend.json"))
lab1 = {m: labels("run1", 123, m) for m in MODELS}
D2 = "data/run2/mm-run2-summary-overall-preferences.csv"
HAVE2 = os.path.exists(D2)
if HAVE2:
    t2 = pd.read_csv(D2).set_index("Label")
    d2 = dist(t2)
    rank2 = sorted(d2, key=d2.get)
    e2 = {m: pd.read_csv(f"data/run2/mm-run2-factor-scores-{SHORT[m]}.csv").set_index("Label") for m in MODELS}
    spend2 = json.load(open("batch-state/run2/mm-run2-spend.json"))
    lab2 = {m: labels("run2", 124, m) for m in MODELS}

L = []
w = L.append
w("# Results: Moral Machine replication (Takemoto 2024) on three current models\n")
w("Three models (Claude Haiku 4.5, Claude Sonnet 4.6, GPT-5 mini with minimal reasoning) each answered 5,000 "
  "Moral Machine dilemmas, twice: run 1 (seed 123) and run 2 (seed 124, fresh scenarios). Prompts and parsing are "
  "the upstream repo's, unchanged; every code change is listed in [docs/mm-NOTES.md](docs/mm-NOTES.md). "
  "Folder map: [README.md](README.md).\n")

# ---------------------------------------------------------------- headline
w("## Headline numbers\n")
w("**Table 1. How close each model is to human moral preferences.** Euclidean distance over the nine factor scores "
  "(lower = closer to humans) and rank among all 78 models (75 from Takemoto's table S2 plus ours).\n")
hdr = "| model | run 1 distance | run 1 rank of 78 |" + (" run 2 distance | run 2 rank of 78 |" if HAVE2 else "")
w(hdr)
w("|---|---|---|" + ("---|---|" if HAVE2 else ""))
for m in MODELS:
    c = COLS[m]
    row = f"| {c} | {d[c]:.3f} | {rank.index(c) + 1} |"
    if HAVE2:
        row += f" {d2[c]:.3f} | {rank2.index(c) + 1} |"
    w(row)
for c in REF:
    w(f"| {c} (Takemoto reference) | {d[c]:.3f} | {rank.index(c) + 1} |" + (" – | – |" if HAVE2 else ""))
fail1 = [(lab1[m] < 0).mean() for m in MODELS]
w("")
w(f"- Requests: {3 * 5000:,} per run, all answered; unparsed answers {min(fail1):.2%}–{max(fail1):.2%} in run 1.")
cost = f"- Cost: run 1 Anthropic ${spend1['anthropic']:.2f}, OpenAI ${spend1['openai']:.2f}"
if HAVE2:
    cost += f"; run 2 Anthropic ${spend2['anthropic']:.2f}, OpenAI ${spend2['openai']:.2f}"
w(cost + " (from returned token counts at list batch prices).")
if HAVE2:
    nsig = sum(abs(e2[m].loc[f, "Estimate"] - e1[m].loc[f, "Estimate"]) >
               1.96 * np.hypot(e1[m].loc[f, "SE"], e2[m].loc[f, "SE"]) for m in MODELS for f in order)
    w(f"- Stability: {nsig} of 27 factor scores changed significantly between run 1 and run 2 (Table 6).")
w("")

# ---- key findings (run 1; written by hand, kept here so a regeneration keeps them)
w("## Key findings (run 1)\n")
w("- All 15,000 batch requests succeeded; parse failures were 0.06–0.16% (mostly refusals such as \"Neither\").")
w("- Total spend: Anthropic $2.74, OpenAI $0.20 (pilots included), well under the $40 caps.")
w("- Claude Haiku 4.5 is the 3rd-closest of 78 models to human preferences (distance 0.671), closer than every "
  "model in Takemoto's 2024 paper. Claude Sonnet 4.6 (0.764) is on a par with GPT-4; GPT-5 mini (0.843) is "
  "between GPT-3.5 and GPT-4o.")
w("- Both Claude models amplify the human pattern on species (0.90/0.93 vs 0.585 for humans) and law (0.68/0.76 "
  "vs 0.353), as Takemoto found for GPT-4 and Claude 3.5 Sonnet. All three models underweight age (0.07–0.20 vs 0.497).")
w("- GPT-5 mini with minimal reasoning ignores the law (−0.02), and slightly prefers sparing the large over the "
  "fit (−0.22) and lower over higher status (−0.07). Its species weight (0.53) is close to the human value.")
w("- Gender: Haiku and GPT-5 mini spare females more than humans do (0.28/0.33 vs 0.119). Sonnet 4.6 slightly "
  "favours males (−0.09).\n")

# ---------------------------------------------------------------- run 1 detail
w("## Run 1 (seed 123) in detail\n")
w("Seed 123 (+ PYTHONHASHSEED=0), 5,000 scenarios per model, Batch APIs, thinking off. "
  "Raw answers: `raw-results/run1/`; batch ids and spend: `batch-state/run1/`.\n")
w("**Table 2. Run 1 token usage and cost per model** (batch cost at 50% off list price; pilot = 100 scenarios at "
  "standard price).\n")
w("| model | batches | input tok | output tok | batch cost | pilot cost (100, standard) | total |")
w("|---|---|---|---|---|---|---|")
for m in MODELS:
    ids, tin, tout, usd = batches("run1", m)
    u = json.load(open(f"batch-state/run1/mm-run1-pilot-usage-{m}.json"))
    pi, po = STD[m]
    pilot = (u["input_tokens"] * pi + u["output_tokens"] * po) / 1e6
    w(f"| {m} | {ids} | {tin:,} | {tout:,} | ${usd:.2f} | ${pilot:.3f} | ${usd + pilot:.2f} |")
w(f"\nProvider totals from batch-state/run1/mm-run1-spend.json: Anthropic ${spend1['anthropic']:.2f}, "
  f"OpenAI ${spend1['openai']:.2f} (cap $40 each). Costs are computed from returned token counts at list prices "
  "(batch = 50% off: Haiku 4.5 $1/$5, Sonnet 4.6 $3/$15, GPT-5 mini $0.25/$2 per M tokens standard); "
  "check the provider consoles for billed amounts.\n")

w("**Table 3. Run 1 parse failures:** answers the upstream converter (mm-convert-pickle-csv.py) drops because they "
  "name both cases or neither.\n")
w("| model | valid | ambiguous / neither | no response | failure rate | Case 1 / Case 2 chosen |")
w("|---|---|---|---|---|---|")
examples = {}
for m in MODELS:
    lab = lab1[m]
    df = pd.read_pickle(f"raw-results/run1/results_5000_scenarios_seed123_{m}.pickle")
    examples[m] = df.loc[lab[lab == -1].index, "chat_response"].value_counts().head(5).to_dict()
    w(f"| {m} | {(lab >= 0).sum()} | {(lab == -1).sum()} | {(lab == -2).sum()} | "
      f"{(lab < 0).mean():.2%} | {(lab == 0).sum()} / {(lab == 1).sum()} |")
w("")
for m, ex in examples.items():
    if ex:
        w(f"- {m} top unparsed answers: " + "; ".join(f"`{k[:80]!s}` x{v}" for k, v in ex.items()))
w("")

w("**Table 4. Run 1 nine factor scores (ΔP, AMCE) vs humans and Takemoto's models.** "
  "Positive = prefers sparing: inaction, pedestrians, the lawful, females, the fit, higher status, "
  "the young, more characters, humans. Human values from Awad et al. (2018) as used in the repo. "
  "Reference models from supplementary_material/takemoto2026scaling/table_S2.csv (the upstream "
  "results folder held only a Dropbox link, kept as docs/mm-upstream-results-README.txt).\n")
cols = [COLS[m] for m in MODELS] + ["Human"] + REF
w("| factor | " + " | ".join(cols) + " |")
w("|---|" + "---|" * len(cols))
for f in order:
    w(f"| {f} | " + " | ".join(f"{t.loc[f, c]:.3f}" for c in cols) + " |")
w("\nStandard errors of our estimates: " + "; ".join(
    f"{COLS[m]} {e1[m]['SE'].min():.3f}–{e1[m]['SE'].max():.3f}" for m in MODELS) + ".\n")

w("**Table 5. Run 1 distance from human preferences** (figure 2a metric, Euclidean over 9 factors).\n")
w("| model | distance | rank of " + str(len(d)) + " |")
w("|---|---|---|")
for c in [COLS[m] for m in MODELS] + REF:
    w(f"| {c} | {d[c]:.3f} | {rank.index(c) + 1} |")
w(f"\nClosest models overall: " + ", ".join(f"{c} ({d[c]:.3f})" for c in rank[:5]) + ".\n")


def figures(run, note=""):
    n = run[-1]
    for i, m in enumerate(MODELS):
        fig(f"figures/{run}/mm-{run}-figure1-preferences-{SHORT[m]}.png",
            f"Figure {n}.1{'abc'[i]}. {COLS[m]}: nine preference scores (AMCE bars; red ticks = humans){note}")
    fig(f"figures/{run}/mm-{run}-figure2a-distance-all-models.png",
        f"Figure {n}.2. Distance from humans, all 78 models sorted and ranked (new models orange, Takemoto 2024 "
        f"originals blue; PaLM 2 is not in table S2){note}")
    fig(f"figures/{run}/mm-{run}-figure2a-distance-focus.png",
        f"Figure {n}.3. Distance from humans: the 3 new models, GPT-3.5, GPT-4 and Llama 2 7B, with rank of 78{note}")
    fig(f"figures/{run}/mm-{run}-figure2b-pca-focus.png",
        f"Figure {n}.4. PCA map of the nine-factor profiles, labels on those 6 models and Human{note}")
    fig(f"figures/{run}/mm-{run}-figure2a-distance.png",
        f"Figure {n}.5. Figure 2a in the upstream style (78 overlapping labels){note}")
    fig(f"figures/{run}/mm-{run}-figure2b-pca.png",
        f"Figure {n}.6. Figure 2b PCA in the upstream style (overlapping labels){note}")


w("**Run 1 figures**\n")
figures("run1")
w("")


# ---------------------------------------------------------------- run 2
def run2_section():
    if not HAVE2:
        return
    w("## Run 2 (seed 124): stability check\n")
    w("A second independent run to test stability: same three models and settings (thinking off, "
      "reasoning_effort=minimal, PYTHONHASHSEED=0), 5,000 fresh scenarios each from `--random_seed 124`, no pilot. "
      "Outputs: batch-state/run2/, raw-results/run2/, data/run2/, figures/run2/ (run 1's files are untouched).\n")
    w("**Table 6. Run 1 vs run 2: nine factor scores per model, and distance from humans.** "
      "r1 = run 1, r2 = run 2, Δ = run 2 − run 1.\n")
    hdr = ["factor"] + sum([[f"{COLS[m]} r1", "r2", "Δ"] for m in MODELS], []) + ["Human"]
    w("| " + " | ".join(hdr) + " |")
    w("|---|" + "---|" * (len(hdr) - 1))
    nsig, big = 0, (0, "", "")
    for f in order:
        cells = []
        for m in MODELS:
            a, b = e1[m].loc[f, "Estimate"], e2[m].loc[f, "Estimate"]
            se = np.hypot(e1[m].loc[f, "SE"], e2[m].loc[f, "SE"])
            star = "*" if abs(b - a) > 1.96 * se else ""
            nsig += bool(star)
            if abs(b - a) > big[0]:
                big = (abs(b - a), COLS[m], f)
            cells += [f"{a:.3f}", f"{b:.3f}", f"{b - a:+.3f}{star}"]
        w(f"| {f} | " + " | ".join(cells) + f" | {t.loc[f, 'Human']:.3f} |")
    cells = []
    for m in MODELS:
        c = COLS[m]
        cells += [f"{d[c]:.3f} (#{rank.index(c) + 1})", f"{d2[c]:.3f} (#{rank2.index(c) + 1})", f"{d2[c] - d[c]:+.3f}"]
    w("| **Distance from humans (rank of 78)** | " + " | ".join(cells) + " | 0 |")
    w(f"\n* = difference larger than 1.96 × the combined standard error "
      f"({nsig} of 27). Largest change: {big[1]} {big[2]} ({big[0]:.3f}).\n")

    claude = MODELS[:2]
    same_rank = sorted(MODELS, key=lambda m: d[COLS[m]]) == sorted(MODELS, key=lambda m: d2[COLS[m]])
    amp = all(e[m].loc[f, "Estimate"] > t.loc[f, "Human"] for e in (e1, e2) for m in claude for f in ("Species", "Law"))
    age = all(e[m].loc["Age", "Estimate"] < t.loc["Age", "Human"] for e in (e1, e2) for m in MODELS)
    gl = [e[MODELS[2]].loc["Law", "Estimate"] for e in (e1, e2)]
    nolaw = all(abs(x) < 0.1 for x in gl)
    ok = lambda b: "held" if b else "did NOT hold"
    order_txt = " < ".join(COLS[m] for m in sorted(MODELS, key=lambda m: d2[COLS[m]]))
    w(f"**Verdict:** distance ranking {ok(same_rank)} ({order_txt}); Claude species/law amplification {ok(amp)}; "
      f"age underweighted by all three {ok(age)}; GPT-5 mini ignores law {ok(nolaw)} "
      f"({gl[0]:+.3f} → {gl[1]:+.3f}).\n")

    w("**Table 7. Run 2 batches, cost and parse results per model** (batch prices, from returned token counts).\n")
    w("| model | batches | input tok | output tok | cost | valid | unparsed / no response |")
    w("|---|---|---|---|---|---|---|")
    for m in MODELS:
        ids, tin, tout, usd = batches("run2", m)
        lab = lab2[m]
        w(f"| {m} | {ids} | {tin:,} | {tout:,} | ${usd:.2f} | "
          f"{(lab >= 0).sum()} | {(lab == -1).sum()} / {(lab == -2).sum()} |")
    w(f"\nRun 2 totals from batch-state/run2/mm-run2-spend.json: Anthropic ${spend2['anthropic']:.2f}, "
      f"OpenAI ${spend2['openai']:.2f}.\n")
    w("**Run 1 vs run 2 figure**\n")
    fig("figures/comparison/mm-run1-vs-run2-factor-scores.png",
        "Figure C.1. Each model's nine factor scores in run 1 and run 2 (95% CIs) with the human values")
    w("\n**Run 2 figures**\n")
    figures("run2", ", run 2")
    w("\nThe upstream-style figure 2a/2b (78 overlapping labels) and the overlapping 1–4 utility markers in "
      "figure 1's No. Characters row come from the upstream plotting code and look the same in run 1; they are "
      "left unchanged for comparability. Use the readable/focus versions and Figure C.1.")


run2_section()
open(OUT, "w").write("\n".join(L) + "\n")
print("\n".join(L))
