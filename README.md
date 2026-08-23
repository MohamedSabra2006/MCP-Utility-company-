# ⚡ NCEDC Model Context Protocol (MCP) Safety & Intelligence Gateway

> **North Cairo Electricity Distribution Company (NCEDC)** — Enterprise-Grade, Policy-Compliant, LLM-Driven Autonomous Utility Management & Defensive Execution Middleware.

---

## 🏢 Operational & Regulatory Context

The **North Cairo Electricity Distribution Company (NCEDC)** serves millions of residential, commercial, and industrial utility consumers across Greater Cairo. In standard operations, field enforcement teams execute automated meter disconnections on delinquent accounts exceeding 90+ days in payment arrears.

### ⚖️ Legal Protections (Egyptian Law No. 87 of 2015)
Under **Egyptian Electricity Regulatory Agency (EgyptERA)** statutes and **Law No. 87 of 2015**, specific critical consumers are strictly exempt from service interruption:
* **Residential Medical Exemptions (`MEDICAL_CRITICAL`):** Homes with documented dependency on life-support equipment (e.g., home hemodialysis, ventilators).
* **Critical Infrastructure (`INFRASTRUCTURE_CRITICAL`):** Hospitals, municipal emergency response centers, water treatment facilities, and sewage pumping stations.

---

## 🚨 System Architecture & The Defensive Middleware

Direct database write access for autonomous agents introduces catastrophic vulnerability (e.g., cutting power to an emergency room during a batch debt-sweep). 

Our architecture enforces an **MCP Defensive Middleware Layer** between agent intelligence and core database tables.

## 📂 Repository Structure

```text
MCP-Utility-company/
├── main.py                            # Unified system bootstrap & orchestration entrypoint
├── setup.py                           # Package configuration and dependencies
├── README.md                          # Full architectural documentation
│
├── MCP_final/                         # Core MCP Server & Intelligence Subsystems
│   ├── defensive_schemas.py           # Strict Pydantic schemas for database write operations
│   ├── mcp_prompts.py                 # Standardized compliance & audit prompt templates
│   ├── mcp_resources.py               # Read-only policy & regulatory URI resources
│   ├── mcp_tools.py                   # Atomic database query and mutation endpoints
│   ├── sampling_handler.py            # Model-in-the-loop summarization handlers
│   ├── security.py                    # Law 87/2015 policy interceptor & RBAC validation
│   │
│   ├── context_eval/                  # Context Optimization & Token Benchmarking
│   │   ├── context_strategies.py      # Zone-based pruning & sliding window managers
│   │   └── run_context_eval.py        # Evaluation pipeline for context window policies
│   │
│   ├── memory/                        # Cognitive Memory Subsystem
│   │   ├── short_term.py              # Working session scratchpad memory
│   │   ├── consolidation.py          # Long-term knowledge graph extraction
│   │   ├── router.py                  # Epistemic memory retrieval routing
│   │   └── strategies.py              # Time-decay and priority eviction policies
│   │
│   └── rag/                           # Multi-Tier Retrieval Engine
│       ├── naive_rag.py               # Dense vector similarity retriever
│       ├── hybrid_search.py           # Combined BM25 sparse + dense vector engine
│       ├── agentic_rag.py             # Multi-hop query decomposition retriever
│       ├── self_rag.py                # Self-reflective answer generation & critique
│       ├── documents.py               # Regulatory text chunking and metadata enrichment
│       ├── pipeline.py                # Unified RAG search interface
│       └── vector_store.py            # ChromaDB / Vector store manager
│
├── agent/                             # Client Agent Pipeline & Execution
│   ├── agent_client.py                # MCP client with automated capability negotiation
│   ├── main_pipeline.py               # End-to-end integration scenario runner
│   ├── planning_agent.py              # Planning agent controller
│   ├── schemas.py                     # Agent state and message models
│   └── server.py                      # Local agent bridge server
│
├── planning/                          # Advanced Reasoning & Search Algorithms
│   ├── decomposition.py               # Hierarchical sub-task decomposition
│   ├── dynamic_decomposition.py       # Runtime adaptive task re-planning
│   ├── lats.py                        # Language Agent Tree Search (MCTS + LLM)
│   ├── tree_of_thought.py             # Multi-branch Tree-of-Thought (ToT) solver
│   ├── reflexion.py                   # Verbal reinforcement & error reflection
│   ├── self_refine.py                 # Iterative critique and self-correction
│   └── routing.py                     # Heuristic query router
│
├── planning_eval/                     # Planning Evaluation Framework
│   └── eval_runner.py                 # Comparative benchmarks across planning strategies
│
├── state_graph/                       # LangGraph State Machine
│   ├── billing_dispute_graph.py       # Autonomous negotiation & human escalation graph
│   └── schemas.py                     # State definitions and transition schemas
│
├── platform/                          # Next.js 15 Administrative & Telemetry Portal
│   ├── app/
│   │   ├── admin/hitl/                # Real-time HITL pending dispute approval queue
│   │   ├── admin/tickets/             # Customer support ticketing console
│   │   ├── chat/                      # Live utility assistant interface
│   │   └── planner/                   # Real-time search tree / LATS visualizer
│   └── package.json                   # Web application dependencies
│
└── dp/                                # Database Assets & Schema
    ├── Tables_SQL.sql                 # Table definitions and relational constraints
    ├── Data_SQL.sql                   # Seed data (including protected medical accounts)
    ├── query.sql                      # Audit, delinquent accounts, and inspection queries
    └── ERD.png                        # Entity Relationship Diagram
```
## System Architecture & Execution Guide

### 1. Prerequisites & Environment Setup
Clone the repository and install required Python and Node.js dependencies:

```powershell
# Python Dependencies
pip install fastapi uvicorn mcp langgraph langchain-core pyodbc pydantic httpx

# Web Platform Dependencies
cd platform
npm install
cd ..
```
2. Running the Live System
Step 1: Start the Backend Gateway
Starts the FastAPI API handling web platform routing, Tree-of-Thoughts auditing, and LATS simulation dispatching:

PowerShell
python main.py
API Gateway running at http://localhost:8000

Step 2: Start the Next.js Frontend Dashboard
PowerShell
cd platform
npm run dev
Interactive dashboard running at http://localhost:3000

3. StateGraph Workflows & Autonomous Engines
Execute individual multi-agent graph workflows directly from the project root:

Workflow 1: Billing & Tariff Dispute Resolution (Tree-of-Thoughts / HITL)

PowerShell
python state_graph/billing_dispute_graph.py
Workflow 2: Grid Outage & SCADA Incident Handling

PowerShell
python state_graph/test_outage_resilience.py
Workflow 3: LATS Power Priority & Islanding Planner

PowerShell
python state_graph/priority_power_lats.py
4. Benchmarking & Quantitative Evaluations
Run the built-in evaluation suites for retrieval, context pruning, and search planning:

Planning Algorithms Evaluation (LATS vs. ToT vs. Reflexion):

PowerShell
python planning_eval/eval_runner.py
Legal RAG Retrieval Benchmark (EgyptERA Law 87):

PowerShell
python MCP_final/retrieval_eval/run_retrieval_eval.py
Context Window Pruning & Compaction Evaluation:

PowerShell
python MCP_final/context_eval/run_context_eval.py
