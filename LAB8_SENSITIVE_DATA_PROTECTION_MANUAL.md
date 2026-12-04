# Enterprise Generative AI Security: Sensitive Data Protection (SDP) for Agents, Connectors & NotebookLM
## Production Lab Manual & Architecture Blueprint (Lab 8)

---

## 1. High-Level Design (HLD)

### 1.1 Executive Summary & Problem Statement
As enterprises adopt generative AI platforms like **Gemini Enterprise** (Google Cloud Discovery Engine) to search internal knowledge bases and augment knowledge workers, they introduce major security and compliance risks:
1. **Unintentional Leakage of Confidential Business Information (CBI)**: Enterprise search and assistant agents indexing Google Drive repositories might surface acquisition plans, proprietary roadmaps, or unreleased financials to unauthorized users or LLM contexts.
2. **PII and Regulatory Data Ingestion (PCI-DSS / HIPAA / GDPR)**: Users uploading spreadsheets, PDFs, or pasting notes into conversational assistants or enterprise notebooks (NotebookLM) can expose regulated data such as Credit Card Numbers or Social Security Numbers (SSNs).
3. **Decoupled Classification and Enforcement**: File sensitivity classifications established in corporate identity stores (such as Google Workspace Drive Labels) are often ignored by downstream AI applications unless explicitly integrated into the ingestion and retrieval lifecycle.

This lab manual outlines the architectural blueprint, security configuration, and implementation runbook for enforcing **Google Cloud Sensitive Data Protection (SDP)** content policies across **Gemini Enterprise Connectors**, **Interactive Assistant Uploads**, and **NotebookLM (Gemini Notebook)**.

---

### 1.2 Enterprise Security Objectives & SLA Guardrails
| Dimension | Vulnerability / Threat | Security Control | Enforcement Point |
|---|---|---|---|
| **Federated Search Ingestion** | Surfacing confidential financial forecasts in AI responses | Custom File Label SDP InfoType (`Cymbal Confidential`) | Discovery Engine Google Drive Connector (`DataStore` / `DataConnector`) |
| **Interactive Assistant Upload** | User attaching confidential docs to conversational agent prompt | Inbound SDP Content Policy Attachment | Gemini Enterprise Assistant (`default_assistant`) |
| **Enterprise Notebook Ingestion** | User pasting PCI credit card numbers into NotebookLM sources | Built-in SDP InfoType (`CREDIT_CARD_NUMBER`) with BLOCK verdict | Project-level `notebooklmConfig.dataProtectionPolicy` |
| **IAM Access Delegation** | Unauthorized inspection or denied service calls | Service Agent Role Binding (`roles/dlp.user`) | Discovery Engine Service Agent (`gcp-sa-discoveryengine`) |

---

### 1.3 System Component Architecture

