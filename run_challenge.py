import os
import sys
import json
import time
import warnings
import logging

warnings.filterwarnings("ignore")
os.environ["TQDM_DISABLE"] = "1"
logging.getLogger("google_adk").setLevel(logging.CRITICAL)

PROJECT_ID = os.popen("gcloud config get-value project").read().strip().split()[-1]
PROJECT = os.environ.get("GOOGLE_CLOUD_PROJECT", PROJECT_ID)
LOCATION = "global"
EVAL_LOCATION = "global"

os.environ.update(
    GOOGLE_GENAI_USE_VERTEXAI="TRUE",
    GOOGLE_CLOUD_PROJECT=PROJECT,
    GOOGLE_CLOUD_LOCATION=LOCATION,
)

print(f"Running challenge with Project: {PROJECT}, Location: {LOCATION}")

from code_assistant.agents import build_code_assistant, answer_query
from code_assistant.retrieval import build_index, embed_texts
from code_assistant.ledger import UsageLedger
from code_assistant.display import show_result, show_verdict, show_target
from code_assistant.data import load_jsonl
from code_assistant.quality import run_quality_eval
from code_assistant import vais
from google.cloud import storage

PRICING = {
    # USD per 1M tokens:              input        cached       output (thoughts bill as output)
    "gemini-3.1-pro-preview": {"input": 2.00, "cached": 0.20, "output": 12.00},
    "gemini-3.5-flash":       {"input": 1.50, "cached": 0.15, "output":  9.00},
    "gemini-3.1-flash-lite":  {"input": 0.25, "cached": 0.025, "output": 1.50},
    "gemini-2.5-pro":         {"input": 1.25, "cached": 0.13, "output": 10.00},
    "gemini-2.5-flash":       {"input": 0.30, "cached": 0.03, "output":  2.50},
    "embedding":  {"per_1m_tokens": 0.15},    # gemini-embedding-001: $0.00015 per 1k input tokens
    "vais_query": {"per_1k_queries": 1.50},   # Agent Search queries, Standard Edition
}

def cost_of(record):
    "USD for one billable event. Thought (reasoning) tokens bill at the output rate."
    ct = record.get("call_type")
    if ct == "model":
        p = PRICING[record["model"]]
        out = record.get("output_tokens", 0) + record.get("thought_tokens", 0)
        return round((record.get("input_tokens", 0) * p["input"]
                      + record.get("cached_tokens", 0) * p["cached"]
                      + out * p["output"]) / 1e6, 12)
    if ct == "embedding":
        return round(record.get("embed_tokens", 0) * PRICING["embedding"]["per_1m_tokens"] / 1e6, 12)
    if ct == "retrieval":
        return round(record.get("retrieval_queries", 0) * PRICING["vais_query"]["per_1k_queries"] / 1e3, 12)
    return 0.0

def measure(coordinator, items, qid_holder, ledger, project, location, label):
    ledger.reset()
    answers = []
    total = len(items)
    for idx, item in enumerate(items):
        t0 = time.time()
        for attempt in (1, 2):
            try:
                ans = answer_query(coordinator, item["query"], str(item["id"]), qid_holder)
                if not ans.strip():
                    raise RuntimeError("agent returned an empty answer")
                break
            except Exception as e:
                if attempt == 2:
                    raise RuntimeError(f"query {item['id']} failed twice ({e}); re-run this cell") from e
                print(f"[run warning] query {item['id']}: {str(e).splitlines()[0]}; retrying once")
                time.sleep(5)
        dt = time.time() - t0
        print(f"[{idx+1}/{total}] Query {item['id']} completed in {dt:.1f}s")
        answers.append({"query": item["query"], "answer": ans, "reference": item.get("reference", "")})
    print("Evaluating quality with judge model...")
    quality = run_quality_eval(answers, project, location)
    return {"configuration": label, "cost_per_query": ledger.cost_per_query(),
            "quality": quality, "breakdown": ledger.cost_breakdown()}, answers

VAIS_LOCATION, DS_ID, ENGINE_ID = "global", "code_assistant-docs", "code_assistant-docs-engine"
DOCS_SC = vais.ensure(PROJECT, VAIS_LOCATION, DS_ID, ENGINE_ID, load_jsonl("assets/docs.jsonl"))
print("DocsAgent backend: Agent Search engine", ENGINE_ID)

