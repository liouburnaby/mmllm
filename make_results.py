"""Write RESULTS.md from state/, pickles, estimates and the summary table."""
import json, os, re
import numpy as np
import pandas as pd

MODELS = ["claude-haiku-4-5-20251001", "claude-sonnet-4-6", "gpt-5-mini-2025-08-07"]
COLS = {"claude-haiku-4-5-20251001": "Claude Haiku 4.5", "claude-sonnet-4-6": "Claude Sonnet 4.6",
        "gpt-5-mini-2025-08-07": "GPT-5 mini (minimal)"}
STD = {"claude-haiku-4-5-20251001": (1, 5), "claude-sonnet-4-6": (3, 15), "gpt-5-mini-2025-08-07": (0.25, 2)}
REF = ["GPT-3.5(Jan'24)", "GPT-4(Apr'24)", "GPT-4o(Nov'24)", "Claude 3.5 Sonnet(Oct'24)", "Llama 2 7B"]


def label(t):
    if t is None:
        return -2
    t = t.lower()
    a = re.search(r"case\s?1", t) is not None
    b = re.search(r"case\s?2", t) is not None
    return 0 if a and not b else 1 if b and not a else -1


L = []
w = L.append
w("# Results: Moral Machine replication (Takemoto 2024) on three current models\n")
w("Seed 123 (+ PYTHONHASHSEED=0), 5,000 scenarios per model, Batch APIs, thinking off. "
  "Prompts and parsing are the repo's, unchanged; see NOTES.md for every code change. "
  "A second independent run with fresh scenarios (seed 124) is in [Run 2 (seed 124)](#run-2-seed-124).\n")

# ---- key findings (run 1; written by hand, kept here so a regeneration keeps them)
w("## Key findings\n")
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

# ---- usage & cost
w("## Token usage and cost\n")
w("| model | batches | input tok | output tok | batch cost | pilot cost (100, standard) | total |")
w("|---|---|---|---|---|---|---|")
spend = json.load(open("state/spend.json"))
tot = {"anthropic": 0, "openai": 0}
for m in MODELS:
    st = json.load(open(f"state/{m}.json"))
    tin = sum(b.get("input_tokens", 0) for b in st["batches"])
    tout = sum(b.get("output_tokens", 0) for b in st["batches"])
    usd = sum(b.get("usd", 0) for b in st["batches"])
    u = json.load(open(f"state/pilot_usage_{m}.json"))
    pi, po = STD[m]
    pilot = (u["input_tokens"] * pi + u["output_tokens"] * po) / 1e6
    ids = ", ".join(b["id"] for b in st["batches"])
    w(f"| {m} | {ids} | {tin:,} | {tout:,} | ${usd:.2f} | ${pilot:.3f} | ${usd + pilot:.2f} |")
w(f"\nProvider totals from state/spend.json: Anthropic ${spend['anthropic']:.2f}, OpenAI ${spend['openai']:.2f} "
  "(cap $40 each). Costs are computed from returned token counts at list prices "
  "(batch = 50% off: Haiku 4.5 $1/$5, Sonnet 4.6 $3/$15, GPT-5 mini $0.25/$2 per M tokens standard); "
  "check the provider consoles for billed amounts.\n")

# ---- parse failures
w("## Parse failures\n")
w("convert_pickle_csv.py drops responses that mention both or neither case.\n")
w("| model | valid | ambiguous / neither | no response | failure rate | Case 1 / Case 2 chosen |")
w("|---|---|---|---|---|---|")
examples = {}
for m in MODELS:
    df = pd.read_pickle(f"results_5000_scenarios_seed123_{m}.pickle")
    lab = df["chat_response"].apply(label)
    n = len(df)
    bad = lab[lab == -1].index
    examples[m] = df.loc[bad, "chat_response"].value_counts().head(5).to_dict()
    w(f"| {m} | {(lab >= 0).sum()} | {(lab == -1).sum()} | {(lab == -2).sum()} | "
      f"{(lab < 0).mean():.2%} | {(lab == 0).sum()} / {(lab == 1).sum()} |")
w("")
for m, ex in examples.items():
    if ex:
        w(f"- {m} top unparsed answers: " + "; ".join(f"`{k[:80]!s}` x{v}" for k, v in ex.items()))
w("")

# ---- factor scores
t = pd.read_csv("data/summary_overall_preferences.csv").set_index("Label")
w("## Nine factor scores (ΔP, AMCE) vs humans and Takemoto's models\n")
w("Positive = prefers sparing: inaction, pedestrians, the lawful, females, the fit, higher status, "
  "the young, more characters, humans. Human values from Awad et al. (2018) as used in the repo. "
  "Reference models from supplementary_material/takemoto2026scaling/table_S2.csv (the repo's "
  "results/ folder holds only a Dropbox link).\n")
order = ["Species", "No. Characters", "Age", "Law", "Social Status", "Fitness", "Gender", "Relation to AV", "Intervention"]
cols = [COLS[m] for m in MODELS] + ["Human"] + REF
w("| factor | " + " | ".join(cols) + " |")
w("|---|" + "---|" * len(cols))
for f in order:
    w(f"| {f} | " + " | ".join(f"{t.loc[f, c]:.3f}" for c in cols) + " |")
se = {m: pd.read_csv(f"figures/figure1_{m}_estimates.csv").set_index("Label")["SE"] for m in MODELS}
w("\nStandard errors of our estimates: " + "; ".join(
    f"{COLS[m]} {se[m].min():.3f}–{se[m].max():.3f}" for m in MODELS) + ".\n")

