# Soca AI — Limitations and Future Improvements

## 1. Overview

Soca AI demonstrates a functional integration of artificial intelligence, production scheduling, material forecasting, real-time replanning and human-controlled decision-making.

The current implementation is an academic prototype with measurable operational improvements and several remaining technical limitations.

## 2. Production Optimization Limitations

The final optimizer achieved a combined simulated cost reduction of 9.75%, below the aspirational 30% target.

Combined on-time delivery improved from 46.83% to 53.17%, below the aspirational 80% target.

The selected optimizer uses deterministic scheduling heuristics rather than a globally optimal mathematical scheduling solution.

Future improvements could investigate constraint programming, mixed-integer optimization and multi-objective scheduling.

## 3. Material Planning Limitations

Material shortage events increased from 20 to 29.

Material shortage units increased from 2,864 to 3,365.

Although the final optimizer improved overall cost and delivery performance, its material planning strategy requires further improvement.

The experimental Version 3 strategy introduced enhanced forecasting and expedited purchasing but generated substantial additional purchasing premiums.

Future improvements should balance inventory holding costs, supplier reliability, purchasing constraints, expedited delivery costs and late-delivery penalties.

## 4. Historical Forecasting Limitations

The current forecasting approach uses historical demand averages and supplier delivery statistics.

It does not comprehensively model seasonality, changing product demand, supplier uncertainty or dynamic production constraints.

Enhanced forecasting is available as an advisory feature but is not fully integrated into the selected final optimizer.

Future improvements could introduce rolling forecasts, probabilistic demand estimation and dynamic safety stock calculations.

## 5. AI Interpretation Limitations

The live AI evaluation achieved 15 passing cases out of 15 selected cases.

This dataset is insufficient to establish universal model accuracy.

AI interpretations may be incorrect when operational messages are ambiguous, contradictory or contain unfamiliar terminology.

Model-reported confidence is not statistically calibrated.

The system does not automatically apply AI-interpreted operational changes or communicate clarification questions through external messaging platforms.

Future development should include larger multilingual datasets, human feedback, persistent clarification workflows and comprehensive adversarial testing.

## 6. Security Limitations

The prototype uses a shared approval credential instead of individual operator accounts.

It does not implement complete role-based access control, enterprise identity management or comprehensive API rate limiting.

The simulator's direct API can bypass the planner approval workflow.

The local deployment uses HTTP rather than HTTPS.

Future deployment should introduce authenticated user accounts, role-based permissions, HTTPS, network segmentation and centralized secret management.

## 7. Reliability and Persistence Limitations

Production draft history and AI inbox deduplication are maintained in memory.

Application restarts may remove these records.

The bounded SSE queue coalesces events but does not provide durable event delivery.

Processed-message tracking is not comprehensively bounded.

Failed inbox interpretations do not have a durable retry workflow.

Factory state fingerprint validation reduces stale-plan risks but does not provide a fully atomic distributed transaction.

Future improvements should introduce persistent databases, durable event queues, idempotent submission mechanisms and transactional state management.

## 8. Machine Capacity Projection Limitations

Future machine capacity projections depend on available maintenance information and interpreted recovery durations.

When recovery information is missing, future capacity estimates remain uncertain.

Future development should integrate maintenance scheduling, equipment health monitoring and predictive maintenance models.

## 9. Scalability Limitations

The application was evaluated under controlled local conditions.

No comprehensive concurrent workload stress test has been performed.

The observed response latency may change under larger order volumes, simultaneous operators, increased AI request frequency or unstable network conditions.

Future development should include concurrent workload testing, centralized monitoring, resource utilization measurements and scalable deployment strategies.

## 10. Financial Evaluation Limitations

Factory operating cost savings are derived from simulated scenarios.

The AI operating cost estimates use measured token consumption and assumed token prices and currency conversion rates.

Infrastructure, maintenance, electricity and taxation are excluded.

Real-world financial benefits require validation using actual manufacturing data.

## 11. Future Development Roadmap

| Priority | Improvement |
|---|---|
| High | Reduce material shortage events and improve purchasing optimization. |
| High | Improve on-time delivery through advanced scheduling strategies. |
| High | Introduce persistent state and transactional production submission. |
| High | Implement individual user accounts and role-based access control. |
| Medium | Integrate historical forecasting into production optimization. |
| Medium | Expand multilingual AI evaluation datasets. |
| Medium | Introduce persistent clarification and maintenance workflows. |
| Medium | Conduct concurrent workload and adversarial security testing. |
| Long-term | Integrate with enterprise manufacturing and resource planning systems. |

## 12. Conclusion

Soca AI establishes a practical foundation for AI-assisted manufacturing operations.

The prototype demonstrates measurable cost reduction, improved order completion, fast disruption response and human-controlled production execution.

Further optimization, security hardening, persistence improvements and real-world validation are required before enterprise production deployment.