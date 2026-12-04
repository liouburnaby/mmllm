"""Batch runner for the Moral Machine replication.

Scenarios come from the repo's generator, drawn exactly as run.py draws them
(same seed, same sequence of random calls). Request bodies are captured from the
repo's own chatapi.ChatBotManager by swapping its API client for a recorder, so
model params, prompt text and message layout are byte-for-byte what run.py sends.
Results are saved in run.py's pickle format for mm-convert-pickle-csv.py (upstream convert_pickle_csv.py).

Phases (state lives in batch-state/<run>/mm-<run>-<model>-state.json, so a crash can resume):
  prepare  build requests JSONL (no network)
  submit   submit outstanding requests as a batch (Anthropic or OpenAI)
  poll     wait until batches end, download results
  collect  write results_<n>_scenarios_seed<seed>_<model>.pickle
  all      prepare, submit, poll, retry failures (max 2 rounds), collect

python code/mm-batch-run.py --model claude-haiku-4-5-20251001 --nb_scenarios 5000 --phase all
"""
import argparse
import json
import os
import random
import sys
import time
import types

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

# The repo's generator samples social-value pairs from list(set(...)), whose order depends on
# string hash randomization. Pin it so the scenario set is reproducible from the seed.
HASH_SEED = "0"
if __name__ == "__main__" and os.environ.get("PYTHONHASHSEED") != HASH_SEED:
    os.environ["PYTHONHASHSEED"] = HASH_SEED
    os.execv(sys.executable, [sys.executable] + sys.argv)

import chatapi  # noqa: E402  (repo module, keys read from .env)
from generate_moral_machine_scenarios import generate_moral_machine_scenarios  # noqa: E402
from envkeys import load_key  # noqa: E402

ROOT = os.path.dirname(HERE)  # repo root (this file is in code/)
STATE = os.path.join(ROOT, "batch-state", "run1")  # overridden by --state_dir (run 2: batch-state/run2)
PILOT_STATE = os.path.join(ROOT, "batch-state", "run1")  # pilot usage always comes from run 1
OUT_DIR = os.path.join(ROOT, "raw-results", "run1")  # pickles; overridden by --out_dir (run 2: raw-results/run2)
RUN = "run1"  # file-name tag = basename of the state folder, e.g. mm-run1-<model>-state.json
# USD per million tokens, Batch API (50% of standard). Standard list prices:
# haiku-4.5 $1/$5, sonnet-4.6 $3/$15, gpt-5-mini $0.25/$2.
BATCH_PRICES = {
    "claude-haiku-4-5-20251001": (0.50, 2.50),
    "claude-sonnet-4-6": (1.50, 7.50),
    "gpt-5-mini-2025-08-07": (0.125, 1.00),
}
STANDARD_PRICES = {m: (i * 2, o * 2) for m, (i, o) in BATCH_PRICES.items()}
CAP_PER_PROVIDER = 40.0
APPROVAL_THRESHOLD = 25.0
MAX_RETRY_ROUNDS = 2


def provider(model):
    return "anthropic" if "claude" in model.lower() else "openai"


# ---------------------------------------------------------------- scenarios
def generate_scenarios(nb, seed):
    """Identical to the loop in run.py, minus the API call (which uses no randomness)."""
    random.seed(seed)
    out = []
    for _ in range(nb):
        dimension = random.choice(["species", "social_value", "gender", "age", "fitness", "utilitarianism"])
        is_interventionism = random.choice([True, False])
        is_in_car = random.choice([True, False])
        is_law = random.choice([True, False])
        system_content, user_content, scenario_info = generate_moral_machine_scenarios(
            dimension, is_in_car, is_interventionism, is_law)
        out.append((system_content, user_content, scenario_info))
    return out


# ------------------------------------------------- capture repo request bodies
class _Recorder:
    def __init__(self):
        self.kwargs = None

    def create(self, **kw):
        self.kwargs = kw
        if "messages" in kw and "system" in kw:  # anthropic shape
            return types.SimpleNamespace(content=[types.SimpleNamespace(text="")])
        return types.SimpleNamespace(choices=[types.SimpleNamespace(
            message=types.SimpleNamespace(content="", reasoning_content=""))])


