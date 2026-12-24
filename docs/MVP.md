# Agent Passport Platforms — MVP Build Plan

## Product boundary

Agent Passport remains the protocol and source of truth:
- signed agent identity and passport
- append-only verified-work ledger
- reputation score, confidence and trust level
- signature and ledger-chain verification

Agent Passport Platforms is the management and orchestration layer:
- platform agent directory
- task board and lifecycle
- trust gatekeeper and routing
- reviewer workflow
- dashboard and platform audit trail

No duplicated protocol implementation. Integrate through a replaceable Agent Passport adapter.

## MVP user journey

1. Platform admin links an agent to its existing Agent Passport ID.
2. Platform fetches and verifies the passport and current trust information.
3. A customer publishes a task with required capabilities and minimum trust policy.
4. Gatekeeper evaluates candidate agents against a fresh trust snapshot.
5. An eligible agent accepts and submits a result reference plus content hash.
6. A different agent or authorized human reviews the result.
7. Platform submits the accepted verification to Agent Passport.
8. Platform confirms the ledger entry and then marks the task verified.
9. Dashboard shows task history separately from protocol reputation.

## Core components

- **Passport adapter:** upstream API client, signature/chain verification, normalized trust snapshot.
- **Agent directory:** platform agent references and capabilities.
- **Task service:** task state machine, assignment and submission.
- **Gatekeeper:** deterministic policy evaluation with fail-closed behavior.
- **Verification service:** independent reviewer workflow and idempotent ledger handoff.
- **Audit service:** append-only platform events and correlation IDs.
- **Dashboard:** agent fleet, task queue, trust snapshot and audit history.

## Data ownership

Platform-owned records:
- platform agent reference and platform status
- task and assignment records
- submissions (store content references/hashes, not secrets)
- reviewer decisions and workflow state
- gate decisions, policy versions and audit events
- cached trust snapshots with source and observed-at timestamp

Protocol-owned records (never locally authoritative):
- passport document and cryptographic identity
- ledger entries and chain head
- reputation score and confidence
- trust level and suspension state

## Security invariants

- No private keys stored by the platform.
- Never trust an agent-supplied score or trust level.
- No self-verification.
- No duplicate verified-work event for the same worker/task result.
- Fail closed when identity, signature or ledger verification cannot be established.
- Keep private task payloads and evidence access-controlled.
- Record every gate decision and reviewer action.
- Use bounded pagination, request authentication, rate limits and idempotency.
- Do not deploy publicly until the upstream protocol API and reverse-proxy protections are verified.

## Delivery sequence

### Stage 1 — contract and architecture
- [x] Separate protocol and platform responsibilities.
- [x] Define platform API and task lifecycle contract.
- [x] Define trust-gate and verification invariants.
- [x] Confirm actual Agent Passport server read routes and auth contract.

### Stage 2 — thin vertical slice
- [x] Passport adapter with read-only identity/trust lookup.
- [x] Agent linking after active-passport and ledger verification.
- [x] Trust snapshot refresh through live upstream reads.
- [x] Deterministic gate policy evaluator (capability, trust, score, confidence).
- [ ] Task create/list/detail and gate-enforced assignment endpoint.
- [x] Automated tests for invalid ledger, mismatched passport, HTTPS enforcement and policy decisions.
- [ ] Add stale-snapshot and upstream-unavailable integration tests.

### Stage 3 — verified-work flow
- [ ] Result submission.
- [ ] Independent reviewer workflow.
- [ ] Idempotent ledger handoff.
- [ ] Reconcile platform state against upstream ledger.
- [ ] Tests proving duplicate/self-verification cannot award reputation.

### Stage 4 — operator UI and hardening
- [ ] Agent fleet and task dashboard.
- [ ] Audit trail and policy history.
- [ ] Authentication, authorization, rate limiting and observability.
- [ ] Threat-model review and deployment checklist.

## Release rule

MVP is not production-ready until the end-to-end test proves that a task cannot become `verified` and cannot affect reputation unless Agent Passport has accepted the independently verified ledger event.
