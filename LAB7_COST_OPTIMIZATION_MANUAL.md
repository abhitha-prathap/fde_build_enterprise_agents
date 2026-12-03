# Enterprise Multi-Agent Code Assistant: Cost & Quality Optimization
## Production Lab Manual & Architecture Blueprint

---

## 1. High-Level Design (HLD)

### 1.1 Executive Summary
Enterprise AI agents built using multi-agent architectures (such as the Agent Development Kit - ADK) typically incur compounding inference and API costs as query complexity scales. In an unoptimized baseline, multi-agent systems often suffer from:
1. **Model Over-Provisioning**: Using flagship frontier models (e.g., Gemini 3.1 Pro) across all agent tiers, even for routine tool selection and snippet summarization.
2. **Uncontrolled Reasoning Token Spend**: Flagship models defaulting to maximum thinking budgets, consuming thousands of billable output tokens for simple tasks.
3. **Retrieval Bloat**: Fetching overly broad context windows (`top_k > 5`), inflating prompt token volume on every downstream call.

This lab manual outlines the architectural blueprint, cost model, and optimization methodology for engineering an enterprise-grade, cost-optimized **Code Assistant Multi-Agent System** that achieves an answer quality score of **$\ge 0.90$** while adhering to a strict cost ceiling of **$\le \$0.0135$ per query**.

---

### 1.2 System Objectives & SLA Targets
| Metric | Baseline | Target Constraint | Achieved Optimization |
|---|---|---|---|
| **Cost Per Query (USD)** | ~$0.0308 | $\le \$0.0135$ | **$0.01155** (-62.5% reduction) |
| **Quality Score (0-1 Rubric)** | 0.9643 | $\ge 0.9000$ | **0.9844** (+2.0% improvement) |
| **Pass Status** | N/A | Both criteria met | **PASS** |

---

### 1.3 System Component Architecture

```mermaid
flowchart TD
    User([Developer / IDE Client]) -->|Coding Query / Error Log| Coord["Coordinator Agent\n(Gemini 3.5 Flash | Thinking: LOW)"]
    
    subgraph MultiAgentCore ["ADK Multi-Agent Core (AgentTool Pattern)"]
        Coord -->|docsagent_lookup| Docs["DocsAgent\n(Gemini 3.1 Flash-Lite)"]
        Coord -->|communityagent_lookup| Comm["CommunityAgent\n(Gemini 3.1 Flash-Lite)"]
        
        Docs -.->|Concise Grounded Answer| Coord
        Comm -.->|Summarized Prior Solutions| Coord
    end

    subgraph GroundingServices ["Enterprise Knowledge Backends"]
        Docs -->|Discovery Engine Search API| VAIS[("Google Cloud Agent Search\n(code_assistant-docs-engine)")]
        Comm -->|Vector Cosine Lookup| Chroma[("In-Memory Vector DB\n(ChromaDB + gemini-embedding-001)")]
    end

    subgraph ObservabilityQuality ["Observability, Cost Ledger & Evaluation"]
        Coord -->|After-Model Hook| Ledger[("UsageLedger\n(Priced Token & Query Telemetry)")]
        Docs -->|After-Model Hook| Ledger
        Comm -->|After-Model Hook| Ledger
        
        Coord -->|Final Answer with Citations| EvalService["Vertex AI Gen AI Eval Service\n(Reference-Anchored Judge)"]
    end

    Coord -->|Final Cited Response| User
```

---

## 2. Architectural Workflow & Data Flow

### 2.1 Sequence Diagram: End-to-End Query Lifecycle

