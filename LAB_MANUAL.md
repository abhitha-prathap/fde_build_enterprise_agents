# Enterprise Multi-Agent Code Assistant: End-to-End Lab Manual & Architectural Blueprint

---

## Table of Contents
1. [Executive Summary](#1-executive-summary)
2. [High-Level Design (HLD) & Architectural Workflow](#2-high-level-design-hld--architectural-workflow)
   - [2.1 End-to-End Multi-Agent Architecture](#21-end-to-end-multi-agent-architecture)
   - [2.2 Execution Sequence & Query Lifecycle](#22-execution-sequence--query-lifecycle)
   - [2.3 Core Communication Protocols & Standards](#23-core-communication-protocols--standards)
   - [2.4 Long-Term Memory Architecture & Scoping](#24-long-term-memory-architecture--scoping)
3. [Lab Prerequisites & Environment Setup](#3-lab-prerequisites--environment-setup)
4. [Step-by-Step Implementation Guide](#4-step-by-step-implementation-guide)
   - [Task 1: Knowledge Store Ingestion (Vertex AI Search)](#task-1-knowledge-store-ingestion-vertex-ai-search)
   - [Task 2: GitHub Specialist Agent (Vertex AI Agent Runtime + MCP)](#task-2-github-specialist-agent-vertex-ai-agent-runtime--mcp)
   - [Task 3: Stack Exchange Specialist Agent (LangGraph on Cloud Run)](#task-3-stack-exchange-specialist-agent-langgraph-on-cloud-run)
   - [Task 4: Skill Registry & Code Assistant Scaffolding](#task-4-skill-registry--code-assistant-scaffolding)
   - [Task 5: BigQuery Incident Specialist Agent (GKE + Vector Search)](#task-5-bigquery-incident-specialist-agent-gke--vector-search)
   - [Task 6: Publish Orchestrator to Gemini Enterprise](#task-6-publish-orchestrator-to-gemini-enterprise)
   - [Task 7: Salesforce Knowledge Specialist Agent (Cloud Run + SOSL)](#task-7-salesforce-knowledge-specialist-agent-cloud-run--sosl)
   - [Task 8: Long-Term Memory with Vertex AI Memory Bank](#task-8-long-term-memory-with-vertex-ai-memory-bank)
5. [Verification & Validation Runbook](#5-verification--validation-runbook)
6. [Production Hardening & Architectural Considerations](#6-production-hardening--architectural-considerations)
7. [Appendix: Environment Variables & Reference Catalog](#7-appendix-environment-variables--reference-catalog)

---

## 1. Executive Summary

In contemporary enterprise software engineering, diagnosing production incidents and resolving technical ambiguities requires engineers to traverse multiple disparate data silos:
- Historical incident post-mortems and bug tracking databases (BigQuery).
- Enterprise architecture decision records (ADRs) and compliance policies (Salesforce Files).
- Internal runtime runbooks, coding standards, and platform handbooks (Vertex AI Search).
- Official cloud provider reference architecture and API documentation (Developer Knowledge MCP).
- Open-source repository issues, pull requests, and commit histories (GitHub Copilot MCP).
- Community troubleshooting and debugging threads (Stack Exchange).

This lab demonstrates how to architect, build, deploy, and govern an **Enterprise Multi-Agent Code Assistant** leveraging the **Google Agent Development Kit (ADK 2.0)**, **Agent-to-Agent (A2A)** protocol, **Model Context Protocol (MCP)**, **Vertex AI Agent Runtime**, **Google Kubernetes Engine (GKE)**, **Cloud Run**, and **Vertex AI Memory Bank**.

### Key Architectural Capabilities
- **ADK 2.0 Graph Workflow**: Parallel fan-out orchestration across 5 specialized sub-agents with a barrier synchronization join node and authoritative synthesis.
- **Polyglot & Multi-Framework Agent Interoperability**: Orchestrates across native ADK agents and external LangGraph agents via standard A2A JSON-RPC contracts.
- **Hybrid Deployment Models**: Serverless Vertex AI Reasoning Engines (Agent Runtime), managed containers on Cloud Run, and Kubernetes-orchestrated workloads on GKE.
- **Semantic Vector Search at Scale**: Parameterized BigQuery `VECTOR_SEARCH` with `text-embedding-004` (768 dimensions) using cosine distance over historical incidents.
- **Secure 2-Legged OAuth2 & Document Parsing**: Automated token exchange with Salesforce Connected Apps to download, extract, and excerpt `.docx`, `.pdf`, `.txt`, and `.md` ADRs.
- **Cross-Session Long-Term Memory**: Persistent fact extraction, deduplication, and semantic retrieval powered by Vertex AI Memory Bank, uniquely scoped per user identity across A2A invocations.
- **Enterprise Publishing**: Registration in Gemini Enterprise / Agent Registry for enterprise discovery.

---

## 2. High-Level Design (HLD) & Architectural Workflow

### 2.1 End-to-End Multi-Agent Architecture

```mermaid
flowchart TD
    subgraph Client_Layer ["Client & Interface Layer"]
        User(["Enterprise Engineer / User"])
        GeminiApp["Gemini Enterprise App\n(Agent Registry)"]
        CLI["agents-cli / Terminal"]
    end

    subgraph Root_Orchestrator ["Root Agent: Code Assist Orchestrator (Vertex AI Agent Runtime)"]
        Intake["query_extractor Node\n(Distills Error & Loads Artifacts)"]
        MergeNode{{"JoinNode ('merge')\n(Synchronization Barrier)"}}
        Synthesizer["code_assist_synthesizer Node\n(Prioritizes Internal > Official > Community)"]
    end

    subgraph Specialist_Agents ["Specialized Sub-Agents (A2A & In-Process)"]
        subgraph Local_Specialist ["In-Process Specialist"]
            ManualAgent["manual_search_agent"]
            VAIS[("Vertex AI Search\nEngineering Handbook")]
            DKMCP["Developer Knowledge MCP\n(Official Google Docs)"]
            SkillReg[("GCP Skill Registry\nusing-developer-knowledge-mcp")]
        end

        subgraph Remote_A2A_Agents ["Remote A2A Specialists"]
            GHAgent["github_agent\n(Vertex AI Reasoning Engine)"]
            CopilotMCP["GitHub Copilot MCP"]
            
            SEAgent["stackexchange_agent\n(LangGraph on Cloud Run)"]
            SETool["StackExchangeTool"]

            BQAgent["bq-agent\n(ADK on GKE + Workload Identity)"]
            BQVector[("BigQuery VECTOR_SEARCH\ncode_assist_bugs.known_bugs")]
            EmbedModel["Vertex AI text-embedding-004"]

            SFAgent["salesforce-agent\n(ADK on Cloud Run)"]
            SFAuth["2-Legged OAuth2 / SOSL"]
            SFDoc[("Salesforce Files\nContentVersion (ADRs)")]
            MemBank[("Vertex AI Memory Bank\nAgent Engine (user_id scoped)")]
        end
    end

    User -->|Prompts / Incidents| GeminiApp
    User -->|CLI Invocations| CLI
    GeminiApp -->|Invoke Agent| Root_Orchestrator
    CLI -->|Invoke Agent| Root_Orchestrator

    Root_Orchestrator --> Intake
    Intake -->|clean_query| GHAgent
    Intake -->|clean_query| SEAgent
    Intake -->|clean_query| BQAgent
    Intake -->|clean_query| SFAgent
    Intake -->|clean_query| ManualAgent

    ManualAgent --> VAIS
    ManualAgent --> DKMCP
    ManualAgent --> SkillReg

    GHAgent --> CopilotMCP
    SEAgent --> SETool
    BQAgent --> EmbedModel
    BQAgent --> BQVector
    SFAgent --> SFAuth
    SFAuth --> SFDoc
    SFAgent <-->|Preload & Add Session| MemBank

    GHAgent -->|github_findings| MergeNode
    SEAgent -->|stackexchange_findings| MergeNode
    BQAgent -->|bug_findings| MergeNode
    SFAgent -->|salesforce_findings| MergeNode
    ManualAgent -->|manual_findings| MergeNode

    MergeNode --> Synthesizer
    Synthesizer -->|Unified Cited Resolution| GeminiApp
    Synthesizer -->|Unified Cited Resolution| CLI
```

---

### 2.2 Execution Sequence & Query Lifecycle

The following sequence diagram outlines the chronological execution lifecycle of an enterprise incident investigation:

```mermaid
sequenceDiagram
    autonumber
    actor Dev as Developer
    participant Root as Code Assist Orchestrator (ADK Graph)
    participant Intake as query_extractor
    participant BQ as bq-agent (GKE)
    participant SF as salesforce-agent (Cloud Run)
    participant GH as github-agent (Agent Runtime)
    participant SE as stackexchange-agent (Cloud Run)
    participant Manual as manual_search_agent (In-Process)
    participant Mem as Vertex AI Memory Bank
    participant Join as JoinNode (Barrier)
    participant Synth as synthesizer

    Dev->>Root: Submit Error Trace & Context (User ID: user-1)
    Root->>Intake: Execute Intake & Term Extraction
    Intake-->>Root: clean_query ("FastAPI startup 500 dependency bump")
    
    par Fan-Out to Specialists Concurrently
        Root->>+BQ: A2A Request: clean_query
        BQ->>BQ: Generate 768-dim Embedding (text-embedding-004)
        BQ->>BQ: Query BigQuery VECTOR_SEARCH (Cosine Distance)
        BQ-->>-Join: bug_findings (BUG-1001 fix & distance)
    and
        Root->>+SF: A2A Request: clean_query + Meta {user_id: user-1}
        SF->>Mem: PreloadMemoryTool(user-1)
        Mem-->>SF: Facts: "Lead Architect; Prefer concise table with File IDs"
        SF->>SF: 2LO OAuth2 Token + SOSL Query + Excerpt Extraction
        SF-->>-Join: salesforce_findings (ADR-011, ADR-014, File IDs)
        SF--)Mem: Post-Turn: add_session_to_memory (Async extraction)
    and
        Root->>+GH: A2A Request (Auth: Bearer Token)
        GH->>GH: Query GitHub Copilot MCP (Issues & PRs)
        GH-->>-Join: github_findings (Upstream Pydantic Issue)
    and
        Root->>+SE: A2A Request (JSON-RPC 2.0)
        SE->>SE: LangGraph Deterministic StackExchangeTool
        SE-->>-Join: stackexchange_findings (Community discussions)
    and
        Root->>+Manual: Search Vertex AI Search & Developer Knowledge MCP
        Manual->>Manual: Consult Handbook & GCP Skill Registry
        Manual-->>-Join: manual_findings (Internal Coding Standards)
    end

    Join->>Synth: All 5 Branches Complete -> Trigger Synthesis
    Synth->>Synth: Enforce Priority: Internal (BQ, SF, Handbook) > Official Docs > Community (GH, SE)
    Synth-->>Dev: Grounded Resolution with Exact Citations & Tailored Format
```

---

### 2.3 Core Communication Protocols & Standards

#### 1. Agent-to-Agent (A2A) Protocol
- **Discovery**: Each agent serves a standard Agent Card at `/.well-known/agent-card.json` (or `/a2a/app/.well-known/agent-card.json`). The card declares skills, input/output schemas, protocol versions (`1.0` and `0.3`), and endpoint URLs.
- **Invocation**: Standard JSON-RPC 2.0 payloads exchanged over HTTP POST (`/a2a/jsonrpc` or `/a2a/app`).
- **Backward Compatibility**: To bridge clients expecting A2A v0.3 with modern v1.0 servers, endpoints implement legacy fallback adapters (`enable_v0_3_compat=True` and dual-schema cards).

#### 2. Model Context Protocol (MCP)
- Utilized for tools requiring rich contextual interaction:
  - **GitHub Copilot MCP** (`https://api.githubcopilot.com/mcp/`): Provides specialized semantic indexing into GitHub pull requests and commit diffs.
  - **Developer Knowledge MCP** (`https://developerknowledge.googleapis.com/mcp`): Streams official, grounded Google Cloud technical documentation without hallucination.

#### 3. Enterprise Identity & Authorization
- **Google ADC & Workload Identity**: Eliminates long-lived JSON service account credentials. GKE workloads assume Google Service Accounts (`roles/bigquery.jobUser`, `roles/bigquery.dataViewer`, `roles/aiplatform.user`) transparently.
- **2-Legged OAuth (Client Credentials)**: App-to-app authentication for enterprise SaaS (Salesforce) without requiring interactive human user consent.

---

### 2.4 Long-Term Memory Architecture & Scoping

#### The Short-Term vs. Long-Term Challenge
In distributed multi-agent systems, remote sub-agents receive isolated A2A requests. By default, each conversation generates an ephemeral `context_id`, causing sub-agents to generate temporary identities (e.g. `A2A_USER_{context_id}`) and forget user-specific instructions, architectural roles, or output preferences once the turn concludes.

#### The End-to-End Solution
1. **Root Metadata Provider**: The root orchestrator inspects its caller identity and injects the verified `user_id` into the outbound A2A metadata envelope:
   ```python
   def user_id_meta_provider(ctx: InvocationContext, a2a_message) -> dict[str, str]:
       return {"user_id": ctx.user_id}
   ```
2. **Sub-Agent Request Converter**: The sub-agent extracts `metadata.user_id` and binds it directly to its execution context:
   ```python
   def _user_scoped_request_converter(request, part_converter=convert_a2a_part_to_genai_part):
       run_request = convert_a2a_request_to_agent_run_request(request, part_converter)
       forwarded_user_id = (request.metadata or {}).get("user_id")
       if forwarded_user_id:
           run_request.user_id = forwarded_user_id
       return run_request
   ```
3. **Vertex AI Memory Bank Storage**:
   - **Read Phase**: `PreloadMemoryTool` queries the user's memory bank using `(app_name, user_id)` before LLM execution, retrieving durable facts.
   - **Write Phase**: An asynchronous `after_agent_callback` triggers `add_session_to_memory()`. The managed engine analyzes the full session dialog, extracts stable persona attributes or rules, and commits them to vector storage.

---

## 3. Lab Prerequisites & Environment Setup

### 3.1 Tools and Dependencies
Execute the following commands in Google Cloud Shell or an authorized Linux terminal:

```bash
# Export baseline environment variables
export PROJECT_ID=$(gcloud config get-value project)
export REGION="us-central1"
export PROJECT_NUMBER=$(gcloud projects describe ${PROJECT_ID} --format="value(projectNumber)")

gcloud config set project ${PROJECT_ID}

# Ensure Python 3.11+ / uv is installed
curl -LsSf https://astral.sh/uv/install.sh | sh
source $HOME/.local/bin/env

# Install Google Agents CLI
uv tool install google-agents-cli
agents-cli info

# Install Terraform
wget -O - https://apt.releases.hashicorp.com/gpg | sudo gpg --dearmor -o /usr/share/keyrings/hashicorp-archive-keyring.gpg
echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/hashicorp-archive-keyring.gpg] https://apt.releases.hashicorp.com $(grep -oP '(?<=UBUNTU_CODENAME=).*' /etc/os-release || lsb_release -cs) main" | sudo tee /etc/apt/sources.list.d/hashicorp.list
sudo apt update && sudo apt install -y terraform
```

### 3.2 Enable Required Google Cloud APIs
```bash
gcloud services enable \
    aiplatform.googleapis.com \
    discoveryengine.googleapis.com \
    bigquery.googleapis.com \
    container.googleapis.com \
    run.googleapis.com \
    cloudbuild.googleapis.com \
    artifactregistry.googleapis.com
```

---

## 4. Step-by-Step Implementation Guide

### Task 1: Knowledge Store Ingestion (Vertex AI Search)
The engineering handbook (runbooks, architecture blueprints, coding guidelines) is indexed in Vertex AI Search (Discovery Engine) for high-precision document retrieval.

```bash
# 1. Create the Generic DataStore for Code Manuals
curl -X POST \
  -H "Authorization: Bearer $(gcloud auth print-access-token)" \
  -H "Content-Type: application/json" \
  -H "X-Goog-User-Project: ${PROJECT_ID}" \
  "https://discoveryengine.googleapis.com/v1/projects/${PROJECT_ID}/locations/global/collections/default_collection/dataStores?dataStoreId=code-manuals-datastore" \
  -d '{
    "displayName": "Code manuals",
    "industryVertical": "GENERIC",
    "solutionTypes": ["SOLUTION_TYPE_SEARCH"],
    "contentConfig": "CONTENT_REQUIRED"
  }'

# 2. Ingest Engineering Handbook Documents from Cloud Storage
curl -X POST \
  -H "Authorization: Bearer $(gcloud auth print-access-token)" \
  -H "Content-Type: application/json" \
  "https://discoveryengine.googleapis.com/v1/projects/${PROJECT_ID}/locations/global/collections/default_collection/dataStores/code-manuals-datastore/branches/0/documents:import" \
  -d '{
    "reconciliationMode": "INCREMENTAL",
    "gcsSource": {
      "inputUris": ["gs://'${PROJECT_ID}'-bucket/code_manuals/*"],
      "dataSchema": "content"
    }
  }'
```

---

### Task 2: GitHub Specialist Agent (Vertex AI Agent Runtime + MCP)
Deploys a specialized agent capable of searching repositories, PRs, and issues using the GitHub Copilot MCP server.

```bash
cd ~/agents/github-agent

# Create the environment configuration
cat << EOF > .env
GOOGLE_CLOUD_PROJECT=${PROJECT_ID}
GOOGLE_CLOUD_LOCATION=global
GOOGLE_GENAI_USE_VERTEXAI=True
MODEL=gemini-3.5-flash
GITHUB_PERSONAL_ACCESS_TOKEN=<YOUR_GITHUB_PAT>
GITHUB_MCP_URL=https://api.githubcopilot.com/mcp/
EOF

# Deploy to Vertex AI Agent Runtime (Reasoning Engine)
agents-cli deploy --project ${PROJECT_ID} --no-confirm-project --no-wait \
  --update-env-vars "$(grep -v '^#' .env | grep -v '^$' | grep -v '^GOOGLE_CLOUD_PROJECT' | paste -sd,)"

# Monitor deployment status until ready
agents-cli deploy --status

# Export and persist the deployed Agent Card URL
export GITHUB_AGENT_URL=$(gcloud ai reasoning-engines list --region=us-central1 --format="value(name)" | head -n 1)
# Convert reasoning engine resource to the well-known A2A card URL
export GITHUB_AGENT_URL="https://us-central1-aiplatform.googleapis.com/reasoningEngines/v1/${GITHUB_AGENT_URL}/api/a2a/app/.well-known/agent-card.json"
echo "export GITHUB_AGENT_URL='${GITHUB_AGENT_URL}'" >> ~/.bashrc
```

---

### Task 3: Stack Exchange Specialist Agent (LangGraph on Cloud Run)
Builds and deploys a deterministic LangGraph agent running `StackExchangeTool`, packaged with `a2a-sdk` 1.x and mounted on Starlette.

```bash
cd ~/agents/stackexchange-agent

# Build container image with Cloud Build
gcloud builds submit --tag ${REGION}-docker.pkg.dev/${PROJECT_ID}/agents/stackexchange-agent:latest

# Deploy to Cloud Run (publicly accessible for A2A invocations)
gcloud run deploy stackexchange-agent \
  --image ${REGION}-docker.pkg.dev/${PROJECT_ID}/agents/stackexchange-agent:latest \
  --region ${REGION} \
  --allow-unauthenticated \
  --port 8080

# Capture Service URL and configure PUBLIC_URL for A2A card discovery
export SE_URL=$(gcloud run services describe stackexchange-agent --region ${REGION} --format='value(status.url)')
gcloud run services update stackexchange-agent --region ${REGION} --set-env-vars PUBLIC_URL=${SE_URL}

export STACKEXCHANGE_AGENT_URL="${SE_URL}/.well-known/agent-card.json"
echo "export STACKEXCHANGE_AGENT_URL='${STACKEXCHANGE_AGENT_URL}'" >> ~/.bashrc

# Validate Agent Card schema
curl -sS "${STACKEXCHANGE_AGENT_URL}" | python3 -m json.tool
```

---

### Task 4: Skill Registry & Code Assistant Scaffolding
Publishes official guidance skills to the GCP Skill Registry and configures the root orchestrator.

```bash
cd ~/agents/code-assistant

# Publish the Developer Knowledge MCP skill to GCP Skill Registry
uv run python scripts/publish_skill.py \
  --project ${PROJECT_ID} \
  --location us-central1

# Configure Root Orchestrator .env
cat << EOF > .env
GOOGLE_CLOUD_PROJECT=${PROJECT_ID}
GOOGLE_CLOUD_LOCATION=global
GOOGLE_GENAI_USE_VERTEXAI=True
MODEL=gemini-3.5-flash
DATASTORE_ID=code-manuals-datastore
DEVELOPER_KNOWLEDGE_MCP_URL=https://developerknowledge.googleapis.com/mcp
SKILL_REGISTRY_LOCATION=us-central1
GITHUB_AGENT_URL=${GITHUB_AGENT_URL}
STACKEXCHANGE_AGENT_URL=${STACKEXCHANGE_AGENT_URL}
SALESFORCE_AGENT_URL=added-in-task-7
BQ_AGENT_URL=added-in-task-5
EOF
```

---

### Task 5: BigQuery Incident Specialist Agent (GKE + Vector Search)
The Bug Database agent performs semantic search over pre-populated incident records (`code_assist_bugs.known_bugs`).

#### 1. Implementation Details (`bq-agent/app/tools.py`)
The agent generates query embeddings via `text-embedding-004` (768 dimensions) and queries BigQuery:
```sql
SELECT
  base.bug_id AS bug_id,
  base.title AS title,
  base.description AS description,
  base.resolution AS resolution,
  distance
FROM VECTOR_SEARCH(
  TABLE `<project>.code_assist_bugs.known_bugs`,
  'description_embedding',
  (SELECT @query_embedding AS embedding),
  top_k => 3,
  distance_type => 'COSINE'
)
ORDER BY distance ASC
```

#### 2. Deploy to GKE
```bash
cd ~/agents/bq-agent

# Execute Terraform automation and cluster deployment
agents-cli deploy --project ${PROJECT_ID} --no-confirm-project

# Retrieve public LoadBalancer IP
export BQ_INGRESS_IP=$(kubectl get svc -n default -l app=bq-agent -o jsonpath='{.items[0].status.loadBalancer.ingress[0].ip}')
export BQ_AGENT_URL="http://${BQ_INGRESS_IP}:8080/a2a/app/.well-known/agent-card.json"
echo "export BQ_AGENT_URL='${BQ_AGENT_URL}'" >> ~/.bashrc

# Update Root Agent .env with BQ_AGENT_URL
sed -i "s#BQ_AGENT_URL=.*#BQ_AGENT_URL=${BQ_AGENT_URL}#" ~/agents/code-assistant/.env
```

---

### Task 6: Publish Orchestrator to Gemini Enterprise
Register the consolidated Code Assist root agent into Gemini Enterprise so teams can interact with it across enterprise portals.

```bash
cd ~/agents/code-assistant

# Deploy root agent to Vertex AI Agent Runtime
rm -rf .venv
agents-cli deploy --project ${PROJECT_ID} --no-confirm-project --no-wait \
  --update-env-vars "$(grep -v '^#' .env | grep -v '^$' | grep -v '^GOOGLE_CLOUD_PROJECT' | paste -sd,)"

# Publish to Gemini Enterprise Application Collection
agents-cli publish gemini-enterprise \
  --gemini-enterprise-app-id "projects/${PROJECT_NUMBER}/locations/global/collections/default_collection/engines/enterprise-app" \
  --display-name "Code Assist" \
  --description "Researches a production error across a bug database, the engineering handbook, Salesforce, GitHub, and Stack Exchange, and returns one cited fix."
```

---

### Task 7: Salesforce Knowledge Specialist Agent (Cloud Run + SOSL)
Enables semantic and full-text document search across corporate Architecture Decision Records (ADRs) stored in Salesforce Files (`ContentVersion`).

#### 1. OAuth2 Client-Credentials & SOSL Extraction (`salesforce_client.py`)
```python
# Authenticate via 2-legged OAuth 2.0 (app identity)
resp = requests.post(
    f"https://{self.domain}/services/oauth2/token",
    data={
        "grant_type": "client_credentials",
        "client_id": self.client_id,
        "client_secret": self.client_secret,
    },
    timeout=10,
)
```

#### 2. Deploy to Cloud Run & Rewire Root Agent
```bash
cd ~/agents/salesforce-agent

cat << EOF > .env
GOOGLE_CLOUD_PROJECT=${PROJECT_ID}
GOOGLE_CLOUD_LOCATION=global
GOOGLE_GENAI_USE_VERTEXAI=True
MODEL=gemini-3.5-flash
SALESFORCE_DOMAIN=<YOUR_SALESFORCE_DOMAIN>
SALESFORCE_CLIENT_ID=<YOUR_CONSUMER_KEY>
SALESFORCE_CLIENT_SECRET=<YOUR_CONSUMER_SECRET>
EOF

# Deploy service
agents-cli deploy --project ${PROJECT_ID} --region ${REGION} --no-confirm-project \
  --update-env-vars "$(grep -v '^#' .env | grep -v '^$' | grep -v '^GOOGLE_CLOUD_PROJECT' | paste -sd,)"

# Grant public invoker access
gcloud run services add-iam-policy-binding salesforce-agent \
  --region=${REGION} --member=allUsers --role=roles/run.invoker

# Obtain A2A Card URL
export SF_URL=$(gcloud run services describe salesforce-agent --region ${REGION} --format='value(status.url)')
export SALESFORCE_AGENT_URL="${SF_URL}/a2a/app/.well-known/agent-card.json"
echo "export SALESFORCE_AGENT_URL='${SALESFORCE_AGENT_URL}'" >> ~/.bashrc

# Wire into code-assistant/.env and redeploy root
sed -i "s#SALESFORCE_AGENT_URL=.*#SALESFORCE_AGENT_URL=${SALESFORCE_AGENT_URL}#" ~/agents/code-assistant/.env
cd ~/agents/code-assistant
rm -rf .venv
agents-cli deploy --project ${PROJECT_ID} --no-confirm-project --no-wait \
  --update-env-vars "$(grep -v '^#' .env | grep -v '^$' | grep -v '^GOOGLE_CLOUD_PROJECT' | paste -sd,)"
```

---

### Task 8: Long-Term Memory with Vertex AI Memory Bank
Empower the Salesforce agent to remember durable facts across completely independent sessions (e.g., developer role, preferred output formats, specific file constraints).

#### 1. Provision Agent Engine Memory Bank (`scripts/create_memory_bank.py`)
```python
import vertexai

client = vertexai.Client(project=PROJECT, location=LOCATION)
target_engine = client.agent_engines.create(
    config={"display_name": "salesforce-agent-memory"}
)
print(f"MEMORY_BANK_ID={target_engine.api_resource.name.split('/')[-1]}")
```

Execute the provisioning script:
```bash
cd ~/agents/salesforce-agent
uv run python scripts/create_memory_bank.py
```

#### 2. Update Environment & Redeploy
```bash
# Add Memory Bank IDs to salesforce-agent/.env
echo "MEMORY_BANK_ID=<OUTPUT_FROM_SCRIPT>" >> .env
echo "MEMORY_BANK_LOCATION=us-central1" >> .env

# Redeploy to Cloud Run
agents-cli deploy --project ${PROJECT_ID} --region ${REGION} --no-confirm-project \
  --update-env-vars "$(grep -v '^#' .env | grep -v '^$' | grep -v '^GOOGLE_CLOUD_PROJECT' | paste -sd,)"

# Re-grant invoker permissions
gcloud run services add-iam-policy-binding salesforce-agent \
  --region=${REGION} --member=allUsers --role=roles/run.invoker
```

---

## 5. Verification & Validation Runbook

### 5.1 Verification Matrix

| Test Scenario | Executed Command | Expected Result |
| :--- | :--- | :--- |
| **Salesforce A2A Direct** | `agents-cli run --url "$SF_URL" --mode a2a "ADR-007"` | Returns excerpt of mTLS architecture standard from Salesforce Files. |
| **End-User Memory Storing (Turn 1)** | `agents-cli run --user-id user-1 "I am the lead architect for Salesforce integrations. Remember that I prefer concise answers with file IDs when available."` | Returns initial response; persists extracted facts asynchronously in Memory Bank. |
| **Cross-Session Recall (Turn 2)** | `agents-cli run --user-id user-1 "What ADRs are in Salesforce? Keep in mind my role and preference."` | Retrieves facts without prompting; delivers a structured markdown table containing exact Salesforce File IDs (`069...`) and direct links. |
| **Full Graph Blended Incident Resolution** | `agents-cli run "FastAPI startup 500 error after dependency bump"` | Synthesizes response citing BigQuery `BUG-1001`, Salesforce `ADR-011`, and GitHub issue resolution. |

---

## 6. Production Hardening & Architectural Considerations

1. **Token Refresh Lifecycles**:
   - Salesforce does not return `expires_in` for client-credentials tokens; implement conservative in-memory caching with proactive re-authentication on HTTP 401.
2. **Network Perimeter & IAM**:
   - While public endpoints with `roles/run.invoker` (`allUsers`) facilitate sandbox interoperability, production deployments should use Cloud Run private services, generating Google OIDC identity tokens targeted to the specific service audience URL.
3. **Graceful Degradation**:
   - Each branch of the ADK graph workflow should catch network timeouts and return clear degradation notices rather than failing the entire orchestrator.
4. **Rate Limiting & Throttling**:
   - Wrap external MCP and community API calls with exponential backoff and jitter algorithms (in compliance with ADR-021).

---

## 7. Appendix: Environment Variables & Reference Catalog

### Core Environment Variables Reference

| Variable | Scope | Description |
| :--- | :--- | :--- |
| `GOOGLE_CLOUD_PROJECT` | All | GCP Project ID hosting Vertex AI, BigQuery, and Cloud Run. |
| `MODEL` | All | Foundation model utilized (`gemini-3.5-flash`). |
| `GITHUB_AGENT_URL` | `code-assistant` | Agent Card URL for GitHub Specialist (Agent Runtime). |
| `STACKEXCHANGE_AGENT_URL` | `code-assistant` | Agent Card URL for Stack Exchange (Cloud Run). |
| `BQ_AGENT_URL` | `code-assistant` | Agent Card URL for BigQuery Specialist (GKE LoadBalancer). |
| `SALESFORCE_AGENT_URL` | `code-assistant` | Agent Card URL for Salesforce Specialist (Cloud Run). |
| `DATASTORE_ID` | `code-assistant` | Discovery Engine generic DataStore ID (`code-manuals-datastore`). |
| `MEMORY_BANK_ID` | `salesforce-agent` | Vertex AI Agent Engine resource ID for persistent memory. |
| `MEMORY_BANK_LOCATION` | `salesforce-agent` | Regional endpoint for memory operations (`us-central1`). |

---
*Created as part of the Enterprise AI Agent Engineering Curriculum.*
