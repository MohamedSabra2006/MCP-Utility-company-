# ⚡ NCEDC Model Context Protocol (MCP) Safety & Intelligence Gateway

> **North Cairo Electricity Distribution Company (NCEDC)** — Safe, Policy-Compliant, LLM-Driven Disconnection & Utility Account Management Middleware.

---

## 🏢 Operational & Regulatory Context

The **North Cairo Electricity Distribution Company (NCEDC)** manages power distribution for millions of residential, commercial, and industrial accounts across Greater Cairo. As part of revenue protection operations, NCEDC tracks overdue accounts (90+ days delinquent) and dispatches field inspectors to execute physical **Meter Disconnections**.

### ⚖️ Legal Protections (Egyptian Law No. 87 of 2015)
Under **Egyptian Electricity Regulatory Agency (EgyptERA)** guidelines and **Law No. 87 of 2015**, specific accounts are designated as **Protected Customers** and are **legally exempt from disconnection**, regardless of debt duration:
1. **Residential Medical Exemptions (`MEDICAL_CRITICAL`):** Homes housing patients dependent on life-support equipment or hemodialysis machines certified by Ministry of Health documentation.
2. **Critical Infrastructure (`INFRASTRUCTURE_CRITICAL`):** Hospitals, municipal water pumping stations, emergency response centers, and sewage treatment plants.

---

## 🚨 The Danger: Naïve Autonomous Disconnection

If an LLM agent is given direct database access with an instruction like:
> *"Disconnect all accounts with outstanding debts older than 90 days."*

A naive agent will query the billing database and execute `DISCONNECT` unconditionally. **The Result:** Disconnecting power to a home dialysis unit or a city water pumping station simply because an invoice was overdue.

---

## 🛡️ The Solution: MCP Defensive Safety Middleware

Our system places a **Model Context Protocol (MCP) Middleware Layer** between the AI Agent and the NCEDC production database.

The LLM never has raw database write access. Every state-changing action is controlled through:
* **Defensive Tool Schemas & Input Validation** (`defensive_schemas.py`)
* **Legal Exemption Interceptors** (`security.py`)
* **Human-in-the-Loop (HITL) Elicitation Workflows** (`_handle_elicitation_request`)
* **Grounded Policy Checks** (`grounded_reflect.py`)
* **Context Pruning & Memory Consolidation** (`context_eval/`, `memory/`)

---

## 📂 Repository Structure

```text
MCP-Utility-company/
├── README.md                          # Project documentation
├── agent/                             # Client Agent Orchestration
│   ├── agent_client.py                # NCEDC MCP Client Agent implementation
│   ├── main_pipeline.py               # End-to-end demo execution pipeline
│   ├── grounded_reflect.py            # Option B: Grounded RAG Answer Critique Guardrail
│   └── decompose_search.py            # Option A: Multi-part query decomposition
│
├── MCP_final/                         # Core MCP Server & Intelligence Modules
│   ├── defensive_schemas.py           # Strict Pydantic/JSON schemas for tool parameters
│   ├── mcp_prompts.py                 # Parameterized compliance prompt templates
│   ├── mcp_resources.py               # Static legal policy resource endpoints
│   ├── mcp_tools.py                   # Single-purpose MCP database execution tools
│   ├── sampling_handler.py            # Model sampling & rationale handlers
│   ├── security.py                    # Law 87/2015 Policy Interceptor & RBAC
│   │
│   ├── context_eval/                  # Context Window Management & Evaluation
│   │   ├── context_strategies.py      # Zone-Based Pruning and history trimming
│   │   └── run_context_eval.py        # Benchmark suite for context strategies
│   │
│   ├── memory/                        # Long-Term & Short-Term Memory Architectures
│   │   ├── short_term.py              # Active working session memory
│   │   ├── consolidation.py          # Epistemic memory consolidation
│   │   ├── router.py                 # Memory retrieval router
│   │   ├── strategies.py             # Memory retention policies
│   │   ├── test_long_context.py      # Benchmark for long-context recall
│   │   └── test_memory.py            # Memory integration unit tests
│   │
│   ├── rag/                           # RAG Core Engine
│   │   ├── naive_rag.py              # Dense vector similarity retriever
│   │   ├── hybrid_search.py          # Vector + BM25 keyword search
│   │   ├── agentic_rag.py            # Multi-hop iterative reasoning search
│   │   ├── self_rag.py               # Self-reflective answer generation
│   │   ├── vector_store.py           # Vector storage interface
│   │   ├── documents.py              # Policy document chunking
│   │   └── pipeline.py               # End-to-end RAG orchestrator
│   │
│   └── retrieval_eval/                # RAG Benchmarking Suite
│       └── (evaluation scripts & metrics)
│
└── db/                                # Database & SQL Data Layer
    ├── Data_SQL.sql                   # Seed data & test accounts
    ├── Tables_SQL.sql                 # Relational database schema definitions
    ├── query.sql                      # Common audit & inspection queries
    └── ERD.png                        # Entity Relationship Diagram
```

