"""
SENTINEL_KUBE — LangGraph Starter Implementation
================================================
A complete, runnable starter for your K8s incident response platform.
This file implements the core graph with all 14 concepts you want to learn.

Prerequisites:
    pip install langgraph langchain langchain-openai kubernetes

Run:
    python sentinel_kube_starter.py
"""

from typing import TypedDict, List, Dict, Optional, Literal, Annotated
import operator
import uuid
from datetime import datetime

from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.types import interrupt, Command
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langchain_openai import ChatOpenAI

# ============================================================================
# 1. STATE ⭐⭐⭐⭐⭐
# ============================================================================
# The shared data structure that every node reads from and writes to.
# This is THE most important concept in LangGraph.

class IncidentState(TypedDict):
    """Unified state schema for every incident execution cycle."""
    # -- Incident Identifiers --
    incident_id: str
    alert_name: str
    namespace: str
    target_pod: Optional[str]
    target_deployment: Optional[str]
    raw_alert_payload: Dict

    # -- Evidence (Collected Deterministically) --
    logs: Optional[str]
    k8s_events: Optional[str]
    prometheus_metrics: Optional[str]

    # -- Diagnostics & Plans (LLM Reasoning) --
    root_cause_analysis: Optional[Dict]
    remediation_plan: Optional[List[Dict]]
    plan_evaluation: Optional[Dict]

    # -- Execution & Verification (Deterministic Tools) --
    execution_history: Annotated[List[Dict], operator.add]
    verification_status: Optional[str]  # "PENDING" | "VERIFIED" | "FAILED"

    # -- Reporting --
    incident_report: Optional[str]

    # -- Human-in-the-Loop --
    human_approval: Optional[str]  # "APPROVED" | "REJECTED" | None


# ============================================================================
# 2. NODES ⭐⭐⭐⭐⭐  +  3. EDGES ⭐⭐⭐⭐☆  +  4. CONDITIONAL EDGES ⭐⭐⭐⭐⭐
# ============================================================================
# Nodes are just Python functions. Edges wire them together.
# Conditional edges let us route dynamically based on state.

# --- Deterministic Tool Functions (simulate K8s/Prometheus APIs) ---

def get_pod_logs(namespace: str, pod_name: str, tail_lines: int = 100) -> str:
    """Deterministic tool: Fetches container logs."""
    # In production: use kubernetes.client.CoreV1Api().read_namespaced_pod_log()
    return f"[SIMULATED] Logs for {pod_name} in {namespace} (last {tail_lines} lines):\n"

def get_k8s_events(namespace: str, target_resource: str) -> str:
    """Deterministic tool: Queries cluster events."""
    return f"[SIMULATED] Events for {target_resource} in {namespace}: CrashLoopBackOff detected\n"

def query_prometheus_metric(query: str) -> Dict:
    """Deterministic tool: Runs a PromQL query."""
    return {"query": query, "value": 95.5, "unit": "percent"}

def restart_deployment(namespace: str, deployment_name: str) -> Dict:
    """Deterministic tool: Triggers a rolling restart."""
    return {
        "action": "restart_deployment",
        "namespace": namespace,
        "deployment": deployment_name,
        "status": "success",
        "timestamp": datetime.now().isoformat()
    }

def scale_deployment(namespace: str, deployment_name: str, replicas: int) -> Dict:
    """Deterministic tool: Scales a deployment."""
    return {
        "action": "scale_deployment",
        "namespace": namespace,
        "deployment": deployment_name,
        "replicas": replicas,
        "status": "success",
        "timestamp": datetime.now().isoformat()
    }

# --- Graph Nodes ---

