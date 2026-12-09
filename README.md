# Soca AI — Production Intelligence System

An AI-assisted production planning, material forecasting and real-time factory disruption management system.

## 1. Project Overview

Soca AI is a hybrid artificial intelligence and deterministic production planning system designed to improve manufacturing efficiency, production scheduling and operational decision-making.

The system integrates with the supplied factory simulator to monitor customer orders, material inventory, machine availability, supplier conditions and operational messages.

Unlike conventional static production scheduling, Soca AI automatically generates revised production drafts when factory disruptions occur while retaining human approval over production execution.

## 2. Project Objectives

- Reduce total simulated factory operating costs.
- Improve production scheduling and on-time order delivery.
- Interpret operational messages in English, Malay and mixed-language formats.
- Forecast material requirements using historical manufacturing data.
- Automatically revise production schedules following factory disruptions.
- Provide transparent planning explanations and operational recommendations.
- Prevent unauthorized production execution through human approval controls.
- Minimize AI operating costs through hybrid system architecture.

## 3. Key Features

| Feature | Description |
|---|---|
| AI Operational Agent | Structured interpretation of free-text operational reports using GPT-4.1 mini. |
| Automatic AI Inbox | Background processing and deduplication of factory messages. |
| Production Optimizer | Deterministic scheduling based on order urgency, machine capacity, material availability and production progress. |
| Material Forecasting | Historical demand analysis and supplier reliability estimation. |
| Real-Time Replanning | Server-Sent Events trigger automatic production schedule revisions. |
| Capacity Projection | Seven-day advisory machine capacity and recovery estimates. |
| Decision Explanations | Rule-based explanations, operational risks and recommended actions. |
| Human Approval | Authenticated approval and rejection of production drafts. |
| Audit Trail | Persistent records of production approval decisions. |
| Interactive Dashboard | Centralized monitoring of factory operations and AI recommendations. |
| Docker Deployment | Reproducible containerized application environment. |

## 4. System Architecture

Soca AI uses a hybrid architecture that separates natural-language interpretation from deterministic production optimization.

The OpenAI agent interprets operational messages and identifies missing information. The production optimizer independently processes structured factory conditions to generate and validate production schedules.

All production drafts require human approval before submission through the planner application.

The factory simulator remains the authoritative source of operational conditions.

See [System Architecture](docs/architecture.md) for detailed component interactions.

## 5. Technology Stack

| Component | Technology |
|---|---|
| Programming language | Python 3.12 |
| Backend | FastAPI |
| Application server | Uvicorn |
| Factory simulator | Flask |
| AI provider | OpenAI |
| AI model | GPT-4.1 mini |
| Structured validation | Pydantic |
| Data processing | Pandas and NumPy |
| Real-time communication | Server-Sent Events |
| Frontend | HTML, CSS and JavaScript |
| Deployment | Docker and Docker Compose |
| Automated testing | Pytest |
| Audit persistence | JSON Lines |
| Version control | Git and GitHub |

## 6. Prerequisites

- Docker Desktop with Docker Compose.
- Python 3.12 for local evaluation scripts.
- Git.
- OpenAI API key for live AI operation.
- A modern web browser.

An OpenAI API key is not required when using the deterministic fake AI provider.

## 7. Installation and Deployment

Open a terminal in the project root directory.

Create the environment configuration:

```cmd
copy .env.example .env
```

Generate a secure approval key:

```cmd
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

Open the environment file:

```cmd
code .env
```

Configure the required environment variables:

```env
FACTORY_URL=http://127.0.0.1:8090
LLM_PROVIDER=fake
OPENAI_API_KEY=
OPENAI_MODEL=gpt-4.1-mini
AI_TIMEOUT_SECONDS=15
AI_MAX_RETRIES=1
PLANNER_APPROVAL_KEY=
PLANNER_VIEWER_PASSWORD=
PLANNER_AUDIT_PATH=results/audit.jsonl
```

Set `PLANNER_APPROVAL_KEY` to the Lead password. Generate a second, different password for `PLANNER_VIEWER_PASSWORD` and share it with read-only Planners. Keep your existing Lead key when upgrading.

For live AI operation, change `LLM_PROVIDER` to `openai` and provide a valid OpenAI API key.

Never commit the `.env` file or disclose private credentials.

Build and start the application:

```cmd
docker compose up --build -d
```

Verify container health:

```cmd
docker compose ps
```

Access the dashboard:

http://localhost:8100/dashboard

At the dashboard sign-in screen, select **Lead** or **Planner** and enter the corresponding password. Lead can interpret messages, generate drafts and approve or reject them. Planner can read the same live views and audit history. Use a private browser window to test the second role independently. Select **Sign out** to end a session.

### Planner demo

[Watch the captioned Soca AI walkthrough (MP4)](docs/soca-ai-demo.mp4). Open the file in a video player if your repository viewer offers a download.

To follow along live, use a fresh Practice 1 simulator in manual mode.

1. Sign in as **Lead**. Open **Overview** to check the day, then select **Replanning → Generate Revised Plan** to establish the baseline.
2. Leave **Machines** open. In a second terminal in the project directory, run `python evals/evaluate_disruption.py`. This practice exercise generates a baseline, takes a scheduled station offline for two days and writes an evaluation result. Watch that station change from **UP** to **DOWN** without reloading the page.
3. Open **Replanning**. Check the new draft ID and the `event_injected` trigger. Compare runs and scheduled units in **Before**, **After** and **Change**. Open **Production** to see which stations now carry the work.
4. Review the decision explanation and risks. In **Production**, verify that the affected station has no scheduled work. Open **Approval**, check the draft ID, enter your reason and select **Approve & Commit**. Confirm the decision and look for `plan_committed` against that draft ID in the audit history.
5. Sign out and sign back in as **Planner**. Open **Approval → View Audit History** to read the same decision and reason. The new day's draft is visible with read-only access.

The [dashboard design notes](docs/architecture.md#planner-dashboard-design) explain what each view contributes to this decision.

## 8. Application Endpoints

| Service | Address |
|---|---|
| Soca AI Dashboard | http://localhost:8100/dashboard |
| FastAPI Documentation | http://localhost:8100/docs |
| Planner Health | http://localhost:8100/api/health |
| Factory Simulator | http://localhost:8090 |
| AI Configuration | http://localhost:8100/api/ai/status |
| Real-Time Status | http://localhost:8100/api/realtime/status |

## 9. Dashboard Operation

The dashboard contains eight primary navigation sections:

1. Overview — factory status and key performance indicators.
2. Machines — machine availability and projected capacity.
3. Production — proposed production schedules and order priorities.
4. Materials — material requirements and purchase recommendations.
5. Forecast — historical material demand and supplier reliability.
6. AI Agent — operational message interpretation and automatic inbox processing.
7. Replanning — revised production drafts, changes and explanations.
8. Approval — authenticated production approval, rejection and audit history.

Production drafts are not automatically committed.

## 10. Evaluation Results

### Automated Verification

| Evaluation | Passed | Failed |
|---|---:|---:|
| Integration tests | 27 | 0 |
| Security regression tests | 17 | 0 |
| Live AI interpretation cases | 15 | 0 |
| Automated disruption checks | 13 | 0 |
| Total | 72 | 0 |

These results apply to the selected evaluation cases and do not guarantee universal correctness or production-grade security.

### Production Benchmark

Two 25-day factory practice scenarios were evaluated against the supplied baseline planner.

| Scenario | Baseline Cost | Soca AI Cost | Reduction |
|---|---:|---:|---:|
| Practice 1 | RM 60,669.20 | RM 57,129.59 | 5.83% |
| Practice 2 | RM 63,309.82 | RM 54,764.90 | 13.50% |
| Combined | RM 123,979.02 | RM 111,894.49 | 9.75% |

Total simulated cost savings: **RM 12,084.53**.

### Combined Operational Performance

| Metric | Baseline | Soca AI |
|---|---:|---:|
| On-time delivery | 46.83% | 53.17% |
| On-time orders | 59 | 67 |
| Completed orders | 89 | 95 |
| Open orders | 37 | 31 |
| Late days | 118 | 100 |
| Shortage events | 20 | 29 |
| Shortage units | 2,864 | 3,365 |

The final optimizer improves overall cost and delivery performance. However, material shortage performance deteriorates and remains an area for further improvement.

## 11. Real-Time Performance

| Metric | Measured Result |
|---|---:|
| Practice 1 average planning latency | 18.1 ms |
| Practice 2 average planning latency | 19.4 ms |
| Maximum observed daily planning latency | 45.5 ms |
| Controlled disruption internal replanning | 16.1 ms |
| Controlled disruption end-to-end replanning | 35.5 ms |
| Average live AI response latency | 2.2999 seconds |
| Maximum evaluated AI response latency | 4.3941 seconds |

These measurements were obtained under the local evaluation environment and are not guaranteed under concurrent production workloads.

## 12. AI Operating Cost

The live AI evaluation recorded 11,961 input tokens and 1,339 output tokens across 15 requests.

Average token consumption was 886.67 tokens per request.

| Workload | Requests per Day | Estimated Monthly API Cost |
|---|---:|---:|
| Light | 10 | RM 0.52 |
| Normal | 50 | RM 2.60 |
| Moderate | 100 | RM 5.20 |
| Heavy | 200 | RM 10.39 |
| Stress workload | 1,000 | RM 51.95 |

These projections assume 25 working days per month, USD 0.40 per million input tokens, USD 1.60 per million output tokens and an exchange rate of RM 4.50 per USD.

The pricing and exchange rate are budgeting assumptions, not verified billing records. Infrastructure, taxes, electricity and additional retries are excluded.

## 13. Running Automated Tests

Create and activate a Python 3.12 environment, then install the required planner dependencies:

```cmd
python -m pip install -r requirements-planner.txt
python -m pip install pytest
```

Ensure both Docker containers are running and healthy.

Run the integration and security regression suite:

```cmd
python -m pytest tests -v
```

Run live AI evaluation:

```cmd
python evals\evaluate_ai.py
```

Live AI evaluation requires a valid OpenAI API key and consumes API tokens.

Run automated disruption evaluation:

```cmd
python evals\evaluate_disruption.py
```

The disruption evaluation intentionally modifies simulated machine availability without committing a production plan.

## 14. Reproducing Production Benchmarks

Temporarily stop the planner container while keeping the factory simulator operational:

```cmd
docker compose stop planner
```

Set the local simulator address:

```cmd
set FACTORY_URL=http://127.0.0.1:8090
```

Run both practice scenarios:

```cmd
python evals\run_planner_final.py --scenario practice1
python evals\run_planner_final.py --scenario practice2
```

Generate the benchmark comparison and AI cost analysis:

```cmd
python evals\compare_results.py
python evals\calculate_ai_cost.py
```

The benchmark harness directly submits production plans to the simulator for controlled evaluation. It intentionally operates separately from the application's human approval workflow.

Restore the simulator and planner:

```cmd
curl -X POST http://localhost:8090/reset -H "Content-Type: application/json" -d "{\"scenario\":\"practice1.json\"}"
docker compose start planner
```

## 15. Security and Reliability

Soca AI implements:

- Environment-based credential configuration.
- Authenticated production approval.
- Structured request and AI output validation.
- Draft fingerprint verification.
- Stale draft rejection.
- Prompt injection safeguards.
- Bounded real-time event queue.
- AI timeout and fallback handling.
- Inbox message deduplication.
- Persistent approval audit records.
- Localhost-bound Docker service ports.

The dashboard uses shared Lead and Planner logins. The server restricts changes to Lead sessions or clients holding the Lead API credential. The simulator's direct API must remain restricted to a trusted environment.

## 16. Known Limitations

- The final optimizer does not achieve the aspirational 30% cost reduction or 80% on-time delivery targets.
- Material shortages increased despite improvements in overall cost and order delivery.
- Historical forecasting is advisory and is not fully integrated into the selected final optimization strategy.
- AI interpretations require human review and do not directly modify factory conditions.
- Machine recovery projections depend on available maintenance information.
- AI inbox deduplication and draft history are maintained in memory.
- Concurrent workload and enterprise-scale deployment have not been comprehensively validated.
- API operating cost projections are estimates rather than actual invoices.

## 17. Supporting Documentation

- [Original Factory Simulator Instructions](docs/factory-simulator-original.md)
- [System Architecture](docs/architecture.md)
- [AI Harness](docs/ai-harness.md)
- [Security and Load Management](docs/security-and-load.md)
- [Evaluation Report](docs/evaluation.md)
- [Cost and Performance Analysis](docs/cost-and-performance.md)
- [User Guide](docs/user-guide.md)
- [Verification Log](docs/verification-log.md)
- [Limitations and Future Improvements](docs/limitations.md)

## 18. Evaluation Evidence

The `results/` directory contains reproducible evaluation evidence, including baseline reports, optimizer experiments, final benchmark reports, automated test results, AI interpretations and operating cost projections.

## 19. Project Scope

Soca AI is an academic capstone prototype developed to demonstrate practical integration of artificial intelligence, manufacturing operations, production planning, real-time event processing and human-controlled decision-making.

The supplied factory simulator is retained as the evaluation environment.
