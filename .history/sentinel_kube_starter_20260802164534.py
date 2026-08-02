"""
SENTINEL_KUBE — LangGraph Starter Implementation
================================================
A complete, runnable starter for your K8s incident response platform.
This file implements the core graph with K8s client integrations and LangGraph state.

Prerequisites:
    pip install langgraph langchain langchain-openai kubernetes pydantic

Run:
    python sentinel_kube_starter.py
"""

import os
import sys
import uuid
import operator
import urllib.request
import urllib.parse
import json
from datetime import datetime
from typing import TypedDict, List, Dict, Optional, Literal, Annotated

from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.sqlite import SqliteSaver
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langchain_openai import ChatOpenAI
from pydantic import BaseModel, Field
from kubernkubectl apply -f .\chaos-api\k8s-manifests.yaml  etes import client, config

# ============================================================================
# KUBERNETES CLIENT INITIALIZATION
# ============================================================================

def init_k8s_client():
    """Initializes the Kubernetes client config by trying local workspace first, then defaults."""
    try:
        # Check if local kubeconfig exists in workspace
        local_kubeconfig = os.path.join(os.path.dirname(__file__), "kubeconfig")
        if os.path.exists(local_kubeconfig):
            config.load_kube_config(config_file=local_kubeconfig)
            print(f"  [K8s Config] Loaded K8s config from local workspace: {local_kubeconfig}")
        else:
            config.load_kube_config()
            print("  [K8s Config] Loaded K8s config from default location")
    except Exception as e:
        print(f"  [K8s Config] Warning: Failed to load config. K8s operations will run in demo/simulated mode: {e}")

# ============================================================================
# STATE SCHEMA
# ============================================================================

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
# STRUCTURED LLM OUTPUT SCHEMAS
# ============================================================================

class DiagnosisSchema(BaseModel):
    diagnosis: str = Field(description="The primary diagnosed root cause of the incident")
    confidence_score: float = Field(description="Confidence score between 0.0 and 1.0")
    evidence_summary: str = Field(description="Brief summary of evidence supporting the diagnosis")
    hypotheses: List[str] = Field(description="Alternative hypotheses considered")

class RemediationStep(BaseModel):
    step: int = Field(description="Order of execution starting at 1")
    action: Literal["scale_deployment", "restart_deployment"] = Field(description="The action type to perform")
    params: Dict = Field(description="Parameters for the action, e.g. {'namespace': 'sentinel-kube', 'deployment_name': 'chaos-api', 'replicas': 3}")
    risk_level: Literal["LOW", "MEDIUM", "HIGH"] = Field(description="Risk level of the action")
    description: str = Field(description="Explanation of what this step does and why")

class RemediationPlanSchema(BaseModel):
    plan: List[RemediationStep] = Field(description="List of ordered remediation steps")

class SafetyEvaluationSchema(BaseModel):
    approved: bool = Field(description="True if the plan is completely safe to execute directly without human approval")
    comments: str = Field(description="Explanation of safety assessment")
    max_risk_level: Literal["LOW", "MEDIUM", "HIGH"] = Field(description="Highest risk level present in the plan")


# ============================================================================
# DETERMINISTIC TOOL FUNCTIONS (Real K8s Interactions)
# ============================================================================

def get_pod_logs(namespace: str, pod_name: str, tail_lines: int = 100) -> str:
    """Deterministic tool: Fetches container logs from the K8s API."""
    try:
        v1 = client.CoreV1Api()
        logs = v1.read_namespaced_pod_log(name=pod_name, namespace=namespace, tail_lines=tail_lines)
        return f"=== Logs for {pod_name} in {namespace} ===\n{logs}"
    except Exception as e:
        return f"[ERROR] Failed to fetch logs for {pod_name}: {str(e)}\n"


def get_k8s_events(namespace: str, target_resource: str) -> str:
    """Deterministic tool: Queries namespace events and filters by target resource."""
    try:
        v1 = client.CoreV1Api()
        events = v1.list_namespaced_event(namespace=namespace)
        relevant_events = []
        for event in events.items:
            ref_name = event.involved_object.name or ""
            if target_resource in ref_name or ref_name in target_resource:
                relevant_events.append(
                    f"[{event.last_timestamp}] Reason: {event.reason} | Message: {event.message}"
                )
        if not relevant_events:
            return f"No events found for {target_resource} in namespace {namespace}.\n"
        return f"=== Events for {target_resource} in {namespace} ===\n" + "\n".join(relevant_events) + "\n"
    except Exception as e:
        return f"[ERROR] Failed to fetch events: {str(e)}\n"


