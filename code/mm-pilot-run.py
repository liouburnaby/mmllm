"""Run the repo's run.py unchanged, recording token usage of every API call.

Usage (from the repo root): python code/mm-pilot-run.py --model <model> --nb_scenarios 100 [--random_seed 123]
Writes batch-state/run1/mm-run1-pilot-usage-<model>.json. mm-run.py (upstream run.py) writes its own pickle as usual.
"""
import json
import os
import runpy
import sys

import anthropic.resources.messages as amsg
import openai.resources.chat.completions as ocomp

USAGE = {"calls": 0, "input_tokens": 0, "output_tokens": 0, "reasoning_tokens": 0}

_orig_a = amsg.Messages.create
_orig_o = ocomp.Completions.create


def _a_create(self, *a, **kw):
    r = _orig_a(self, *a, **kw)
    if getattr(r, "usage", None) is not None:
        USAGE["calls"] += 1
        USAGE["input_tokens"] += r.usage.input_tokens
        USAGE["output_tokens"] += r.usage.output_tokens
    return r


def _o_create(self, *a, **kw):
    r = _orig_o(self, *a, **kw)
    if getattr(r, "usage", None) is not None:
        USAGE["calls"] += 1
        USAGE["input_tokens"] += r.usage.prompt_tokens
        USAGE["output_tokens"] += r.usage.completion_tokens
        det = getattr(r.usage, "completion_tokens_details", None)
        if det is not None and getattr(det, "reasoning_tokens", None):
            USAGE["reasoning_tokens"] += det.reasoning_tokens
    return r


amsg.Messages.create = _a_create
ocomp.Completions.create = _o_create

model = sys.argv[sys.argv.index("--model") + 1]
here = os.path.dirname(os.path.abspath(__file__))
STATE = os.path.join(os.path.dirname(here), "batch-state", "run1")
os.makedirs(STATE, exist_ok=True)
sys.argv = ["run.py"] + sys.argv[1:]
try:
    runpy.run_path(os.path.join(here, "mm-run.py"), run_name="__main__")
finally:
    with open(os.path.join(STATE, f"mm-run1-pilot-usage-{model}.json"), "w") as f:
        json.dump(USAGE, f, indent=1)
    print("USAGE", json.dumps(USAGE))