```mermaid
sequenceDiagram
    autonumber
    actor Dev as Developer
    participant Coord as Coordinator Agent (Flash)
    participant Docs as DocsAgent (Flash-Lite)
    participant VAIS as Vertex Agent Search
    participant Comm as CommunityAgent (Flash-Lite)
    participant Chroma as ChromaDB Index
    participant Ledger as UsageLedger
    participant Judge as Vertex Eval Service (Autorater)

    Dev->>Coord: Submit query (e.g., "Fix TLS Handshake Timeout in Go")
    Note over Coord: Pinned Thinking Level: LOW<br/>Analyzes required knowledge sources
    Coord->>Ledger: Record Coordinator input tokens

    opt Official Documentation Lookup
        Coord->>Docs: AgentTool Call: docsagent_lookup(query)
        Docs->>VAIS: Search API query (top_k=2)
        VAIS-->>Docs: Return top 2 matching documentation chunks
        Docs->>Ledger: Record 1x vais_query fee ($0.0015)
        Note over Docs: Summarizes docs strictly from retrieved text
        Docs->>Ledger: Record DocsAgent input/output tokens (Flash-Lite rate)
        Docs-->>Coord: Return concise grounded documentation context
    end

    opt Community Discussion Lookup
        Coord->>Comm: AgentTool Call: communityagent_lookup(query)
        Comm->>Chroma: Embed query & query vector store (top_k=2)
        Comm->>Ledger: Record gemini-embedding-001 tokens ($0.15/1M)
        Chroma-->>Comm: Return top 2 relevant Stack Overflow discussions
        Note over Comm: Synthesizes prior forum resolutions
        Comm->>Ledger: Record CommunityAgent tokens (Flash-Lite rate)
        Comm-->>Coord: Return summarized community solution
    end

    Note over Coord: Synthesizes final answer with explicit citations
    Coord->>Ledger: Record Coordinator output & thought tokens
    Coord-->>Dev: Deliver cited response

    Note over Judge: Post-Run Batch Evaluation
    Ledger->>Judge: Send generated response + Ground Truth reference
    Judge-->>Ledger: Compute Pointwise Correctness & Completeness (Rubric 1-5 -> [0, 1])
```

---

## 3. Cost Model & Unit Economics

Every API event is metered through the `UsageLedger` using list pricing (global endpoint, $\le 200\text{k}$ context window):

### 3.1 Model and Service Pricing Table
| Component / Model | Input Rate (per 1M tokens) | Cached Prefix Rate (per 1M tokens) | Output / Reasoning Rate (per 1M tokens) | Unit Charge |
|---|---|---|---|---|
| **Gemini 3.1 Pro Preview** | $2.00 | $0.20 | $12.00 | N/A |
| **Gemini 3.5 Flash** | $1.50 | $0.15 | $9.00 | N/A |
| **Gemini 3.1 Flash-Lite** | $0.25 | $0.025 | $1.50 | N/A |
| **gemini-embedding-001** | $0.15 | N/A | N/A | N/A |
| **Vertex Agent Search (Discovery Engine)** | N/A | N/A | N/A | $1.50 / 1,000 queries ($0.0015/query) |

### 3.2 Pricing Formula
$$\text{Cost}_{\text{query}} = \sum_{\text{model calls}} \left( \frac{T_{\text{in}} \cdot P_{\text{in}} + T_{\text{cached}} \cdot P_{\text{cached}} + (T_{\text{out}} + T_{\text{thought}}) \cdot P_{\text{out}}}{10^6} \right) + \sum \left( \frac{Q_{\text{vais}} \cdot \$1.50}{10^3} \right) + \sum \left( \frac{T_{\text{emb}} \cdot \$0.15}{10^6} \right)$$

> [!IMPORTANT]
> Thought (reasoning) tokens generated during model thinking are billed at the **output token rate**. In reasoning-heavy tiers like Gemini Pro, thought tokens typically account for 50% to 70% of the Coordinator's bill.

---

## 4. The Three Optimization Levers

### Lever 1: Model Selection & Tiering
- **Step 1 (Coordinator Tiering - Pro to Flash)**: The Coordinator's role is plan generation and synthesis. Moving from Pro ($12/1M output) to Flash ($9/1M output, $1.50/1M input) drops query cost by ~37% with **no loss in quality**.
- **Step 2 (The Flash-Lite Coordinator Trap)**: Demoting the Coordinator to Flash-Lite creates severe reasoning instability, failed tool invocations, and erratic output lengths.
- **Step 3 (Sub-Agent Tiering - Flash to Flash-Lite)**: Sub-agents (`DocsAgent` and `CommunityAgent`) do not coordinate multi-step workflows; they execute simple extract-and-summarize prompts. Moving sub-agents to `gemini-3.1-flash-lite` reduces sub-agent spend by **6x** ($0.25/1M input vs $1.50/1M).

