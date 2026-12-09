# Soca AI — Cost and Performance Analysis

## 1. Overview

This report evaluates simulated factory operating costs, AI inference expenses and application response latency.

Factory operating costs are obtained from simulator benchmark reports. AI operating costs are estimated using measured token consumption and documented pricing assumptions.

## 2. Factory Operating Cost Comparison

| Cost Category | Baseline | Final Optimizer |
|---|---:|---:|
| Inventory holding | RM 2,679.02 | RM 2,799.49 |
| Late-delivery penalties | RM 121,300.00 | RM 105,600.00 |
| Overtime | RM 0.00 | RM 3,495.00 |
| Expedited purchasing | RM 0.00 | RM 0.00 |
| Total | RM 123,979.02 | RM 111,894.49 |

Combined simulated savings amounted to RM 12,084.53, equivalent to a 9.75% cost reduction.

Late-delivery penalties decreased by RM 15,700.

The additional overtime expense contributed to improved production completion and delivery performance.

## 3. AI Model Usage

The live AI evaluation used GPT-4.1 mini across fifteen operational message interpretation requests.

| Measurement | Value |
|---|---:|
| Total input tokens | 11,961 |
| Total output tokens | 1,339 |
| Total tokens | 13,300 |
| Average input tokens per request | 797.40 |
| Average output tokens per request | 89.27 |
| Average total tokens per request | 886.67 |

## 4. Pricing Assumptions

| Parameter | Assumption |
|---|---:|
| Input token price | USD 0.40 per million tokens |
| Output token price | USD 1.60 per million tokens |
| Currency conversion | RM 4.50 per USD |
| Monthly operating days | 25 |

Pricing reference: https://platform.openai.com/pricing/

The token prices and currency conversion rate are budgeting assumptions and have not been independently verified against actual billing records.

## 5. Cost Calculation Method

Estimated API cost in USD:

Input tokens multiplied by the input token price per million, plus output tokens multiplied by the output token price per million.

Estimated API cost in MYR:

USD cost multiplied by the assumed USD-to-MYR exchange rate.

## 6. Measured Evaluation Cost Estimate

| Measurement | Estimated Cost |
|---|---:|
| Entire 15-case evaluation | RM 0.031171 |
| Average cost per request | RM 0.002078 |

## 7. Daily and Monthly Operating Projections

| Workload | Requests per Day | Daily Cost | Monthly Cost |
|---|---:|---:|---:|
| Light | 10 | RM 0.0208 | RM 0.5195 |
| Normal | 50 | RM 0.1039 | RM 2.5976 |
| Moderate | 100 | RM 0.2078 | RM 5.1951 |
| Heavy | 200 | RM 0.4156 | RM 10.3902 |
| Stress workload | 1,000 | RM 2.0780 | RM 51.9510 |

The stress workload represents a hypothetical cost projection rather than a completed concurrent load test.

## 8. Token Efficiency Strategy

Soca AI minimizes unnecessary AI inference through:

- Deterministic production scheduling.
- Independent AI interpretation and replanning workers.
- Inbox message fingerprinting.
- Structured output responses.
- Cached historical forecasting data.
- Configured request timeouts and retries.
- Deterministic fallback interpretation.

Production schedule generation does not require an LLM request.

## 9. Application Performance

| Measurement | Latency |
|---|---:|
| Practice 1 average planning | 18.1 ms |
| Practice 2 average planning | 19.4 ms |
| Combined average daily planning | 18.75 ms |
| Maximum observed daily planning | 45.5 ms |
| Controlled disruption internal replanning | 16.1 ms |
| Controlled disruption end-to-end replanning | 35.5 ms |
| Average live AI interpretation | 2.2999 seconds |
| Maximum evaluated live AI interpretation | 4.3941 seconds |

The separation between AI interpretation and deterministic planning allows the system to revise production schedules without waiting for language model responses.

## 10. Cost Limitations

The estimated AI expenses exclude:

- Hosting and cloud infrastructure.
- Electricity consumption.
- Network infrastructure.
- Taxes and billing adjustments.
- Additional retry-related token consumption.
- Long-term storage.
- Maintenance and development expenses.

Factory cost savings are simulated results rather than verified real-world financial savings.

The factory benchmark represents two separate 25-day scenarios and should not be directly interpreted as monthly financial savings for a real manufacturing company.

## 11. Reproducibility

The automated cost analysis can be regenerated using:

`python evals/calculate_ai_cost.py`

The generated report is stored in:

`results/ai_cost_analysis.json`

This calculation uses previously recorded token usage and does not initiate additional AI requests.