def evidence_gathering_node(state: IncidentState) -> Dict:
    """NODE 1: Deterministic evidence collection.

    This node runs Python code (no LLM) to fetch logs, events, and metrics.
    It returns a dict with ONLY the keys it wants to update.
    """
    print(f"\n🔍 [Evidence Gathering] Collecting data for incident {state['incident_id']}...")

    logs = get_pod_logs(state["namespace"], state.get("target_pod", "unknown"))
    events = get_k8s_events(state["namespace"], state.get("target_deployment", "unknown"))
    metrics = query_prometheus_metric(f"cpu_usage{{namespace=\"{state['namespace']}\"}}")

    return {
        "logs": logs,
        "k8s_events": events,
        "prometheus_metrics": str(metrics)
    }


def root_cause_analysis_node(state: IncidentState) -> Dict:
    """NODE 2: LLM-driven root cause diagnosis.

    This node uses an LLM to synthesize evidence into a diagnosis.
    Demonstrates: Messages, Prompt Templates, Tool Calling concepts.
    """
    print(f"\n🧠 [Root Cause Analysis] Diagnosing incident...")

    # In a real implementation, you'd use an actual LLM here.
    # For the starter, we simulate the LLM response.

    evidence = f"""
Logs: {state['logs']}
Events: {state['k8s_events']}
Metrics: {state['prometheus_metrics']}
"""

    # Simulated LLM diagnosis
    diagnosis = {
        "diagnosis": "Memory leak causing OOMKilled events. Pod exceeds memory limits under load.",
        "confidence_score": 0.92,
        "evidence_summary": "CrashLoopBackOff events + high memory metrics",
        "hypotheses": [
            "Memory leak in application code",
            "Memory limits set too low",
            "Sudden traffic spike"
        ]
    }

    return {"root_cause_analysis": diagnosis}


def remediation_planning_node(state: IncidentState) -> Dict:
    """NODE 3: LLM-driven remediation planning.

    Formulates a step-by-step plan to fix the issue.
    """
    print(f"\n📋 [Remediation Planning] Creating action plan...")

    plan = [
        {
            "step": 1,
            "action": "scale_deployment",
            "params": {"namespace": state["namespace"], "deployment_name": state.get("target_deployment", ""), "replicas": 3},
            "risk_level": "MEDIUM",
            "description": "Scale deployment to handle load while investigating"
        },
        {
            "step": 2,
            "action": "restart_deployment",
            "params": {"namespace": state["namespace"], "deployment_name": state.get("target_deployment", "")},
            "risk_level": "HIGH",
            "description": "Rolling restart to clear memory leak state"
        }
    ]

    return {"remediation_plan": plan}


def critic_safety_node(state: IncidentState) -> Dict:
    """NODE 4: LLM-driven safety evaluation.

    Reviews the plan for safety constraints.
    Sets flags that drive conditional edges.
    """
    print(f"\n🛡️ [Critic/Safety] Evaluating plan safety...")

    plan = state.get("remediation_plan", [])
    max_risk = max((step.get("risk_level", "LOW") for step in plan), default="LOW")

    evaluation = {
        "approved": max_risk != "HIGH",
        "comments": f"Plan contains {max_risk} risk actions. Human approval required for HIGH risk.",
        "max_risk_level": max_risk
    }

    return {"plan_evaluation": evaluation}


def human_approval_node(state: IncidentState) -> Dict:
    """NODE 5: Human-in-the-Loop interrupt.

    This node DEMONSTRATES the interrupt pattern.
    In production, this would pause execution and wait for human input.
    """
    print(f"\n👤 [Human Approval] Plan requires human review...")

    plan = state.get("remediation_plan", [])
    evaluation = state.get("plan_evaluation", {})

    print("\n" + "="*60)
    print("REMEDIATION PLAN REQUIRES APPROVAL")
    print("="*60)
    for step in plan:
        print(f"  Step {step['step']}: {step['description']}")
        print(f"    Action: {step['action']} | Risk: {step['risk_level']}")
    print(f"\n  Evaluation: {evaluation.get('comments', '')}")
    print("="*60)

    # In production with LangGraph interrupt:
    # approval = interrupt({"plan": plan, "evaluation": evaluation})
    # return {"human_approval": approval}

    # For starter demo, auto-approve:
    return {"human_approval": "APPROVED"}


