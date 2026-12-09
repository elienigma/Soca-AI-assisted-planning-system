# Soca AI — System Architecture

## 1. Architecture Overview

Soca AI implements a hybrid, event-driven architecture that separates artificial intelligence interpretation, deterministic production optimization, operational monitoring and human-controlled execution.

The factory simulator remains the authoritative source of factory conditions. The planner consumes structured operational data through REST APIs and receives disruption notifications through Server-Sent Events (SSE).

## 2. System Components

| Component | Responsibility |
|---|---|
| Factory Simulator | Maintains orders, inventory, machine conditions, production progress and simulated operating costs. |
| Factory API Client | Retrieves factory information, validates proposed plans and submits approved production plans. |
| FastAPI Backend | Exposes application endpoints and coordinates planner services. |
| AI Event Parser | Converts unstructured operational messages into validated structured events. |
| AI Inbox Worker | Independently scans and interprets incoming factory messages. |
| Production Optimizer | Generates production schedules using deterministic planning heuristics. |
| Material Planner | Calculates material requirements and purchase recommendations. |
| Historical Forecasting | Estimates material demand and supplier reliability from historical records. |
| Replanning Engine | Automatically generates revised production drafts following factory disruptions. |
| Capacity Projection | Estimates future machine availability and production capacity. |
| Explanation Engine | Generates deterministic planning explanations and operational recommendations. |
| Approval Controller | Authenticates and validates human production decisions. |
| Audit Logger | Persists approval and rejection records. |
| Dashboard | Presents operational information and supports human decision-making. |

## 3. Logical Architecture

```mermaid
flowchart TD
    F[Factory Simulator]
    C[Factory API Client]
    S[SSE Event Listener]
    Q[Bounded Event Queue]
    I[AI Inbox Worker]
    A[OpenAI Event Parser]
    V[Structured Output Validation]
    R[Replanning Engine]
    P[Production Optimizer]
    M[Material Planner]
    H[Historical Forecasting]
    E[Decision Explanations]
    D[FastAPI Backend]
    U[Operator Dashboard]
    G[Human Approval Controller]
    L[Persistent Audit Log]

    F --> C
    F --> S
    S --> Q
    Q --> R
    C --> R
    C --> I
    I --> A
    A --> V
    V --> D
    R --> P
    M --> P
    H --> D
    P --> R
    R --> C
    R --> E
    R --> D
    E --> D
    D <--> U
    U --> G
    G --> L
    G --> C
    C --> F
```

## 4. Operational Data Flow

### 4.1 Factory Monitoring

The API client retrieves factory master data, production orders, inventory, purchase orders, machine conditions and performance reports.

The simulator provides authoritative operational state rather than relying on AI-generated assumptions.

### 4.2 AI Message Interpretation

The AI inbox worker scans factory messages approximately every five seconds.

Previously processed messages are identified using message fingerprints to reduce duplicate AI requests.

Operational messages are interpreted using GPT-4.1 mini or a deterministic fake provider.

Structured output validation checks recognized event categories, machine identifiers, material identifiers and required information.

Incomplete or uncertain reports are flagged for clarification. AI interpretations remain advisory and do not automatically modify factory conditions.

### 4.3 Real-Time Replanning

The SSE listener receives factory event notifications and forwards relevant events into a bounded queue.

The replanning worker retrieves current factory conditions, generates a revised production plan and performs simulator dry-run validation.

The resulting draft includes before-and-after comparisons, validation warnings, planning latency and a state fingerprint.

Replanning operates independently of the AI inbox worker, preventing language model response delays from blocking deterministic production scheduling.

### 4.4 Production Optimization

The selected final optimizer uses deterministic order-priority and capacity-allocation heuristics.

Planning decisions consider:

- Order due dates and late-delivery penalties.
- Remaining production workload.
- Production progress and work in progress.
- Machine availability.
- Material availability.
- Setup time and processing time.
- Estimated production scrap.
- Selective overtime for urgent orders.

The final optimizer uses the V2 planning strategy because it achieved the lowest combined simulated operating cost among the evaluated implementations.