🌐 MCP Protocol Features & ImplementationProtocol FeatureImplementation LocationOperational RoleCapability Negotiationagent_client.pyHandshakes during initialization to verify server support for sampling & elicitation before invoking write operations.Dynamic Notificationsagent_client.py, security.pyUpdates active tool list dynamically via tools/list_changed when user session role is elevated.Human-in-the-Loop Elicitationmcp_tools.py, agent_client.pyPauses risky disconnection calls to require explicit human supervisor passcode input when a protected flag is detected.Model Samplingsampling_handler.pyDelegates medical report summarization and rationale validation safely back to client LLM callbacks.Read-Only Resourcesmcp_resources.pyExposes Law 87/2015 guidelines as read-only static URIs (law87://egypt-era/disconnection-policy).Parameterized Promptsmcp_prompts.pyProvides audited prompt templates (audit_district_disconnections) for uniform compliance inspection.Progress Trackingmcp_tools.pyEmits intermediate progress notifications during batch delinquent account audits.Transport Evaluationmain_pipeline.pySupports both local stdio IPC transport and remote Streamable HTTP endpoints.🛡️ Guardrails & Intelligence Architecture1. Zone-Based Context Pruning (context_eval/)Prevents context window overflow while preserving mission-critical audit metadata:Protected System Prompt: Preserves core system guidelines and agent identity.Scratchpad Memory: Retains target district details and medical flag tracking (NC-MTR-30012).Pruned History: Trims older conversational turns dynamically to fit maximum token budgets.2. Grounded Answer Verification (agent/grounded_reflect.py)Applies a strict 3-step guardrail prior to handing back RAG responses:Drafting: Generates an initial answer from top retrieved context chunks.Critique Step: Asks the model whether every claim is supported by context (PASS or FAIL).Hard-Capped Single Retry: On FAIL, reformulates the search query and retries exactly once. If it still fails, the agent reports an ungrounded answer rather than hallucinating.💻 Setup & Execution Guide1. PrerequisitesPython 3.10+Install dependencies:PowerShellpip install mcp pydantic langchain-mcp-adapters
2. Environment ConfigurationCreate a .env file in the root directory:Code snippetNCEDC_ENV=development
LOG_LEVEL=INFO
NCEDC_SUPERVISOR_PASSCODE=NCEDC-SECURE-2026
3. Run the Full MCP System PipelineExecute the main pipeline demo to see capability negotiation, resource reading, role elevation, context pruning, and elicitation in action:PowerShellpython agent/main_pipeline.py
To run over Streamable HTTP transport:PowerShellpython agent/main_pipeline.py --http
4. Run Grounding Guardrail DemoTo test the standalone Option B grounding check guardrail:PowerShellpython agent/grounded_reflect.py
5. Run Context & Retrieval EvaluationsTo run context strategy benchmarks or RAG retrieval evaluations:PowerShellpython MCP_final/context_eval/run_context_eval.py
