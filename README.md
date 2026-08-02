# SENTINEL_KUBE: Autonomous Kubernetes Incident Response Platform

**SENTINEL_KUBE** is a hybrid deterministic/reasoning platform that detects Kubernetes deployment incidents, investigates them by pulling live logs/events, determines root cause using LangGraph and LLMs, prompts for human approval, executes remediation actions, and generates post-mortem reports.

This document details the step-by-step instructions to set up and run this project on any machine.

---

## 🛠️ 1. Prerequisites (To Download & Install)

Before starting, download and install the following tools on the target machine:

1.  **Docker Desktop**: Required to run container workloads and host the local Kubernetes nodes.
    *   [Download Docker Desktop](https://www.docker.com/products/docker-desktop/) (Enable WSL 2 backend on Windows).
2.  **Kind (Kubernetes in Docker)**: A tool for running local Kubernetes clusters using Docker container nodes.
    *   *Windows*: `choco install kind` or download binary from GitHub.
    *   *macOS*: `brew install kind`
    *   *Linux*: `curl -Lo ./kind https://kind.sigs.k8s.io/dl/v0.23.0/kind-linux-amd64 && chmod +x ./kind && mv ./kind /usr/local/bin/kind`
3.  **kubectl**: The Kubernetes command-line tool.
    *   *Windows*: `choco install kubernetes-cli` or download binary.
    *   *macOS*: `brew install kubernetes-cli`
    *   *Linux*: Download via standard package managers or curl.
4.  **Python 3.11+**: The programming language runtime.
    *   [Download Python](https://www.python.org/downloads/) (Make sure to check "Add Python to PATH" during installation).

---

## 📦 2. Python Dependencies

Once Python is installed, open your terminal (PowerShell, Command Prompt, or Bash) and run:

```bash
pip install langgraph langchain langchain-openai kubernetes pydantic
```

---

## 🚀 3. Step-by-Step Setup & Running Guide

### Step 3.1: Start Docker Desktop
Ensure Docker Desktop is running and active (green status indicator).

### Step 3.2: Create the Cluster & Deploy the Chaos Target
You can use the automated script or run the commands manually.

*   **Option A: Automated Script (Windows)**:
    In PowerShell, run:
    ```powershell
    .\setup_env.ps1
    ```
*   **Option B: Manual Commands (Cross-Platform - macOS, Linux, Windows)**:
    1.  Create the Kind cluster (using a highly stable Kubernetes version):
        ```bash
        kind create cluster --name sentinel-kube --image kindest/node:v1.29.2
        ```
    2.  Set your context:
        ```bash
        kind export kubeconfig --name sentinel-kube
        ```
    3.  Build the Chaos API image:
        ```bash
        cd chaos-api
        docker build -t chaos-api:latest .
        cd ..
        ```
    4.  Load the local image into your Kind cluster:
        ```bash
        kind load docker-image chaos-api:latest --name sentinel-kube
        ```
    5.  Apply the Kubernetes manifests:
        ```bash
        kubectl apply -f chaos-api/k8s-manifests.yaml
        ```

Verify the deployment is running:
```bash
kubectl get pods -n sentinel-kube
```
*(You should see `chaos-api-...` pod status as `Running`)*.

---

## 🔥 4. Testing & Running the SRE Agent Workflow

To test the full autonomous loops, follow this sequence:

### Step 4.1: Enable Port-Forwarding
To talk to the target Chaos API application, forward its port to your host machine:
```bash
kubectl port-forward svc/chaos-api-service 8000:8000 -n sentinel-kube
```
*(Leave this terminal running in the background).*

### Step 4.2: Inject a Failure (Trigger Chaos)
In a new terminal window, invoke one of the failure endpoints on the Chaos API using `curl` or opening the link in your browser:

*   **Trigger OOM (Out Of Memory)**:
    ```bash
    curl http://localhost:8000/chaos/oom
    ```
    *This triggers a memory leak. The K8s resource limits of 64Mi will quickly terminate the container and you will see `OOMKilled` and `CrashLoopBackOff` in your events.*
*   **Trigger Crash**:
    ```bash
    curl http://localhost:8000/chaos/crash
    ```
*   **Trigger Readiness Probe Failure**:
    ```bash
    curl http://localhost:8000/chaos/readiness-fail
    ```

### Step 4.3: Set OpenAI API Key (Optional)
If you want to run with real LLM analysis, set your OpenAI API key:
*   *Windows (PowerShell)*: `$env:OPENAI_API_KEY="your-key-here"`
*   *macOS/Linux (Bash)*: `export OPENAI_API_KEY="your-key-here"`

*(If no key is set, the script will gracefully run in **Demo/Simulation Mode** for its reasoning steps, allowing you to test the K8s API commands and LangGraph state logic without cost).*

### Step 4.4: Execute the Agent Engine
Run the engine script:
```bash
python sentinel_kube_starter.py
```

### Step 4.5: Interactive Human approval
The script will perform the initial investigation and pause at the approval gate:
```text
Proposed Plan:
  Step 1: Scale deployment to handle load while investigating
    Action: scale_deployment | Risk: MEDIUM
  Step 2: Rolling restart to clear memory leak state
    Action: restart_deployment | Risk: HIGH

Safety Assessment: Plan contains HIGH risk actions. Human approval required.
============================================================

Approve remediation execution? (yes/no):
```
1.  Type **`yes`** and hit Enter.
2.  The engine will execute the actions on the cluster, verify that the deployment has successfully recovered to a healthy state, and output an SRE report: `incident_report_<id>.md`.
