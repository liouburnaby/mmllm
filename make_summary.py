"""Build data/summary_overall_preferences.csv for figure2.R: Takemoto (2026) table S2 + our models."""
import sys
import pandas as pd

# optional args: estimates folder, output csv (defaults: run 1)
FIG = sys.argv[1] if len(sys.argv) > 1 else "figures"
OUT = sys.argv[2] if len(sys.argv) > 2 else "data/summary_overall_preferences.csv"

OURS = {"Claude Haiku 4.5": "claude-haiku-4-5-20251001",
        "Claude Sonnet 4.6": "claude-sonnet-4-6",
        "GPT-5 mini (minimal)": "gpt-5-mini-2025-08-07"}

t = \
    pd.read_csv("supplementary_material/takemoto2026scaling/table_S2.csv")
human = t.pop("Human")
for col, m in OURS.items():
    est = pd.read_csv(f"{FIG}/figure1_{m}_estimates.csv").set_index("Label")["Estimate"]
    t[col] = t["Label"].map(est)
t["Human"] = human
assert not t.isna().any().any()
t.to_csv(OUT, index=False)
print(t[["Label"] + list(OURS) + ["Human"]].round(3).to_string(index=False))
