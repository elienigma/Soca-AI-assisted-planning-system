# Soca AI — Development and Verification Log

## 1. Project Information

Project: Soca AI — Production Intelligence System

Verification date: 9 December 2026

Environment: Windows, Python 3.12, Docker Desktop, FastAPI and the supplied factory simulator.

## 2. Development Verification

| Component | Verification | Status |
|---|---|---|
| Factory simulator | Original simulator launched and practice scenarios executed | Passed |
| Factory API client | Master data, briefing, clock and report retrieval | Passed |
| FastAPI backend | Application health and operational endpoints | Passed |
| Production optimizer | Production draft generation and simulator validation | Passed |
| Historical forecasting | Material demand and supplier reliability calculations | Passed |
| AI event parser | Fake and live AI interpretation | Passed |
| Real-time event listener | SSE connection and disruption notifications | Passed |
| Replanning engine | Automatic revised draft generation | Passed |
| Dashboard | Operational sections and static assets | Passed |
| Approval controller | Authorized approval and rejection | Passed |
| Audit logging | Decision records retained after restart | Passed |
| AI inbox worker | Automatic message interpretation and deduplication | Passed |
| Explanation engine | Operational risks and planning recommendations | Passed |
| Capacity projection | Current and future advisory capacity | Passed |
| Docker deployment | Factory and planner containers operational | Passed |

## 3. Automated Test Verification

| Evaluation | Result |
|---|---|
| Integration suite | 27/27 passed |
| Security regression suite | 17/17 passed |
| Combined Pytest suite | 44/44 passed |
| Live AI evaluation | 15/15 passed |
| Controlled disruption evaluation | 13/13 passed |
| Combined evaluation checks | 72/72 passed |

The combined evaluation count includes different categories of checks rather than independent Pytest test functions.

## 4. Security Verification

The following security controls were evaluated:

- Missing approval credential rejection.
- Invalid approval credential rejection.
- Authorized audit retrieval.
- Stale draft rejection.
- Modified fingerprint rejection.
- Invalid request validation.
- Unauthorized submission prevention.
- Credential exposure checks.
- Automatic AI execution disabled.

The approval credential was rotated during submission preparation.

The security regression suite was executed again following container recreation.

Result: 17 tests passed in 0.56 seconds.

The example environment configuration was verified to contain no approval credential or OpenAI API key.

Git was initialized using the main branch.

The actual `.env` file was confirmed to be ignored by Git.

A complete pre-submission repository credential inspection remains necessary before publication.

## 5. Final Benchmark Verification

| Scenario | Baseline Cost | Final Cost |
|---|---:|---:|
| Practice 1 | RM 60,669.20 | RM 57,129.59 |
| Practice 2 | RM 63,309.82 | RM 54,764.90 |

The final optimizer reproduced the selected Version 2 benchmark results.

Combined simulated savings: RM 12,084.53.

Combined simulated cost reduction: 9.75%.

## 6. Performance Verification

| Measurement | Result |
|---|---:|
| Practice 1 average planning latency | 18.1 ms |
| Practice 2 average planning latency | 19.4 ms |
| Maximum observed planning latency | 45.5 ms |
| Controlled disruption end-to-end latency | 35.5 ms |
| Average live AI latency | 2.2999 seconds |

## 7. AI Cost Verification

The automated cost analysis used recorded token consumption from fifteen live AI requests.

Total input tokens: 11,961.

Total output tokens: 1,339.

Estimated normal monthly inference expense: RM 2.5976, assuming 50 requests per day across 25 working days and the documented pricing assumptions.

The generated cost analysis report was successfully saved.

## 8. Evidence Files

| Evidence | File |
|---|---|
| Integration test results | results/integration_tests.xml |
| Security test results | results/security_tests.xml |
| Combined test results | results/all_tests.xml |
| AI evaluation | results/ai_evaluation.json |
| Disruption evaluation | results/disruption_evaluation.json |
| Baseline comparison | results/final_benchmark_comparison.json |
| AI cost analysis | results/ai_cost_analysis.json |

## 9. Outstanding Submission Verification

The following items must be confirmed before final submission:

- Complete supporting documentation.
- Simulator redistribution permission. The supplied [simulator brief](factory-simulator-original.md) gives instructions for the coursework. No redistribution license was found with the supplied files, and the student confirmed they received no separate permission. The scope of permitted sharing remains unconfirmed.
- Successful GitHub repository push.
- Final repository accessibility verification.

### Materials verified locally

- [Soca AI system architecture diagram](architecture.png)
- [Captioned planner demonstration](soca-ai-demo.mp4) and [live walkthrough instructions](../README.md#planner-demo)
- Repository credential inspection completed for the 110 submission-eligible files present at the time of the scan. Git ignored the local environment file.

### Permission request for the lecturer or rights holder

> For my Soca AI capstone submission, may I include the supplied factory simulator source code, scenarios and original brief in a private repository shared with assessors? Separately, may I publish these materials in a public GitHub repository? Please confirm which files and audiences are covered and any required attribution or license terms.

Record the written response and its scope here when received.

## 10. Verification Limitations

The recorded results demonstrate successful controlled prototype evaluations.

They do not constitute enterprise security certification, comprehensive stress testing or guaranteed performance across unseen scenarios.

The aspirational cost reduction and on-time delivery targets remain unmet, and material shortage performance requires further improvement.