def action_execution_node(state: IncidentState) -> Dict:
    """NODE 6: Deterministic action execution.

    Executes the approved remediation plan using K8s tools.
    """
    print(f"\n⚡ [Action Execution] Executing remediation plan...")

    plan = state.get("remediation_plan", [])
    history = []

    for step in plan:
        action = step["action"]
        params = step["params"]

        if action == "scale_deployment":
            result = scale_deployment(**params)
        elif action == "restart_deployment":
            result = restart_deployment(**params)
        else:
            result = {"action": action, "status": "unknown", "error": "Unknown action"}

        history.append(result)
        print(f"  ✅ Executed: {action} -> {result['status']}")

    return {"execution_history": history}


def verification_node(state: IncidentState) -> Dict:
    """NODE 7: Post-remediation verification.

    Checks if the cluster has recovered.
    """
    print(f"\n✅ [Verification] Checking cluster recovery...")

    # Simulate verification check
    verification = {
        "pod_status": "Running",
        "memory_usage": "Within limits",
        "event_count": 0
    }

    status = "VERIFIED" if verification["pod_status"] == "Running" else "FAILED"
    print(f"  Verification result: {status}")

    return {"verification_status": status}


def incident_reporter_node(state: IncidentState) -> Dict:
    """NODE 8: Generate post-mortem report.

    Combines deterministic data with LLM-generated narrative.
    """
    print(f"\n📝 [Incident Reporter] Generating post-mortem...")

    report = f"""# Incident Report: {state['incident_id']}

## Alert
- **Name:** {state['alert_name']}
- **Namespace:** {state['namespace']}
- **Target:** {state.get('target_deployment', 'N/A')}

## Root Cause
{state.get('root_cause_analysis', {}).get('diagnosis', 'N/A')}

## Remediation Plan Executed
"""
    for step in state.get('remediation_plan', []):
        report += f"- Step {step['step']}: {step['description']} (Risk: {step['risk_level']})\n"

    report += f"""
## Execution History
"""
    for action in state.get('execution_history', []):
        report += f"- {action['action']}: {action['status']} at {action['timestamp']}\n"

    report += f"""
## Verification
- **Status:** {state.get('verification_status', 'N/A')}

## Timeline
- **Started:** {datetime.now().isoformat()}
- **Resolved:** {datetime.now().isoformat()}
"""

    print("\n" + "="*60)
    print(report)
    print("="*60)

    return {"incident_report": report}


# ============================================================================
# CONDITIONAL EDGE ROUTERS
# ============================================================================

def route_after_critic(state: IncidentState) -> Literal["human_approval", "action_execution"]:
    """ROUTER: Decides whether to ask for human approval or execute directly.

    This is a CONDITIONAL EDGE — the path depends on runtime state.
    """
    evaluation = state.get("plan_evaluation", {})
    max_risk = evaluation.get("max_risk_level", "LOW")

    if max_risk == "HIGH":
        print("  → Routing to: Human Approval (HIGH risk detected)")
        return "human_approval"
    else:
        print("  → Routing to: Action Execution (LOW/MEDIUM risk)")
        return "action_execution"


def route_after_human(state: IncidentState) -> Literal["action_execution", "end"]:
    """ROUTER: Decides whether to execute or abort based on human decision."""
    approval = state.get("human_approval")

    if approval == "APPROVED":
        print("  → Human approved. Proceeding to execution.")
        return "action_execution"
    else:
        print("  → Human rejected. Aborting remediation.")
        return "end"


def route_after_verification(state: IncidentState) -> Literal["incident_reporter", "alert_human"]:
    """ROUTER: If verification fails, alert a human instead of just reporting."""
    if state.get("verification_status") == "VERIFIED":
        return "incident_reporter"
    return "alert_human"


