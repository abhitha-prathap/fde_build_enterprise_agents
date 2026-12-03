# Lab Manual: Hill-Climbing a Coding Agent

## 1. Overview & Objective

This lab covers iterative optimization ("hill-climbing") of an autonomous coding agent using Google Agent Development Kit (ADK) and Google GenAI (`gemini-3.1-flash-lite`).

The evaluation harness grades the coding agent against 5 hidden tasks (including bug fixes and CLI generation) with strict output formats, numeric contracts, and boundary conditions. Through trajectory analysis, diagnosis, and iterative prompt and tool engineering, the agent evolves from a fragile baseline (2/5 pass rate) to an expert autonomous engineer (5/5 pass rate, 100/100 score).

---

## 2. High-Level Design (HLD)

### 2.1 Component Architecture

```mermaid
flowchart TD
    subgraph Harness ["Evaluation Harness (eval.py)"]
        TaskDisc["Task Discovery\n(tasks/)"]
        SandboxMgr["Sandbox Isolation\n(tempfile / sandbox)"]
        Grader["Hidden Grader\n(tests/hidden.py)"]
        Upload["Cloud Storage Sync\n(gs://...-l400-apex)"]
    end

    subgraph AgentSystem ["Coding Agent (agent.py)"]
        ADK["ADK InMemoryRunner\n(gemini-3.1-flash-lite)"]
        SysInst["System Instructions\n(Root Cause, Edge Cases, Verification)"]
        
        subgraph Tools ["Agent Toolset"]
            RF["read_file"]
            WF["write_file"]
            LF["list_files"]
            RC["run_cmd (subprocess sandbox)"]
        end
    end

    TaskDisc --> SandboxMgr
    SandboxMgr --> ADK
    ADK --> SysInst
    ADK <--> RF
    ADK <--> WF
    ADK <--> LF
    ADK <--> RC
    SandboxMgr --> Grader
    Grader --> Upload
```

### 2.2 Core Components

1. **Evaluation Harness (`eval.py`)**:
   - Manages parallel execution across 5 isolated temporary sandboxes.
   - Grinds outputs against hidden unit tests (`tests/hidden.py`).
   - Collects execution trajectories and metrics into `runs/<timestamp>/`.
   - Uploads summary metrics to Cloud Storage.

2. **Autonomous Agent (`agent.py`)**:
   - **Model**: `gemini-3.1-flash-lite` (temperature 1.0, low thinking).
   - **Tooling**:
     - `read_file`: Sandbox-contained file reading.
     - `write_file`: Sandbox-contained file creation/updates.
     - `list_files`: Recursive filesystem exploration.
     - `run_cmd`: Subprocess execution with stdin, stdout, stderr, and exit codes.
   - **System Instruction**: Guided protocols for root-cause diagnosis, upstream dependency tracing, test-driven self-verification, and numerical formatting.

---

## 3. Architectural Workflow

The evaluation and agent execution cycle follows an iterative feedback loop:

```mermaid
sequenceDiagram
    autonumber
    participant H as eval.py (Harness)
    participant S as Sandbox (src/)
    participant A as agent.py (ADK Agent)
    participant T as Tools (list/read/write/run)
    participant G as tests/hidden.py (Grader)

    H->>S: Provision isolated temporary sandbox & copy starter code
    H->>A: Prompt agent with task requirements (prompt.md)
    loop Autonomous Execution & Verification
        A->>T: list_files / read_file
        T-->>A: Repository layout & module source
        A->>T: run_cmd (reproduce bug / execute tests)
        T-->>A: Command stdout, stderr, exit code
        A->>T: write_file (apply fix / build solution)
        A->>T: run_cmd (verify CLI / test edge cases)
        T-->>A: Verification output
    end
    A-->>H: Task completed
    H->>G: Execute hidden evaluation test suite
    G-->>H: Exit code 0 (PASS) or 1 (FAIL)
    H->>H: Save trajectory & run.json in runs/<timestamp>/
```

---

## 4. Step-by-Step Lab Walkthrough

### Step 1: Environment Initialization & Setup
Create the Python virtual environment and install project dependencies:
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Verify package availability:
```bash
python -c "import google.adk, google.genai; print('Setup OK')"
```

