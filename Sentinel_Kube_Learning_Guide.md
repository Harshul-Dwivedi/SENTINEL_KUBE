# SENTINEL_KUBE: Pre-Requisite Learning Guide

To build **SENTINEL_KUBE**, you do not need to become a certified Kubernetes Administrator or an AI researcher. You only need a working familiarity with specific core concepts. 

This guide outlines exactly what you need to know, complete with quick examples.

---

## ☸️ 1. Kubernetes (K8s) Fundamentals

You will be running a local Kubernetes cluster using [Kind (Kubernetes in Docker)](https://kind.sigs.k8s.io/).

### The Core Resources to Understand:
*   **Pod**: The smallest deployable unit in K8s (runs your containers).
*   **Deployment**: Manages your Pods. It defines how many replicas (copies) should run and handles updates (rolling restarts).
*   **Service**: Exposes your Pods to the network (allows the Alert Listener or a browser to talk to your app).
*   **Namespace**: Virtual folders to isolate resources. We will run our system in `default` or a custom `sentinel` namespace.
*   **Event**: Cluster-level logs showing resource creation, scheduling issues, restarts, or crashes.

### The 5 Essential `kubectl` Commands:
You should know how to run these in your terminal:
1.  `kubectl get pods -n <namespace>`: Lists all running pods.
2.  `kubectl logs <pod-name> -n <namespace>`: Prints standard output logs from a pod.
3.  `kubectl describe pod <pod-name> -n <namespace>`: Shows detailed configuration, events, state, and crash reasons (e.g. `OOMKilled`).
4.  `kubectl get events -n <namespace> --sort-by='.metadata.creationTimestamp'`: Shows chronological events in the namespace.
5.  `kubectl rollout restart deployment/<deployment-name> -n <namespace>`: Gracefully restarts all pods in a deployment.

---

## 📈 2. Prometheus Metrics & Alertmanager

Prometheus collects numerical metrics from applications and Kubernetes itself, storing them as time-series data.

### The Concepts to Understand:
*   **Scraping**: Prometheus polls applications at a regular interval (e.g., every 15s) to pull metrics from an `/metrics` endpoint.
*   **PromQL (Prometheus Query Language)**: Used to search metrics. You only need to understand basic queries:
    *   `container_memory_working_set_bytes`: Check pod memory usage.
    *   `container_cpu_usage_seconds_total`: Check pod CPU usage.
    *   `http_requests_total`: Rate of HTTP requests.
*   **Alertmanager**: When a metric exceeds a threshold (e.g., CPU > 90% for 2 mins), Prometheus sends an alert payload. We will configure Alertmanager to send this alert as an HTTP webhook post to our Alert Listener.

---

## 🐍 3. Python `kubernetes` Client Library

Instead of typing terminal commands, our deterministic Python agents will use the official Python client.

### What you need to know:
Understand that `kubectl` actions map directly to Python SDK calls:
*   `kubectl get pods` ──► `client.CoreV1Api().list_namespaced_pod(namespace)`
*   `kubectl logs` ──► `client.CoreV1Api().read_namespaced_pod_log(pod_name, namespace)`
*   `kubectl get events` ──► `client.CoreV1Api().list_namespaced_event(namespace)`

You will learn how to write simple helper functions around these API calls.

---

## 🦜 4. LangGraph & AI Orchestration

LangGraph is a library for building stateful, multi-agent applications with LLMs. Think of it as a state machine.

### The 3 Core Concepts:
1.  **State**: A shared memory structure (represented as a Python dictionary or Class) that holds all incident information throughout the investigation (e.g., alerts, logs, root cause, plans). Every node in the graph can read and modify this state.
2.  **Nodes**: Standard Python functions. Each agent (Logs, Root Cause, Planner) is a node that takes the State, does some work, and returns updated State fields.
3.  **Edges**: Direct the flow of execution. They connect Node A to Node B. Conditional Edges determine what to execute next based on the state (e.g., if risk is "High", route to `human_approval_node`; otherwise route to `execution_node`).

---

## 💡 Practical Setup Checklist to Start

To prepare your machine:
1.  **Install Docker Desktop**: Required to host your local Kubernetes cluster.
2.  **Install Kind**: Run `choco install kind` (Windows) or download the executable.
3.  **Install kubectl**: The CLI tool to control Kubernetes clusters.
4.  **Python 3.11+**: Ensure you have Python installed and can run `pip install langgraph kubernetes langchain-openai`.