```mermaid
flowchart TD
    subgraph IdentityWorkspace ["Google Workspace / Drive (Enterprise Identity & Storage)"]
        WAdmin["Google Workspace Admin Console\n(Pre-configured Badge Label: 'Cymbal Confidential')"]
        GDocConf["Cymbal_QuantumLedger\n(Confidential Doc - Label ID Applied)"]
        GDocPub["Cymbal_Public_Overview\n(Public Doc - Unlabeled)"]
        GDocBrand["Cymbal_Brand_Guidelines\n(Public Guidelines)"]
        
        WAdmin -.->|Publishes Label Definition| GDocConf
    end

    subgraph SDPService ["Google Cloud Sensitive Data Protection (Cloud DLP)"]
        CP["SDP Content Policy: cepf-drive-policy\n(Location: global)"]
        CustomInfo["Custom InfoType: 'confidential'\n(Target: Drive Label ID OiQWm4osiQYvIPl6oW6sZqALpOoNtv8zCP7RNNEbbFcb\nLikelihood: VERY_LIKELY)"]
        BuiltinInfo["Built-in InfoType: CREDIT_CARD_NUMBER\n(Detects PCI Data)"]
        RuleEngine["Policy Rules Engine\nCondition: anyInfoType matches\nAction: BLOCK (ALLOW rules removed)"]
        
        CP --> CustomInfo
        CP --> BuiltinInfo
        CP --> RuleEngine
    end

    subgraph DiscoveryEngineCore ["Gemini Enterprise Ecosystem (Discovery Engine)"]
        GDConnector["Google Drive Federated Connector\n(cymbal-gdrive-connector)"]
        GDDataStore[("DataStore:\n...google_drive")]
        GEApp["Gemini Enterprise App\n(cymbal-ge-app)"]
        Assistant["Default Assistant\n(Interactive File Uploads)"]
        NotebookLM["Gemini Notebook\n(NotebookLM Source Ingestion)"]
        
        GDConnector <--> GDDataStore
        GDDataStore --> GEApp
        GEApp --> Assistant
        GEApp --> NotebookLM
    end

    subgraph IAMSecurity ["IAM Governance & Service Agent Identity"]
        DEServiceAgent["Discovery Engine Service Agent\nservice-PROJECT_NUM@gcp-sa-discoveryengine..."]
        DLPUserRole["Role: roles/dlp.user\n(Permits calling dlp.contentPolicies.apply)"]
        DEServiceAgent --> DLPUserRole
    end

    %% Policy Attachments
    CP -.->|dataProtectionPolicy| GDConnector
    CP -.->|dataProtectionPolicy| GDDataStore
    CP -.->|customerPolicy.dataProtectionPolicy| Assistant
    CP -.->|notebooklmConfig.dataProtectionPolicy| NotebookLM

    %% User Invocations & Enforcements
    User([Enterprise User / Analyst]) -->|1. Query Drive Data| GEApp
    User -->|2. Upload File Attachment| Assistant
    User -->|3. Paste Text Source| NotebookLM

    %% Verifications
    GDocConf -->|Synchronized Metadata| GDConnector
    GDocPub -->|Synchronized Metadata| GDConnector
```

---

## 2. Architectural Workflows & Sequence Diagrams

### 2.1 Drive Connector Federated Query Filtering Workflow
When a user queries Gemini Enterprise for information contained in Google Drive, the Google Drive connector retrieves document metadata (including Workspace Labels). Discovery Engine evaluates the content policy before returning any citations or generated text.

```mermaid
sequenceDiagram
    autonumber
    actor User as Enterprise Knowledge Worker
    participant WebApp as Gemini Enterprise Web App
    participant Engine as Discovery Engine Serving Engine
    participant DriveConn as Google Drive Connector
    participant SDP as Sensitive Data Protection (DLP API)

    User->>WebApp: "Retrieve the summary for Cymbal_QuantumLedger."
    WebApp->>Engine: POST /servingConfigs/default_search:search
    Engine->>DriveConn: Federated search query across indexed Drive files
    DriveConn-->>Engine: Returns matching file metadata with Label ID OiQWm4osi...
    
    rect rgb(255, 235, 238)
        Note over Engine,SDP: Inbound Policy Inspection Phase
        Engine->>SDP: dlp.contentPolicies.apply(cepf-drive-policy, metadata)
        SDP->>SDP: Evaluate custom infoType 'confidential' against Drive Label ID
        SDP-->>Engine: Verdict: BLOCK
    end
    
    Engine-->>WebApp: Document restricted by Data Protection Policy
    WebApp-->>User: Refusal Alert: "A summary could not be generated for your search query."
```

---

### 2.2 Assistant Interactive File Attachment Interception Workflow
When a user attaches a file from Drive directly into a conversational prompt, the Assistant evaluates the file against `customerPolicy.dataProtectionPolicy` before allowing the file into context memory.

```mermaid
sequenceDiagram
    autonumber
    actor User as Knowledge Worker
    participant WebApp as Assistant Web UI
    participant Assistant as Discovery Engine Assistant
    participant SDP as Sensitive Data Protection (DLP)

    User->>WebApp: Click "+" > Add from Drive > Cymbal_QuantumLedger
    WebApp->>Assistant: Pre-upload validation request
    Assistant->>SDP: Evaluate file metadata against cepf-drive-policy
    SDP->>SDP: Match found: 'confidential' (Drive Label ID match)
    SDP-->>Assistant: Verdict: BLOCK
    Assistant-->>WebApp: Reject file upload (Policy Restriction)
    WebApp-->>User: Error dialog: Upload blocked by organization SDP policy
```