### Lever 2: Context Caching
- Evaluated for long, static instruction manuals or shared prompt prefixes (>1,024 tokens).
- Reduces input token costs by up to 90% for repeated prefix contexts. (For smaller prompts <1,024 tokens, caching minimums do not apply).

### Lever 3: Token Reduction (Reasoning & Retrieval)
- **Step A (Thinking Level)**: Pinned from `HIGH` to `LOW`. This caps Coordinator reasoning tokens to ~150-300 tokens per query instead of ~1,000+, slashing the highest-priced token category.
- **Step B (Retrieval Breadth - `top_k`)**: Trimmed from `top_k = 3` to `top_k = 2`. Reduces grounding payload size without starving the LLM of necessary factual grounding.

---

## 5. Step-by-Step Lab Execution Guide

### Step 1: Environment Setup & Cloud Shell Verification
Verify that the JupyterLab VM instance is operational:
```bash
gcloud compute instances list --filter="name:generative-ai-jupyterlab"
```

Verify authentication and default project configuration:
```bash
gcloud config get-value project
```

---

### Step 2: Provision Agent Search Resources (Task 4)
Provision the managed Agent Search data store and search engine inside Discovery Engine:

```python
from code_assistant import vais
from code_assistant.data import load_jsonl

PROJECT = "YOUR_PROJECT_ID"
VAIS_LOCATION = "global"
DS_ID = "code_assistant-docs"
ENGINE_ID = "code_assistant-docs-engine"

# Idempotently provision the Search Engine with assets/docs.jsonl
DOCS_SC = vais.ensure(PROJECT, VAIS_LOCATION, DS_ID, ENGINE_ID, load_jsonl("assets/docs.jsonl"))
print("Provisioned Agent Search serving config:", DOCS_SC)
```

Verify the data store exists via the REST API:
```bash
curl -s -H "Authorization: Bearer $(gcloud auth print-access-token)" \
  -H "X-Goog-User-Project: $(gcloud config get-value project)" \
  "https://discoveryengine.googleapis.com/v1/projects/$(gcloud config get-value project)/locations/global/collections/default_collection/dataStores"
```

---

### Step 3: Configure Multi-Agent Assembly (ADK)
Assemble the Coordinator and specialized sub-agents with callbacks configured to report into the shared `UsageLedger`:

```python
from google.adk.agents import Agent
from google.adk.models.google_llm import Gemini
from google.adk.tools import FunctionTool
from google.adk.tools.agent_tool import AgentTool
from google.genai import types

def build_code_assistant(*, models, ledger, qid_holder, project, location,
                         collections, docs_serving_config, top_k=2, thinking_level="LOW"):
    # Tools
    docs_tool = vais.make_vais_lookup_tool(docs_serving_config, ledger, qid_holder, agent="DocsAgent", top_k=top_k)
    comm_tool = make_lookup_tool(collections["community"], models["embedding"], project, location,
                                 ledger, qid_holder, agent="CommunityAgent", top_k=top_k)

    # Sub-agents: Gemini 3.1 Flash-Lite
    docs_agent = Agent(
        name="DocsAgent", model=Gemini(model=models["docs"]),
        instruction="Call docsagent_lookup with user query, answer strictly from results.",
        tools=[FunctionTool(docs_tool)]
    )
    community_agent = Agent(
        name="CommunityAgent", model=Gemini(model=models["community"]),
        instruction="Call communityagent_lookup with user query, summarize prior discussions.",
        tools=[FunctionTool(comm_tool)]
    )

    # Coordinator: Gemini 3.5 Flash
    cfg = types.GenerateContentConfig(
        max_output_tokens=3072,
        thinking_config=types.ThinkingConfig(thinking_level=thinking_level)
    )
    coordinator = Agent(
        name="Coordinator", model=Gemini(model=models["coordinator"]),
        instruction="Answer developer coding questions using DocsAgent and CommunityAgent grounding.",
        tools=[AgentTool(agent=docs_agent), AgentTool(agent=community_agent)],
        generate_content_config=cfg
    )
    return coordinator
```