so = load_jsonl("assets/stackoverflow.jsonl")
holdout = load_jsonl("assets/eval_holdout.jsonl")
community = build_index(so, "gemini-embedding-001", PROJECT, LOCATION, name="community")
print("Indexed Stack Overflow posts into ChromaDB")

qid = {"v": "_"}
def build(models, thinking_level="HIGH", max_output_tokens=None, top_k=3):
    ledger = UsageLedger(cost_of)
    coord = build_code_assistant(models=models, ledger=ledger, qid_holder=qid,
                            project=PROJECT, location=LOCATION,
                            collections={"community": community}, docs_serving_config=DOCS_SC,
                            top_k=top_k, max_output_tokens=max_output_tokens,
                            thinking_level=thinking_level)
    return coord, ledger

BUDGET = 0.0135
QUALITY_FLOOR = 0.90

def check_challenge_pass(cost_per_query, quality, *, budget, quality_floor):
    reasons = []
    if cost_per_query > budget:
        reasons.append("cost/query %.6f exceeds budget %.6f" % (cost_per_query, budget))
    if quality < quality_floor:
        reasons.append("quality %.3f below floor %.3f" % (quality, quality_floor))
    return {"passed": not reasons, "cost_per_query": cost_per_query, "quality": quality,
            "budget": budget, "quality_floor": quality_floor, "reasons": reasons}

MY_MODELS = {"coordinator": "gemini-3.5-flash",
             "docs":        "gemini-3.1-flash-lite",
             "community":   "gemini-3.1-flash-lite",
             "embedding":   "gemini-embedding-001"}
MY_THINKING = "LOW"
MY_TOPK     = 2
MY_MAXOUT   = None

assert None not in MY_MODELS.values() and MY_THINKING and MY_TOPK
_MEASURED = {"gemini-3.1-pro-preview", "gemini-3.5-flash", "gemini-3.1-flash-lite"}
_bad = {k: m for k, m in MY_MODELS.items() if k != "embedding" and m not in _MEASURED}
assert not _bad, f"Model id(s) {_bad} are not tiers this lab measured"
assert MY_MODELS["coordinator"] != "gemini-3.1-flash-lite"
assert "embedding" in str(MY_MODELS["embedding"])

print("Building agent with configuration:", MY_MODELS, "THINKING:", MY_THINKING, "TOP_K:", MY_TOPK)
coord, ledger = build(MY_MODELS, thinking_level=MY_THINKING, max_output_tokens=MY_MAXOUT, top_k=MY_TOPK)

print("Starting measurement on held-out dataset (16 queries)...")
cap, _ = measure(coordinator=coord, items=holdout, qid_holder=qid, ledger=ledger,
                 project=PROJECT, location=EVAL_LOCATION, label="final challenge submission")

res = check_challenge_pass(cap["cost_per_query"], cap["quality"], budget=BUDGET, quality_floor=QUALITY_FLOOR)
print("=== FINAL RESULTS ===")
print(f"Cost per query: ${cap['cost_per_query']:.6f} (Budget: ${BUDGET:.6f})")
print(f"Quality:        {cap['quality']:.4f} (Floor:  {QUALITY_FLOOR:.4f})")
print(f"Passed:         {res['passed']}")
if res["reasons"]:
    print(f"Reasons:        {res['reasons']}")

print("\nCost breakdown per agent:")
df_spend = ledger.to_df().groupby("agent")[["input_tokens", "thought_tokens", "output_tokens", "cost_usd"]].sum()
print(df_spend)

# Cell 52 logic
RESULT_BUCKET = f"{PROJECT_ID}-metrics-result"
results = {
    "cost_per_query": cap['cost_per_query'],
    "quality": cap['quality'],
    "budget": BUDGET,
    "quality_floor": QUALITY_FLOOR,
    "passed": res['passed']
}

metrics_path = "/home/jupyter/final_metrics.json"
with open(metrics_path, "w") as f:
    json.dump(results, f, indent=2)
print(f"Saved {metrics_path}")

client = storage.Client(project=PROJECT_ID)
bucket = client.bucket(RESULT_BUCKET)
blob = bucket.blob("results/final_metrics.json")
blob.upload_from_filename(metrics_path)
print(f"Uploaded to gs://{RESULT_BUCKET}/results/final_metrics.json")