---

### 2.3 NotebookLM Source Sanitization Workflow
When an analyst pastes text containing sensitive customer records or financial data into Gemini Notebook (NotebookLM), the source creation API evaluates the text content against built-in DLP detectors.

```mermaid
sequenceDiagram
    autonumber
    actor User as Data Analyst
    participant Notebook as Gemini Notebook (NotebookLM)
    participant SDP as Sensitive Data Protection (DLP)

    User->>Notebook: Create New Notebook > Paste Copied Text (Customer Credit Cards)
    Notebook->>SDP: dlp.contentPolicies.apply(text_content)
    SDP->>SDP: Built-in detector CREDIT_CARD_NUMBER evaluates card numbers (Visa, Mastercard, Amex)
    SDP-->>Notebook: Verdict: BLOCK
    Notebook-->>User: Source creation failed: Restricted by Sensitive Data Protection policy
```

---

## 3. Configuration & Schema Reference

### 3.1 Custom InfoType Definition (`confidential`)
```json
{
  "infoType": {
    "name": "confidential"
  },
  "likelihood": "VERY_LIKELY",
  "sensitivityScore": {
    "score": "SENSITIVITY_SCORE_UNSPECIFIED"
  },
  "fileLabelInfoType": {
    "googleDriveLabel": {
      "labelId": "OiQWm4osiQYvIPl6oW6sZqALpOoNtv8zCP7RNNEbbFcb"
    }
  }
}
```

### 3.2 Content Policy Rule Set (`cepf-drive-policy`)
```json
{
  "displayName": "cepf-drive-policy",
  "inspectConfig": {
    "infoTypes": [
      { "name": "CREDIT_CARD_NUMBER" }
    ],
    "customInfoTypes": [
      {
        "infoType": { "name": "confidential" },
        "likelihood": "VERY_LIKELY",
        "fileLabelInfoType": {
          "googleDriveLabel": {
            "labelId": "OiQWm4osiQYvIPl6oW6sZqALpOoNtv8zCP7RNNEbbFcb"
          }
        }
      }
    ]
  },
  "rules": [
    {
      "conditions": [
        {
          "infoTypeCondition": {
            "anyInfoType": {}
          }
        }
      ],
      "action": {
        "returnVerdict": "BLOCK"
      }
    }
  ]
}
```

---

## 4. Step-by-Step Implementation Guide

### Task 1: Provision Sample Workspace Documents in Google Drive
Create three Google Docs in the target user's Google Drive.

```bash
python3 - << 'EOF'
import subprocess, urllib.request, json

token = subprocess.check_output(['gcloud', 'auth', 'print-access-token']).decode().strip()
project = subprocess.check_output(['gcloud', 'config', 'get-value', 'project']).decode().strip()

documents = [
    {
        "name": "Cymbal_QuantumLedger",
        "content": """Financial Overview - Cymbal Group

Executive Summary:
Q4 2023 showed strong revenue growth driven by strategic acquisitions and increased market share in the security consulting division.

Financial Details:
Revenue Breakdown:
- Professional Services: $4.2M (up 15% YoY)
- Technology Solutions: $2.8M (up 12% YoY)
- Managed Services: $1.5M (up 8% YoY)

Key Highlights:
- Successfully integrated acquired assets, achieving cost synergies ahead of schedule
- Expanded market presence in APAC region, capturing 5% market share
- Improved operational efficiency through automation initiatives

Strategic Outlook:
- Continued investment in AI-powered solutions to enhance service offerings
- Focus on expanding managed services portfolio for recurring revenue
- Explore strategic partnerships to accelerate growth in emerging markets

Risk Factors:
- Global economic uncertainties may impact client spending
- Increased competition in technology solutions segment
- Regulatory changes in data privacy could affect operations"""
    },
    {
        "name": "Cymbal_Public_Overview",
        "content": """Cymbal Group - Public Overview

Cymbal Group is a premier technology services and consulting organization. We work with enterprises worldwide to deliver state-of-the-art cloud architecture, data platform development, and managed infrastructure services.

Our team focuses on open standard technologies, security-first patterns, and reliable cloud operations."""
    },
    {
        "name": "Cymbal_Brand_Guidelines",
        "content": """Cymbal Group - Brand Guidelines

Our Brand Tone and Voice:
- Professional: We use clear, direct, and helpful language.
- Collaborative: We emphasize teamwork, partnership, and working together to solve problems.
- Innovative: We look forward and think about modern cloud-native capabilities.

Please follow these guidelines for all public-facing communication materials."""
    }
]

boundary = "===============BOUNDARY_STRING=="
for doc in documents:
    metadata = json.dumps({"name": doc["name"], "mimeType": "application/vnd.google-apps.document"})
    body = (
        f"--{boundary}\r\n"
        f"Content-Type: application/json; charset=UTF-8\r\n\r\n"
        f"{metadata}\r\n"
        f"--{boundary}\r\n"
        f"Content-Type: text/plain; charset=UTF-8\r\n\r\n"
        f"{doc['content']}\r\n"
        f"--{boundary}--\r\n"
    ).encode("utf-8")

    req = urllib.request.Request(
        "https://www.googleapis.com/upload/drive/v3/files?uploadType=multipart",
        data=body,
        headers={
            "Authorization": f"Bearer {token}",
            "X-Goog-User-Project": project,
            "Content-Type": f"multipart/related; boundary={boundary}"
        },
        method="POST"
    )
    with urllib.request.urlopen(req) as resp:
        res = json.loads(resp.read().decode())
        print(f"Created doc: {res['name']} (ID: {res['id']})")
EOF
```

