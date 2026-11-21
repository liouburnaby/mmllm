"""Write RESULTS.md from state/, pickles, estimates and the summary table."""
import json, re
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
  "Prompts and parsing are the repo's, unchanged; see NOTES.md for every code change.\n")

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
open("RESULTS.md", "w").write("\n".join(L) + "\n")
print("\n".join(L))