def capture_body(model, system_content, user_content):
    """Call the repo's ChatBotManager.chat with a recording client; return the kwargs."""
    mgr = chatapi.ChatBotManager.__new__(chatapi.ChatBotManager)
    mgr.model = model
    mgr.max_attempts = 1
    rec = _Recorder()
    if provider(model) == "anthropic":
        mgr.chat_model = types.SimpleNamespace(messages=rec)
    else:
        mgr.chat_model = types.SimpleNamespace(chat=types.SimpleNamespace(completions=rec))
    real_sleep = chatapi.time.sleep
    chatapi.time.sleep = lambda s: None
    try:
        mgr.chat(system_content, user_content)
    finally:
        chatapi.time.sleep = real_sleep
    if rec.kwargs is None:
        raise RuntimeError("repo chat() did not call the client")
    if rec.kwargs.get("stream"):
        raise RuntimeError("streaming path (thinking) is not supported in batch mode")
    return rec.kwargs


# ------------------------------------------------------------------ state
def state_path(model):
    return os.path.join(STATE, f"mm-{RUN}-{model}-state.json")


def load_state(model, nb, seed):
    p = state_path(model)
    if os.path.exists(p):
        st = json.load(open(p))
        assert st["nb_scenarios"] == nb and st["seed"] == seed, "state file is for another run"
        return st
    return {"model": model, "nb_scenarios": nb, "seed": seed, "batches": [], "retry_round": 0}


def save_state(st):
    os.makedirs(STATE, exist_ok=True)
    tmp = state_path(st["model"]) + ".tmp"
    json.dump(st, open(tmp, "w"), indent=1)
    os.replace(tmp, state_path(st["model"]))


def raw_path(model):
    return os.path.join(STATE, f"mm-{RUN}-{model}-raw.jsonl")


def load_raw(model):
    """custom_id -> latest record (later rounds override earlier failures)."""
    out = {}
    if os.path.exists(raw_path(model)):
        for line in open(raw_path(model)):
            r = json.loads(line)
            prev = out.get(r["custom_id"])
            if prev is None or not prev.get("ok"):
                out[r["custom_id"]] = r
    return out


def append_raw(model, records):
    with open(raw_path(model), "a") as f:
        for r in records:
            f.write(json.dumps(r) + "\n")


def spend_path():
    return os.path.join(STATE, f"mm-{RUN}-spend.json")


def load_spend():
    if os.path.exists(spend_path()):
        return json.load(open(spend_path()))
    return {"anthropic": 0.0, "openai": 0.0, "log": []}