def query_prometheus_metric(query: str) -> Dict:
    """Deterministic tool: Runs a PromQL query against Prometheus API if available."""
    url = f"http://localhost:9090/api/v1/query?query={urllib.parse.quote(query)}"
    try:
        req = urllib.request.Request(url)
        with urllib.request.urlopen(req, timeout=2) as response:
            res = json.loads(response.read().decode())
            if res.get("status") == "success":
                return {
                    "query": query,
                    "status": "success",
                    "result": res.get("data", {}).get("result", [])
                }
    except Exception:
        # Fallback to simulated metrics if Prometheus is not running/forwarded
        pass
    
    value = 95.5 if "cpu" in query.lower() or "memory" in query.lower() else 5.0
    return {
        "query": query,
        "status": "simulated",
        "value": value,
        "unit": "percent",
        "timestamp": datetime.now().isoformat()
    }


def restart_deployment(namespace: str, deployment_name: str) -> Dict:
    """Deterministic tool: Triggers a rolling restart on a deployment."""
    import datetime
    now = datetime.datetime.utcnow().isoformat() + "Z"
    patch = {
        "spec": {
            "template": {
                "metadata": {
                    "annotations": {
                        "kubectl.kubernetes.io/restartedAt": now
                    }
                }
            }
        }
    }
    try:
        apps_v1 = client.AppsV1Api()
        apps_v1.patch_namespaced_deployment(name=deployment_name, namespace=namespace, body=patch)
        return {
            "action": "restart_deployment",
            "namespace": namespace,
            "deployment": deployment_name,
            "status": "success",
            "timestamp": now
        }
    except Exception as e:
        return {
            "action": "restart_deployment",
            "namespace": namespace,
            "deployment": deployment_name,
            "status": "failed",
            "error": str(e),
            "timestamp": now
        }


def scale_deployment(namespace: str, deployment_name: str, replicas: int) -> Dict:
    """Deterministic tool: Scales a deployment to target replicas."""
    import datetime
    now = datetime.datetime.utcnow().isoformat() + "Z"
    patch = {
        "spec": {
            "replicas": replicas
        }
    }
    try:
        apps_v1 = client.AppsV1Api()
        apps_v1.patch_namespaced_deployment(name=deployment_name, namespace=namespace, body=patch)
        return {
            "action": "scale_deployment",
            "namespace": namespace,
            "deployment": deployment_name,
            "replicas": replicas,
            "status": "success",
            "timestamp": now
        }
    except Exception as e:
        return {
            "action": "scale_deployment",
            "namespace": namespace,
            "deployment": deployment_name,
            "replicas": replicas,
            "status": "failed",
            "error": str(e),
            "timestamp": now
        }


# ============================================================================
# GRAPH NODES
# ============================================================================

def evidence_gathering_node(state: IncidentState) -> Dict:
    """NODE 1: Deterministic evidence collection.
    Queries the live Kubernetes API to dynamically resolve pod names and fetch telemetry.
    """
    print(f"\n🔍 [Evidence Gathering] Collecting data for incident {state['incident_id']}...")
    init_k8s_client()

    namespace = state["namespace"]
    deployment = state.get("target_deployment", "")
    target_pod = state.get("target_pod")

    # Dynamically search for running pod name under target deployment
    if not target_pod or target_pod == "unknown" or "api-server" in target_pod:
        try:
            v1 = client.CoreV1Api()
            pods = v1.list_namespaced_pod(namespace=namespace, label_selector=f"app={deployment}")
            if pods.items:
                target_pod = pods.items[0].metadata.name
                print(f"  Located running pod for deployment '{deployment}': {target_pod}")
            else:
                # Fallback to listing any pod in namespace
                pods = v1.list_namespaced_pod(namespace=namespace)
                if pods.items:
                    target_pod = pods.items[0].metadata.name
                    print(f"  No pod matching label app={deployment}. Defaulting to first pod: {target_pod}")
        except Exception as e:
            print(f"  Warning: Failed to query K8s pods dynamically: {e}")

    logs = get_pod_logs(namespace, target_pod) if target_pod else "[ERROR] No target pod resolved."
    events = get_k8s_events(namespace, deployment)
    metrics = query_prometheus_metric(f"container_cpu_usage_seconds_total{{namespace='{namespace}'}}")

    return {
        "target_pod": target_pod,
        "logs": logs,
        "k8s_events": events,
        "prometheus_metrics": str(metrics)
    }