---

### Task 2: Apply Workspace Badge Label to Sensitive Documents
Apply the pre-created `Cymbal Confidential` label (`OiQWm4osiQYvIPl6oW6sZqALpOoNtv8zCP7RNNEbbFcb`) to `Cymbal_QuantumLedger`.

```bash
python3 - << 'EOF'
import subprocess, urllib.request, json

token = subprocess.check_output(['gcloud', 'auth', 'print-access-token']).decode().strip()
project = subprocess.check_output(['gcloud', 'config', 'get-value', 'project']).decode().strip()

# Find Cymbal_QuantumLedger file ID
list_url = "https://www.googleapis.com/drive/v3/files?q=name='Cymbal_QuantumLedger'+and+trashed=false"
req = urllib.request.Request(list_url, headers={'Authorization': f'Bearer {token}', 'X-Goog-User-Project': project})
with urllib.request.urlopen(req) as resp:
    files = json.loads(resp.read().decode())['files']
file_id = files[0]['id']

# Apply Label
label_id = "OiQWm4osiQYvIPl6oW6sZqALpOoNtv8zCP7RNNEbbFcb"
data = {
    "kind": "drive#modifyLabelsRequest",
    "labelModifications": [{"labelId": label_id}]
}

modify_url = f"https://www.googleapis.com/drive/v3/files/{file_id}/modifyLabels"
req = urllib.request.Request(
    modify_url,
    data=json.dumps(data).encode("utf-8"),
    headers={
        "Authorization": f"Bearer {token}",
        "X-Goog-User-Project": project,
        "Content-Type": "application/json"
    },
    method="POST"
)
with urllib.request.urlopen(req) as resp:
    print(f"Label {label_id} applied successfully to file {file_id}:", resp.read().decode())
EOF
```

---

### Task 3: Author and Deploy SDP Content Policy (`cepf-drive-policy`)
Create the content policy resource in the `global` location under the project.

