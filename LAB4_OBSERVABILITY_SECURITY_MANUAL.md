# Enterprise Multi-Agent Architecture, Observability, and Security Lab Manual

## Overview

This manual provides an architectural blueprint, High-Level Design (HLD), sequence workflows, and a step-by-step implementation guide for building, discovering, cataloging, observing, and securing multi-agent systems on Google Cloud Platform (GCP).

The lab demonstrates how heterogeneous agent workloads—deployed across **Agent Runtime (Vertex AI Reasoning Engine)** and **Cloud Run**—can communicate across the **Agent-to-Agent (A2A)** protocol, leverage external tools via the **Model Context Protocol (MCP)**, stream telemetry into **Cloud Trace**, populate **Agent Topology**, and adhere to enterprise security and least-privilege standards monitored through **Security Command Center (SCC) AI Protection** and **IAM Policy Analyzer**.

---

## Table of Contents

1. [High-Level Design (HLD)](#1-high-level-design-hld)
   - [Architectural Components](#architectural-components)
   - [Runtime & Protocol Matrix](#runtime--protocol-matrix)
2. [Architectural Workflows & Sequence Diagrams](#2-architectural-workflows--sequence-diagrams)
   - [System Architecture Diagram](#system-architecture-diagram)
   - [End-to-End Request & Distributed Tracing Flow](#end-to-end-request--distributed-tracing-flow)
   - [Discovery & Agent Registry Ingestion Pipeline](#discovery--agent-registry-ingestion-pipeline)
   - [Security Threat Detection & IAM Governance Lifecycle](#security-threat-detection--iam-governance-lifecycle)
3. [Prerequisites & Initial Setup](#3-prerequisites--initial-setup)
4. [Step-by-Step Implementation Guide](#4-step-by-step-implementation-guide)
   - [Task 1: Enable Core Services & Platform APIs](#task-1-enable-core-services--platform-apis)
   - [Task 2: Configure OpenTelemetry & Trace Ingestion](#task-2-configure-opentelemetry--trace-ingestion)
   - [Task 3: Confirm Automatic Discovery in App Hub & Agent Registry](#task-3-confirm-automatic-discovery-in-app-hub--agent-registry)
   - [Task 4: Register the Cloud Run Agent (A2A Card)](#task-4-register-the-cloud-run-agent-a2a-card)
   - [Task 5: Register the GitHub Model Context Protocol (MCP) Server](#task-5-register-the-github-model-context-protocol-mcp-server)
   - [Task 6: Visualize Distributed Fleet in Agent Topology](#task-6-visualize-distributed-fleet-in-agent-topology)
   - [Task 7: Simulate Security Vulnerability (Excessive IAM Privilege)](#task-7-simulate-security-vulnerability-excessive-iam-privilege)
   - [Task 8: Audit Exposure Scope with SCC AI Protection & Policy Analyzer](#task-8-audit-exposure-scope-with-scc-ai-protection--policy-analyzer)
   - [Task 9: Remediate IAM Privilege to Enforce Zero-Trust Least Privilege](#task-9-remediate-iam-privilege-to-enforce-zero-trust-least-privilege)
   - [Task 10: Runtime Attack Simulation with Threat Detection](#task-10-runtime-attack-simulation-with-threat-detection)
5. [Security & Least-Privilege Role Reference](#5-security--least-privilege-role-reference)
6. [Troubleshooting & Verification Runbook](#6-troubleshooting--verification-runbook)

---

## 1. High-Level Design (HLD)

### Architectural Components

```
+---------------------------------------------------------------------------------------------------------+
|                                        GOOGLE CLOUD PLATFORM (GCP)                                      |
|                                                                                                         |
|    +-----------------------------+                                                                      |
|    |      Cloud Trace &          |<========================= Telemetry API                              |
|    |     Cloud Logging           |                                 ^                                    |
|    +-----------------------------+                                 |                                    |
|                   | (aggregates spans)                             |                                    |
|                   v                                                |                                    |
|    +-----------------------------+                                 |                                    |
|    |       Agent Topology        |                                 |                                    |
|    |      (Graph Explorer)       |                                 |                                    |
|    +-----------------------------+                                 |                                    |
|                   ^                                                |                                    |
|                   |                                                |                                    |
|    +-----------------------------+       Auto-Discovery            |                                    |
|    |           App Hub           |------------------------+        |                                    |
|    |    (Workload Inventory)     |                        |        |                                    |
|    +-----------------------------+                        v        |                                    |
|                   |                               +------------------+                                  |
|                   v                               |  Agent Registry  |                                  |
|    +-----------------------------+  Manual Reg    |  (Fleet Catalog) |                                  |
|    |       SCC AI Protection     |<---------------+------------------+                                  |
|    |    (Governance & Posture)   |                         ^                                            |
|    +-----------------------------+                         |                                            |
|                                                            |                                            |
|    ========================== RUNTIME WORKLOADS ===========|=========================================    |
|                                                            |                                            |
|    +------------------------------------+                  | (Service Register)                         |
|    | Vertex AI Agent Runtime            |                  |                                            |
|    | (Reasoning Engine)                 |                  |                                            |
|    |   +----------------------------+   |                  |                                            |
|    |   | Root / Specialist Agent    |---+------------------+                                            |
|    |   | (github-agent)             |   | (ADK query)      |                                            |
|    |   +----------------------------+   |                  |                                            |
|    +------------------|-----------------+                  |                                            |
|                       |                                    |                                            |
|                       | A2A Protocol (JSON-RPC / HTTP)     |                                            |
|                       v                                    |                                            |
|    +------------------------------------+                  |                                            |
|    | Cloud Run Container                |                  |                                            |
|    |   +----------------------------+   |                  |                                            |
|    |   | Specialist Agent           |---+------------------+                                            |
|    |   | (salesforce-agent)         |   |                                                               |
|    |   |  - A2A Endpoint            |   |                                                               |
|    |   |  - Agent Card: /.well-known|   |                                                               |
|    |   +----------------------------+   |                                                               |
|    +------------------------------------+                                                               |
|                       |                                                                                 |
|                       | MCP JSON-RPC (Tools)                                                            |
|                       v                                                                                 |
|    +------------------------------------+                                                               |
|    | Model Context Protocol (MCP)       |                                                               |
|    |   +----------------------------+   |                                                               |
|    |   | GitHub MCP Copilot Server  |---+---------------------------------------------------------------+
|    |   +----------------------------+   |
|    +------------------------------------+
+---------------------------------------------------------------------------------------------------------+
```

### Runtime & Protocol Matrix

| Component | Hosting Runtime | Communication Protocol | Discovery Mechanism | Service Identity & Principal |
| :--- | :--- | :--- | :--- | :--- |
| **`github-agent`** | Vertex AI Agent Runtime (Reasoning Engine) | ADK (`:streamQuery` / `:query`) & A2A (`/a2a/{app}`) | **App Hub** (Automatic cataloging with `functionalType.type = AGENT`) | `service-{PROJECT_NUMBER}@gcp-sa-aiplatform-re.iam.gserviceaccount.com` |
| **`salesforce-agent`** | Cloud Run (Fully Managed Serverless Container) | Agent-to-Agent (A2A over HTTP/JSON-RPC) | **Agent Registry** (Manual registration via published `agent-card.json`) | `{PROJECT_NUMBER}-compute@developer.gserviceaccount.com` |
| **`github-mcp`** | Remote HTTP Server (`api.githubcopilot.com`) | Model Context Protocol (MCP JSON-RPC) | **Agent Registry** (Endpoint registration with `no-spec` or `tool-spec`) | External Token / mTLS Channel |

---

## 2. Architectural Workflows & Sequence Diagrams

### System Architecture Diagram

```mermaid
graph TD
    User(["Client / Developer"]) -->|Stream Query / CLI| GH["github-agent\n(Vertex AI Reasoning Engine)"]
    
    subgraph GCP ["Google Cloud Project"]
        GH -->|A2A Request / JSON-RPC| SF["salesforce-agent\n(Cloud Run Service)"]
        GH -->|MCP Tool Execution| MCP["GitHub MCP Server\n(Remote Endpoint)"]
        
        GH -.->|Export Spans| OTel["Cloud Trace Telemetry API"]
        SF -.->|Export Spans| OTel
        
        OTel --> AT["Agent Topology\n(Aggregated Service Graph)"]
        
        AH["App Hub Engine"] -->|Auto-Detect Workload| AR["Agent Registry"]
        SF -->|Manual Register Agent Card| AR
        MCP -->|Manual Register Endpoint| AR
        
        AR --> SCC["Security Command Center\n(AI Protection Dashboard)"]
        IAM["IAM Policy & Policy Analyzer"] -->|Zero-Trust Governance| SCC
    end
```

### End-to-End Request & Distributed Tracing Flow

When an agent handles an intent, distributed tracing captures the execution tree. Spans are labeled with standardized OpenTelemetry semantic conventions (`agent_run`, `call_llm`, `execute_tool`).

```mermaid
sequenceDiagram
    autonumber
    actor Caller as Client / agents-cli
    participant GH as github-agent (Agent Runtime)
    participant Model as Vertex AI Gemini (LLM)
    participant MCP as GitHub MCP Server
    participant SF as salesforce-agent (Cloud Run)
    participant Trace as Google Cloud Trace

    Caller->>GH: POST :query (User Prompt)
    activate GH
    GH->>Trace: Start Span: "agent_run (github-agent)"
    
    GH->>Model: GenerateContent(prompt, tools)
    activate Model
    GH->>Trace: Start Span: "call_llm"
    Model-->>GH: ToolCall: search_repositories / A2A Delegation
    deactivate Model
    GH->>Trace: End Span: "call_llm"

    alt MCP Tool Invocation
        GH->>MCP: JSON-RPC tools/call (search_repositories)
        activate MCP
        GH->>Trace: Start Span: "execute_tool"
        MCP-->>GH: Repository metadata list
        deactivate MCP
        GH->>Trace: End Span: "execute_tool"
    else A2A Sub-Agent Delegation
        GH->>SF: POST /a2a/app (JSON-RPC Run Task)
        activate SF
        SF->>Trace: Start Nested Span: "agent_run (salesforce-agent)"
        SF->>Model: GenerateContent(SOSL Search)
        Model-->>SF: Salesforce Files Excerpt
        SF-->>GH: Task Status & Result
        deactivate SF
        SF->>Trace: End Nested Span: "agent_run (salesforce-agent)"
    end

    GH->>Model: GenerateContent(Final Synthesis)
    Model-->>GH: Synthesized Response
    GH-->>Caller: Final Answer
    GH->>Trace: End Span: "agent_run"
    deactivate GH
```

### Discovery & Agent Registry Ingestion Pipeline

```mermaid
flowchart LR
    subgraph Runtime_Discovery ["Runtime Discovery"]
        A1["Vertex AI Reasoning Engine"] -->|Native Integration| AH["App Hub API"]
        AH -->|Auto Classify: AGENT| AR["Agent Registry"]
    end

    subgraph Explicit_A2A ["Explicit A2A Registration"]
        CR["Cloud Run: salesforce-agent"] -->|Expose agent-card.json| Card["A2A Agent Card"]
        Card -->|gcloud services create| AR
    end

    subgraph Tool_Registry ["Tool Registry"]
        M1["GitHub MCP Server"] -->|gcloud services create --interfaces| AR
    end

    AR --> Topo["Agent Topology UI"]
    AR --> SCC["SCC AI Protection Dashboard"]
```

### Security Threat Detection & IAM Governance Lifecycle

```mermaid
stateDiagram-v2
    [*] --> DeployedService: Service Account Attached
    DeployedService --> NarrowRoles: Least-Privilege Roles Assigned
    
    NarrowRoles --> OverPrivileged: Misconfiguration (roles/editor added)
    OverPrivileged --> SCC_Detection: Cloud Asset Inventory Sync
    
    SCC_Detection --> FindingGenerated: SCC AI Protection Flags Excessive Perms
    FindingGenerated --> PolicyAnalyzerQuery: Run Custom Query on Service Account
    PolicyAnalyzerQuery --> ScopeConfirmed: Resource Blast Radius Proved
    
    ScopeConfirmed --> Remediation: Remove roles/editor Binding
    Remediation --> NarrowRoles: Restored Least-Privilege Zero-Trust
    NarrowRoles --> [*]
```

---

## 3. Prerequisites & Initial Setup

Ensure the following variables and tools are established in your terminal environment:

```bash
# 1. Ensure user-local binaries are on PATH
export PATH="${HOME}/.local/bin:${PATH}"

# 2. Set Core Environment Variables
export PROJECT_ID=$(gcloud config get-value project)
export PROJECT_NUMBER=$(gcloud projects describe ${PROJECT_ID} --format='value(projectNumber)')
export LOCATION="us-central1"

# 3. Verify CLI Authenticated State & Project Selection
gcloud config set project ${PROJECT_ID}
echo "Configured Project: ${PROJECT_ID} (${PROJECT_NUMBER}) in ${LOCATION}"

# 4. Verify or Setup agents-cli
if ! command -v agents-cli &> /dev/null; then
  echo "Installing Google Agents CLI..."
  uvx google-agents-cli setup
fi
agents-cli info
```

---

## 4. Step-by-Step Implementation Guide

### Task 1: Enable Core Services & Platform APIs

Multi-agent tracing, topology aggregation, registry cataloging, and threat detection require underlying Google Cloud infrastructure APIs.

```bash
gcloud services enable \
  observability.googleapis.com \
  cloudtrace.googleapis.com \
  telemetry.googleapis.com \
  apphub.googleapis.com \
  apptopology.googleapis.com \
  agentregistry.googleapis.com \
  cloudasset.googleapis.com \
  monitoring.googleapis.com \
  logging.googleapis.com \
  aiplatform.googleapis.com \
  run.googleapis.com \
  discoveryengine.googleapis.com \
  --project=${PROJECT_ID}
```

---

### Task 2: Configure OpenTelemetry & Trace Ingestion

Agent Runtime workloads export traces through the Google Cloud Telemetry API. The service agent powering the Reasoning Engine and compute service accounts requires the Telemetry Trace Writer role (`roles/telemetry.tracesWriter`).

#### 1. Grant the Trace Writer Role to the Service Accounts

```bash
# 1. Grant to the Cloud Run Compute Default Service Account
gcloud projects add-iam-policy-binding ${PROJECT_ID} \
  --member="serviceAccount:${PROJECT_NUMBER}-compute@developer.gserviceaccount.com" \
  --role="roles/telemetry.tracesWriter" \
  --condition=None \
  --quiet

# 2. Grant to the Agent Runtime Reasoning Engine Service Agent
gcloud projects add-iam-policy-binding ${PROJECT_ID} \
  --member="serviceAccount:service-${PROJECT_NUMBER}@gcp-sa-aiplatform-re.iam.gserviceaccount.com" \
  --role="roles/telemetry.tracesWriter" \
  --condition=None \
  --quiet
```

#### 2. Trigger a Test Query to Ingest Spans

Query the root agent to generate OpenTelemetry spans (`agent_run`, `call_llm`):

```bash
# Retrieve Reasoning Engine resource name via Vertex AI REST API
RE_NAME=$(curl -s -H "Authorization: Bearer $(gcloud auth print-access-token)" \
  "https://${LOCATION}-aiplatform.googleapis.com/v1/projects/${PROJECT_ID}/locations/${LOCATION}/reasoningEngines" \
  | jq -r '.reasoningEngines[0].name')

echo "Discovered Reasoning Engine: ${RE_NAME}"

# Invoke the agent using agents-cli to execute a tool call and emit traces
agents-cli run "Use search_repositories with query 'google/adk-python'" \
  --url="https://${LOCATION}-aiplatform.googleapis.com/v1/${RE_NAME}" \
  --mode=adk \
  --app-name="app"
```

#### 3. Confirm Traces Landed in Cloud Trace

1. Navigate to **Google Cloud Console > Monitoring > Trace Explorer**.
2. Select time range **Last 1 hour**.
3. In the span filter, enter `call_llm` or `agent_run`.
4. Open the trace waterfall to inspect span nesting and latency metrics.

---

### Task 3: Confirm Automatic Discovery in App Hub & Agent Registry

Reasoning Engine agents deployed on Agent Runtime are autodiscovered by **App Hub** and cataloged under **Agent Registry**.

#### 1. Query Agent Registry

```bash
gcloud alpha agent-registry agents list \
  --location=${LOCATION} \
  --project=${PROJECT_ID} \
  --format="table(displayName,name)"
```
*Expected output: `github-agent` is registered automatically.*

#### 2. Validate App Hub Classification

Verify that App Hub categorizes the underlying Reasoning Engine workload as `AGENT`:

```bash
TOKEN=$(gcloud auth print-access-token)
curl -s -H "Authorization: Bearer ${TOKEN}" \
     -H "x-goog-user-project: ${PROJECT_ID}" \
     "https://apphub.googleapis.com/v1/projects/${PROJECT_ID}/locations/${LOCATION}/discoveredWorkloads" \
  | jq -r '.discoveredWorkloads[] | "\(.workloadProperties.functionalType.type // "-")\t\(.workloadReference.uri)"'
```
*Output confirmation: Displays `AGENT` alongside `//aiplatform.googleapis.com/.../reasoningEngines/...`.*

---

### Task 4: Register the Cloud Run Agent (A2A Card)

Cloud Run services are generic containers; to participate as first-class citizens in Agent Topology and SCC AI Protection, they must be registered in Agent Registry using their **A2A Agent Card**.

#### 1. Create the Discovery Engine Service Identity

A2A registration reads the agent's card via the Discovery Engine service identity:

```bash
gcloud beta services identity create \
  --service=discoveryengine.googleapis.com \
  --project=${PROJECT_ID} \
  --quiet
```

#### 2. Grant Cloud Run Invoker to Discovery Engine

```bash
gcloud run services add-iam-policy-binding salesforce-agent \
  --region=${LOCATION} \
  --project=${PROJECT_ID} \
  --member="serviceAccount:service-${PROJECT_NUMBER}@gcp-sa-discoveryengine.iam.gserviceaccount.com" \
  --role="roles/run.invoker" \
  --condition=None \
  --quiet
```

#### 3. Fetch the A2A Agent Card

```bash
# Retrieve Cloud Run Service URL
SF_URL=$(gcloud run services describe salesforce-agent --region=${LOCATION} --project=${PROJECT_ID} --format='value(status.url)')

# Fetch the authenticated agent card payload
curl -s -H "Authorization: Bearer $(gcloud auth print-identity-token)" \
  "${SF_URL}/a2a/app/.well-known/agent-card.json" \
  -o salesforce_card.json

# Confirm valid JSON schema
jq . salesforce_card.json | head -n 15
```

#### 4. Register the Service in Agent Registry

```bash
gcloud alpha agent-registry services create salesforce-agent \
  --location=${LOCATION} \
  --project=${PROJECT_ID} \
  --display-name="salesforce-agent" \
  --agent-spec-type=a2a-agent-card \
  --agent-spec-content=salesforce_card.json \
  --quiet
```

---

### Task 5: Register the GitHub Model Context Protocol (MCP) Server

Registering external MCP servers establishes the third node type in the Agent Topology graph.

#### 1. Register GitHub MCP

```bash
gcloud alpha agent-registry services create github-mcp \
  --location=${LOCATION} \
  --project=${PROJECT_ID} \
  --display-name="github-mcp" \
  --mcp-server-spec-type=no-spec \
  --interfaces="url=https://api.githubcopilot.com/mcp/,protocolBinding=JSONRPC" \
  --quiet
```

#### 2. Verify MCP Server Listing

```bash
gcloud alpha agent-registry mcp-servers list \
  --location=${LOCATION} \
  --project=${PROJECT_ID} \
  --format="table(displayName,name)"
```

---

### Task 6: Visualize Distributed Fleet in Agent Topology

1. In the Google Cloud Console, navigate to **Agent Platform > Agent Registry** (or search **Agent Registry**).
2. Click **github-agent**.
3. Select the **Topology** tab.
4. Observe the aggregated directed graph:
   - **Nodes**: Spans multiple runtimes:
     - `github-agent` (Agent Runtime)
     - `salesforce-agent` (Cloud Run)
     - `github-mcp` (External MCP Tool Server)
   - **Edges**: Inferred dynamically from OpenTelemetry trace data.

---

### Task 7: Simulate Security Vulnerability (Excessive IAM Privilege)

Demonstrate real-world operational drift where an agent service account is over-permissioned with `roles/editor`.

```bash
# Capture the Salesforce Cloud Run Service Account
export SF_SA=$(gcloud run services describe salesforce-agent --region=${LOCATION} --project=${PROJECT_ID} \
  --format='value(spec.template.spec.serviceAccountName)')

# Deliberately grant project-wide Editor permissions
gcloud projects add-iam-policy-binding ${PROJECT_ID} \
  --member="serviceAccount:${SF_SA}" \
  --role="roles/editor" \
  --condition=None \
  --quiet
```

---

### Task 8: Audit Exposure Scope with SCC AI Protection & Policy Analyzer

1. **SCC AI Protection Dashboard**:
   - Go to **Agent Platform > Security** (`https://console.cloud.google.com/agent-platform/security`).
   - Examine the **Agents with excessive permissions** and **AI inventory** widgets.
2. **Policy Analyzer Verification**:
   - Go to **IAM & Admin > Policy Analyzer**.
   - Select **Create custom query**.
   - Parameter: Principal = `${SF_SA}` (`375073545634-compute@developer.gserviceaccount.com`).
   - Check **List resources within resource(s) matching your query**.
   - Click **Run query**.
   - **Result**: Proves that `roles/editor` grants mutation permissions across Compute, Storage, BigQuery, IAM, and Networking—violating zero-trust principles for a specialized AI agent.

---

### Task 9: Remediate IAM Privilege to Enforce Zero-Trust Least Privilege

#### 1. Confirm Current Role Set

```bash
gcloud projects get-iam-policy ${PROJECT_ID} \
  --flatten="bindings[].members" \
  --filter="bindings.members:${SF_SA}" \
  --format="value(bindings.role)"
```

#### 2. Remove the Broad `roles/editor` Binding

```bash
gcloud projects remove-iam-policy-binding ${PROJECT_ID} \
  --member="serviceAccount:${SF_SA}" \
  --role="roles/editor" \
  --condition=None \
  --quiet
```

#### 3. Verify Only Strict, Narrow Roles Remain

```bash
# Verify roles/editor is completely absent
gcloud projects get-iam-policy ${PROJECT_ID} \
  --flatten="bindings[].members" \
  --filter="bindings.members:${SF_SA} AND bindings.role:roles/editor" \
  --format="value(bindings.role)"

# Check baseline narrow roles
gcloud projects get-iam-policy ${PROJECT_ID} \
  --flatten="bindings[].members" \
  --filter="bindings.members:${SF_SA}" \
  --format="value(bindings.role)"
```
*Confirmed Narrow Roles:*
- `roles/aiplatform.user`
- `roles/telemetry.tracesWriter`
- `roles/logging.logWriter`
- `roles/cloudtrace.agent`

---

### Task 10: Runtime Attack Simulation with Threat Detection

Agent Platform Threat Detection monitors runtime containers for malicious processes, container breakouts, reverse shells, and unauthorized binary downloads.

1. In **Agent Platform > Security**, open the **AI threats** panel.
2. Simulated attacks (e.g., executing the standard EICAR test string or unapproved tool compilation) generate immediate SCC findings:
   - Category: `Execution: Added Malicious Binary Executed`
   - Target: Agent Runtime Workload ID
   - Posture: Automatically flagged with recommended containment actions.

---

## 5. Security & Least-Privilege Role Reference

| Role Name | Scope / Purpose | Minimum Assignment Target |
| :--- | :--- | :--- |
| `roles/aiplatform.user` | Allows invoking Gemini models via Vertex AI Predict API | Agent Service Accounts (`github-agent`, `salesforce-agent`) |
| `roles/telemetry.tracesWriter` | Ingests OpenTelemetry spans through Telemetry API | Reasoning Engine SA & Cloud Run Compute SA |
| `roles/cloudtrace.agent` | Fallback agent role for direct Trace API communication | Agent Runtime Service Agent |
| `roles/logging.logWriter` | Writes stdout/stderr and GenAI structured payloads | Agent Service Accounts |
| `roles/run.invoker` | Allows Discovery Engine to retrieve A2A cards | Discovery Engine Service Identity (`gcp-sa-discoveryengine`) |
| `roles/agentregistry.editor` | Administrative rights to register custom agent services and MCPs | CI/CD Deployer / Cloud Platform Engineer |

---

## 6. Troubleshooting & Verification Runbook

| Issue / Symptom | Root Cause | Remediation Command |
| :--- | :--- | :--- |
| **Traces do not appear in Trace Explorer** | `roles/telemetry.tracesWriter` missing from Reasoning Engine service agent | `gcloud projects add-iam-policy-binding ${PROJECT_ID} --member="serviceAccount:service-${PROJECT_NUMBER}@gcp-sa-aiplatform-re.iam.gserviceaccount.com" --role="roles/telemetry.tracesWriter"` |
| **Cloud Run Agent Registration fails with 403 Forbidden** | Discovery Engine SA lacks permissions to invoke private Cloud Run URL | `gcloud run services add-iam-policy-binding salesforce-agent --region=${LOCATION} --member="serviceAccount:service-${PROJECT_NUMBER}@gcp-sa-discoveryengine.iam.gserviceaccount.com" --role="roles/run.invoker"` |
| **Agent Registry `services create` fails with invalid spec** | `interfaces` was supplied with `a2a-agent-card` (mutex constraint) | Omit `--interfaces` when using `--agent-spec-type=a2a-agent-card`. The endpoint is parsed directly from the card. |
| **`gcloud ai reasoning-engines` command not found / invalid choice** | Reasoning Engines are part of Vertex AI API and accessed via REST/curl or `agents-cli` | Use the Vertex AI REST endpoint (`curl -H "Authorization: Bearer $(gcloud auth print-access-token)" https://${LOCATION}-aiplatform.googleapis.com/v1/.../reasoningEngines`) or `agents-cli run`. |
| **Policy Analyzer still shows `roles/editor` after removal** | Cloud Asset Inventory ingestion cache lag (~60s) | The live IAM policy (`gcloud projects get-iam-policy`) is the real-time ground truth. Wait 60 seconds before refreshing Policy Analyzer. |

---

## 7. Git & GitHub Repository Management

To synchronize this lab manual and architecture artifacts with your remote GitHub repository (`fde_build_enterprise_agents`):

### Option A: Using the GitHub CLI (`gh`)

```bash
# 1. Authenticate with GitHub (follow the interactive terminal prompts)
gh auth login

# 2. Add remote origin (if not already configured)
git remote add origin https://github.com/<YOUR_GITHUB_USERNAME>/fde_build_enterprise_agents.git

# 3. Stage, commit, and push updates
git add .
git commit -m "Update lab manual, HLD, and architectural workflows"
git push -u origin main
```

### Option B: Using Git with HTTPS / Personal Access Token (PAT)

```bash
# 1. Set the remote URL with credentials or standard HTTPS
git remote add origin https://github.com/<YOUR_GITHUB_USERNAME>/fde_build_enterprise_agents.git

# 2. Push to main branch
git branch -M main
git push -u origin main
```
*(When prompted, enter your GitHub username and your Personal Access Token as the password).*