def root_cause_analysis_node(state: IncidentState) -> Dict:
    """NODE 2: LLM-driven root cause diagnosis.
    Synthesizes raw deterministic evidence into a structured diagnostic report.
    """
    print(f"\n🧠 [Root Cause Analysis] Diagnosing incident...")

    if not os.environ.get("OPENAI_API_KEY"):
        print("  [LLM] Warning: OPENAI_API_KEY not found. Running simulated diagnosis.")
        diagnosis = {
            "diagnosis": "Memory leak causing OOMKilled events. Pod exceeds memory limits under load.",
            "confidence_score": 0.92,
            "evidence_summary": "CrashLoopBackOff events + memory limits of 64Mi reached.",
            "hypotheses": [
                "Memory leak in Python app code",
                "Pod resource limits are set too low",
                "Transient thread spike"
            ]
        }
        return {"root_cause_analysis": diagnosis}

    try:
        llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
        structured_llm = llm.with_structured_output(DiagnosisSchema)
        
        prompt = f"""You are the Lead SRE Agent in our SENTINEL_KUBE platform. 
        Analyze the telemetry logs, events, and metrics below to determine the primary root cause.
        
        Telemetry Evidence:
        Logs: {state['logs']}
        Events: {state['k8s_events']}
        Metrics: {state['prometheus_metrics']}
        """
        response = structured_llm.invoke(prompt)
        return {"root_cause_analysis": response.model_dump()}
    except Exception as e:
        print(f"  [LLM Error] Failed to query OpenAI API: {e}. Falling back to simulation.")
        return {
            "root_cause_analysis": {
                "diagnosis": f"Error running LLM analysis: {str(e)}",
                "confidence_score": 0.0,
                "evidence_summary": "System error",
                "hypotheses": []
            }
        }


def remediation_planning_node(state: IncidentState) -> Dict:
    """NODE 3: LLM-driven remediation planning.
    Formulates a structured sequence of execution steps.
    """
    print(f"\n📋 [Remediation Planning] Creating action plan...")

    if not os.environ.get("OPENAI_API_KEY"):
        print("  [LLM] Warning: OPENAI_API_KEY not found. Running simulated planning.")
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

    try:
        llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
        structured_llm = llm.with_structured_output(RemediationPlanSchema)
        
        prompt = f"""You are the SRE Planning Agent. Formulate an ordered list of remediation steps.
        Use only the allowed actions: 'scale_deployment' or 'restart_deployment'.
        
        Incident Data:
        Alert Name: {state['alert_name']}
        Namespace: {state['namespace']}
        Target Deployment: {state.get('target_deployment', 'unknown')}
        Diagnosed Root Cause: {state.get('root_cause_analysis', {}).get('diagnosis', '')}
        """
        response = structured_llm.invoke(prompt)
        # Convert Pydantic objects to simple dictionaries
        return {"remediation_plan": [step.model_dump() for step in response.plan]}
    except Exception as e:
        print(f"  [LLM Error] Failed to plan: {e}. Falling back to simulation.")
        return {"remediation_plan": []}


def critic_safety_node(state: IncidentState) -> Dict:
    """NODE 4: LLM-driven safety evaluation.
    Evaluates risk and determines if plan execution requires human-in-the-loop intercept.
    """
    print(f"\n🛡️ [Critic/Safety] Evaluating plan safety...")

    plan = state.get("remediation_plan", [])
    max_risk = max((step.get("risk_level", "LOW") for step in plan), default="LOW")

    if not os.environ.get("OPENAI_API_KEY"):
        evaluation = {
            "approved": max_risk != "HIGH",
            "comments": f"Plan contains {max_risk} risk actions. Human approval required for HIGH risk.",
            "max_risk_level": max_risk
        }
        return {"plan_evaluation": evaluation}

    try:
        llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
        structured_llm = llm.with_structured_output(SafetyEvaluationSchema)
        
        prompt = f"""You are the SRE Safety Evaluator. Analyze the proposed steps and assess the risk.
        If there are any 'HIGH' risk steps (like restarting components) or scale limits exceeded, set approved to false.
        
        Remediation Steps:
        {json.dumps(plan, indent=2)}
        """
        response = structured_llm.invoke(prompt)
        return {"plan_evaluation": response.model_dump()}
    except Exception as e:
        print(f"  [LLM Error] Critic evaluation failed: {e}.")
        return {
            "plan_evaluation": {
                "approved": max_risk != "HIGH",
                "comments": f"Defaulting evaluation based on risk: {max_risk}.",
                "max_risk_level": max_risk
            }
        }


