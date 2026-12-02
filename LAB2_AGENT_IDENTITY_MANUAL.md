# Enterprise Agent Identity Foundations — HLD, Architectural Workflows & Step-by-Step Lab Manual

This document provides the **High-Level Design (HLD)**, **End-to-End Architectural Workflows**, and **Complete Step-by-Step Lab Manual** for refactoring enterprise AI sub-agents (**GitHub Specialist Agent** and **Salesforce Specialist Agent**) to eliminate hardcoded credentials using **Google Cloud Agent Identity & Auth Manager** and **Agent Development Kit (ADK)**.

---

## Table of Contents

1. [Executive Summary & Objectives](#1-executive-summary--objectives)
2. [High-Level Design (HLD)](#2-high-level-design-hld)
   - [2.1 Problem Statement: From Static Secrets to Managed Agent Identity](#21-problem-statement-from-static-secrets-to-managed-agent-identity)
   - [2.2 Component Architecture](#22-component-architecture)
   - [2.3 Identity & Authentication Pattern Comparison](#23-identity--authentication-pattern-comparison)
   - [2.4 Least-Privilege IAM & Security Model](#24-least-privilege-iam--security-model)
3. [Architectural Workflows](#3-architectural-workflows)
   - [3.1 System Context & Topology](#31-system-context--topology)
   - [3.2 Workflow A: GitHub Agent (SPIFFE Identity + API-Key Auth Provider + MCP)](#32-workflow-a-github-agent-spiffe-identity--api-key-auth-provider--mcp)
   - [3.3 Workflow B: Salesforce Agent (Cloud Run SA + 2LO OAuth Auth Provider + SOSL)](#33-workflow-b-salesforce-agent-cloud-run-sa--2lo-oauth-auth-provider--sosl)
4. [Step-by-Step Lab Manual](#4-step-by-step-lab-manual)
   - [Task 1: Environment Setup & Prerequisites](#task-1-environment-setup--prerequisites)
   - [Task 2: Enable APIs & Create the GitHub API-Key Auth Provider](#task-2-enable-apis--create-the-github-api-key-auth-provider)
   - [Task 3: Refactor & Deploy `github-agent` with SPIFFE Agent Identity](#task-3-refactor--deploy-github-agent-with-spiffe-agent-identity)
   - [Task 4: Create the Salesforce 2-Legged OAuth (2LO) Auth Provider](#task-4-create-the-salesforce-2-legged-oauth-2lo-auth-provider)
   - [Task 5: Refactor & Deploy `salesforce-agent` on Cloud Run](#task-5-refactor--deploy-salesforce-agent-on-cloud-run)
5. [Troubleshooting & Operational Runbook](#5-troubleshooting--operational-runbook)
6. [Production Hardening & Architectural Considerations](#6-production-hardening--architectural-considerations)
7. [Appendix: Environment Variables & Reference Catalog](#7-appendix-environment-variables--reference-catalog)

---

## 1. Executive Summary & Objectives

In initial enterprise prototypes, AI agents frequently authenticate to external SaaS tools and Model Context Protocol (MCP) servers using static secrets injected via `.env` files or container environment variables (such as a GitHub Personal Access Token or a Salesforce Connected App Consumer Key/Secret). Storing long-lived master credentials inside agent runtimes creates secret sprawl, rotation risk, and overly broad blast radii.

This lab upgrades two **Agent-to-Agent (A2A)** specialist agents to **zero-embedded-secret** architectures using **Google Cloud Agent Identity Auth Manager** and **Google ADK (`google-adk[gcp,agent-identity]`)**:

1. **`github-agent` (Vertex AI Agent Runtime)**: Uses a cryptographically attested **SPIFFE Agent Identity** (`principal://agents.global.org-<ORG_ID>.system.id.goog/...`) to retrieve an API key from an Auth Provider and authenticate outbound MCP requests to the GitHub Copilot MCP server.
2. **`salesforce-agent` (Cloud Run)**: Uses its **Cloud Run Service Account** identity to request fresh **2-Legged OAuth (Client Credentials)** access tokens from an Auth Provider, searching enterprise Architecture Decision Records (ADRs) and engineering policies in **Salesforce Files** via SOSL.

---

## 2. High-Level Design (HLD)

### 2.1 Problem Statement: From Static Secrets to Managed Agent Identity

| Dimension | Legacy Approach (Lab 1 Starter) | Target Architecture (Lab 2 Solution) |
| :--- | :--- | :--- |
| **Secret Storage** | Plaintext `.env` / runtime environment variables (`GITHUB_PERSONAL_ACCESS_TOKEN`, `SALESFORCE_CLIENT_SECRET`) | Centralized **Agent Identity Auth Providers** (`agentidentity.googleapis.com`) |
| **Token Lifecycle** | Custom application-side token exchange, caching, and 401 retry boilerplate | Delegated to **Agent Identity Credentials Service** (`agentidentitycredentials.googleapis.com`) and ADK `CredentialManager` |
| **Workload Identity** | Shared/implicit runtime credentials | **SPIFFE Agent Identity** (Agent Runtime) or dedicated **Cloud Run Service Account** |
| **Access Governance** | Anyone with container inspect / env read access can extract raw SaaS credentials | Per-provider IAM policies (`roles/agentidentity.user`) audited via Cloud Audit Logs |
| **Code Footprint** | Tightly coupled OAuth/token plumbing inside tool and client classes | Declarative `GcpAuthProviderScheme` + `AuthenticatedFunctionTool` / `McpToolset` |

### 2.2 Component Architecture

1. **A2A Client / Orchestrator (`agents-cli` or Root `code-assistant` Agent)**
   - Communicates with specialist sub-agents over HTTPS using the **A2A protocol** (`/a2a/<app_name>` and `/.well-known/agent-card.json`).
   - Attaches Google Cloud identity/bearer tokens for authenticated ingress.
2. **GitHub Specialist Agent (`github-agent`)**
   - Hosted on **Vertex AI Agent Runtime (Reasoning Engine)** with `identityType: AGENT_IDENTITY`.
   - Built with Google ADK (`Agent` + `Gemini` + `McpToolset`).
   - Exposes filtered read-only GitHub MCP tools (`search_repositories`, `search_issues`, `list_issues`).
3. **Salesforce Specialist Agent (`salesforce-agent`)**
   - Hosted on **Google Cloud Run** (`FastAPI` + `uvicorn` + ADK `Runner` + `PreloadMemoryTool`).
   - Uses `AuthenticatedFunctionTool` to inject resolved OAuth tokens into `search_salesforce` prior to invocation.
   - Executes SOSL `FIND {...} IN ALL FIELDS RETURNING ContentVersion(...)` queries and enriches top-K `.docx`/`.pdf`/`.txt`/`.md` hits with 1,500-character contextual snippets.
4. **Google Cloud Agent Identity & Auth Manager**
   - **Control Plane (`agentidentity.googleapis.com`)**: Stores Auth Provider configurations (`github-mcp-auth-provider` for API Key; `salesforce-2lo-auth-provider` for 2-Legged OAuth) and enforces resource-level IAM policies.
   - **Data Plane (`agentidentitycredentials.googleapis.com`)**: Validates the caller's Google Cloud identity (`RetrieveCredentials`), performs upstream 2LO token exchanges with Salesforce when needed, and returns short-lived credentials to ADK's `GcpAuthProvider`.

### 2.3 Identity & Authentication Pattern Comparison

| Attribute | `github-agent` | `salesforce-agent` |
| :--- | :--- | :--- |
| **Compute Platform** | Vertex AI Agent Runtime (`ReasoningEngine`) | Google Cloud Run (`Service`) |
| **Workload Identity** | SPIFFE Principal (`principal://agents.global.org-<ORG_ID>.system.id.goog/resources/aiplatform/projects/<PROJECT_NUMBER>/locations/<REGION>/reasoningEngines/<ENGINE_ID>`) | IAM Service Account (`serviceAccount:<PROJECT_NUMBER>-compute@developer.gserviceaccount.com` or custom SA) |
| **Auth Provider Type** | API Key (`--api-key`) | 2-Legged OAuth / Client Credentials (`--two-legged-oauth-*`) |
| **ADK Tool Integration** | `McpToolset` with `auth_scheme=GcpAuthProviderScheme(...)` + `header_provider` | `AuthenticatedFunctionTool` with `AuthConfig(auth_scheme=GcpAuthProviderScheme(...))` |
| **External Target** | GitHub Copilot Remote MCP (`https://api.githubcopilot.com/mcp/`) | Salesforce REST/SOSL API (`https://<SALESFORCE_DOMAIN>/services/data/v62.0/search`) |

### 2.4 Least-Privilege IAM & Security Model

- **Auth Provider Resource IAM (`roles/agentidentity.user`)**:
  - Grants `agentidentity.authProviders.retrieveCredentials` and `agentidentity.authProviders.exchangeCredentials` **only** on the specific Auth Provider resource needed by each agent.
  - Bound to `github-agent`'s SPIFFE principal on `github-mcp-auth-provider`, and to `salesforce-agent`'s Cloud Run Service Account on `salesforce-2lo-auth-provider` (never cross-granted).
- **Project-Level Supporting Roles**:
  - `roles/aiplatform.user` — Invoke Gemini models on Vertex AI.
  - `roles/serviceusage.serviceUsageConsumer` — Required to call Agent Identity Credentials API quotas/endpoints.
  - `roles/logging.logWriter`, `roles/cloudtrace.agent`, `roles/monitoring.metricWriter` — Emit structured logs, OpenTelemetry traces, and metrics.
- **Ingress Protection**:
  - Cloud Run deploys with `--no-allow-unauthenticated` and `--no-iap` so A2A callers authenticate directly with IAM identity tokens.

---

## 3. Architectural Workflows

### 3.1 System Context & Topology

```mermaid
flowchart TB
    Caller["User / Root Orchestrator Agent\n(agents-cli A2A Client)"]

    subgraph GCP ["Google Cloud Project (us-central1 / global)"]
        subgraph RuntimeA ["Vertex AI Agent Runtime"]
            GHAgent["github-agent\nADK + McpToolset\nIdentity: SPIFFE Principal"]
        end

        subgraph RuntimeB ["Google Cloud Run"]
            SFAgent["salesforce-agent\nFastAPI + ADK + AuthenticatedFunctionTool\nIdentity: Cloud Run Service Account"]
        end

        subgraph AuthMgr ["Agent Identity & Auth Manager"]
            GHProv["github-mcp-auth-provider\n(API Key Auth Provider)"]
            SFProv["salesforce-2lo-auth-provider\n(2-Legged OAuth Auth Provider)"]
            CredSvc["Credentials Service\n(agentidentitycredentials.googleapis.com)"]
        end

        Gemini["Vertex AI Gemini API\n(gemini-3.5-flash)"]
    end

    subgraph External ["External SaaS & Tool Endpoints"]
        GHMCP["GitHub Copilot MCP Server\nhttps://api.githubcopilot.com/mcp/"]
        SFOAuth["Salesforce OAuth2 Token Endpoint\n/services/oauth2/token"]
        SFRest["Salesforce Files REST / SOSL API\n/services/data/v62.0/search & VersionData"]
    end

    Caller -->|"A2A HTTPS + Bearer Token"| GHAgent
    Caller -->|"A2A HTTPS + Identity Token"| SFAgent

    GHAgent -->|"GenerateContent"| Gemini
    SFAgent -->|"GenerateContent"| Gemini

    GHAgent -->|"RetrieveCredentials (SPIFFE)"| CredSvc
    SFAgent -->|"RetrieveCredentials (Service Account)"| CredSvc

    CredSvc -->|"IAM Check + Read Key"| GHProv
    CredSvc -->|"IAM Check + Read Client Config"| SFProv
    CredSvc -->|"POST grant_type=client_credentials"| SFOAuth

    GHAgent -->|"Streamable HTTP MCP + Bearer PAT"| GHMCP
    SFAgent -->|"SOSL Search + File Download + Bearer Token"| SFRest
```

### 3.2 Workflow A: GitHub Agent (SPIFFE Identity + API-Key Auth Provider + MCP)

```mermaid
sequenceDiagram
    autonumber
    participant Client as A2A Client (agents-cli)
    participant Engine as github-agent (Agent Runtime)
    participant LLM as Vertex AI (Gemini)
    participant CredMgr as ADK CredentialManager / GcpAuthProvider
    participant AuthMgr as Agent Identity Credentials API
    participant MCP as GitHub Copilot MCP Server

    Client->>Engine: POST /a2a/agent (Query: "List all my open GitHub issues")
    Engine->>CredMgr: Resolve tools from McpToolset (GcpAuthProviderScheme)
    CredMgr->>AuthMgr: RetrieveCredentials(github-mcp-auth-provider) [SPIFFE Identity]
    AuthMgr-->>CredMgr: Return Authorization Bearer credential (GitHub PAT)
    CredMgr->>MCP: Initialize MCP session & list filtered tools (Authorization: Bearer <token>)
    MCP-->>Engine: Tool schemas (search_repositories, search_issues, list_issues)
    Engine->>LLM: User query + MCP tool declarations
    LLM-->>Engine: FunctionCall: list_issues(...)
    Engine->>MCP: Call list_issues via header_provider (Authorization: Bearer <token>)
    MCP-->>Engine: Issue records JSON
    Engine->>LLM: Tool response payload
    LLM-->>Engine: Concise answer citing repositories & issue numbers
    Engine-->>Client: A2A Task Artifact / Message response
```

### 3.3 Workflow B: Salesforce Agent (Cloud Run SA + 2LO OAuth Auth Provider + SOSL)

```mermaid
sequenceDiagram
    autonumber
    participant Client as A2A Client (agents-cli)
    participant CR as salesforce-agent (Cloud Run)
    participant LLM as Vertex AI (Gemini)
    participant AuthTool as AuthenticatedFunctionTool / GcpAuthProvider
    participant AuthMgr as Agent Identity Credentials API
    participant SFOAuth as Salesforce OAuth2 (/services/oauth2/token)
    participant SFAPI as Salesforce REST/SOSL API

    Client->>CR: POST /a2a/app (Query: "Search for ADRs about timeouts")
    CR->>LLM: Prompt + search_salesforce declaration + PreloadMemoryTool
    LLM-->>CR: FunctionCall: search_salesforce(query="architecture decision records timeouts")
    CR->>AuthTool: Intercept call before executing search_salesforce()
    AuthTool->>AuthMgr: RetrieveCredentials(salesforce-2lo-auth-provider) [Cloud Run SA]
    alt Token Pending / Cache Miss
        AuthMgr->>SFOAuth: POST grant_type=client_credentials (client_id, client_secret)
        SFOAuth-->>AuthMgr: 200 OK (access_token)
        AuthTool->>AuthMgr: Poll RetrieveCredentials until success
    end
    AuthMgr-->>AuthTool: Return HttpAuth Bearer token
    AuthTool->>CR: Inject credential: AuthCredential into search_salesforce(query, credential)
    CR->>SFAPI: GET /services/data/v62.0/search?q=FIND {...} RETURNING ContentVersion(...)
    SFAPI-->>CR: Matching ContentVersion IDs & metadata
    loop Top-K Hits (K <= 5)
        CR->>SFAPI: GET /sobjects/ContentVersion/{Id}/VersionData
        SFAPI-->>CR: Raw .docx / .pdf / .txt / .md bytes
        CR->>CR: Extract plain text (python-docx / pypdf) & build 1500-char excerpt
    end
    CR->>LLM: Return {'status': 'success', 'data': [{'name', 'url', 'snippet'}]}
    LLM-->>CR: Synthesized answer citing ADR titles, URLs, and quoted snippets
    CR-->>Client: A2A response + background session memory persistence
```

---

## 4. Step-by-Step Lab Manual

### Task 1: Environment Setup & Prerequisites

1. **Authenticate `gcloud` and Application Default Credentials (ADC)**:
   ```bash
   gcloud auth login
   gcloud auth application-default login
   ```

2. **Configure project, region, and organization environment variables**:
   ```bash
   export PROJECT_ID="YOUR_PROJECT_ID"
   export LOCATION="us-central1"
   export REGION="us-central1"

   gcloud config set project "${PROJECT_ID}"
   export PROJECT_NUMBER=$(gcloud projects describe "${PROJECT_ID}" --format='value(projectNumber)')
   export ORGANIZATION_ID=$(gcloud projects get-ancestors "${PROJECT_ID}" --format=json | jq -r '.[] | select(.type=="organization") | .id')

   echo "Project: ${PROJECT_ID} (${PROJECT_NUMBER}), Org: ${ORGANIZATION_ID}, Location: ${LOCATION}, Agents: ${REGION}"
   ```

3. **Stage lab prerequisites and verify `agents-cli` (`>= 1.0.0`)**:
   ```bash
   export PATH="$HOME/.local/bin:$PATH"
   gcloud storage cp -r "gs://${PROJECT_ID}-bucket/apex_labs" .
   bash apex_labs/lab2_prereqs.sh
   agents-cli info
   ```

---

### Task 2: Enable APIs & Create the GitHub API-Key Auth Provider

1. **Enable the Agent Identity, STS, IAM Credentials, and Vertex AI APIs**:
   ```bash
   gcloud services enable \
     iam.googleapis.com \
     agentidentity.googleapis.com \
     aiplatform.googleapis.com \
     agentidentitycredentials.googleapis.com \
     iamcredentials.googleapis.com \
     sts.googleapis.com \
     --project="${PROJECT_ID}"
   ```

2. **Capture your GitHub Personal Access Token (without echoing it to shell history) and create the API-Key Auth Provider**:
   ```bash
   read -rs GITHUB_PAT && echo
   # Paste your GitHub PAT (ghp_...) and press Enter

   gcloud alpha agent-identity auth-providers create github-mcp-auth-provider \
     --project="${PROJECT_ID}" \
     --location="${LOCATION}" \
     --api-key="${GITHUB_PAT}"
   ```

3. **Verify the Auth Provider is `ENABLED` and export its URI**:
   ```bash
   gcloud alpha agent-identity auth-providers list \
     --project="${PROJECT_ID}" \
     --location="${LOCATION}"

   export GITHUB_AUTH_PROVIDER_URI="projects/${PROJECT_ID}/locations/${LOCATION}/authProviders/github-mcp-auth-provider"
   echo "${GITHUB_AUTH_PROVIDER_URI}"
   ```

---

### Task 3: Refactor & Deploy `github-agent` with SPIFFE Agent Identity

1. **Update `~/agents/github-agent/.env` to remove `GITHUB_PERSONAL_ACCESS_TOKEN` and reference `GITHUB_AUTH_PROVIDER_URI`**:
   ```bash
   cd ~/agents/github-agent
   cat << EOF > .env
   GOOGLE_CLOUD_PROJECT=${PROJECT_ID}
   GOOGLE_CLOUD_LOCATION=global
   GOOGLE_GENAI_USE_VERTEXAI=True
   MODEL=gemini-3.5-flash
   GITHUB_MCP_URL=https://api.githubcopilot.com/mcp/
   GITHUB_AUTH_PROVIDER_URI=projects/${PROJECT_ID}/locations/${LOCATION}/authProviders/github-mcp-auth-provider
   EOF
   ```

2. **Refactor `~/agents/github-agent/agent/agent.py`** to register `GcpAuthProvider`, define `GcpAuthProviderScheme`, and pass resolved credentials to `McpToolset` via `header_provider`:
   ```python
   import inspect
   import os

   from dotenv import load_dotenv
   from google.adk.agents import Agent
   from google.adk.apps import App
   from google.adk.auth.credential_manager import CredentialManager
   from google.adk.integrations.agent_identity import GcpAuthProvider, GcpAuthProviderScheme
   from google.adk.models import Gemini
   from google.adk.tools.mcp_tool import McpToolset, StreamableHTTPConnectionParams
   from google.genai import types

   load_dotenv()

   MODEL = os.getenv("MODEL", "gemini-2.5-flash")
   GITHUB_MCP_URL = os.getenv("GITHUB_MCP_URL", "https://api.githubcopilot.com/mcp/")
   GITHUB_AUTH_PROVIDER_URI = os.getenv("GITHUB_AUTH_PROVIDER_URI", "")
   GITHUB_TOOL_FILTER = ["search_repositories", "search_issues", "list_issues"]

   # Register Google Cloud Auth Provider with ADK CredentialManager
   _provider = GcpAuthProvider()
   if hasattr(CredentialManager, "register_auth_provider"):
       CredentialManager.register_auth_provider(_provider)
   elif hasattr(CredentialManager, "register_credential_provider"):
       CredentialManager.register_credential_provider(_provider)

   # Point ADK at the Agent Identity Auth Provider resource
   github_auth_scheme = GcpAuthProviderScheme(name=GITHUB_AUTH_PROVIDER_URI)


   def github_mcp_toolset() -> McpToolset:
       """MCP toolset for the GitHub server, authenticated via Auth Manager."""
       toolset = None

       def github_header_provider(readonly_ctx) -> dict[str, str]:
           if not toolset or not toolset.get_auth_config():
               return {}
           auth_config = toolset.get_auth_config()
           cred = None
           if readonly_ctx and hasattr(readonly_ctx, "get_credential"):
               cred = readonly_ctx.get_credential(auth_config.credential_key)
           if not cred:
               cred = auth_config.exchanged_auth_credential
           if not cred or not cred.http:
               return {}
           token = None
           if cred.http.credentials and cred.http.credentials.token:
               token = cred.http.credentials.token
           elif cred.http.additional_headers:
               token = cred.http.additional_headers.get(
                   "X-API-Key"
               ) or cred.http.additional_headers.get("X-GOOG-API-KEY")
           if token:
               return {"Authorization": f"Bearer {token}"}
           return {}

       toolset = McpToolset(
           connection_params=StreamableHTTPConnectionParams(url=GITHUB_MCP_URL),
           auth_scheme=github_auth_scheme,
           tool_filter=GITHUB_TOOL_FILTER,
           header_provider=github_header_provider,
       )
       return toolset
   ```

3. **Deploy `github-agent` to Vertex AI Agent Runtime with `AGENT_IDENTITY` enabled**:
   > **Note**: Provisioning `identityType: AGENT_IDENTITY` first and patching source code in a second step avoids simultaneous identity+code creation races on Reasoning Engine.
   ```bash
   cd ~/agents/github-agent
   chmod +x ./deploy_with_identity.sh
   REGION="${REGION}" \
     A2A_APP_NAME="agent" \
     AUTH_PROVIDER_NAME="github-mcp-auth-provider" \
     DISPLAY_NAME="github-agent-v2" \
     ./deploy_with_identity.sh
   ```

4. **Resolve the Reasoning Engine ID and SPIFFE `effectiveIdentity`**:
   ```bash
   export GITHUB_ENGINE_ID="YOUR_REASONING_ENGINE_ID"  # Printed by deploy_with_identity.sh
   export GITHUB_AGENT_IDENTITY="principal://$(curl -s -H "Authorization: Bearer $(gcloud auth print-access-token)" \
     "https://${REGION}-aiplatform.googleapis.com/v1beta1/projects/${PROJECT_NUMBER}/locations/${REGION}/reasoningEngines/${GITHUB_ENGINE_ID}" \
     | python3 -c 'import sys, json; print(json.load(sys.stdin)["spec"]["effectiveIdentity"])')"

   export GITHUB_AGENT_URL="https://${REGION}-aiplatform.googleapis.com/v1/projects/${PROJECT_NUMBER}/locations/${REGION}/reasoningEngines/${GITHUB_ENGINE_ID}"
   echo "Identity: ${GITHUB_AGENT_IDENTITY}"
   echo "URL:      ${GITHUB_AGENT_URL}"
   ```

5. **Authorize the SPIFFE Agent Identity (and your lab user) on `github-mcp-auth-provider`**:
   ```bash
   gcloud alpha agent-identity auth-providers add-iam-policy-binding github-mcp-auth-provider \
     --project="${PROJECT_ID}" \
     --location="${LOCATION}" \
     --member="${GITHUB_AGENT_IDENTITY}" \
     --role="roles/agentidentity.user"

   gcloud alpha agent-identity auth-providers add-iam-policy-binding github-mcp-auth-provider \
     --project="${PROJECT_ID}" \
     --location="${LOCATION}" \
     --member="user:YOUR_LAB_EMAIL" \
     --role="roles/agentidentity.user"
   ```

6. **Test `github-agent` over A2A**:
   ```bash
   agents-cli run \
     --url "${GITHUB_AGENT_URL}" \
     --mode a2a \
     --app-name agent \
     "List all my open GitHub issues"
   ```

---

### Task 4: Create the Salesforce 2-Legged OAuth (2LO) Auth Provider

1. **Set your Salesforce My Domain, Consumer Key, and Consumer Secret**:
   ```bash
   export SF_DOMAIN="your-org.develop.my.salesforce.com"  # Bare host, no https://
   export SF_CLIENT_ID="YOUR_CONNECTED_APP_CONSUMER_KEY"
   read -rs SF_CLIENT_SECRET && echo
   # Paste your Connected App Consumer Secret and press Enter
   ```

2. **Create `salesforce-2lo-auth-provider` in Auth Manager**:
   ```bash
   gcloud alpha agent-identity auth-providers create salesforce-2lo-auth-provider \
     --project="${PROJECT_ID}" \
     --location="${LOCATION}" \
     --two-legged-oauth-client-id="${SF_CLIENT_ID}" \
     --two-legged-oauth-client-secret="${SF_CLIENT_SECRET}" \
     --two-legged-oauth-token-url="https://${SF_DOMAIN}/services/oauth2/token"
   ```

3. **Verify both Auth Providers are `ENABLED`**:
   ```bash
   gcloud alpha agent-identity auth-providers list \
     --project="${PROJECT_ID}" \
     --location="${LOCATION}"

   export SALESFORCE_AUTH_PROVIDER_URI="projects/${PROJECT_ID}/locations/${LOCATION}/authProviders/salesforce-2lo-auth-provider"
   echo "${SALESFORCE_AUTH_PROVIDER_URI}"
   ```

---

### Task 5: Refactor & Deploy `salesforce-agent` on Cloud Run

1. **Add the `agent-identity` extra to `pyproject.toml` and update `uv.lock`**:
   ```bash
   cd ~/agents/salesforce-agent
   sed -i 's/google-adk\[gcp\]/google-adk[gcp,agent-identity]/' pyproject.toml
   uv lock
   ```

2. **Update `~/agents/salesforce-agent/.env` to remove `SALESFORCE_CLIENT_ID` and `SALESFORCE_CLIENT_SECRET`**:
   ```bash
   cat << EOF > .env
   GOOGLE_CLOUD_PROJECT=${PROJECT_ID}
   GOOGLE_CLOUD_LOCATION=global
   GOOGLE_GENAI_USE_VERTEXAI=True
   MODEL=gemini-3.5-flash
   SALESFORCE_DOMAIN=${SF_DOMAIN}
   SALESFORCE_AUTH_PROVIDER_URI=${SALESFORCE_AUTH_PROVIDER_URI}
   EOF
   ```

3. **Refactor `app/salesforce_client.py` into a credential-free client**:
   Replace the legacy `SalesforceClient` methods (`__init__` with `client_id`/`client_secret`, `authenticate`, and `instance_url` parameters) so `SalesforceClient` holds **only** `domain` and `api_version`, deriving `self.instance_url = f"https://{self.domain}"`:
   ```python
   class SalesforceClient:
       """Credential-free client to search Salesforce Files."""

       def __init__(
           self,
           domain: str,
           api_version: str | None = None,
       ):
           self.domain = domain.replace("https://", "").replace("http://", "").strip("/")
           self.api_version = api_version or _DEFAULT_API_VERSION
           self.instance_url = f"https://{self.domain}"

       def download_version_text(
           self, access_token: str, version_id: str, name: str
       ) -> str:
           resp = requests.get(
               f"{self.instance_url}/services/data/{self.api_version}"
               f"/sobjects/ContentVersion/{version_id}/VersionData",
               headers={"Authorization": f"Bearer {access_token}"},
               timeout=_CONTENT_TIMEOUT_SECONDS,
           )
           _raise_for_status(resp)
           return _extract_text(name, resp.content)

       def search_files(self, access_token: str, query: str) -> list:
           resp = requests.get(
               f"{self.instance_url}/services/data/{self.api_version}/search",
               headers={"Authorization": f"Bearer {access_token}"},
               params={"q": _build_sosl(query)},
               timeout=_TIMEOUT_SECONDS,
           )
           _raise_for_status(resp)

           documents = []
           for i, record in enumerate(resp.json().get("searchRecords", [])):
               version_id = record.get("Id")
               document_id = record.get("ContentDocumentId")
               name = _file_name(record.get("Title"), record.get("FileExtension"))
               snippet = ""
               if i < _ENRICH_TOP_K and version_id:
                   try:
                       text = self.download_version_text(access_token, version_id, name)
                       snippet = _build_excerpt(text, query)
                   except Exception:
                       snippet = ""
               documents.append(
                   {
                       "name": name,
                       "url": (
                           f"{self.instance_url}/lightning/r/ContentDocument/{document_id}/view"
                           if document_id
                           else self.instance_url
                       ),
                       "snippet": snippet,
                   }
               )
           return documents
   ```
   > **Important**: Ensure the legacy `__init__(self, domain, client_id, client_secret, ...)` and `authenticate()` methods at the bottom of `SalesforceClient` are completely deleted, not left below the new methods—otherwise Python overwrites `__init__` and raises `TypeError` on container startup.

4. **Refactor `app/tools.py` to use `GcpAuthProvider` and `AuthenticatedFunctionTool`**:
   ```python
   import os

   from google.adk.auth.auth_credential import AuthCredential
   from google.adk.auth.auth_tool import AuthConfig
   from google.adk.auth.credential_manager import CredentialManager
   from google.adk.integrations.agent_identity import (
       GcpAuthProvider,
       GcpAuthProviderScheme,
   )
   from google.adk.tools.authenticated_function_tool import AuthenticatedFunctionTool

   from app.salesforce_client import SalesforceClient

   SALESFORCE_AUTH_PROVIDER_URI = os.environ["SALESFORCE_AUTH_PROVIDER_URI"]

   CredentialManager.register_auth_provider(GcpAuthProvider())
   salesforce_auth_config = AuthConfig(
       auth_scheme=GcpAuthProviderScheme(name=SALESFORCE_AUTH_PROVIDER_URI)
   )


   def _extract_token(credential: AuthCredential) -> str | None:
       """Pulls the access token out of the credential Auth Manager resolved."""
       if not credential:
           return None
       if credential.oauth2 and credential.oauth2.access_token:
           return credential.oauth2.access_token
       if (
           credential.http
           and credential.http.credentials
           and credential.http.credentials.token
       ):
           return credential.http.credentials.token
       if credential.http and credential.http.additional_headers:
           h = credential.http.additional_headers
           return (
               h.get("X-API-Key")
               or h.get("X-GOOG-API-KEY")
               or h.get("Authorization", "").replace("Bearer ", "")
               or None
           )
       return None


   def build_search_salesforce(client: SalesforceClient):
       def search_salesforce(query: str, credential: AuthCredential) -> dict:
           """Searches the company's Salesforce document library (Files)."""
           access_token = _extract_token(credential)
           if not access_token:
               return {
                   "status": "error",
                   "error_message": "Salesforce auth failed: no token from Auth Manager.",
               }

           try:
               documents = client.search_files(access_token, query)
           except Exception as e:
               return {
                   "status": "error",
                   "error_message": f"Salesforce search failed: {e}",
               }

           return {
               "status": "success",
               "query": query,
               "data": documents,
           }

       return AuthenticatedFunctionTool(
           func=search_salesforce, auth_config=salesforce_auth_config
       )
   ```

5. **Update `app/agent.py` to instantiate `SalesforceClient` without credentials**:
   ```python
   SALESFORCE_DOMAIN = os.environ["SALESFORCE_DOMAIN"]

   salesforce_client = SalesforceClient(
       domain=SALESFORCE_DOMAIN,
       api_version=os.environ.get("SALESFORCE_API_VERSION"),
   )
   search_salesforce = build_search_salesforce(salesforce_client)
   ```

6. **Redeploy `salesforce-agent` to Cloud Run and poll until ready**:
   ```bash
   cd ~/agents/salesforce-agent
   agents-cli deploy --project "${PROJECT_ID}" --region "${REGION}" \
     --no-confirm-project --no-wait \
     --update-env-vars "$(grep -v '^#' .env | grep -v '^$' | grep -v '^GOOGLE_CLOUD_PROJECT' | paste -sd,)"

   # Poll until the service reports ready:
   agents-cli deploy --status
   ```

7. **Grant the Cloud Run Service Account (and lab user) access to `salesforce-2lo-auth-provider`**:
   ```bash
   export SF_SA=$(gcloud run services describe salesforce-agent \
     --region "${REGION}" \
     --format='value(spec.template.spec.serviceAccountName)')
   echo "${SF_SA}"

   # Authorize the Cloud Run Service Account on the 2LO Auth Provider
   gcloud alpha agent-identity auth-providers add-iam-policy-binding salesforce-2lo-auth-provider \
     --project="${PROJECT_ID}" \
     --location="${LOCATION}" \
     --member="serviceAccount:${SF_SA}" \
     --role="roles/agentidentity.user"

   # Ensure serviceUsageConsumer on the project so the SA can call Agent Identity APIs
   gcloud projects add-iam-policy-binding "${PROJECT_ID}" \
     --member="serviceAccount:${SF_SA}" \
     --role="roles/serviceusage.serviceUsageConsumer" \
     --condition=None

   # Authorize your user account for local testing
   gcloud alpha agent-identity auth-providers add-iam-policy-binding salesforce-2lo-auth-provider \
     --project="${PROJECT_ID}" \
     --location="${LOCATION}" \
     --member="user:YOUR_LAB_EMAIL" \
     --role="roles/agentidentity.user"
   ```

8. **Disable IAP, remove any residual secret env vars from earlier revisions, and test over A2A**:
   ```bash
   gcloud run services update salesforce-agent \
     --region="${REGION}" \
     --no-iap \
     --remove-env-vars="SALESFORCE_CLIENT_ID,SALESFORCE_CLIENT_SECRET"

   export SF_URL=$(gcloud run services describe salesforce-agent \
     --region "${REGION}" \
     --format='value(status.url)')

   # Allow ~60 seconds after IAM binding for policy propagation, then query:
   agents-cli run \
     --url "${SF_URL}" \
     --mode a2a \
     "Search for any architecture decision records about timeouts."
   ```

9. **Expected Output**:
   The agent resolves a fresh 2LO token from `salesforce-2lo-auth-provider`, searches Salesforce Files via SOSL, downloads the top `.docx` documents, and cites:
   - **`ADR-014: Async I/O & Timeout Standards.docx`** (Platform Engineering standards for async handlers and outbound request deadlines)
   - **`Policy: Database Connection Pooling & Limits.docx`** (Bounded pool acquisition timeouts and fail-fast overflow limits)

---

## 5. Troubleshooting & Operational Runbook

| Symptom | Root Cause | Resolution |
| :--- | :--- | :--- |
| **Cloud Run fails startup (`PORT=8080` timeout)** | `TypeError: SalesforceClient.__init__() missing 2 required positional arguments: 'client_id' and 'client_secret'` due to duplicate legacy methods left in `app/salesforce_client.py`, or missing `google-adk[agent-identity]` in `uv.lock`. | Remove the legacy `__init__` / `authenticate` methods in `app/salesforce_client.py`, run `uv lock`, and redeploy. |
| **A2A query returns an empty response immediately after IAM binding** | `403 IAM_PERMISSION_DENIED` on `agentidentity.authProviders.retrieveCredentials` while IAM policy bindings propagate (~60s), or missing `roles/serviceusage.serviceUsageConsumer` on the project. | Verify `gcloud alpha agent-identity auth-providers get-iam-policy salesforce-2lo-auth-provider --location=${LOCATION}`, confirm `roles/serviceusage.serviceUsageConsumer`, wait 60 seconds, and retry `agents-cli run`. |
| **`CONNECTOR_AUTH_TOKEN_EXCHANGE_ERROR` in Cloud Run logs** | Invalid Salesforce Consumer Key, Consumer Secret, Token URL (`https://<SF_DOMAIN>/services/oauth2/token`), or Connected App lacks Client Credentials Run-As User enabled. | Recreate or update `salesforce-2lo-auth-provider` with verified Connected App credentials and ensure the Run-As user has **Query All Files** permission in Salesforce. |
| **`agents-cli run` receives HTML sign-in redirect or `401/403` before hitting FastAPI** | Identity-Aware Proxy (IAP) is enabled on Cloud Run, intercepting the bearer identity token sent by `agents-cli`. | Run `gcloud run services update salesforce-agent --region=${REGION} --no-iap`. |
| **Agent Runtime deploy fails with `"failed to start and cannot serve traffic"`** | Setting `identityType: AGENT_IDENTITY` in the same API call that uploads source code, or missing `roles/aiplatform.user` on the Reasoning Engine service agent. | Use the two-step pattern in `deploy_with_identity.sh`: create the Reasoning Engine with `identityType: AGENT_IDENTITY` first, grant IAM roles to the resulting SPIFFE principal, then `PATCH` source code without `identityType` in `updateMask`. |

---

## 6. Production Hardening & Architectural Considerations

1. **Dedicated Least-Privilege Cloud Run Service Accounts**:
   - In production, replace the default Compute Engine service account (`<PROJECT_NUMBER>-compute@developer.gserviceaccount.com`) with a dedicated per-agent service account (e.g., `salesforce-agent-sa@<PROJECT_ID>.iam.gserviceaccount.com`) via `agents-cli deploy --service-account=...` so `roles/agentidentity.user` on `salesforce-2lo-auth-provider` cannot be inherited by unrelated workloads in the project.
2. **Cloud Run Native SPIFFE Agent Identity (Preview)**:
   - Cloud Run also supports assigning system-managed SPIFFE identities directly (`gcloud beta run services update <SERVICE> --functional-type=agent --identity-type=agent-identity`), unifying identity formats (`principal://agents.global.org-<ORG_ID>.system.id.goog/...`) across Vertex AI Agent Runtime and Cloud Run and enabling automatic registration in **Agent Registry**.
3. **2LO vs. 3LO (User-Delegated OAuth)**:
   - Use **2-Legged OAuth (Client Credentials)** when searching org-wide shared engineering policies or ADRs under a dedicated read-only Connected App Run-As user.
   - Switch to **3-Legged OAuth (Authorization Code + `continue_uri`)** on `GcpAuthProviderScheme` when queries must respect per-user Salesforce sharing rules or perform mutations on behalf of a specific human user.
4. **Credential Rotation & Auditability**:
   - Rotating a compromised GitHub PAT or Salesforce Consumer Secret requires updating only the **Agent Identity Auth Provider** resource—zero container rebuilds or agent redeployments are needed.
   - Enable **Data Access Audit Logs** on `agentidentity.googleapis.com` and `agentidentitycredentials.googleapis.com` to track every `RetrieveCredentials` call by agent principal and session `user_id`.

---

## 7. Appendix: Environment Variables & Reference Catalog

### 7.1 `github-agent` Environment Variables (`~/agents/github-agent/.env`)

| Variable | Example / Value | Description |
| :--- | :--- | :--- |
| `GOOGLE_CLOUD_PROJECT` | `<PROJECT_ID>` | Target Google Cloud project ID (injected automatically on Agent Runtime). |
| `GOOGLE_CLOUD_LOCATION` | `global` | Vertex AI endpoint location for `gemini-3.5-flash` calls. |
| `GOOGLE_GENAI_USE_VERTEXAI` | `True` | Directs `google-genai` SDK to Vertex AI rather than AI Studio. |
| `MODEL` | `gemini-3.5-flash` | Backing Gemini model identifier. |
| `GITHUB_MCP_URL` | `https://api.githubcopilot.com/mcp/` | Streamable HTTP endpoint for GitHub Copilot MCP server. |
| `GITHUB_AUTH_PROVIDER_URI` | `projects/<PROJECT_ID>/locations/us-central1/authProviders/github-mcp-auth-provider` | Full resource name of the API-key Auth Provider in Agent Identity. |

### 7.2 `salesforce-agent` Environment Variables (`~/agents/salesforce-agent/.env`)

| Variable | Example / Value | Description |
| :--- | :--- | :--- |
| `GOOGLE_CLOUD_PROJECT` | `<PROJECT_ID>` | Target Google Cloud project ID for Vertex AI, Logging, and Trace. |
| `GOOGLE_CLOUD_LOCATION` | `global` | Vertex AI endpoint location for Gemini model calls. |
| `GOOGLE_GENAI_USE_VERTEXAI` | `True` | Enables Vertex AI backend in ADK. |
| `MODEL` | `gemini-3.5-flash` | Backing Gemini model identifier. |
| `SALESFORCE_DOMAIN` | `<your-org>.develop.my.salesforce.com` | Salesforce My Domain hostname (no `https://` scheme) used to derive REST/SOSL URLs. |
| `SALESFORCE_AUTH_PROVIDER_URI` | `projects/<PROJECT_ID>/locations/us-central1/authProviders/salesforce-2lo-auth-provider` | Full resource name of the 2-Legged OAuth Auth Provider in Agent Identity. |
| `SALESFORCE_API_VERSION` | `v62.0` *(optional)* | Salesforce REST API version path segment. |
| `MEMORY_BANK_ID` | *(optional)* | Vertex AI Agent Engine ID for cross-session long-term memory persistence. |
