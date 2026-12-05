# 01 – System Context, Container and Deployment Design

**Document Purpose:** Provide C4-style System Context, Container, and Deployment architecture views representing all external actors, runtime containers, and infrastructure boundaries.

---

## A. System Context Diagram

```mermaid
flowchart TB
    VA["Upstream Voice Agent Platforms<br/>(e.g., YuVoice, Telephony/Bot Runtimes)"] -->|"Submit Completed Transcripts +<br/>Optional AgentActions (HTTPS / Batch)"| SENTINEL["SENTINEL Platform<br/>(Independent AI-Agent Safety &<br/>Invariant Verification Layer)"]
    CI["Existing Conversation Intelligence<br/>(e.g., YuCI — QA/Sentiment/Coaching)"] -.->|"Complementary Layer<br/>(Optional Transcript Feed)"| SENTINEL
    DEV["Integration Developer / CLI Runner"] -->|"Configure Agents, Keys &<br/>Run 3-Min Sample Eval"| SENTINEL
    COMP["Compliance Administrator"] -->|"Author Declarative Policies &<br/>Manage Immutable Versions"| SENTINEL
    REV["Safety Reviewer"] -->|"Inspect Evidence, Coverage Gaps<br/>& Record Review Verdicts"| SENTINEL
    AUD["Auditor / Platform Admin"] -->|"Inspect Append-Only Audit Trail<br/>& Pipeline Health Metrics"| SENTINEL
    SENTINEL -->|"Redacted-Only Semantic Eval<br/>(Read-Only, Optional / Swappable)"| LLM["External or Local AI Provider<br/>(or Offline Fallback)"]
    SENTINEL -->|"OTLP Traces & Metrics"| OBS["Observability Backend<br/>(Prometheus / OTLP Collector)"]
```

---

## B. Container Architecture Diagram

```mermaid
flowchart TB
    subgraph ClientTier ["Client & Integration Tier"]
        BROWSER["Safety Reviewer / Admin Browser<br/>(React 19 + TypeScript + Vite SPA)"]
        UPSTREAM["Upstream Voice Platform / CLI Batch Runner"]
    end

    subgraph RuntimeContainers ["SENTINEL Docker Compose Runtime"]
        FE["Frontend Static Container<br/>(Nginx stable / Static Bundle + CSP)"]
        API["Backend API Container<br/>(Python 3.12+ + FastAPI 0.x + Pydantic v2 + Uvicorn)<br/>Auth, Ingestion, Redaction (Approach A), Policy CRUD, Review, Analytics"]
        WORKER["Background Worker Container(s)<br/>(Python 3.12+ Worker Pool)<br/>Ordering, Coverage, 5-Dim Provenance, Track 1, Track 2, Incidents"]
        DB[("PostgreSQL 17 Container<br/>Redacted Canonical Calls, Turns, Actions, Policies,<br/>Evaluations, Incidents, AuditEvents, Outbox")]
    end

    subgraph ExternalProviders ["External / Optional Services"]
        EXT_AI["External / Local LLM API<br/>(Strictly Redacted Payloads Only)"]
        OTEL["OTLP / Metrics Collector"]
    end

    BROWSER -->|"HTTPS"| FE
    FE -->|"REST /api/v1/* (JWT)"| API
    UPSTREAM -->|"REST /api/v1/calls/ingest (API Key)"| API
    API -->|"ACID Read/Write + Outbox Enqueue"| DB
    WORKER -->|"SKIP LOCKED Claim + Results Persist"| DB
    WORKER -->|"Redacted Prompt + Schema Gate"| EXT_AI
    API -->|"OTLP / /metrics"| OTEL
    WORKER -->|"OTLP / /metrics"| OTEL
```

---

## E. Deployment Architecture Diagram (Challenge & Production Profiles)

```mermaid
flowchart LR
    subgraph ChallengeProfile ["Challenge Single-Command Profile (<=180s E2E)"]
        CMD["Single CLI / Docker Compose Command"] --> C_DB[("PostgreSQL 17")]
        CMD --> C_API["sentinel-api (1 replica)"]
        CMD --> C_WRK["sentinel-worker (1..2 replicas, offline/mock or live Track 2)"]
        CMD --> C_FE["sentinel-ui (Nginx static)"]
    end

    subgraph ProductionProfile ["Horizontal Production Profile (100k+ calls/day)"]
        LB["TLS Ingress / Load Balancer"] --> P_API["API Replicas (Stateless xN)"]
        P_API --> P_DB[("PostgreSQL 17 Primary + Read Replica<br/>+ Optional RLS & Time Partitioning")]
        P_WRK["Worker Pool (Horizontally Scaled xM<br/>Queue-Depth Autoscale)"] --> P_DB
        P_WRK -->|"mTLS / Zero-Retention Tier"| P_LLM["External or Self-Hosted LLM"]
    end
```