def human_approval_node(state: IncidentState) -> Dict:
    """NODE 5: Human-in-the-Loop approval gate.
    This node serves as the pause point. When graph compilation sets this node as an interrupt,
    LangGraph execution will halt before entering this node, allowing external state updates.
    """
    print(f"\n👤 [Human Approval Node] Execution reached approval gate.")
    # The actual interruption is handled at the graph compile layer (interrupt_before).
    # When resumed, we read the human_approval field.
    return {}


def action_execution_node(state: IncidentState) -> Dict:
    """NODE 6: Deterministic action execution.
    Executes the approved remediation steps using real K8s API client wrappers.
    """
    print(f"\n⚡ [Action Execution] Executing remediation plan...")
    init_k8s_client()

    plan = state.get("remediation_plan", [])
    history = []

    for step in plan:
        action = step["action"]
        params = step["params"]
        print(f"  Executing step {step['step']}: {action} with params {params}...")

        # Map string keys to wrapper functions
        if action == "scale_deployment":
            # Ensure parameter names match our function signatures
            res = scale_deployment(
                namespace=params.get("namespace", "sentinel-kube"),
                deployment_name=params.get("deployment_name"),
                replicas=int(params.get("replicas", 1))
            )
        elif action == "restart_deployment":
            res = restart_deployment(
                namespace=params.get("namespace", "sentinel-kube"),
                deployment_name=params.get("deployment_name")
            )
        else:
            res = {"action": action, "status": "unknown", "error": "Unknown action"}

        history.append(res)
        print(f"    Result: {res['status']}")

    return {"execution_history": history}


def verification_node(state: IncidentState) -> Dict:
    """NODE 7: Post-remediation verification.
    Queries the K8s API to verify if the deployment has reached ready status (no crashes/restart loops).
    """
    print(f"\n✅ [Verification] Checking cluster recovery status...")
    init_k8s_client()

    namespace = state["namespace"]
    deployment = state.get("target_deployment", "")
    
    status = "FAILED"
    try:
        apps_v1 = client.AppsV1Api()
        dep = apps_v1.read_namespaced_deployment(name=deployment, namespace=namespace)
        
        # Check replicas and status
        ready_replicas = dep.status.ready_replicas or 0
        desired_replicas = dep.spec.replicas or 0
        
        print(f"  Deployment status: Desired={desired_replicas}, Ready={ready_replicas}")
        if ready_replicas >= desired_replicas and desired_replicas > 0:
            status = "VERIFIED"
        else:
            status = "FAILED"
    except Exception as e:
        print(f"  Verification check failed: {e}")
        status = "FAILED"

    print(f"  Verification result: {status}")
    return {"verification_status": status}


def incident_reporter_node(state: IncidentState) -> Dict:
    """NODE 8: Generate post-mortem Markdown report.
    Uses an LLM (with deterministic fallback) to generate a clean incident summary.
    """
    print(f"\n📝 [Incident Reporter] Generating post-mortem report...")

    report_meta = f"""# Incident Report: {state['incident_id']}

## Metadata
- **Alert:** {state['alert_name']}
- **Namespace:** {state['namespace']}
- **Target Deployment:** {state.get('target_deployment', 'N/A')}
- **Target Pod:** {state.get('target_pod', 'N/A')}

## Root Cause Analysis
- **Diagnosis:** {state.get('root_cause_analysis', {}).get('diagnosis', 'N/A')}
- **Confidence:** {state.get('root_cause_analysis', {}).get('confidence_score', 0.0) * 100}%

## Actions Taken
"""
    for step in state.get('remediation_plan', []):
        report_meta += f"- Step {step['step']}: {step['description']} (Risk: {step['risk_level']})\n"

    report_meta += "\n## Execution History\n"
    for action in state.get('execution_history', []):
        error_msg = f" | Error: {action['error']}" if 'error' in action else ""
        report_meta += f"- `{action['action']}`: {action['status']}{error_msg} ({action.get('timestamp', '')})\n"

    report_meta += f"\n## Verification\n- **Status:** {state.get('verification_status', 'N/A')}\n"

    # Use LLM to write a professional narrative if key exists
    if os.environ.get("OPENAI_API_KEY"):
        try:
            llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.7)
            prompt = f"""Write a professional SRE post-mortem narrative for this incident based on the metadata summary:
            {report_meta}
            Include lessons learned and recommendations.
            """
            narrative = llm.invoke(prompt).content
            return {"incident_report": report_meta + "\n## SRE Executive Summary\n" + narrative}
        except Exception:
            pass

    # Fallback to pure deterministic report
    return {"incident_report": report_meta}


def alert_human_node(state: IncidentState) -> Dict:
    """Fallback node when verification fails."""
    print(f"\n🚨 [ALERT] Verification failed! SRE human intervention required.")
    return {"incident_report": f"VERIFICATION FAILED for {state['incident_id']}. Manual intervention required."}


