# Review & Feedback: Sentinel AI Resume Project

## Overall Assessment

**Verdict:** The optimized plan is significantly stronger for a resume
project than the original enterprise-scale design.

  Category                Rating
  ---------------------- --------
  Resume Value            10/10
  Technical Depth         10/10
  Feasibility             9.5/10
  Learning Potential      10/10
  Interview Discussion    10/10

The goal should be to showcase excellent engineering decisions rather
than reproducing every production technology.

------------------------------------------------------------------------

# What I Strongly Agree With

## Single LangGraph Service

-   Keep all agents inside one Python service.
-   Preserve multi-agent orchestration without unnecessary networking
    complexity.

## Python

-   Best ecosystem for LangGraph, LLM SDKs, and AI tooling.

## Skip Kafka Initially

Progression: 1. LangGraph State 2. Redis (optional) 3. Kafka (future
enhancement)

## SQLite

Use SQLite during development for incidents and reports. PostgreSQL can
be introduced later if desired.

## Prometheus Without Loki

Use: - kubectl logs - kubectl describe - kubectl get events - Prometheus
metrics

This dramatically reduces setup complexity.

## Chaos API

Expose endpoints such as: - /chaos/cpu-spike - /chaos/memory-leak -
/chaos/crash - /chaos/error-rate - /chaos/readiness-fail

------------------------------------------------------------------------

# My Recommended Improvements

## 1. Only Use LLMs Where Reasoning Is Needed

### Deterministic Components

-   Alert Agent
-   Log Agent
-   Metrics Agent
-   Events Agent
-   Verification Agent
-   Execution Agent

### LLM Components

-   Root Cause Agent
-   Planner Agent
-   Reporter Agent

The deterministic agents should summarize evidence before sending it to
the LLM.

Benefits: - Lower cost - Faster execution - Better reliability - More
production-like architecture

------------------------------------------------------------------------

## 2. Build Tool-Using Agents

Expose tools such as: - get_pod_logs() - describe_pod() - get_events() -
query_prometheus() - restart_deployment() - scale_deployment() -
verify_endpoint()

Reasoning agents should invoke these tools instead of relying purely on
prompts.

------------------------------------------------------------------------

## 3. Human Approval Gate

Planner → Risk Assessment → Safe? → Execute or → Human Approval

High-risk actions should require approval.

------------------------------------------------------------------------

## 4. Confidence Scores

Every diagnosis should contain: - Root Cause - Confidence - Evidence -
Alternative hypotheses

------------------------------------------------------------------------

## 5. Incident Timeline

Generate a complete timeline: - Alert fired - Investigation started -
Logs analyzed - Root cause identified - Action executed - Verification
complete - Incident closed

This makes reports look professional.

------------------------------------------------------------------------

## 6. Incident Memory

Persist previous incidents and successful remediations.

Future investigations can recommend proven fixes.

------------------------------------------------------------------------

## 7. Evaluator Agent

Planner → Evaluator → Approve / Reject → Execute

An evaluator reviewing another agent's output is a common multi-agent
design pattern.

------------------------------------------------------------------------

# Suggested MVP

## Phase 1

-   Kind
-   Chaos API
-   Prometheus
-   Alert Listener

## Phase 2

-   LangGraph
-   Log Agent
-   Metrics Agent
-   Events Agent

## Phase 3

-   Root Cause Agent
-   Planner

## Phase 4

-   Executor
-   Verification
-   Markdown Reporting

## Phase 5

-   Redis
-   Grafana
-   Human Approval
-   Memory
-   Slack

------------------------------------------------------------------------

# Final Recommendation

Treat Sentinel AI as an engineering platform rather than an AI demo.

A concise project summary:

> Built an autonomous Kubernetes incident response platform using
> multi-agent orchestration. Deterministic agents gathered operational
> evidence from Kubernetes and Prometheus, while reasoning agents
> synthesized findings, planned safe remediation actions, verified
> recovery, and generated post-incident reports.

This project demonstrates: - Kubernetes - Docker - Distributed Systems -
Backend Engineering - AI Agents - Observability - System Design