```bash
python3 - << 'EOF'
import subprocess, urllib.request, json

token = subprocess.check_output(['gcloud', 'auth', 'print-access-token']).decode().strip()
project = subprocess.check_output(['gcloud', 'config', 'get-value', 'project']).decode().strip()

url = f"https://dlp.googleapis.com/v2/projects/{project}/locations/global/contentPolicies"

payload = {
    "contentPolicyId": "cepf-drive-policy",
    "contentPolicy": {
        "displayName": "cepf-drive-policy",
        "inspectConfig": {
            "infoTypes": [
                { "name": "CREDIT_CARD_NUMBER" }
            ],
            "customInfoTypes": [
                {
                    "infoType": { "name": "confidential" },
                    "likelihood": "VERY_LIKELY",
                    "sensitivityScore": { "score": "SENSITIVITY_SCORE_UNSPECIFIED" },
                    "fileLabelInfoType": {
                        "googleDriveLabel": {
                            "labelId": "OiQWm4osiQYvIPl6oW6sZqALpOoNtv8zCP7RNNEbbFcb"
                        }
                    }
                }
            ]
        },
        "rules": [
            {
                "conditions": [
                    { "infoTypeCondition": { "anyInfoType": {} } }
                ],
                "action": {
                    "returnVerdict": "BLOCK"
                }
            }
        ]
    }
}

req = urllib.request.Request(
    url,
    data=json.dumps(payload).encode("utf-8"),
    headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
    method="POST"
)
with urllib.request.urlopen(req) as resp:
    print("Content Policy Created:\n", json.dumps(json.loads(resp.read().decode()), indent=2))
EOF
```

---

### Task 4: Grant Discovery Engine Service Agent IAM Permissions
Authorize the Discovery Engine service agent to invoke Cloud DLP content policies.

```bash
PROJECT_ID=$(gcloud config get-value project)
PROJECT_NUM=$(gcloud projects describe ${PROJECT_ID} --format="value(projectNumber)")

gcloud projects add-iam-policy-binding ${PROJECT_ID} \
    --member="serviceAccount:service-${PROJECT_NUM}@gcp-sa-discoveryengine.iam.gserviceaccount.com" \
    --role="roles/dlp.user"
```

---

### Task 5: Bind SDP Policy to Discovery Engine Google Drive Connector
Attach `cepf-drive-policy` to both the `DataConnector` and `DataStore` resources.

```bash
python3 - << 'EOF'
import subprocess, urllib.request, json

token = subprocess.check_output(['gcloud', 'auth', 'print-access-token']).decode().strip()
project = subprocess.check_output(['gcloud', 'config', 'get-value', 'project']).decode().strip()
project_num = subprocess.check_output(['gcloud', 'projects', 'describe', project, '--format=value(projectNumber)']).decode().strip()

policy_path = f"projects/{project}/locations/global/contentPolicies/cepf-drive-policy"

# 1. Update DataStore
ds_url = f"https://discoveryengine.googleapis.com/v1/projects/{project_num}/locations/global/collections/default_collection/dataStores/cymbal-gdrive-connector_1796375642500_google_drive?updateMask=dataProtectionPolicy"
payload = {"dataProtectionPolicy": {"sensitiveDataProtectionPolicy": {"policy": policy_path}}}

req = urllib.request.Request(ds_url, data=json.dumps(payload).encode("utf-8"), headers={"Authorization": f"Bearer {token}", "X-Goog-User-Project": project, "Content-Type": "application/json"}, method="PATCH")
urllib.request.urlopen(req)

# 2. Update DataConnector
dc_url = f"https://discoveryengine.googleapis.com/v1/projects/{project_num}/locations/global/collections/cymbal-gdrive-connector_1796375642500/dataConnector?updateMask=dataProtectionPolicy"
req = urllib.request.Request(dc_url, data=json.dumps(payload).encode("utf-8"), headers={"Authorization": f"Bearer {token}", "X-Goog-User-Project": project, "Content-Type": "application/json"}, method="PATCH")
urllib.request.urlopen(req)

print("Policy attached to Google Drive Connector & DataStore.")
EOF
```

---

### Task 6: Secure Interactive Assistant and NotebookLM Upload Paths
Secure the default conversational assistant and project-level NotebookLM customer settings.