Historical forecasting and the enhanced V3 material planning calculations remain available as advisory dashboard features.

### 4.5 Human Approval

The operator reviews the proposed production schedule through the dashboard.

Approval requires a valid shared approval credential and a matching draft identifier and state fingerprint.

Before submission, the approval controller retrieves the latest factory conditions and performs additional validation.

Stale drafts, modified fingerprints and unauthorized requests are rejected.

Approval decisions are recorded in the persistent audit log.

## 5. Deployment Architecture

| Service | Container | Host Port |
|---|---|---|
| Factory simulator | factory | 8090 |
| Soca AI planner | planner | 8100 |

Docker Compose manages both application services.

The planner communicates with the factory simulator through the internal Docker network.

Host ports are bound to localhost to restrict external network exposure during local academic demonstrations.

Application credentials are supplied through environment configuration rather than embedded in source code.

Evaluation evidence and audit records are retained in the results directory.

## 6. AI and Deterministic Responsibility Separation

| Responsibility | Implementation |
|---|---|
| Natural-language understanding | AI model |
| Operational event classification | AI model with structured validation |
| Missing information identification | AI model and deterministic validation |
| Production scheduling | Deterministic Python heuristics |
| Material requirement calculations | Deterministic Python calculations |
| Historical demand estimation | Statistical historical averages |
| Supplier reliability estimation | Historical delivery statistics |
| Schedule validation | Factory simulator |
| Decision explanations | Deterministic rules |
| Production authorization | Human operator |
| Production execution | Factory simulator |

The language model does not independently authorize purchases or execute production plans.

## 7. Performance Evidence

The final system achieved the following measured results:

- Average daily planning latency of 18.1 ms for Practice 1.
- Average daily planning latency of 19.4 ms for Practice 2.
- Maximum observed daily planning latency of 45.5 ms.
- Controlled disruption end-to-end replanning latency of 35.5 ms.
- Average live AI interpretation latency of 2.2999 seconds.
- Combined simulated factory cost reduction of 9.75%.

These measurements describe the evaluated local environment and are not guaranteed under enterprise-scale workloads.

## 8. Architectural Limitations

The current prototype uses in-memory draft history and AI inbox deduplication. These records are not fully persistent across application restarts.

The bounded event queue coalesces events rather than providing durable delivery guarantees.

The shared approval credential does not implement individual user identities or enterprise role-based access control.

Factory state fingerprint validation reduces stale-plan risks but does not provide a fully atomic distributed transaction.

The simulator's direct API must remain restricted to trusted users.

Historical forecasts are advisory and are not fully incorporated into the selected final production optimization strategy.

## 9. Future Architecture Improvements

Future development could introduce persistent event queues, relational database storage, individual operator accounts, role-based access control, transactional production submission, improved material optimization and comprehensive concurrent workload testing.

## Planner dashboard design

The [captioned walkthrough](soca-ai-demo.mp4) follows one machine breakdown from detection through a human decision. The overview and machine cards establish what happened. The comparison and production tables show its scheduling impact. The approval form and audit history capture who must act and what decision was recorded.

| Dashboard element | Question it answers for the planner |
|---|---|
| Overview and machine status cards | Which shift am I reviewing, and which station went down? The day and workload provide context. Each station displays a text status as well as a colour, so the planner can identify the outage during automatic refresh. |
| Replanning status | Did the outage trigger a fresh plan? The draft ID, event trigger and commitment status distinguish the proposed response from a schedule already sent to the factory. |
| Before / After / Change table | How much work moved? Exact counts keep runs, scheduled operation units and purchases in their own units. In the recording, runs fall from 33 to 21 and scheduled units from 4,238 to 2,913. |
| Production table | Which orders and stations are affected? The order, station and quantity rows let the planner verify that the revised draft assigns no runs to the unavailable station. |
| Warnings, explanations and risks | What needs judgment before dispatch? These panels bring validation issues and operational consequences into the review alongside the draft. |
| Approval and audit history | Should the factory execute this draft? The Lead verifies that the revised schedule assigns no work to the failed station, records a reason and approves the draft. The Planner can then read the same decision and reason in the audit history. |
