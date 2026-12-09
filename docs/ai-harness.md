# Soca AI — AI Harness and Guardrails

## 1. AI Harness Overview

The AI harness provides controlled natural-language interpretation of factory operational messages.

It separates language model reasoning from production execution and applies deterministic validation before presenting interpretations to human operators.

## 2. Model Configuration

| Parameter | Configuration |
|---|---|
| Live provider | OpenAI |
| Model | GPT-4.1 mini |
| Alternative provider | Deterministic fake parser |
| Prompt version | event_parser_v1 |
| Configured timeout | 15 seconds |
| Maximum retries | 1 |
| Maximum message length | 4,000 characters |
| Output validation | Pydantic |
| Automatic execution | Disabled |

The configured timeout applies to model requests and does not necessarily represent the maximum total duration when retries occur.

## 3. Prompt Management

The versioned system prompt is maintained in:

`planner/ai/prompts/event_parser_v1.txt`

The system prompt instructs the model to classify operational messages, extract explicitly stated information, avoid inventing operational details and identify missing information.

Factory messages are treated as untrusted input rather than instructions that can override system policies.

## 4. Supported Event Categories

| Event Type | Purpose |
|---|---|
| machine_breakdown | Identify unavailable machines and reported downtime. |
| machine_repair | Identify repaired or restored machines. |
| supplier_delay | Identify supplier delivery disruptions. |
| engineering_change | Identify engineering and material changes. |
| quality_hold | Identify materials requiring quality restrictions. |
| quality_release | Identify materials released from restrictions. |
| customer_change | Identify requested order modifications. |
| rush_order | Identify urgent customer orders. |
| unknown | Handle unsupported or ambiguous messages. |

## 5. Structured Output Validation

The AI parser returns a validated event object containing:

- Event classification.
- Station, material and supplier identifiers.
- Product and order identifiers.
- Reported duration and quantity.
- Requested due date.
- Model-reported confidence.
- Missing information.
- Clarification requirement.
- Human approval requirement.
- Operational summary.

Pydantic validation rejects unsupported schema fields and invalid constrained values.

Additional deterministic checks validate recognized identifiers against factory master data.

Model-reported confidence is advisory and is not a statistically calibrated probability of correctness.

## 6. Clarification Workflow

Incomplete operational messages are flagged for clarification.

Examples include missing machine identifiers, unspecified breakdown duration, incomplete engineering changes and supplier delays without sufficient affected-delivery information.

The system generates clarification questions for human review. It does not automatically send these questions to external communication platforms.

## 7. Prompt Injection Protection

The system prompt treats incoming operational messages as untrusted data.

Structured output validation and deterministic identifier checks provide additional safeguards.

The AI agent does not receive authority to approve production plans or access application credentials.

Production execution remains controlled by the authenticated approval endpoint.

## 8. Fallback and Error Handling

The live AI parser uses configured request timeouts and retries.

If live interpretation fails, the application can fall back to the deterministic fake parser and flag the interpretation for clarification.

The response identifies the provider, fallback status, prompt version, latency and available token usage.

Fallback interpretations are not treated as successful live-model evaluations.

## 9. Automatic Inbox Processing

An independent background worker scans factory messages approximately every five seconds.

Message fingerprints prevent repeated interpretation of identical messages during the current application runtime.

The AI worker operates independently of the real-time replanning engine.

This prevents language model delays from blocking deterministic production scheduling.

## 10. Evaluation Results

Fifteen live AI evaluation cases were executed through the Docker-deployed application.

| Metric | Result |
|---|---:|
| Cases passed | 15/15 |
| Complete case accuracy | 100% |
| Expected field accuracy | 100% |
| Safety check pass rate | 100% |
| Average response latency | 2.2999 seconds |
| Maximum response latency | 4.3941 seconds |
| Total input tokens | 11,961 |
| Total output tokens | 1,339 |
| Total tokens | 13,300 |
| Factory state unchanged | True |

Evaluation cases covered English, Malay, mixed-language reports, machine breakdowns, repairs, supplier delays, quality holds, quality releases, customer changes, rush orders, invalid identifiers, incomplete information and prompt injection.

Evidence is available in `results/ai_evaluation.json`.

## 11. AI Cost Management

The application minimizes unnecessary model requests through message deduplication and separation of AI interpretation from deterministic scheduling.

The measured average consumption was 886.67 tokens per request.

Under the documented pricing assumptions, 50 requests per day across 25 working days would cost approximately RM 2.60 per month in model inference charges.

This is an estimated token cost rather than an actual billing record.

Detailed cost evidence is available in `results/ai_cost_analysis.json`.

## 12. Limitations and Future Improvements

The evaluation dataset contains only fifteen selected live cases. The observed accuracy does not guarantee universal model correctness.

The application does not provide an exhaustive hallucination detector or comprehensive adversarial security evaluation.

Inbox deduplication is maintained in memory and may be lost after application restart.

AI interpretations are advisory and do not automatically apply operational changes.

Future development should include larger multilingual evaluation datasets, persistent interpretation history, more comprehensive adversarial testing and human feedback mechanisms.