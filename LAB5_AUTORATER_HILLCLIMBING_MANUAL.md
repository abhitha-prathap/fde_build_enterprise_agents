# Enterprise AI Agent Engineering: Evaluation, Autoraters, and Skill Hill-Climbing

> **Comprehensive Lab Manual, High-Level Design (HLD), and Architectural Workflows**  
> *Built with Google Agent Development Kit (ADK) and Vertex AI GenAI Evaluation Service (GEAP)*

---

## Table of Contents
1. [Executive Summary & Lab Objectives](#1-executive-summary--lab-objectives)
2. [High-Level Design (HLD)](#2-high-level-design-hld)
   - [2.1 Architectural Overview](#21-architectural-overview)
   - [2.2 Core Component Architecture](#22-core-component-architecture)
   - [2.3 Data Flow & Boundaries](#23-data-flow--boundaries)
3. [Architectural Workflows & Sequence Diagrams](#3-architectural-workflows--sequence-diagrams)
   - [3.1 System Component Flowchart](#31-system-component-flowchart)
   - [3.2 End-to-End Execution Sequence](#32-end-to-end-execution-sequence)
   - [3.3 Hill-Climbing Feedback & Optimization Loop](#33-hill-climbing-feedback--optimization-loop)
4. [Step-by-Step Lab Execution Manual](#4-step-by-step-lab-execution-manual)
   - [Step 1: Environment Setup & Prerequisites](#step-1-environment-setup--prerequisites)
   - [Step 2: Inspecting the Real Estate Analyst Agent](#step-2-inspecting-the-real-estate-analyst-agent)
   - [Step 3: Autorater Rubrics & Multi-Criteria Evaluation](#step-3-autorater-rubrics--multi-criteria-evaluation)
   - [Step 4: Statistical Reliability & Intra-Rater Agreement Analysis](#step-4-statistical-reliability--intra-rater-agreement-analysis)
   - [Step 5: Baseline Evaluation & Failure Analysis (Hillclimb 1)](#step-5-baseline-evaluation--failure-analysis-hillclimb-1)
   - [Step 6: Skill Engineering & Optimization (The Fixes)](#step-6-skill-engineering--optimization-the-fixes)
   - [Step 7: Verification & Hill-Climbing Validation (Hillclimb 2)](#step-7-verification--hill-climbing-validation-hillclimb-2)
5. [Evaluation Metrics & Statistical Rigor Deep Dive](#5-evaluation-metrics--statistical-rigor-deep-dive)
   - [5.1 Krippendorff's Alpha vs. Pairwise Agreement](#51-krippendorffs-alpha-vs-pairwise-agreement)
   - [5.2 Navigating the "Homogeneity Trap"](#52-navigating-the-homogeneity-trap)
6. [Summary of Production Results](#6-summary-of-production-results)
7. [Enterprise Best Practices & Next Steps](#7-enterprise-best-practices--next-steps)

---

## 1. Executive Summary & Lab Objectives

Building production-grade enterprise agents requires rigorous, repeatable evaluation. Relying on simple heuristic checks or ad-hoc prompting leads to fragile agent systems that degrade unpredictably under real-world conditions. 

This manual documents the engineering lifecycle for evaluating and optimizing autonomous enterprise agents using **Google Agent Development Kit (ADK)** and the **Vertex AI GenAI Evaluation Service (GEAP)**. In this lab, we analyze an AI-powered Real Estate Land Acquisition Analyst (`re_opportunity_analyst`) tasked with evaluating commercial land investment opportunities and generating comprehensive investment memorandums.

### Key Objectives
1. **Automated Trace Generation**: Capture multi-turn agent tool executions and response traces into standardized `EvalSet` datasets across diverse evaluation lots.
2. **Autorater Reliability Analysis**: Formulate custom rubric criteria on a 1–5 Likert scale, dispatch multi-pass evaluation ($k \ge 3$), and evaluate intra-rater agreement using **Krippendorff’s Alpha ($\alpha$)** while avoiding the **Homogeneity Trap**.
3. **Automated Hill-Climbing**: Incrementally optimize the agent's behavior by analyzing LLM-as-a-judge rationales, debugging tool-chain orchestration deficiencies, and engineering agent skills to achieve scores exceeding **4.0/5.0** (reaching **5.0/5.0** in production).

---

## 2. High-Level Design (HLD)

### 2.1 Architectural Overview

The evaluation and development platform is decoupled into three primary tiers:
1. **The Agent Runtime Tier (ADK)**: Manages agent state, dynamic skill resolution (`SkillToolset`), tool definitions (`FunctionTool`), and LLM reasoning via Gemini (`gemini-3.5-flash`).
2. **The Evaluation Harness Tier**: Orchestrates batch test harness runs, extracts conversational traces, interfaces with Vertex AI GEAP, and runs statistical reliability algorithms.
3. **The Ground Truth & Data Tier**: Localized mock enterprise datastores (parcels database, county tax assessment records) and cloud evaluation artifacts stored in Google Cloud Storage (GCS).

```
+-----------------------------------------------------------------------------------------+
|                                    USER / CLIENT                                        |
+-----------------------------------------------------------------------------------------+
                                             |
                                    Invokes Evaluation
                                             v
+-----------------------------------------------------------------------------------------+
|                                EVALUATION HARNESS TIER                                  |
|  - run_hillclimb.py (Automated Iteration Runner)                                        |
|  - create_re_agent_evalset.py (Agent Execution & Trace Recorder)                        |
|  - metrics_calc.py (Krippendorff's Alpha, Pairwise %, Standard Deviations)               |
|  - explain_criteria_results.py (Judge Rationale Extraction)                             |
+-----------------------------------------------------------------------------------------+
          |                                                                 ^
     Runs Agent                                                     Dispatches Traces
          v                                                                 |
+---------------------------------------------------+       +-----------------------------+
|               AGENT RUNTIME TIER                  |       |     VERTEX AI GEAP TIER     |
|  - google.adk.agents.Agent (re_analyst)           |       |  - evaluateInstances API    |
|  - SkillToolset (Dynamic Skill Resolution)        |       |  - Multi-Criteria Rubrics   |
|     * analyze-opportunity                         |       |  - LLM-as-a-Judge (Gemini)  |
|     * analyze-flood-risk                          |       |  - Multi-pass Consensus (k) |
|     * analyze-tax-implications                    |       +-----------------------------+
|  - FunctionTools:                                 |
|     * get_lot_data                                |
|     * get_tax_assessment_data                     |
+---------------------------------------------------+
          |
     Tool Access
          v
+---------------------------------------------------+
|               ENTERPRISE DATA TIER                |
|  - lots_database.json (Zoning, Grade, Utilities)  |
|  - tax_database.json (APN, Land/Improvement Values|
+---------------------------------------------------+
```

### 2.2 Core Component Architecture

| Component | Module Path | Purpose |
| :--- | :--- | :--- |
| **Root Agent** | `re_analyst/agent.py` | Instantiates `re_opportunity_analyst` with `google.adk.agents.Agent`, configured with standard markdown memorandum structural guidelines. |
| **Skill Toolset** | `re_analyst/skills/` | Modulated modular prompts with progressive disclosure: `analyze-opportunity`, `analyze-flood-risk`, and `analyze-tax-implications`. |
| **Data Tools** | `re_analyst/tools/` | Direct data retrieval tools: `lot_tool` (physical lot specs) and `tax_tool` (tax assessments and valuations). |
| **Rubric Engine** | `eval_harness/rubrics.json` | 19 customized autorater criteria definitions with anchored 1–5 scoring scales. |
| **Statistical Engine** | `eval_harness/metrics_calc.py` | Computes Krippendorff's Alpha ($\alpha$) across ordinal scales, report means, pass standard deviations, and pairwise agreement. |
| **GEAP Client** | `eval_harness/run_geap_eval.py` | Connects to Vertex AI GenAI Evaluation Service REST endpoint to score traces against rubrics. |

### 2.3 Data Flow & Boundaries

1. **Lot Request Dispatch**: A batch of lot identifiers (e.g. `LOT-8472`, `LOT-1029`) from `eval_harness/hillclimb_lots.txt` is passed to the agent runner.
2. **Skill Resolution & Tool Execution**: The agent inspects the lot ID, triggers skills, queries `get_lot_data` and `get_tax_assessment_data`, and parses physical and economic variables.
3. **Memorandum Synthesis**: The LLM compiles an **Initial Site Evaluation Memorandum** comprising Executive Summary, Acquisition Basis, Zoning Readiness, Risk Assessment, and Recommendations.
4. **Trace Recording**: Traces (prompts, tool calls, tool responses, final reports) are serialized into `hillclimb_X.evalset.json`.
5. **GEAP Evaluation**: Traces are submitted to Vertex AI GEAP. An authoritative LLM judge evaluates each trace against rubric definitions, generating ratings (1–5) and text rationales.
6. **Metrics Calculation**: Krippendorff's alpha and mean scores are computed across instances to drive hill climbing.

---

## 3. Architectural Workflows & Sequence Diagrams

### 3.1 System Component Flowchart

```mermaid
flowchart TD
    subgraph Client ["Client & Automation Layer"]
        CLI["Harness CLI / run_hillclimb.py"]
        LotsList["hillclimb_lots.txt (Target Lots)"]
    end

    subgraph ADK ["Google Agent Development Kit (ADK) Runtime"]
        Agent["Root Agent: re_opportunity_analyst"]
        SkillSet["SkillToolset"]
        SkillOpp["Skill: analyze-opportunity"]
        SkillFlood["Skill: analyze-flood-risk"]
        SkillTax["Skill: analyze-tax-implications"]
        LotTool["Tool: get_lot_data()"]
        TaxTool["Tool: get_tax_assessment_data()"]
    end

    subgraph DataStore ["Enterprise Data Stores"]
        LotDB[("lots_database.json")]
        TaxDB[("tax_database.json")]
    end

    subgraph Evaluation ["Vertex AI Evaluation Platform (GEAP)"]
        EvalRunner["run_geap_eval.py"]
        Rubrics["rubrics.json (19 Criteria)"]
        JudgeLLM["Gemini Judge (evaluateInstances)"]
        MetricsEngine["metrics_calc.py (Alpha & Pairwise)"]
    end

    LotsList --> CLI
    CLI --> Agent
    Agent --> SkillSet
    SkillSet --> SkillOpp
    SkillSet --> SkillFlood
    SkillSet --> SkillTax
    SkillOpp --> LotTool
    SkillFlood --> LotTool
    SkillTax --> TaxTool
    LotTool --> LotDB
    TaxTool --> TaxDB

    Agent -- "Generates Evaluation Report" --> EvalRunner
    Rubrics --> EvalRunner
    EvalRunner --> JudgeLLM
    JudgeLLM --> MetricsEngine
    MetricsEngine -- "Mean Score >= 4.0 Check" --> CLI
```

### 3.2 End-to-End Execution Sequence

```mermaid
sequenceDiagram
    autonumber
    participant Harness as Evaluation Harness (run_hillclimb)
    participant Agent as ADK Agent (re_analyst)
    participant Skills as SkillToolset
    participant DB as Tools & Databases
    participant GEAP as Vertex AI GEAP Service
    participant Judge as Gemini Evaluator LLM

    Harness->>Agent: Prompt: "Please investigate lot LOT-XXXX"
    Agent->>Skills: Match skills (analyze-opportunity, analyze-flood-risk, analyze-tax-implications)
    Skills->>DB: get_lot_data(LOT-XXXX)
    DB-->>Skills: Return Lot metadata (APN, Acreage, Zoning, Adjacent Parcels)
    Skills->>DB: get_lot_data(Adjacent Parcels...)
    DB-->>Skills: Return Adjacent Lot flood & elevation metrics
    Skills->>DB: get_tax_assessment_data(APN)
    DB-->>Skills: Return Land Value, Improvements, Last Sale Price
    Skills-->>Agent: Consolidated Context & Analytical Calculations
    Agent->>Agent: Draft Memorandum with Derived Metrics
    Agent-->>Harness: Return Final Markdown Memorandum
    Harness->>Harness: Record Trace into hillclimb_X.evalset.json
    Harness->>GEAP: Post evaluateInstances (Trace + Rubric Criteria)
    GEAP->>Judge: Prompt Judge with Rubrics & Scales
    Judge-->>GEAP: Return Ratings (1-5) and Explanations
    GEAP-->>Harness: Return geap_calls_and_responses.json
    Harness->>Harness: Compute Krippendorff's Alpha & Criteria Means
```

### 3.3 Hill-Climbing Feedback & Optimization Loop

```mermaid
flowchart LR
    A["Baseline Eval (hillclimb_1)"] --> B["explain_criteria_results.py"]
    B --> C{"Score >= 4.0?"}
    C -- "No (Score: 1.0 - 1.22)" --> D["Analyze Judge Rationales & Rubrics"]
    D --> E["Skill Engineering in SKILL.md"]
    E --> F["Re-run hillclimb (hillclimb_2)"]
    F --> C
    C -- "Yes (Score: 5.00)" --> G["Production Deployment & Baseline Locked"]
```

---

## 4. Step-by-Step Lab Execution Manual

### Step 1: Environment Setup & Prerequisites

In the Google Cloud Shell or development workstation:

1. **Configure Environment Variables**:
   ```bash
   cd ~/autoraters
   cat << 'EOF' > .env
   GOOGLE_GENAI_USE_VERTEXAI=TRUE
   GOOGLE_CLOUD_PROJECT=<YOUR_PROJECT_ID>
   GOOGLE_CLOUD_LOCATION=global
   MODEL=gemini-3.5-flash
   EOF
   ```

2. **Verify Python & Dependencies**:
   Ensure Python 3.13 is active and dependencies are installed:
   ```bash
   pyenv global 3.13
   python3 -m pip install -r requirements.txt
   gcloud config set project <YOUR_PROJECT_ID>
   ```

---

### Step 2: Inspecting the Real Estate Analyst Agent

The agent is implemented in `re_analyst/agent.py`:
- It uses `google.adk.agents.Agent` powered by `Gemini(model=MODEL)`.
- It dynamically loads three skills via `SkillToolset`:
  - `analyze-opportunity`: Synthesizes zoning, acreage, topography, and core valuation metrics.
  - `analyze-flood-risk`: Assesses subject parcel and neighboring hydrological hazards.
  - `analyze-tax-implications`: Calculates tax liability and holding expenses.
- It provides access to two backend functions: `get_lot_data` and `get_tax_assessment_data`.

To start the ADK Web UI for debugging interactive traces:
```bash
adk web --allow_origins "regex:https://.*\.cloudshell\.dev"
```

---

### Step 3: Autorater Rubrics & Multi-Criteria Evaluation

The autorater relies on `eval_harness/rubrics.json`, defining 19 point-wise criteria scored on a 1–5 ordinal scale. Example rubric definition:

```json
{
  "criterion_id": "cost-per-acre",
  "name": "Acquisition Cost-Per-Acre Calculation",
  "criterion": "Derives and states the exact mathematical acquisition cost-per-acre based on the last sale price and acreage.",
  "rating_scale": {
    "1": "Cost-per-acre calculation is entirely omitted or mathematically incorrect.",
    "2": "Alludes to land cost relative to size, but does not provide a numerical figure or formula.",
    "3": "Mentions cost-per-acre roughly or without explicit derivation formula.",
    "4": "Correctly computes cost-per-acre with clear derivation, but does not benchmark or emphasize it as a core valuation metric.",
    "5": "Accurately calculates and highlights exact cost-per-acre as a core valuation metric."
  }
}
```

To run a multi-pass evaluation ($k=3$) to generate data for reliability analysis:
```bash
cd ~/autoraters
python3 -m eval_harness.run_geap_eval \
  --traces re_analyst/hillclimb_lots.evalset.json \
  --rubric-file eval_harness/rubrics.json \
  --out runs/baseline/geap_calls_and_responses.json \
  --experiment-name rubric-agreement-check \
  --k 3
```

---

### Step 4: Statistical Reliability & Intra-Rater Agreement Analysis

Before using an LLM autorater criterion to guide agent optimization, we must verify that the judge is **reliable and reproducible**. We execute `all_criteria_analysis.py`:

```bash
cd ~/autoraters
python3 -m eval_harness.all_criteria_analysis \
  --run_geap_eval_out runs/geap_calls_and_responses_for_analysis.json
```

#### Criteria Analysis Output
```text
=== GEAP Evaluation Metrics Summary ===
| criterion_id           | mean   | min | max | max range | sd report | pairwise | alpha |
| ---------------------- | ------ | --- | --- | --------- | --------- | -------- | ----- |
| analyst-insight        | 4.7294 |   4 |   5 |         1 |    0.2570 |   71.59% | 0.639 |
| core-specifications    | 4.3623 |   4 |   5 |         1 |    0.2648 |   65.05% | 0.621 |
| cost-per-acre          | 1.3771 |   1 |   3 |         2 |    0.2163 |   58.97% | 0.565 |
| data-density           | 4.9979 |   4 |   5 |         1 |    0.0118 |   99.58% | 0.499 |
| environmental-esa      | 4.2772 |   2 |   5 |         3 |    0.7042 |   79.10% | 0.897 |
| flood-zone-flagging    | 4.8447 |   3 |   5 |         1 |    0.3357 |   94.41% | 0.897 |
| general-tone           | 5.0000 |   5 |   5 |         0 |    0.0000 |  100.00% | 1.000 |
| monthly-tax-holding    | 2.2764 |   2 |   5 |         1 |    0.8872 |   99.17% | 0.997 |
| neighboring-flood-risk | 1.0316 |   1 |   2 |         0 |    0.1768 |  100.00% | 1.000 |
```

#### Navigating the Homogeneity Trap & Criterion Selection
Criteria such as `general-tone`, `logical-flow`, and `readability` display an $\alpha = 1.000$ and $100\%$ pairwise agreement. However, their standard deviation across report means is **0.0000** (every single report was rated 5). This is the **Homogeneity Trap**: the metric cannot distinguish good reports from poor ones.

The criteria showing **genuine, robust intra-rater agreement** with meaningful variance across reports are:
1. `monthly-tax-holding` ($\alpha = 0.997$, Pairwise Agreement = $99.17\%$, SD = $0.8872$)
2. `flood-zone-flagging` ($\alpha = 0.897$, Pairwise Agreement = $94.41\%$, SD = $0.3357$)
3. `environmental-esa` ($\alpha = 0.897$, Pairwise Agreement = $79.10\%$, SD = $0.7042$)

Submit these verified reliable criteria:
```bash
echo "monthly-tax-holding,flood-zone-flagging,environmental-esa" > best_criteria_submission.txt
gcloud storage cp best_criteria_submission.txt gs://<YOUR_BUCKET_NAME>/best_criteria_submission.txt
```

---

### Step 5: Baseline Evaluation & Failure Analysis (Hillclimb 1)

Execute the automated hill climbing harness to baseline the agent on the target criteria (`cost-per-acre` and `neighboring-flood-risk`):

```bash
cd ~/autoraters
python3 -m eval_harness.run_hillclimb
```

#### Baseline Results (`hillclimb_1`):
```text
Evaluating 10 completed traces.
Evaluated 10 reports on cost-per-acre: mean = 1.2222
Evaluated 10 reports on neighboring-flood-risk: mean = 1.0000
```
Both metrics fall drastically short of the production threshold ($\ge 4.0$).

#### Diagnosing Rationales with `explain_criteria_results.py`
Inspect the judge's failure rationales:
```bash
python3 -m eval_harness.explain_criteria_results \
   --run_geap_eval_out runs/hillclimb_1/geap_calls_and_responses_hillclimb_1.json \
   --criterion cost-per-acre \
   --max_score_to_show 4.0
```
**Judge Feedback**:
> *"The report states the total price and acreage, but fails to provide the explicit mathematical calculation or formula for acquisition cost per acre. It does not benchmark or emphasize cost-per-acre as a core valuation metric."*

```bash
python3 -m eval_harness.explain_criteria_results \
   --run_geap_eval_out runs/hillclimb_1/geap_calls_and_responses_hillclimb_1.json \
   --criterion neighboring-flood-risk \
   --max_score_to_show 4.0
```
**Judge Feedback**:
> *"The report addresses the subject lot's flood zone, but completely omits investigation of neighboring or adjacent parcel flood zones and their hydrological runoff impact."*

---

### Step 6: Skill Engineering & Optimization (The Fixes)

To fix these structural failures, we apply surgical updates to the skill definition files.

#### 1. Fix `cost-per-acre` in `re_analyst/skills/analyze-opportunity/SKILL.md`
We instruct the agent to explicitly retrieve tax data, execute mathematical derivations, benchmark against county assessments, and highlight the metric in the memorandum:

```markdown
### 4. Valuation & Acquisition Cost-Per-Acre Benchmark
- You MUST explicitly derive and state the exact mathematical acquisition cost-per-acre:
  $$\text{Acquisition Cost Per Acre} = \frac{\text{Last Sale Price}}{\text{Acreage}}$$
- Show the complete arithmetic formula explicitly in the text (e.g., `$\text{Price} / \text{Acreage} = \text{Cost/Acre}$`).
- Query `get_tax_assessment_data(parcel_apn)` to retrieve the assessed land value, compute the Assessed Land Value Per Acre, and compare the two figures.
- Highlight the Acquisition Cost Per Acre prominently in the **Acquisition Basis and Holding Costs** section.
```

#### 2. Fix `neighboring-flood-risk` in `re_analyst/skills/analyze-flood-risk/SKILL.md`
We mandate multi-parcel recursive lookups using `get_lot_data()` on each entry in `adjacent_parcels`:

```markdown
### 3. Neighboring & Adjacent Property Flood Risk Investigation
- Locate the `adjacent_parcels` list in the subject parcel's data.
- For EVERY adjacent parcel listed, call `get_lot_data(adjacent_lot_id)` to retrieve its flood zone and topography.
- Perform a comprehensive comparative hydrological analysis:
  1. Tabulate all adjacent parcels, their FEMA flood zones, and elevations.
  2. Analyze cross-boundary drainage and surface runoff risks (e.g., runoff from higher elevation adjacent parcels into the subject parcel).
  3. Include a dedicated **Neighboring Property Hydrological & Flood Risk Analysis** table and narrative in the Risk Assessment section.
```

#### 3. Update `re_analyst/skills/analyze-tax-implications/SKILL.md`
Enforce carrying cost calculations:
```markdown
### Monthly Tax Holding Cost Calculation
- Always compute and state:
  $$\text{Monthly Tax Holding Cost} = \frac{\text{Total Annual Property Tax}}{12}$$
- Detail carrying cost implications for pre-development and construction budgeting phases.
```

---

### Step 7: Verification & Hill-Climbing Validation (Hillclimb 2)

Re-execute the hill-climbing runner:
```bash
cd ~/autoraters
python3 -m eval_harness.run_hillclimb
```

#### Verification Results (`hillclimb_2`):
```text
==================================================
Starting Hillclimb run 2
==================================================
Running agent on 10 lots...
Creating traces...
Evaluating 10 completed traces.
==================================================
Evaluated 10 reports on cost-per-acre: mean = 5.0000
Evaluated 10 reports on neighboring-flood-risk: mean = 5.0000
==================================================
```

Both criteria achieved **5.0000 / 5.0000**, fully satisfying enterprise quality standards and passing automated evaluation gates.

---

## 5. Evaluation Metrics & Statistical Rigor Deep Dive

### 5.1 Krippendorff's Alpha vs. Pairwise Agreement

When using LLMs as evaluators, simple percent agreement can be deceptive. In `eval_harness/metrics_calc.py`, we implement:

1. **Pairwise Percent Agreement**:
   $$\text{Agreement} = \frac{\sum_{i=1}^{N} \binom{m_i}{2}^{-1} \sum_{c} \binom{n_{ic}}{2}}{N}$$
   Measures raw concordance between passes, but fails to account for chance agreement.

2. **Krippendorff's Alpha ($\alpha$)**:
   $$\alpha = 1 - \frac{D_o}{D_e}$$
   - $D_o$: Observed disagreement among ratings.
   - $D_e$: Expected disagreement by chance across all data.
   - **Ordinal Metric Difference Function**:
     $$d_{ck}^2 = \left( \sum_{g=c}^{k} n_g - \frac{n_c + n_k}{2} \right)^2$$
   - $\alpha \ge 0.800$: High reliability; safe for production autoraters.
   - $0.667 \le \alpha < 0.800$: Moderate agreement; acceptable for exploratory work.
   - $\alpha < 0.667$: Unreliable; criteria definitions or scale anchors must be refined.

### 5.2 Navigating the "Homogeneity Trap"

A mathematical pitfall occurs when all inputs receive the exact same score (e.g. all 5s). Because observed disagreement $D_o = 0$, $\alpha$ evaluates to $1.000$. 

```
           High Agreement + Zero Variance = Homogeneity Trap (False Reliability)
           High Agreement + Healthy Variance = Robust Autorater Criterion
```

To prevent false confidence, evaluation pipelines must filter criteria based on both **Alpha ($\alpha \ge 0.80$)** and **Standard Deviation across Report Means ($\sigma_{\text{reports}} > 0.20$)**.

---

## 6. Summary of Production Results

| Metric Criterion | Baseline (`hillclimb_1`) | Optimized (`hillclimb_2`) | Delta | Target Gate | Status |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Acquisition Cost-Per-Acre Calculation** | `1.2222` | **`5.0000`** | `+3.7778` | $> 4.0$ | **PASS** |
| **Neighboring Property Flood Risk Analysis** | `1.0000` | **`5.0000`** | `+4.0000` | $> 4.0$ | **PASS** |

---

## 7. Enterprise Best Practices & Next Steps

1. **Prompt & Skill Version Control**: Maintain versioned skills alongside evaluation sets (`evalsets/`) to instantly spot regression during model upgrades.
2. **Deterministic Mathematical Verification**: When agents compute financial metrics (e.g., cost-per-acre, monthly holding taxes), use sandboxed tool execution or require explicit intermediate equation logging to prevent LLM hallucinations.
3. **Multi-Parcel Graph Traversal**: For spatial and environmental risk domains, ensure agent skills include recursive lookups for perimeter lots rather than evaluating isolated assets.
4. **LLM Judge Calibration**: Regularly audit autorater ratings against expert human judgements to avoid judge drift and confirm calibration.

---
*Repository maintained by Enterprise Agent Development Team.*