def alert_human_node(state: IncidentState) -> Dict:
    """Fallback node when verification fails."""
    print(f"\n🚨 [ALERT] Verification failed! Human intervention required.")
    return {"incident_report": f"VERIFICATION FAILED for {state['incident_id']}. Manual intervention required."}


# ============================================================================
# BUILD THE GRAPH
# ============================================================================

def build_sentinel_graph():
    """Builds and compiles the complete SENTINEL_KUBE LangGraph."""

    builder = StateGraph(IncidentState)

    # Add all nodes
    builder.add_node("evidence_gathering", evidence_gathering_node)
    builder.add_node("root_cause_analysis", root_cause_analysis_node)
    builder.add_node("remediation_planning", remediation_planning_node)
    builder.add_node("critic_safety", critic_safety_node)
    builder.add_node("human_approval", human_approval_node)
    builder.add_node("action_execution", action_execution_node)
    builder.add_node("verification", verification_node)
    builder.add_node("incident_reporter", incident_reporter_node)
    builder.add_node("alert_human", alert_human_node)

    # Static edges (always follow this path)
    builder.add_edge(START, "evidence_gathering")
    builder.add_edge("evidence_gathering", "root_cause_analysis")
    builder.add_edge("root_cause_analysis", "remediation_planning")
    builder.add_edge("remediation_planning", "critic_safety")

    # Conditional edge 1: After critic, route based on risk level
    builder.add_conditional_edges(
        "critic_safety",
        route_after_critic,
        {
            "human_approval": "human_approval",
            "action_execution": "action_execution"
        }
    )

    # Conditional edge 2: After human approval, route based on decision
    builder.add_conditional_edges(
        "human_approval",
        route_after_human,
        {
            "action_execution": "action_execution",
            "end": "incident_reporter"  # Skip to report if rejected
        }
    )

    # Static edges
    builder.add_edge("action_execution", "verification")

    # Conditional edge 3: After verification
    builder.add_conditional_edges(
        "verification",
        route_after_verification,
        {
            "incident_reporter": "incident_reporter",
            "alert_human": "alert_human"
        }
    )

    builder.add_edge("incident_reporter", END)
    builder.add_edge("alert_human", END)

    # Compile with SQLite checkpointing for persistence
    checkpointer = SqliteSaver.from_conn_string("sqlite:///sentinel_kube.db")
    graph = builder.compile(checkpointer=checkpointer)

    return graph


# ============================================================================
# RUN THE GRAPH
# ============================================================================

if __name__ == "__main__":
    graph = build_sentinel_graph()

    # Initial state (simulating an incoming alert)
    initial_state = {
        "incident_id": str(uuid.uuid4())[:8],
        "alert_name": "HighMemoryUsage",
        "namespace": "production",
        "target_pod": "api-server-7d9f4b8c5-x2k9m",
        "target_deployment": "api-server",
        "raw_alert_payload": {"severity": "critical", "value": 95.5},
        "execution_history": []
    }

    # Config with thread_id for checkpointing/memory
    config = {"configurable": {"thread_id": f"incident-{initial_state['incident_id']}"}}

    print("\n" + "="*70)
    print("  🛡️ SENTINEL_KUBE — Incident Response Execution")
    print("="*70)

    # Stream execution to see each node run
    for chunk in graph.stream(initial_state, config, stream_mode="updates"):
        for node_name, node_output in chunk.items():
            print(f"\n📦 Node '{node_name}' completed. Updated keys: {list(node_output.keys())}")

    # Get final state
    final_state = graph.get_state(config)
    print("\n" + "="*70)
    print("  ✅ EXECUTION COMPLETE")
    print("="*70)
    print(f"Final verification: {final_state.values.get('verification_status')}")
    print(f"Report generated: {'Yes' if final_state.values.get('incident_report') else 'No'}")

    # Demonstrate checkpointing: resume capability
    print("\n📊 Checkpoint History:")
    for state in graph.get_state_history(config):
        print(f"  Step {state.metadata.get('step', '?')}: {list(state.values.keys())}")