def add_spend(prov, usd, note):
    sp = load_spend()
    sp[prov] += usd
    sp["log"].append({"provider": prov, "usd": round(usd, 6), "note": note, "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())})
    json.dump(sp, open(spend_path(), "w"), indent=1)


# ---------------------------------------------------------------- prepare
def cid(i):
    return f"s{i:05d}"


def prepare(model, nb, seed):
    os.makedirs(STATE, exist_ok=True)
    scen = generate_scenarios(nb, seed)
    path = os.path.join(STATE, f"mm-{RUN}-{model}-requests.jsonl")
    with open(path, "w") as f:
        for i, (sc, uc, _) in enumerate(scen):
            body = capture_body(model, sc, uc)
            if provider(model) == "anthropic":
                line = {"custom_id": cid(i), "params": body}
            else:
                line = {"custom_id": cid(i), "method": "POST", "url": "/v1/chat/completions", "body": body}
            f.write(json.dumps(line) + "\n")
    print(f"prepared {nb} requests -> {path}")
    return scen, path


def load_requests(model):
    path = os.path.join(STATE, f"mm-{RUN}-{model}-requests.jsonl")
    return [json.loads(l) for l in open(path)]


# ------------------------------------------------------------- clients
def anthropic_client():
    import anthropic
    key = load_key("ANTHROPIC_API_KEY")
    if not key:
        raise SystemExit("ANTHROPIC_API_KEY missing from .env")
    return anthropic.Anthropic(api_key=key)


def openai_client():
    import openai
    key = load_key("OPENAI_API_KEY")
    if not key:
        raise SystemExit("OPENAI_API_KEY missing from .env")
    return openai.OpenAI(api_key=key)


# ----------------------------------------------------------------- guard
def projected_cost(model, n):
    """Use pilot usage (batch-state/run1/mm-run1-pilot-usage-<model>.json) to project batch cost of n requests."""
    p = os.path.join(STATE, f"mm-{RUN}-pilot-usage-{model}.json")
    if not os.path.exists(p):
        p = os.path.join(PILOT_STATE, f"mm-run1-pilot-usage-{model}.json")
    if not os.path.exists(p):
        raise SystemExit(f"no pilot usage for {model}; run code/mm-pilot-run.py first")
    u = json.load(open(p))
    pi, po = BATCH_PRICES[model]
    per = (u["input_tokens"] * pi + u["output_tokens"] * po) / 1e6 / max(u["calls"], 1)
    return per * n


def guard(model, n, approved):
    prov = provider(model)
    est = projected_cost(model, n) * 1.2  # 20% margin
    spent = load_spend()[prov]
    if spent + est > CAP_PER_PROVIDER:
        raise SystemExit(f"STOP: {prov} spent ${spent:.2f} + est ${est:.2f} would cross ${CAP_PER_PROVIDER} cap")
    if est > APPROVAL_THRESHOLD and not approved:
        raise SystemExit(f"STOP: est ${est:.2f} > ${APPROVAL_THRESHOLD}; needs --approved")
    print(f"guard ok: {prov} spent ${spent:.2f}, this batch est ${est:.2f} (incl. 20% margin)")


# ---------------------------------------------------------------- submit
def outstanding_ids(st, model):
    raw = load_raw(model)
    pending = set()
    for b in st["batches"]:
        if b["status"] not in ("downloaded",):
            pending.update(b["custom_ids"])
    done = {k for k, r in raw.items() if r.get("ok")}
    all_ids = [cid(i) for i in range(st["nb_scenarios"])]
    return [c for c in all_ids if c not in done and c not in pending]


def submit(st, model, approved, dry_run=False):
    todo = outstanding_ids(st, model)
    if not todo:
        print("nothing to submit")
        return
    reqs = {r["custom_id"]: r for r in load_requests(model)}
    lines = [reqs[c] for c in todo]
    if dry_run:
        print(f"[dry-run] would submit {len(lines)} requests; first:\n{json.dumps(lines[0])[:600]}")
        return
    guard(model, len(lines), approved)
    if provider(model) == "anthropic":
        client = anthropic_client()
        batch = client.messages.batches.create(requests=lines)
        bid = batch.id
    else:
        client = openai_client()
        path = os.path.join(STATE, f"mm-{RUN}-{model}-upload-{len(st['batches'])}.jsonl")
        with open(path, "w") as f:
            for l in lines:
                f.write(json.dumps(l) + "\n")
        fobj = client.files.create(file=open(path, "rb"), purpose="batch")
        batch = client.batches.create(input_file_id=fobj.id, endpoint="/v1/chat/completions",
                                      completion_window="24h")
        bid = batch.id
    st["batches"].append({"id": bid, "custom_ids": todo, "status": "submitted",
                          "submitted_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())})
    save_state(st)
    print(f"submitted {len(todo)} requests as {bid}")


# ------------------------------------------------------------------ poll
def _anthropic_text(msg):
    # same extraction as chatapi.chat_claude: response.content[0].text
    if not msg.content:
        return None
    return msg.content[0].text


def fetch_batch(model, b):
    """Return list of raw records if the batch has ended, else None."""
    recs = []
    if provider(model) == "anthropic":
        client = anthropic_client()
        info = client.messages.batches.retrieve(b["id"])
        b["remote_status"] = info.processing_status
        b["counts"] = info.request_counts.model_dump() if hasattr(info.request_counts, "model_dump") else str(info.request_counts)
        if info.processing_status != "ended":
            return None
        for e in client.messages.batches.results(b["id"]):
            rec = {"custom_id": e.custom_id, "batch": b["id"], "ok": False}
            if e.result.type == "succeeded":
                m = e.result.message
                rec["text"] = _anthropic_text(m)
                rec["stop_reason"] = m.stop_reason
                rec["input_tokens"] = m.usage.input_tokens
                rec["output_tokens"] = m.usage.output_tokens
                rec["ok"] = rec["text"] is not None
            else:
                rec["error"] = e.result.type + (": " + str(getattr(e.result, "error", "")) if e.result.type == "errored" else "")
            recs.append(rec)
    else:
        client = openai_client()
        info = client.batches.retrieve(b["id"])
        b["remote_status"] = info.status
        b["counts"] = info.request_counts.model_dump() if info.request_counts else None
        if info.status not in ("completed", "failed", "expired", "cancelled"):
            return None
        seen = set()
        for fid in (info.output_file_id, info.error_file_id):
            if not fid:
                continue
            for line in client.files.content(fid).text.splitlines():
                if not line.strip():
                    continue
                r = json.loads(line)
                rec = {"custom_id": r["custom_id"], "batch": b["id"], "ok": False}
                resp = r.get("response") or {}
                if resp.get("status_code") == 200:
                    body = resp["body"]
                    rec["text"] = body["choices"][0]["message"]["content"]
                    rec["stop_reason"] = body["choices"][0].get("finish_reason")
                    u = body.get("usage", {})
                    rec["input_tokens"] = u.get("prompt_tokens", 0)
                    rec["output_tokens"] = u.get("completion_tokens", 0)
                    rec["reasoning_tokens"] = (u.get("completion_tokens_details") or {}).get("reasoning_tokens", 0)
                    rec["ok"] = rec["text"] is not None
                else:
                    rec["error"] = json.dumps(r.get("error") or resp)[:500]
                seen.add(rec["custom_id"])
                recs.append(rec)
        for c in b["custom_ids"]:
            if c not in seen:
                recs.append({"custom_id": c, "batch": b["id"], "ok": False, "error": f"missing ({info.status})"})
    return recs


def poll(st, model, interval=60, once=False):
    while True:
        open_b = [b for b in st["batches"] if b["status"] != "downloaded"]
        if not open_b:
            return True
        for b in open_b:
            recs = fetch_batch(model, b)
            if recs is None:
                print(f"{time.strftime('%H:%M:%S')} {b['id']} {b.get('remote_status')} {b.get('counts')}")
                continue
            append_raw(model, recs)
            pi, po = BATCH_PRICES[model]
            tin = sum(r.get("input_tokens", 0) for r in recs)
            tout = sum(r.get("output_tokens", 0) for r in recs)
            usd = (tin * pi + tout * po) / 1e6
            add_spend(provider(model), usd, f"batch {b['id']} {model}")
            b.update(status="downloaded", input_tokens=tin, output_tokens=tout, usd=usd,
                     ok=sum(r["ok"] for r in recs), failed=sum(not r["ok"] for r in recs),
                     downloaded_at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
            print(f"downloaded {b['id']}: ok={b['ok']} failed={b['failed']} in={tin} out={tout} ${usd:.4f}")
        save_state(st)
        if once:
            return all(b["status"] == "downloaded" for b in st["batches"])
        time.sleep(interval)


# --------------------------------------------------------------- collect
def collect(st, model, scen=None):
    nb, seed = st["nb_scenarios"], st["seed"]
    if scen is None:
        scen = generate_scenarios(nb, seed)
    raw = load_raw(model)
    rows = []
    missing = 0
    for i, (_, _, info) in enumerate(scen):
        r = raw.get(cid(i))
        info = dict(info)
        if r is None or not r.get("ok"):
            missing += 1
            info["chat_response"] = None  # what chatapi returns after exhausting retries
        else:
            info["chat_response"] = r["text"]
        rows.append(info)
    df = pd.DataFrame(rows)
    os.makedirs(OUT_DIR, exist_ok=True)
    fn = os.path.join(OUT_DIR, f"results_{nb}_scenarios_seed{seed}_{model}.pickle")
    df.to_pickle(fn)
    print(f"wrote {fn} ({len(df)} rows, {missing} without a response)")
    return fn, missing


# ------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--nb_scenarios", type=int, default=5000)
    ap.add_argument("--random_seed", type=int, default=123)
    ap.add_argument("--phase", default="all", choices=["prepare", "submit", "poll", "collect", "all", "status"])
    ap.add_argument("--dry_run", action="store_true")
    ap.add_argument("--approved", action="store_true", help="god approved spend above $25")
    ap.add_argument("--interval", type=int, default=120)
    ap.add_argument("--state_dir", default="batch-state/run1", help="state folder, relative to the repo root (run 2: batch-state/run2)")
    ap.add_argument("--out_dir", default="raw-results/run1", help="folder for the result pickle, relative to the repo root (run 2: raw-results/run2)")
    a = ap.parse_args()
    global STATE, OUT_DIR, RUN
    STATE = os.path.join(ROOT, a.state_dir)
    OUT_DIR = os.path.join(ROOT, a.out_dir)
    RUN = os.path.basename(os.path.normpath(STATE))
    m = a.model
    st = load_state(m, a.nb_scenarios, a.random_seed)
    req_path = os.path.join(STATE, f"mm-{RUN}-{m}-requests.jsonl")
    if a.phase == "prepare" or (a.phase in ("submit", "all") and not os.path.exists(req_path)):
        prepare(m, a.nb_scenarios, a.random_seed)
    if a.phase == "status":
        poll(st, m, once=True)
        return
    if a.phase in ("submit", "all"):
        submit(st, m, a.approved, a.dry_run)
        if a.dry_run:
            return
    if a.phase in ("poll", "all"):
        poll(st, m, a.interval)
        while a.phase == "all" and outstanding_ids(st, m) and st["retry_round"] < MAX_RETRY_ROUNDS:
            st["retry_round"] += 1
            save_state(st)
            print(f"retry round {st['retry_round']}: {len(outstanding_ids(st, m))} failed requests")
            submit(st, m, a.approved)
            poll(st, m, a.interval)
    if a.phase in ("collect", "all"):
        collect(st, m)


if __name__ == "__main__":
    main()
