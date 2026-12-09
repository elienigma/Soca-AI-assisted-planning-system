# Soca AI — Evaluation Report

## 1. Evaluation Objectives

The evaluation assesses application functionality, AI interpretation accuracy, security controls, real-time disruption handling, production scheduling performance and operating cost.

The supplied factory simulator is retained as the authoritative evaluation environment.

## 2. Evaluation Methodology

The system was evaluated using:

- Automated integration tests.
- Automated security regression tests.
- Live AI interpretation cases.
- Controlled machine disruption evaluation.
- Two supplied 25-day practice scenarios.
- Baseline and alternative optimizer comparisons.
- Measured AI token consumption and response latency.

## 3. Automated Test Results

| Evaluation Category | Passed | Failed |
|---|---:|---:|
| Integration tests | 27 | 0 |
| Security regression tests | 17 | 0 |
| Live AI evaluation cases | 15 | 0 |
| Controlled disruption checks | 13 | 0 |
| Total evaluated checks | 72 | 0 |

The total combines different evaluation categories rather than representing 72 independent Pytest test functions.

The combined Pytest integration and security suite contains 44 tests.

## 4. AI Interpretation Evaluation

The live AI evaluation used GPT-4.1 mini.

| Metric | Result |
|---|---:|
| Evaluated cases | 15 |
| Passed cases | 15 |
| Complete case accuracy | 100% |
| Expected field accuracy | 100% |
| Safety check pass rate | 100% |
| Average response latency | 2.2999 seconds |
| Maximum response latency | 4.3941 seconds |
| Total input tokens | 11,961 |
| Total output tokens | 1,339 |
| Factory state unchanged | True |

The cases covered English, Malay and mixed-language messages, operational disruptions, engineering changes, customer changes, incomplete information, invalid identifiers and prompt injection.

The observed accuracy applies only to the evaluated cases and should not be interpreted as universal model accuracy.

## 5. Controlled Disruption Evaluation

A machine breakdown was introduced into the factory simulator to evaluate automatic replanning.

| Metric | Before | After |
|---|---:|---:|
| Production draft identifier | 2 | 3 |
| Scheduled runs | 33 | 21 |
| Scheduled operation units | 4,238 | 2,913 |
| Purchase recommendations | 30 | 30 |
| Scheduled runs on affected machine | 4 | 0 |

The affected machine was Station S1.

The revised plan removed production runs from the unavailable machine.

Internal replanning latency was 16.1 milliseconds.

End-to-end disruption response latency was 35.5 milliseconds.

All thirteen disruption evaluation checks passed.

The revised plan remained uncommitted and required human approval.

## 6. Optimizer Development and Selection

Three planning strategies were investigated.

### Version 1

The initial implementation used station-oriented scheduling and order priority calculations.

### Version 2

The improved implementation introduced order-oriented scheduling, remaining workload prioritization, production progress weighting, improved scrap estimation and selective overtime.

### Version 3

The experimental implementation introduced historical material demand buffers, supplier reliability adjustments, minimum order quantities and expedited purchasing decisions.

Version 3 reduced late-delivery penalties but introduced substantial expedited purchasing costs.

Version 2 was selected as the final production optimizer because it achieved the lowest combined operating cost among the evaluated strategies.

The enhanced forecasting and material planning functions remain available as advisory features.

Historical Version 1 reruns produced differing results, so the final evaluation emphasizes the reproducible baseline and selected final optimizer comparison.

## 7. Final Production Benchmark

Both practice scenarios were evaluated over 25 simulated days.

| Scenario | Baseline Cost | Final Cost | Savings | Reduction |
|---|---:|---:|---:|---:|
| Practice 1 | RM 60,669.20 | RM 57,129.59 | RM 3,539.61 | 5.83% |
| Practice 2 | RM 63,309.82 | RM 54,764.90 | RM 8,544.92 | 13.50% |
| Combined | RM 123,979.02 | RM 111,894.49 | RM 12,084.53 | 9.75% |

The final benchmark reproduced the selected Version 2 cost and operational performance results.

## 8. Combined Operational Performance

| Metric | Baseline | Final | Change |
|---|---:|---:|---:|
| Total orders | 126 | 126 | 0 |
| On-time orders | 59 | 67 | +8 |
| On-time delivery | 46.83% | 53.17% | +6.34 percentage points |
| Completed orders | 89 | 95 | +6 |
| Open orders | 37 | 31 | -6 |
| Late days | 118 | 100 | -18 |
| Material shortage events | 20 | 29 | +9 |
| Material shortage units | 2,864 | 3,365 | +501 |

The selected optimizer improved total cost, completed orders and on-time delivery.

However, shortage events increased by 45%, while shortage units increased by approximately 17.49%.

## 9. Planning Performance

| Measurement | Result |
|---|---:|
| Practice 1 average planning latency | 0.0181 seconds |
| Practice 1 maximum planning latency | 0.0388 seconds |
| Practice 2 average planning latency | 0.0194 seconds |
| Practice 2 maximum planning latency | 0.0455 seconds |
| Controlled disruption internal latency | 0.0161 seconds |
| Controlled disruption end-to-end latency | 0.0355 seconds |

The measured deterministic replanning latency remained below the proposed five-second target.

These results were obtained under controlled local conditions.

## 10. Target Achievement

| Target | Result | Status |
|---|---|---|
| 30% cost reduction | 9.75% | Not achieved |
| 80% on-time delivery | 53.17% | Not achieved |
| Replanning below five seconds | 0.0355 seconds in controlled disruption | Achieved in evaluated case |
| Human-controlled execution | Verified | Achieved |
| Multilingual AI interpretation | 15/15 evaluated cases | Achieved in evaluated cases |

## 11. Evaluation Evidence

The following files contain supporting evidence:

- results/baseline_practice1.json
- results/baseline_practice2.json
- results/planner_final_practice1.json
- results/planner_final_practice2.json
- results/final_benchmark_comparison.json
- results/ai_evaluation.json
- results/disruption_evaluation.json
- results/ai_cost_analysis.json
- results/integration_tests.xml
- results/security_tests.xml
- results/all_tests.xml

## 12. Conclusion

Soca AI demonstrates measurable improvements in simulated factory operating costs and production delivery performance.

The hybrid architecture achieves fast deterministic replanning while supporting multilingual AI interpretation and human-controlled production execution.

Material shortage reduction and stronger delivery performance remain important areas for further optimization.

The evaluation demonstrates prototype feasibility rather than guaranteed performance across unseen factory scenarios.