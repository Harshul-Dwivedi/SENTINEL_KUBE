# Sentinel AI

## Autonomous Multi-Agent Kubernetes Incident Response Platform

### Objective

Build an autonomous platform capable of:

-   Detecting Kubernetes incidents.
-   Investigating the cluster using multiple specialized AI agents.
-   Determining the most likely root cause.
-   Executing safe remediation actions.
-   Verifying recovery.
-   Producing a human-readable incident report.

The focus is production-grade software engineering, distributed systems,
Kubernetes, and multi-agent orchestration.

------------------------------------------------------------------------

# High-Level Architecture

``` text
                Prometheus Alerts
                       │
                       ▼
              Alert Listener Service
                       │
                       ▼
               Orchestrator Agent
                       │
      ┌────────────────┼────────────────┐
      ▼                ▼                ▼
 Log Agent       Metrics Agent     Events Agent
      │                │                │
      └────────────────┼────────────────┘
                       ▼
              Root Cause Agent
                       ▼
             Action Planner Agent
                       ▼
              Execution Agent
                       ▼
            Verification Agent
                       ▼
             Reporting Agent
```

------------------------------------------------------------------------

# Technology Stack

## Backend

-   Go (preferred) or Python

## AI

-   LangGraph
-   OpenAI API
-   MCP (future)

## Infrastructure

-   Kubernetes (Kind)
-   Docker

## Data

-   PostgreSQL
-   Redis

## Messaging

-   Kafka (preferred) or Redis Streams

## Observability

-   Prometheus
-   Grafana
-   Loki
-   OpenTelemetry

------------------------------------------------------------------------

# Repository Structure

``` text
sentinel-ai/

agents/
    orchestrator/
    alert/
    logs/
    metrics/
    events/
    rootcause/
    planner/
    executor/
    verifier/
    reporter/

services/
    alert-listener/
    kubernetes-client/
    llm-service/

shared/
    prompts/
    models/
    schemas/

deployments/
    kubernetes/

simulation/

docs/
```

------------------------------------------------------------------------

# Agent Responsibilities

## Alert Agent

-   Parse Prometheus alerts
-   Create Incident object
-   Notify orchestrator

## Log Agent

-   Fetch pod logs
-   Detect exceptions
-   Detect OOM
-   Detect timeout
-   Detect database failures

## Metrics Agent

-   Analyze CPU
-   Memory
-   Network
-   Latency
-   Error rate

## Events Agent

-   Analyze Kubernetes events
-   CrashLoopBackOff
-   ImagePullBackOff
-   OOMKilled
-   FailedScheduling
-   NodeNotReady

## Root Cause Agent

Combines outputs from all investigation agents to determine: - Root
cause - Confidence - Supporting evidence - Alternative hypotheses

## Action Planner Agent

Creates an ordered remediation plan without executing it.

## Execution Agent

Safely performs actions such as: - Restart deployment - Restart pod -
Rollback deployment - Scale replicas - Drain node

## Verification Agent

Checks whether remediation solved the issue.

## Reporting Agent

Generates: - Incident timeline - Root cause summary - Actions taken -
Recovery duration - Lessons learned

------------------------------------------------------------------------

# Orchestration Flow

``` text
Alert
  ↓
Orchestrator
  ↓
Parallel Investigation
 ├── Logs
 ├── Metrics
 └── Events
  ↓
Root Cause
  ↓
Planner
  ↓
Executor
  ↓
Verification
  ↓
Report
```

------------------------------------------------------------------------

# Shared Incident State

Every incident maintains:

-   Status
-   Namespace
-   Deployment
-   Pod information
-   Logs summary
-   Metrics summary
-   Events summary
-   Root cause
-   Recovery plan
-   Execution history
-   Verification status
-   Final report

------------------------------------------------------------------------

# Event Bus Topics

-   incident.created
-   logs.completed
-   metrics.completed
-   events.completed
-   rootcause.completed
-   plan.completed
-   execution.completed
-   verification.completed
-   incident.closed

------------------------------------------------------------------------

# Simulation Environment

Deploy a sample application:

``` text
Frontend
   │
API
   │
Redis
   │
Postgres
```

Simulate failures: - Kill Redis - Crash API - OOM - CPU stress - Wrong
image tag - Broken readiness probe - Delete deployment - Scale
deployment to zero

------------------------------------------------------------------------

# Development Roadmap

1.  Learn Kubernetes fundamentals and deploy Kind.
2.  Build Alert Listener.
3.  Implement Log Agent.
4.  Implement Metrics Agent.
5.  Implement Events Agent.
6.  Build Root Cause Agent.
7.  Build Planner.
8.  Build Executor.
9.  Build Verification Agent.
10. Build Reporting Agent.
11. Add Kafka, Redis, and observability.

------------------------------------------------------------------------

# Future Enhancements

-   Human approval workflow
-   Long-term memory
-   Multi-cluster support
-   GitOps integration
-   Argo Rollouts
-   Slack notifications
-   Jira integration
-   Cost-aware remediation
-   Security incident response

------------------------------------------------------------------------

# Resume Skills Demonstrated

-   Kubernetes
-   Docker
-   Distributed Systems
-   Event-driven Architecture
-   Kafka
-   Redis
-   PostgreSQL
-   LangGraph
-   Multi-Agent Orchestration
-   LLM Tool Calling
-   Prometheus
-   Grafana
-   Loki
-   OpenTelemetry
-   Production Observability
-   Autonomous Incident Remediation
-   System Design