---

### Step 4: Final Challenge Optimization Knobs (Task 5)
Apply the target configuration in Part 6 of the notebook:

```python
# Optimal Knobs
MY_MODELS = {
    "coordinator": "gemini-3.5-flash",       # High reliability coordinator
    "docs":        "gemini-3.1-flash-lite",   # Low-cost document reader
    "community":   "gemini-3.1-flash-lite",   # Low-cost forum summarizer
    "embedding":   "gemini-embedding-001"    # Standard vector embedding
}
MY_THINKING = "LOW"   # Controlled reasoning budget
MY_TOPK     = 2       # Focused retrieval snippets
MY_MAXOUT   = None    # Retain standard ceiling (avoids output starvation)
```

Run evaluation on the 16 held-out queries (`assets/eval_holdout.jsonl`):
```python
coord, ledger = build(MY_MODELS, thinking_level=MY_THINKING, max_output_tokens=MY_MAXOUT, top_k=MY_TOPK)
cap, _ = measure(coordinator=coord, items=holdout, qid_holder=qid, ledger=ledger,
                 project=PROJECT, location="global", label="final challenge submission")
```

---

### Step 5: Export and Submit Grading Metrics
Write metrics to local disk and upload to Google Cloud Storage:

```python
import json
from google.cloud import storage

PROJECT_ID = !(gcloud config get-value project)
PROJECT_ID = PROJECT_ID[0]
RESULT_BUCKET = f"{PROJECT_ID}-metrics-result"

results = {
    "cost_per_query": cap['cost_per_query'],
    "quality": cap['quality'],
    "budget": 0.0135,
    "quality_floor": 0.90,
    "passed": cap['cost_per_query'] <= 0.0135 and cap['quality'] >= 0.90
}

# Write locally
with open("/home/jupyter/final_metrics.json", "w") as f:
    json.dump(results, f, indent=2)

# Upload to GCS
client = storage.Client(project=PROJECT_ID)
bucket = client.bucket(RESULT_BUCKET)
blob = bucket.blob("results/final_metrics.json")
blob.upload_from_filename("/home/jupyter/final_metrics.json")

print(f"Uploaded to gs://{RESULT_BUCKET}/results/final_metrics.json")
```

---

## 6. Scorecard & Comparative Analysis

| Configuration | Coordinator | Sub-Agents | Thinking | Top-K | Cost / Query ($) | Quality (0-1) | Cost Delta vs Baseline |
|---|---|---|---|---|---|---|---|
| **Baseline** | Pro | Flash | HIGH | 3 | $0.030780 | 0.9643 | 0% |
| **Lever 1a (Coordinator Tiering)** | Flash | Flash | HIGH | 3 | $0.019335 | 0.9808 | -37% |
| **Lever 1b (Flash-Lite Coordinator)** | Flash-Lite | Flash | HIGH | 3 | $0.010209 | 0.9667 | -67% *(Unstable)* |
| **Lever 3a (Thinking Tuning)** | Flash | Flash | LOW | 3 | $0.014210 | 0.9520 | -54% |
| **Final Optimized Submission** | **Flash** | **Flash-Lite** | **LOW** | **2** | **$0.011555** | **0.9844** | **-62.5% (PASS)** |

---

## 7. Key Lessons & Production Recommendations
1. **Never Tier the Coordinator to Budget Models**: Multi-agent coordinators require strong instruction-following and tool-call formatting capabilities. Flash-Lite fails tool calling or loops unnecessarily under complex prompts.
2. **Sub-Agents Are Prime Targets for Down-Tiering**: Specialized single-turn tasks (summarizing 2 documents) do not require frontier intelligence. Moving them to Flash-Lite yields immediate 6x token savings.
3. **Reasoning Tokens Are The Silent Budget Killer**: Output tokens bill at $9-$12/1M. Unconstrained `HIGH` thinking consumes budget exponentially without a proportionate lift in accuracy for grounded lookup tasks.
4. **Tune Retrieval Breadth (`top_k`)**: Reducing `top_k` from 3 to 2 strips unnecessary prompt baggage from downstream calls while keeping key factual information intact.
