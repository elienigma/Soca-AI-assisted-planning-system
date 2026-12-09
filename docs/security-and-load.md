# Soca AI — Security and Load Management

## 1. Security Overview

Soca AI implements multiple application-level security controls to protect operational decisions, prevent unauthorized production execution and reduce risks associated with AI-generated interpretations.

The application is designed as a locally deployed academic prototype rather than a production-certified enterprise system.

## 2. Credential Management

Sensitive credentials are stored in environment variables.

The `.env` file contains private application credentials and is excluded from Git through `.gitignore`.

The `.env.example` file provides configuration templates without actual credentials.

The application uses the following sensitive environment variables:

- OPENAI_API_KEY
- PLANNER_APPROVAL_KEY

Approval credentials are generated using Python's cryptographically secure secrets module.

## 3. Access Control

Production approval and audit retrieval require a valid approval credential supplied through the X-Approval-Key HTTP header.

The application uses constant-time credential comparison to reduce timing-based information leakage.

Unauthorized requests are rejected with HTTP 403 responses.

The dashboard uses shared Lead and Planner logins. The server restricts changes to Lead sessions or clients holding the Lead API credential.

## 4. Production Execution Protection

Production drafts contain unique runtime identifiers and factory state fingerprints.

Before approving a production draft, the system checks:

- Approval credential validity.
- Draft identifier.
- Draft fingerprint.
- Current draft status.
- Current simulator day.
- Current factory state.
- Existing production submission status.
- Simulator dry-run validation results.

Stale or modified drafts are rejected.

AI-generated interpretations cannot directly authorize production execution.

## 5. Prompt Injection Protection

Operational messages are treated as untrusted input.

The AI harness uses a versioned system prompt, structured output validation, identifier verification and clarification requirements.

The AI model is not provided with application approval credentials or production execution authority.

These safeguards reduce prompt injection risks but do not guarantee protection against every possible adversarial input.

## 6. Input Validation

Pydantic schemas validate incoming API requests and AI-generated event structures.

Validation includes:

- Maximum message length of 4,000 characters.
- Supported operational event categories.
- Valid quantity and duration constraints.
- Valid approval decisions.
- Draft identifier constraints.
- Fingerprint length requirements.
- Maximum approval reason length.

Invalid requests are rejected before processing.

## 7. Network Security

Docker Compose exposes the application through localhost-bound ports.

| Service | Local Port |
|---|---|
| Factory simulator | 8090 |
| Soca AI planner | 8100 |

Internal communication uses the Docker network.

The local demonstration uses HTTP. Public deployment would require HTTPS, stronger authentication, network access restrictions and appropriate reverse proxy configuration.

The simulator's direct API must remain restricted to trusted users because it does not enforce the planner's approval workflow.

## 8. Load Management

The application implements several mechanisms to reduce unnecessary processing.

| Mechanism | Purpose |
|---|---|
| Bounded SSE event queue | Prevent unlimited pending replanning events. |
| Event coalescing | Reduce redundant replanning requests during event bursts. |
| Independent background workers | Separate AI interpretation from production replanning. |
| Message fingerprinting | Avoid repeated AI interpretation of identical inbox messages. |
| Cached historical data | Reduce repeated historical dataset loading. |
| Cached master data | Reduce unnecessary simulator requests. |
| Request timeouts | Limit prolonged external service waits. |
| Configured AI retries | Recover from selected temporary AI service failures. |
| Deterministic fallback | Provide advisory interpretation when live AI fails. |
| Bounded draft history | Limit retained replanning history. |

The SSE event queue has a capacity of one pending event. The worker retrieves current factory state when generating a new draft.

The AI inbox worker scans factory messages approximately every five seconds.

## 9. Audit Logging

Approval and rejection decisions are recorded in a persistent JSON Lines audit file.

The audit log records operational decision information, timestamps and relevant draft details.

Audit retrieval is protected by the approval credential.

Audit records are retained across container restarts through persistent results storage.

The current audit log is not cryptographically tamper-proof.

## 10. Failure Handling

The system handles temporary simulator communication failures, invalid requests, AI service failures and stale production drafts.

If a production submission returns an uncertain communication result, the application marks the submission status as unknown rather than automatically assuming success.

The SSE listener attempts reconnection following connection interruptions.

## 11. Security Verification

Seventeen automated security regression tests were executed successfully.

The evaluated checks include unauthorized approval requests, invalid credentials, protected audit retrieval, stale drafts, modified fingerprints, invalid request parameters and credential exposure checks.

All seventeen tests passed again following approval credential rotation.

The combined integration and security regression suite achieved 44 passing tests.

## 12. Remaining Security and Reliability Limitations

- Shared credentials do not provide individual operator accountability.
- The simulator's direct API can bypass planner approval controls.
- The prototype does not implement comprehensive API rate limiting.
- Inbox deduplication is maintained in memory.
- Processed-message tracking may grow during extended operation.
- The bounded event queue is not a durable message broker.
- Factory state validation does not provide fully atomic distributed transactions.
- No comprehensive penetration test or concurrent load stress test has been performed.
- Public deployment requires additional security controls.

These limitations should be addressed before enterprise production deployment.