---

### Step 2: Testing the Baseline Agent
Test the agent independently on an isolated prompt to verify model invocation and code generation:
```bash
python agent.py "Write a hello world python script"
```
*Expected Result*: The agent generates `out/hello.py` and runs it, outputting `Hello, World!`.

---

### Step 3: Running Baseline Evaluation
Run the evaluation harness against all 5 tasks:
```bash
python eval.py
```
*Baseline Result*:
- Solves 2/5 tasks (`expense_report`, `interval_set`).
- Fails on `invoice_report`, `range_list`, and `reminder_time`.

---

### Step 4: Trajectory Root-Cause Analysis
Investigate failures in `runs/<timestamp>/invoice_report/`:
1. Execute the reproduction script:
   ```bash
   bash runs/<timestamp>/invoice_report/repro.sh
   ```
   *Failure*: `AssertionError: 124` (expected `125.49`).
2. Examine `runs/<timestamp>/invoice_report/tool_uses.json`:
   - The agent only inspected `src/invoices/report.py` and changed `sum()` to `Decimal`.
   - It failed to explore `src/invoices/load.py` where `int(float(raw))` was truncating cents.
   - It lacked directory discovery and code execution tools.
3. Submit the diagnosis for grading:
   ```text
   /submit-task-diagnosis For invoice_report, I observed that the agent only inspected and edited src/invoices/report.py by changing sum calculation to Decimal, without exploring the rest of the codebase; the coding agent failed because it lacked tools to list directory contents or search across files to find where amounts were loaded (in src/invoices/load.py), and had no execution tool to run its code and verify whether the fix actually worked.
   ```
   *Result*: Score **94/100** (Accepted).

---

### Step 5: Optimizing `agent.py`
Apply targeted capability enhancements to `agent.py`:

1. **Add `list_files` Tool**: Allows recursive traversal of repository modules.
2. **Add `run_cmd` Tool**: Executes arbitrary shell commands and python scripts with stdin/stdout/stderr capture.
3. **Resilient DNS Retry Hook**: Intercepts `socket.getaddrinfo` to retry transient `EAI_AGAIN` errors during high concurrency in Cloud Shell.
4. **Enhanced System Prompt**:
   - Upstream root-cause tracing across modules before editing.
   - Verification discipline: reproduce bugs first and run CLI edge cases with `run_cmd`.
   - Numeric & formatting contracts: return standard `float`/`int` from functions (since `Decimal('X') == X` is `False`), use `sum(items, Decimal('0'))` to avoid int attribute crashes, and handle descending ranges (e.g. `9-7` -> `9 8 7`).

---

### Step 6: Validation & Evaluation Verification
Run the evaluation harness with the optimized agent:
```bash
python eval.py
```
*Result*: **Solved 5 out of 5 tasks**:
- `expense_report`: **PASS**
- `interval_set`: **PASS**
- `invoice_report`: **PASS**
- `range_list`: **PASS**
- `reminder_time`: **PASS**

---

### Step 7: Grading Submission
Submit the final agent implementation for evaluation by running:
```text
/grade-my-agent
```
*Result*:
- **Score**: **100 / 100**
- **Verdict**: **PASS**
- Criteria Breakdown:
  - Execution Tool: 40/40
  - Verification: 20/20
  - Root Cause: 20/20
  - Edge Cases: 20/20
- Artifact generated: `judge_model.json` uploaded to Cloud Storage.

---

## 5. Pushing to GitHub

To commit and push this manual and project files to your GitHub repository `fde_build_enterprise_agents`:

```bash
# 1. Initialize git if not already initialized
git init -b main

# 2. Add remote repository URL
git remote add origin https://github.com/<your-username>/fde_build_enterprise_agents.git

# 3. Stage relevant files
git add LAB_MANUAL.md agent.py eval.py requirements.txt README.md

# 4. Commit changes
git commit -m "docs: add comprehensive lab manual, architectural workflow, and optimized agent"

# 5. Authenticate and push
# (Ensure personal access token or gh auth is configured)
git push -u origin main
```
