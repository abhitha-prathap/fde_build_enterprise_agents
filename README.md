# Building Enterprise Multi-Agent Systems on Google Cloud

[![Agent Development Kit](https://img.shields.io/badge/Google-ADK_2.0-4285F4?logo=google&logoColor=white)](https://google.github.io/adk-docs/)
[![Google Cloud Platform](https://img.shields.io/badge/GCP-Vertex_AI-34A853?logo=google-cloud&logoColor=white)](https://cloud.google.com/vertex-ai)
[![Protocol: A2A](https://img.shields.io/badge/Protocol-Agent--to--Agent_(A2A)-FBBC05)](https://github.com/google/a2a)
[![Protocol: MCP](https://img.shields.io/badge/Protocol-Model_Context_Protocol_(MCP)-EA4335)](https://modelcontextprotocol.io/)

This repository contains the architecture, step-by-step implementation guide, and high-level design (HLD) for building an **Enterprise Multi-Agent Code Assistant** on Google Cloud Platform. 

The system unifies fragmented developer knowledge—across internal incident databases, architecture decision records, engineering runbooks, cloud documentation, and open-source communities—into a single, source-attributed resolution engine.

---

## 📖 Quick Links

### Lab 1 — Build Enterprise Agents
- **[Lab 1: Full Lab Manual & Step-by-Step Implementation Guide](LAB_MANUAL.md)**
- **[Lab 1: High-Level Architecture & Workflow](LAB_MANUAL.md#2-high-level-design-hld--architectural-workflow)**
- **[Lab 1: Verification & Testing Runbook](LAB_MANUAL.md#5-verification--validation-runbook)**

### Lab 2 — Agent Identity Foundations & Auth Manager
- **[Lab 2: Agent Identity Lab Manual, HLD & Architectural Workflows](LAB2_AGENT_IDENTITY_MANUAL.md)**
- **[Lab 2: High-Level Design (SPIFFE Identity vs. Cloud Run SA)](LAB2_AGENT_IDENTITY_MANUAL.md#2-high-level-design-hld)**
- **[Lab 2: End-to-End Architectural Sequence Workflows](LAB2_AGENT_IDENTITY_MANUAL.md#3-architectural-workflows)**
- **[Lab 2: Step-by-Step Implementation Guide (Tasks 1–5)](LAB2_AGENT_IDENTITY_MANUAL.md#4-step-by-step-lab-manual)**

### Lab 3 — Zero-Trust Agent Gateway, IAP & Model Armor Governance
- **[Lab 3: Agent Gateway, Registry, IAP & Model Armor Lab Manual](LAB3_AGENT_GATEWAY_MANUAL.md)**
- **[Lab 3: High-Level Design (Zero-Trust Egress & Inline Safety)](LAB3_AGENT_GATEWAY_MANUAL.md#2-high-level-design-hld)**
- **[Lab 3: End-to-End Architectural Sequence & State Workflows](LAB3_AGENT_GATEWAY_MANUAL.md#3-architectural-workflows)**
- **[Lab 3: Step-by-Step Implementation Guide (Tasks 1–8)](LAB3_AGENT_GATEWAY_MANUAL.md#4-step-by-step-lab-manual)**

### Lab 4 — Multi-Agent Observability, Cataloging, Agent Topology & Security Governance
- **[Lab 4: Observability, Topology & Security Lab Manual](LAB4_OBSERVABILITY_SECURITY_MANUAL.md)**
- **[Lab 4: High-Level Design (HLD) & Architectural Components](LAB4_OBSERVABILITY_SECURITY_MANUAL.md#1-high-level-design-hld)**
- **[Lab 4: Architectural Workflows & Mermaid Sequence Diagrams](LAB4_OBSERVABILITY_SECURITY_MANUAL.md#2-architectural-workflows--sequence-diagrams)**
- **[Lab 4: Step-by-Step Implementation Guide (Tasks 1–10)](LAB4_OBSERVABILITY_SECURITY_MANUAL.md#4-step-by-step-implementation-guide)**

### Lab 5 — Enterprise Agent Evaluation, Autoraters & Skill Hill-Climbing
- **[Lab 5: Evaluation & Hill-Climbing Lab Manual](LAB5_AUTORATER_HILLCLIMBING_MANUAL.md)**
- **[Lab 5: High-Level Design (ADK Agent & Vertex AI GEAP)](LAB5_AUTORATER_HILLCLIMBING_MANUAL.md#2-high-level-design-hld)**
- **[Lab 5: Architectural Workflows & Sequence Diagrams](LAB5_AUTORATER_HILLCLIMBING_MANUAL.md#3-architectural-workflows--sequence-diagrams)**
- **[Lab 5: Step-by-Step Implementation Guide](LAB5_AUTORATER_HILLCLIMBING_MANUAL.md#4-step-by-step-lab-execution-manual)**
- **[Lab 5: Autorater Reliability & Krippendorff's Alpha Deep Dive](LAB5_AUTORATER_HILLCLIMBING_MANUAL.md#5-evaluation-metrics--statistical-rigor-deep-dive)**

### Lab 6 — Hill-Climbing a Coding Agent (ADK & Autonomous Optimization)
- **[Lab 6: Coding Agent Hill-Climbing Lab Manual](LAB6_HILLCLIMBING_CODING_AGENT_MANUAL.md)**
- **[Lab 6: High-Level Design (HLD)](LAB6_HILLCLIMBING_CODING_AGENT_MANUAL.md#2-high-level-design-hld)**
- **[Lab 6: Architectural Workflow & Sequence Diagrams](LAB6_HILLCLIMBING_CODING_AGENT_MANUAL.md#3-architectural-workflow)**
- **[Lab 6: Step-by-Step Implementation Guide](LAB6_HILLCLIMBING_CODING_AGENT_MANUAL.md#4-step-by-step-lab-walkthrough)**
- **[Lab 6: Production Agent Code & Submission Artifacts](lab6_coding_agent/)**

### Lab 7 — Code Assistant Agent: Measure & Optimize Multi-Agent Cost & Quality
- **[Lab 7: Cost & Quality Optimization Lab Manual](LAB7_COST_OPTIMIZATION_MANUAL.md)**
- **[Lab 7: High-Level Design (HLD) & Architectural Blueprint](LAB7_COST_OPTIMIZATION_MANUAL.md#1-high-level-design-hld)**
- **[Lab 7: Architectural Workflows & Mermaid Sequence Diagrams](LAB7_COST_OPTIMIZATION_MANUAL.md#2-architectural-workflow--data-flow)**
- **[Lab 7: Cost Model & Token Unit Economics](LAB7_COST_OPTIMIZATION_MANUAL.md#3-cost-model--unit-economics)**
- **[Lab 7: The Three Optimization Levers](LAB7_COST_OPTIMIZATION_MANUAL.md#4-the-three-optimization-levers)**
- **[Lab 7: Step-by-Step Implementation & Grading Submission Guide](LAB7_COST_OPTIMIZATION_MANUAL.md#5-step-by-step-lab-execution-guide)**
- **[Lab 7: Final Scorecard & Proven Metrics Reference](LAB7_COST_OPTIMIZATION_MANUAL.md#6-scorecard--comparative-analysis)**
- **[Lab 7: Executed Notebook & Final Challenge Script](run_challenge.py)**

### Lab 8 — Sensitive Data Protection (SDP) for Enterprise Agents, Connectors & NotebookLM
- **[Lab 8: Sensitive Data Protection Lab Manual, HLD & Implementation Guide](LAB8_SENSITIVE_DATA_PROTECTION_MANUAL.md)**
- **[Lab 8: High-Level Design (HLD) & Threat Mitigation](LAB8_SENSITIVE_DATA_PROTECTION_MANUAL.md#1-high-level-design-hld)**
- **[Lab 8: Architectural Workflows & End-to-End Sequence Diagrams](LAB8_SENSITIVE_DATA_PROTECTION_MANUAL.md#2-architectural-workflows--sequence-diagrams)**
- **[Lab 8: Configuration & Schema Reference](LAB8_SENSITIVE_DATA_PROTECTION_MANUAL.md#3-configuration--schema-reference)**
- **[Lab 8: Step-by-Step Implementation Guide (Tasks 1–6)](LAB8_SENSITIVE_DATA_PROTECTION_MANUAL.md#4-step-by-step-implementation-guide)**
- **[Lab 8: Verification & Validation Runbook](LAB8_SENSITIVE_DATA_PROTECTION_MANUAL.md#5-verification--validation-runbook)**

---

## 🏛️ System Architecture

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

## 🚀 Key Modules Covered

1. **Vertex AI Search (Discovery Engine)**: Ingestion and ground-truth search over unstructured engineering manuals and runbooks.
2. **GitHub Copilot Agent**: Deployed on Vertex AI Agent Runtime (Reasoning Engine), integrating with GitHub Copilot MCP.
3. **Stack Exchange Agent**: A deterministic LangGraph pipeline packaged with `a2a-sdk` 1.x and deployed to Cloud Run.
4. **Skill Registry & Dynamic Discovery**: GCP Skill Registry deployment for on-demand skill loading (`using-developer-knowledge-mcp`).
5. **BigQuery Vector Search Agent**: Running on Google Kubernetes Engine (GKE) with Workload Identity, executing cosine similarity search over incident embeddings using `text-embedding-004`.
6. **Gemini Enterprise Publishing**: Centralizing multi-agent workflows into enterprise agent registries.
7. **Salesforce Files & SOSL Search**: 2-Legged OAuth (client credentials) integration to search corporate ADRs in `.docx`, `.pdf`, `.txt`, and `.md` formats.
8. **Long-Term Memory with Vertex AI Memory Bank**: Preserving durable developer facts and architectural preferences across separate conversations scoped by real user identities.
9. **Distributed Tracing & OpenTelemetry**: End-to-end tracing spanning Reasoning Engines and Cloud Run microservices with standard semantic conventions (`agent_run`, `call_llm`, `execute_tool`).
10. **App Hub & Agent Registry Cataloging**: Automatic cataloging of Vertex AI Reasoning Engines into App Hub and Agent Registry fleet.
11. **Agent Topology Visualization**: Dynamically mapped multi-runtime directed dependency graphs linking root agents, Cloud Run microservices, and external MCP tools.
12. **Zero-Trust Security & Threat Detection**: SCC AI Protection posture monitoring, IAM Policy Analyzer blast-radius auditing, least-privilege remediation, and container runtime threat detection.

---

## 🛠️ Technology Stack

- **Frameworks**: Google Agent Development Kit (ADK 2.0), LangChain / LangGraph, FastAPI, Starlette, OpenTelemetry.
- **Protocols**: Agent-to-Agent (A2A) v1.0 & v0.3 compatibility, Model Context Protocol (MCP).
- **Google Cloud Services**:
  - Vertex AI Agent Runtime (Reasoning Engines)
  - Vertex AI Memory Bank (Agent Engines)
  - Vertex AI Search / Discovery Engine
  - BigQuery `VECTOR_SEARCH`
  - Google Kubernetes Engine (GKE)
  - Cloud Run & Cloud Build
  - GCP Skill Registry
  - Cloud Trace & Cloud Logging
  - Google Cloud App Hub & Agent Registry
  - Google Cloud Agent Topology
  - Security Command Center (SCC) AI Protection & IAM Policy Analyzer
- **LLM / Embedding Models**: Gemini 3.5 Flash, `text-embedding-004`.

---

For complete step-by-step commands, configurations, and deep-dive code walkthroughs, read:
- **[Lab 1: Enterprise Multi-Agent Code Assistant Manual](LAB_MANUAL.md)**
- **[Lab 2: Agent Identity Foundations & Auth Manager Manual](LAB2_AGENT_IDENTITY_MANUAL.md)**
- **[Lab 3: Agent Gateway, Registry, IAP & Model Armor Governance Manual](LAB3_AGENT_GATEWAY_MANUAL.md)**
- **[Lab 4: Multi-Agent Observability, Topology & Security Governance Manual](LAB4_OBSERVABILITY_SECURITY_MANUAL.md)**
- **[Lab 5: Enterprise Agent Evaluation, Autoraters & Skill Hill-Climbing Manual](LAB5_AUTORATER_HILLCLIMBING_MANUAL.md)**
- **[Lab 6: Hill-Climbing a Coding Agent Manual](LAB6_HILLCLIMBING_CODING_AGENT_MANUAL.md)**
- **[Lab 7: Code Assistant Agent Cost & Quality Optimization Manual](LAB7_COST_OPTIMIZATION_MANUAL.md)**
- **[Lab 8: Sensitive Data Protection for Enterprise Agents & NotebookLM](LAB8_SENSITIVE_DATA_PROTECTION_MANUAL.md)**