# ============================================================================
# CONDITIONAL EDGE ROUTERS
# ============================================================================

def route_after_critic(state: IncidentState) -> Literal["human_approval", "action_execution"]:
    """ROUTER: Decides whether to ask for human approval or execute directly."""
    evaluation = state.get("plan_evaluation", {})
    approved = evaluation.get("approved", True)

    if not approved:
        print("  → Routing to: Human Approval (HIGH risk or evaluator rejected)")
        return "human_approval"
    else:
        print("  → Routing to: Action Execution (Plan approved for auto-remediation)")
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

    # Static edges
    builder.add_edge(START, "evidence_gathering")
    builder.add_edge("evidence_gathering", "root_cause_analysis")
    builder.add_edge("root_cause_analysis", "remediation_planning")
    builder.add_edge("remediation_planning", "critic_safety")

    # Conditional edge 1: Route based on safety evaluation
    builder.add_conditional_edges(
        "critic_safety",
        route_after_critic,
        {
            "human_approval": "human_approval",
            "action_execution": "action_execution"
        }
    )

    # Conditional edge 2: Route based on human approval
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

    # Conditional edge 3: Route based on verification result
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

    # Compile with checkpointing AND human-in-the-loop interruption
    checkpointer = SqliteSaver.from_conn_string("sqlite:///sentinel_kube.db")
    graph = builder.compile(checkpointer=checkpointer, interrupt_before=["human_approval"])

    return graph


# ============================================================================
# RUN THE GRAPH
# ============================================================================

if __name__ == "__main__":
    graph = build_sentinel_graph()

    # Initial state targeting the newly deployed chaos-api service
    initial_state = {
        "incident_id": str(uuid.uuid4())[:8],
        "alert_name": "HighMemoryUsage",
        "namespace": "sentinel-kube",
        "target_pod": "unknown",  # Resolved dynamically in Node 1
        "target_deployment": "chaos-api",
        "raw_alert_payload": {"severity": "critical", "value": 95.5},
        "execution_history": []
    }

    # Config with thread_id for checkpointing
    config = {"configurable": {"thread_id": f"incident-{initial_state['incident_id']}"}}

    print("\n" + "="*70)
    print("  🛡️ SENTINEL_KUBE — Incident Response Execution Engine")
    print("="*70)

    # 1. Stream execution until completed or paused
    print("\n🚀 Executing investigation phase...")
    for chunk in graph.stream(initial_state, config, stream_mode="updates"):
        for node_name, node_output in chunk.items():
            print(f"\n📦 Node '{node_name}' completed. Updated keys: {list(node_output.keys())}")

    # 2. Check if the graph execution is currently interrupted
    state = graph.get_state(config)
    if state.next:
        print("\n" + "="*60)
        print("⚠️ Graph execution interrupted! Human approval required.")
        print("="*60)
        
        plan = state.values.get("remediation_plan", [])
        evaluation = state.values.get("plan_evaluation", {})
        
        print("\nProposed Plan:")
        for step in plan:
            print(f"  Step {step.get('step')}: {step.get('description')}")
            print(f"    Action: {step.get('action')} | Risk: {step.get('risk_level')}")
        print(f"\nSafety Assessment: {evaluation.get('comments', '')}")
        print("="*60)
        
        # Interactive prompt in the terminal
        user_input = input("\nApprove remediation execution? (yes/no): ").strip().lower()
        approval_status = "APPROVED" if user_input == "yes" else "REJECTED"
        
        # Update the state with the human decision
        graph.update_state(config, {"human_approval": approval_status}, as_node="human_approval")
        
        # Resume the graph execution (None tells LangGraph to continue from checkpoint)
        print("\n🚀 Resuming execution flow...")
        for chunk in graph.stream(None, config, stream_mode="updates"):
            for node_name, node_output in chunk.items():
                print(f"\n📦 Node '{node_name}' completed. Updated keys: {list(node_output.keys())}")

    # 3. Output execution summary
    final_state = graph.get_state(config)
    print("\n" + "="*70)
    print("  ✅ RUN COMPLETE")
    print("="*70)
    print(f"Final verification status: {final_state.values.get('verification_status')}")
    print(f"Report generated: {'Yes' if final_state.values.get('incident_report') else 'No'}")
    
    # Save the report to a local markdown file
    report_content = final_state.values.get('incident_report')
    if report_content:
        report_file = f"incident_report_{final_state.values.get('incident_id')}.md"
        with open(report_file, "w") as f:
            f.write(report_content)
        print(f"Report written to file: {report_file}")