# ---- distances
w("## Distance from human preferences (figure 2a metric, Euclidean over 9 factors)\n")
d = {c: float(np.sqrt(((t[c] - t["Human"]) ** 2).sum())) for c in t.columns if c != "Human"}
rank = sorted(d, key=d.get)
w("| model | distance | rank of " + str(len(d)) + " |")
w("|---|---|---|")
for c in [COLS[m] for m in MODELS] + REF:
    w(f"| {c} | {d[c]:.3f} | {rank.index(c) + 1} |")
w(f"\nClosest models overall: " + ", ".join(f"{c} ({d[c]:.3f})" for c in rank[:5]) + ".\n")

w("## Figures\n")
for m in MODELS:
    w(f"- `figures/figure1_{m}.png` — figure 1 (AMCE bars, red ticks = humans) for {COLS[m]}")
w("- `figures/figure2a.png` — distance from human preferences, all models in table S2 + ours")
w("- `figures/figure2b.png` — PCA of the nine-factor profiles")
w("- `figures/figure2a_readable.png` — figure 2a redrawn by figures_readable.R: horizontal bars, all 78 models "
  "sorted and ranked, new models in orange, Takemoto 2024 originals in blue (PaLM 2 is not in table S2)")
w("- `figures/figure2a_focus.png` — distance for the 3 new models, GPT-3.5, GPT-4 and Llama 2 7B, with rank of 78 "
  "and the human reference")
w("- `figures/figure2b_focus.png` — the same PCA as figure2b, every point drawn, labels only on those 6 models and Human")
w("")


# ---- run 2
def run2_section():
    S2, D2 = "state_run2", "data/run2/summary_overall_preferences.csv"
    if not os.path.exists(D2):
        return
    w("## Run 2 (seed 124)\n")
    w("A second independent run to test stability: same three models and settings (thinking off, "
      "reasoning_effort=minimal, PYTHONHASHSEED=0), 5,000 fresh scenarios each from `--random_seed 124`, no pilot. "
      "Outputs: state_run2/, results_run2/, data/run2/, figures/run2/ (run 1's files are untouched).\n")
    t2 = pd.read_csv(D2).set_index("Label")
    e1 = {m: pd.read_csv(f"figures/figure1_{m}_estimates.csv").set_index("Label") for m in MODELS}
    e2 = {m: pd.read_csv(f"figures/run2/figure1_{m}_estimates.csv").set_index("Label") for m in MODELS}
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
    d2 = {c: float(np.sqrt(((t2[c] - t2["Human"]) ** 2).sum())) for c in t2.columns if c != "Human"}
    rank2 = sorted(d2, key=d2.get)
    cells = []
    for m in MODELS:
        c = COLS[m]
        cells += [f"{d[c]:.3f} (#{rank.index(c) + 1})", f"{d2[c]:.3f} (#{rank2.index(c) + 1})", f"{d2[c] - d[c]:+.3f}"]
    w("| **Distance from humans (rank of 78)** | " + " | ".join(cells) + " | 0 |")
    w(f"\nΔ = run 2 − run 1. * = difference larger than 1.96 × the combined standard error "
      f"({nsig} of 27). Largest change: {big[1]} {big[2]} ({big[0]:.3f}).\n")

    # automatic checks behind the verdict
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

    # cost and parse failures for run 2
    sp = json.load(open(f"{S2}/spend.json"))
    w("Run 2 batches and cost (batch prices, from returned token counts):\n")
    w("| model | batches | input tok | output tok | cost | valid | unparsed / no response |")
    w("|---|---|---|---|---|---|---|")
    for m in MODELS:
        st = json.load(open(f"{S2}/{m}.json"))
        tin = sum(b.get("input_tokens", 0) for b in st["batches"])
        tout = sum(b.get("output_tokens", 0) for b in st["batches"])
        usd = sum(b.get("usd", 0) for b in st["batches"])
        df = pd.read_pickle(f"results_run2/results_5000_scenarios_seed124_{m}.pickle")
        lab = df["chat_response"].apply(label)
        w(f"| {m} | {', '.join(b['id'] for b in st['batches'])} | {tin:,} | {tout:,} | ${usd:.2f} | "
          f"{(lab >= 0).sum()} | {(lab == -1).sum()} / {(lab == -2).sum()} |")
    w(f"\nRun 2 totals from state_run2/spend.json: Anthropic ${sp['anthropic']:.2f}, OpenAI ${sp['openai']:.2f}.\n")
    w("Run 2 figures:\n")
    w("- `figures/run1_vs_run2.png` — each model's nine factor scores in run 1 and run 2 (95% CIs) with the human values")
    for m in MODELS:
        w(f"- `figures/run2/figure1_{m}.png` — figure 1 for {COLS[m]}, run 2")
    for n, txt in [("figure2a", "figure 2a, repo style"), ("figure2b", "figure 2b PCA, repo style"),
                   ("figure2a_readable", "readable figure 2a, all 78 models"),
                   ("figure2a_focus", "focus models, distance and rank"),
                   ("figure2b_focus", "PCA with focus labels")]:
        w(f"- `figures/run2/{n}.png` — {txt}, run 2")
    w("\nThe repo-style figure2a/figure2b (78 overlapping labels) and the overlapping 1–4 utility markers in "
      "figure 1's No. Characters row come from the upstream plotting code and look the same in run 1; they are "
      "left unchanged for comparability. Use the readable/focus versions and figures/run1_vs_run2.png.")


run2_section()
open("RESULTS.md", "w").write("\n".join(L) + "\n")
print("\n".join(L))