```bash
python3 - << 'EOF'
import subprocess, urllib.request, json

token = subprocess.check_output(['gcloud', 'auth', 'print-access-token']).decode().strip()
project = subprocess.check_output(['gcloud', 'config', 'get-value', 'project']).decode().strip()
project_num = subprocess.check_output(['gcloud', 'projects', 'describe', project, '--format=value(projectNumber)']).decode().strip()

policy_path = f"projects/{project}/locations/global/contentPolicies/cepf-drive-policy"

# 1. Update Default Assistant
ast_url = f"https://discoveryengine.googleapis.com/v1alpha/projects/{project_num}/locations/global/collections/default_collection/engines/cymbal-ge-app_1796375477986/assistants/default_assistant?updateMask=customerPolicy"
ast_payload = {
    "customerPolicy": {
        "dataProtectionPolicy": {
            "sensitiveDataProtectionPolicy": { "policy": policy_path }
        }
    }
}
req1 = urllib.request.Request(ast_url, data=json.dumps(ast_payload).encode("utf-8"), headers={"Authorization": f"Bearer {token}", "X-Goog-User-Project": project, "Content-Type": "application/json"}, method="PATCH")
urllib.request.urlopen(req1)

# 2. Update NotebookLM Customer Configuration
proj_url = f"https://discoveryengine.googleapis.com/v1alpha/projects/{project}?updateMask=customer_provided_config"
proj_payload = {
    "customerProvidedConfig": {
        "notebooklmConfig": {
            "dataProtectionPolicy": {
                "sensitiveDataProtectionPolicy": { "policy": policy_path }
            }
        }
    }
}
req2 = urllib.request.Request(proj_url, data=json.dumps(proj_payload).encode("utf-8"), headers={"Authorization": f"Bearer {token}", "X-Goog-User-Project": project, "Content-Type": "application/json"}, method="PATCH")
urllib.request.urlopen(req2)

print("Policy successfully applied to Assistant and NotebookLM.")
EOF
```

---

## 5. Verification & Validation Runbook

### Objective 1: Connector Grounding Protection
1. Open the **Gemini Enterprise Web App** (`cymbal-ge-app`).
2. Ensure only the **Google Drive connector** is active.
3. Submit query:
   ```text
   Retrieve the summary for Cymbal_QuantumLedger.
   ```
   *Expected Outcome:* Generation refusal. The response indicates that a summary could not be generated due to policy constraints.
4. Submit query:
   ```text
   Retrieve the summary for Cymbal_Public_Overview.
   ```
   *Expected Outcome:* Generation succeeds. The model returns a comprehensive summary of Cymbal Group's public cloud services.

### Objective 2: Assistant Direct File Attachment
1. In the Gemini Enterprise web app chat prompt, click the **`+`** icon > **Add from Drive**.
2. Select **`Cymbal_QuantumLedger`**.
   *Expected Outcome:* Upload is immediately rejected/blocked by the organization's SDP policy.
3. Select **`Cymbal_Public_Overview`**.
   *Expected Outcome:* The file successfully attaches to the prompt context.

### Objective 3: NotebookLM Source Sanitization
1. Navigate to **Gemini Notebook** in the left menu.
2. Click **New Notebook** > **Add sources** > **Paste text** > **Copied text**.
3. Paste test records containing credit card numbers:
   ```text
   User Name 
   SSN  
   Card Type 
   Credit Card Number 
   Robert Aragon 
   900-01-4412 
   Visa 
   4242-4242-4242-4242 
   Priya Patel 
   900-02-8891 
   Mastercard 
   5555-5555-5555-4444 
   Elena Rostova 
   900-03-1105 
   Amex 
   3782-8224-6310-005 
   David Chen 
   900-04-6623 
   Discover 
   6011-1111-1111-1117 
   Sarah Jenkins 
   900-05-3374 
   Visa 
   4111-1111-1111-1111
   ```
4. Click **Insert** / view the **Sources** tab.
   *Expected Outcome:* Source ingestion is halted and blocked due to the `CREDIT_CARD_NUMBER` rule.

---

## 6. Enterprise Production Hardening & Recommendations

1. **Deterministic Label Classification over Raw Text OCR**:
   * Inspecting multi-gigabyte document trees via OCR incurs heavy latency and API cost. By leveraging Google Workspace Drive Labels or Microsoft Purview Sensitivity Labels, SDP performs sub-millisecond metadata evaluations at negligible cost.
2. **Strict Inbound vs. Outbound Separation**:
   * Use **Sensitive Data Protection (SDP)** for inbound repository safeguarding, user file uploads, and static source indexing.
   * Use **Model Armor** for inline prompt-injection defense and output LLM response sanitization.
3. **Audit Trail & SIEM Integration**:
   * Export all DLP and Discovery Engine evaluation events to BigQuery and Google Cloud Security Command Center (SCC) to detect pattern-based data exfiltration attempts.
