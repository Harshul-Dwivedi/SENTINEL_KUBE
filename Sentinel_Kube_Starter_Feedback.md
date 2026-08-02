# SENTINEL_KUBE: Starter Code Review & Enhancements

Your starter code in [sentinel_kube_starter.py](file:///D:/PROJECTS/sentinel_kube/sentinel_kube_starter.py) is exceptionally well-structured! You have successfully implemented:
*   A clean `TypedDict` state schema with an `Annotated` list reducer (`operator.add`) for tracking history.
*   Logical flow separation with clear deterministic nodes, reasoning nodes, and conditional edges.
*   Persistent state using `SqliteSaver`.

Here is an engineering review of your code, followed by concrete upgrade patterns to transition from mock simulations to real LLM, K8s, and human-in-the-loop features.

---

## 🌟 What You Did Well
1.  **State Reducers**: Using `Annotated[List[Dict], operator.add]` for `execution_history` is the correct LangGraph pattern for appending logs across nodes without overwriting them.
2.  **Explicit Mapping**: Your conditional edge mapping in `add_conditional_edges` cleanly translates router keys (`"end"`) to target nodes (`"incident_reporter"`).
3.  **Checkpointer Setup**: Initializing `SqliteSaver.from_conn_string` correctly prepares the graph for asynchronous execution, persistence, and state history tracking.

---

## 🚀 Upgrade Opportunities (Mock to Real)

### 1. Real K8s Tool Integration (Deterministic Nodes)
To transition from `[SIMULATED]` outputs, install the `kubernetes` package and initialize the client. Here is how to update your tools:

```python
from kubernetes import client, config

# Load K8s configuration (auto-detects local Kind config or inside-pod SA token)
try:
    config.load_incluster_config()
except config.ConfigException:
    config.load_kube_config()

v1_client = client.CoreV1Api()
apps_v1_client = client.AppsV1Api()

def get_pod_logs(namespace: str, pod_name: str, tail_lines: int = 100) -> str:
    """Real tool: Fetches container logs from the K8s API."""
    try:
        return v1_client.read_namespaced_pod_log(
            name=pod_name,
            namespace=namespace,
            tail_lines=tail_lines
        )
    except Exception as e:
        return f"Error fetching logs for {pod_name}: {str(e)}"

def restart_deployment(namespace: str, deployment_name: str) -> Dict:
    """Real tool: Performs a rolling restart on a deployment by mutating annotations."""
    import datetime
    now = datetime.datetime.now().isoformat()
    # K8s triggers restarts when annotations on the pod template change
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
        apps_v1_client.patch_namespaced_deployment(
            name=deployment_name,
            namespace=namespace,
            body=patch
        )
        return {"action": "restart_deployment", "status": "success", "timestamp": now}
    except Exception as e:
        return {"action": "restart_deployment", "status": "failed", "error": str(e), "timestamp": now}
```

---

### 2. LLM Structured Output (Reasoning Nodes)
For `root_cause_analysis_node` and `remediation_planning_node`, we want the LLM to output exactly our structured schemas (not raw markdown text). LangChain handles this beautifully using **Pydantic**:

```python
from pydantic import BaseModel, Field

# 1. Define the desired output schema
class DiagnosisSchema(BaseModel):
    diagnosis: str = Field(description="The primary diagnosed root cause of the incident")
    confidence_score: float = Field(description="Confidence score between 0.0 and 1.0")
    evidence_summary: str = Field(description="Brief summary of evidence supporting the diagnosis")
    hypotheses: List[str] = Field(description="Alternative hypotheses considered")

# 2. Bind the schema to ChatOpenAI
llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
structured_llm = llm.with_structured_output(DiagnosisSchema)

def root_cause_analysis_node(state: IncidentState) -> Dict:
    print(f"\n🧠 [Root Cause Analysis] Diagnosing incident with LLM...")
    
    prompt = f"""
    You are the Senior SRE Agent. Analyze the logs, events, and metrics to diagnose the root cause.
    
    Telemetry Evidence:
    Logs: {state['logs']}
    Events: {state['k8s_events']}
    Metrics: {state['prometheus_metrics']}
    """
    
    # The LLM directly returns a Pydantic object matching DiagnosisSchema
    response = structured_llm.invoke(prompt)
    
    return {"root_cause_analysis": response.model_dump()}
```

---

### 3. Native Human-in-the-Loop Interrupts
In your starter code, `human_approval_node` was mock-implemented to auto-approve. To make it a true interactive interrupt, we do two things:

#### A. Compile the graph with `interrupt_before`
```python
# Compile the graph specifying that it should pause BEFORE executing human_approval
graph = builder.compile(checkpointer=checkpointer, interrupt_before=["human_approval"])
```

#### B. Handle the pause and resume in your execution loop
When the graph hits `human_approval`, execution exits the generator stream. You must check the state, ask the user for input, and update the state to resume:

```python
# 1. Run the graph until it interrupts
for chunk in graph.stream(initial_state, config, stream_mode="updates"):
    for node_name, node_output in chunk.items():
        print(f"Node '{node_name}' completed.")

# 2. Check if the graph is currently interrupted
state = graph.get_state(config)
if state.next:  # state.next tells us which node is waiting to run (i.e. 'human_approval')
    print("\n⚠️ Graph execution interrupted! Human approval required.")
    
    # Prompt user in terminal
    user_input = input("Approve remediation plan? (yes/no): ").strip().lower()
    approval_status = "APPROVED" if user_input == "yes" else "REJECTED"
    
    # 3. Update the state with the human decision
    graph.update_state(config, {"human_approval": approval_status}, as_node="human_approval")
    
    # 4. Resume execution (passing None tells the graph to read from the checkpoint)
    for chunk in graph.stream(None, config, stream_mode="updates"):
         for node_name, node_output in chunk.items():
             print(f"Node '{node_name}' completed.")
```

---

## 🛠️ Recommended Action Items
1.  **Phase 1 Environment**: Do you want to build the local Kind cluster manifests now so we can test the `get_pod_logs` and `restart_deployment` tools against a real running pod?
2.  **Mock Replacements**: Shall we implement the real Python `kubernetes` client client integrations in your starter file now?
