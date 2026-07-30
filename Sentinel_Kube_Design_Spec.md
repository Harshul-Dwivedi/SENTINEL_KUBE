# SENTINEL_KUBE: Architecture & Design Specification

Based on the feedback in [Sentinel_AI_Feedback_Review.md](file:///D:/PROJECTS/sentinel_kube/Sentinel_AI_Feedback_Review.md), this document details the design specifications for building **SENTINEL_KUBE** as a **hybrid deterministic/reasoning platform** using Python and LangGraph.

---

## 🏗️ Hybrid Architecture Pattern

We divide the platform into two distinct execution models:
1. **Deterministic Components (Python)**: High-speed, rule-based operations that interact with Kubernetes APIs, query Prometheus metrics, verify endpoint health, and execute cluster modifications. This ensures low costs, reliability, and precision.
2. **Reasoning Components (LLM)**: Large Language Model-driven agents responsible for synthesising raw telemetry, generating root-cause diagnoses, and formulating remediation plans.

```
       [ Prometheus Alerts / Event Listener ]
                       │ (Webhook)
                       ▼
       ┌──────────────────────────────────────────────┐
       │             LangGraph Coordinator            │
       │                                              │
       │  ┌────────────────────────────────────────┐  │
       │  │  1. Evidence Gathering (Deterministic)  │  │
       │  │  - Fetch logs, events, metrics         │  │
       │  └───────────────────┬────────────────────┘  │
       │                      ▼                       │
       │  ┌────────────────────────────────────────┐  │
       │  │  2. Root Cause Analysis (LLM)          │  │
       │  │  - Diagnose issue & output confidence  │  │
       │  └───────────────────┬────────────────────┘  │
       │                      ▼                       │
       │  ┌────────────────────────────────────────┐  │
       │  │  3. Remediation Planning (LLM)         │  │
       │  │  - Formulate steps & evaluate risks    │  │
       │  └───────────────────┬────────────────────┘  │
       │                      ▼                       │
       │  ┌────────────────────────────────────────┐  │
       │  │  4. Critic / Safety Evaluation (LLM)   │  │
       │  │  - Review plan safety constraints      │  │
       │  └───────────────────┬────────────────────┘  │
       │                      ▼                       │
       │             [ Is Plan Safe? ]                │
       │              ├── Yes ──► [ Execute ]         │
       │              └── No  ──► [ Human Approval ]  │
       │                                              │
       │  ┌────────────────────────────────────────┐  │
       │  │  5. Action Execution (Deterministic)   │  │
       │  │  - Run kubernetes-client commands      │  │
       │  └───────────────────┬────────────────────┘  │
       │                      ▼                       │
       │  ┌────────────────────────────────────────┐  │
       │  │  6. Post-Remediation Verification     │  │
       │  │  - Verify cluster recovery (determ.)   │  │
       │  └───────────────────┬────────────────────┘  │
       │                      ▼                       │
       │  ┌────────────────────────────────────────┐  │
       │  │  7. Incident Reporter (LLM + Det.)     │  │
       │  │  - Generate post-mortem Markdown report│  │
       │  └────────────────────────────────────────┘  │
       └──────────────────────────────────────────────┘
```

---

## 🗃️ Unified LangGraph State Schema

Every incident execution cycle maintains a single state object. This is persisted to an SQLite database (`SqliteSaver`) to support restarts, history analysis, and Human-in-the-Loop interrupts.

```python
from typing import TypedDict, List, Dict, Optional

class IncidentState(TypedDict):
    # Incident Identifiers
    incident_id: str
    alert_name: str
    namespace: str
    target_pod: Optional[str]
    target_deployment: Optional[str]
    raw_alert_payload: Dict
    
    # Evidence (Collected Deterministically)
    logs: Optional[str]
    k8s_events: Optional[str]
    prometheus_metrics: Optional[str]
    
    # Diagnostics & Plans (LLM Reasoning)
    root_cause_analysis: Optional[Dict]  # { diagnosis, confidence_score, evidence_summary, hypotheses }
    remediation_plan: Optional[List[Dict]]  # [ { step: int, action: str, params: Dict, risk_level: str } ]
    plan_evaluation: Optional[Dict]  # { approved: bool, comments: str }
    
    # Execution & Verification (Deterministic Tools)
    execution_history: List[Dict]  # [ { action: str, status: str, output: str, timestamp: str } ]
    verification_status: Optional[str]  # "PENDING" | "VERIFIED" | "FAILED"
    
    # Reporting
    incident_report: Optional[str]  # Markdown formatted report
```

---

## 🛠️ Tooling Layer (The Execution Engine)

We define a set of Python functions that wrap the official Python `kubernetes` client and Prometheus HTTP APIs. These functions act as deterministic tools called by either the orchestrator code or LLM agents.

```python
# tools/k8s_tools.py
def get_pod_logs(namespace: str, pod_name: str, tail_lines: int = 100) -> str:
    """Fetches container logs for a pod to check for OOM or panic stack traces."""
    pass

def get_k8s_events(namespace: str, target_resource: str) -> str:
    """Queries cluster events (e.g. CrashLoopBackOff, FailedScheduling, OOMKilled)."""
    pass

def restart_deployment(namespace: str, deployment_name: str) -> bool:
    """Triggers a rolling restart of the specified deployment."""
    pass

def scale_deployment(namespace: str, deployment_name: str, replicas: int) -> bool:
    """Scales a deployment up or down."""
    pass

# tools/metrics_tools.py
def query_prometheus_metric(query: str, start_time: str, end_time: str) -> Dict:
    """Runs a PromQL query to retrieve resource utilization or error rates."""
    pass
```

---

## 🤝 Human-in-the-Loop Approval Gate

In LangGraph, we can declare certain nodes as requiring an interruption. If the **Critic/Evaluator Agent** determines a plan contains `High` risk actions (e.g., rolling back a database, scaling replicas, or deleting resources), it sets a flag that triggers an interruption.

### Operational Flow:
1. **Planner Agent** designs a remediation plan (e.g., `["Scale deployment replica to 3", "Restart deployment"]`).
2. **Evaluator Agent** parses the risk of the plan.
3. If risk is **High**, LangGraph execution halts. The system posts the plan and risk assessment to a webhook (e.g., Slack or a CLI prompt).
4. A human operator approves or rejects the plan.
5. LangGraph resumes execution using the user's input (`resume` state).

---

## 🧠 Memory & Context Store (SQLite)

Instead of complex vector databases, we use an SQLite database containing two tables:
1. **incident_state**: Holds the serialized JSON state of all runs for resume and tracking.
2. **knowledge_base**: A simple lookup table mapping `alert_name` and diagnosed `root_cause` to successful `remediation_plans`.
   * When a new alert arrives, the **Root Cause/Planner Agent** queries `knowledge_base` to check if a similar incident has occurred and what solved it.

---

## 🎯 Revised Phase-wise Roadmap

```mermaid
gantt
    title SENTINEL_KUBE Development Timeline
    dateFormat  YYYY-MM-DD
    section Phase 1: Environment
    Set up Kind & Chaos API         :active, p1, 2026-08-01, 3d
    Deploy Prometheus & Alertmanager: p2, after p1, 2d
    section Phase 2: Orchestrator
    Build Deterministic Collectors  : p3, after p2, 3d
    Implement LangGraph State Engine: p4, after p3, 3d
    section Phase 3: Reasoning
    Root Cause LLM Prompts          : p5, after p4, 2d
    Planner & Critic LLM Agent Nodes: p6, after p5, 3d
    section Phase 4: Remediation
    Deterministic K8s Tooling Layer : p7, after p6, 3d
    Human-in-the-loop Gate (SQLite) : p8, after p7, 2d
    Markdown Report Generation      : p9, after p8, 2d
    section Phase 5: Polish
    Slack Integration & Dashboard   : p10, after p9, 3d
```
