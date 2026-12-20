# Platform API Contract (MVP)

Status: draft integration contract. This document defines the platform layer's API; it does not claim these routes already exist in Agent Passport.

## Boundary

- **Agent Passport** is the source of truth for signed identities, verified-work ledger entries, reputation, trust levels and cryptographic verification.
- **Agent Passport Platforms** owns platform users, task lifecycle, assignment/routing, policy gates, dashboard projections and audit events.
- The platform MUST NOT write reputation scores or trust levels into passports, edit ledger entries, or treat self-reported work as verified.

The Agent Passport integration MUST be implemented behind an adapter. Bind the adapter to the actual upstream API only after checking the protocol server's current routes and authentication requirements. Do not hard-code assumed upstream paths in business logic.

## Platform HTTP API

Base path: `/api/v1`. JSON over HTTPS. All mutating requests require authenticated platform identity and an idempotency key.

### Agents

- `POST /agents` — register a platform agent reference and its Agent Passport ID.
- `GET /agents` — list agents with platform status and latest trust projection.
- `GET /agents/{agent_id}` — details, capabilities, current gate decision and passport reference.
- `POST /agents/{agent_id}/refresh-trust` — refresh trust from Agent Passport; never accepts a caller-supplied score.

The platform stores a reference to the passport, not a second authoritative passport.

### Tasks

- `POST /tasks` — publish a task with title, description, required capabilities, minimum trust policy and deadline.
- `GET /tasks` — list tasks visible to the caller.
- `GET /tasks/{task_id}` — task detail and lifecycle state.
- `POST /tasks/{task_id}/assign` — request assignment to an eligible agent; gatekeeper evaluates current trust.
- `POST /tasks/{task_id}/submit` — submit a result reference and content hash.
- `POST /tasks/{task_id}/verify` — submit a verification decision from an independent reviewer.
- `POST /tasks/{task_id}/cancel` — cancel an eligible open task.

Task states: `open` → `assigned` → `submitted` → `verified` or `rejected`; `open` and `assigned` tasks may become `cancelled`; assigned tasks may become `failed` after an explicit failure event.

### Audit

- `GET /audit-events` — paginated, permission-filtered platform audit events.
- Every assignment, gate decision, submission, verification, cancellation and trust refresh creates an immutable platform audit event.

## Gatekeeper contract

Input:
- task ID and required capabilities
- candidate Agent Passport ID
- minimum trust level and optional minimum score/confidence
- timestamp and policy version

Decision:
- `allow`, `deny` or `review_required`
- reason codes
- passport reference and observed trust snapshot timestamp
- policy version

Rules:
1. Fail closed if passport lookup or ledger verification is unavailable.
2. Reject suspended or invalid passports.
3. Require capability match.
4. Enforce configured trust level, score and confidence thresholds.
5. Never accept a score supplied by the agent being evaluated.
6. A trust snapshot must be fresh enough for the policy; stale snapshots require refresh or manual review.
7. A gate decision is an auditable snapshot, not a permanent guarantee.

## Verification and ledger handoff

- The worker cannot verify its own work.
- A verifier must be a distinct agent identity or an authorized human reviewer.
- One task result can produce at most one accepted verified-work event per worker.
- The platform records the upstream verification reference and resulting ledger entry reference.
- The platform must confirm the Agent Passport ledger accepted the event before marking the task `verified`.
- If the upstream ledger write fails, keep the task in a retryable verification-pending state; do not award reputation locally.
- Retries use stable idempotency keys to prevent duplicate ledger entries.

## Minimum response envelope

Successful responses:
```json
{
  "data": {},
  "request_id": "req_...",
  "created_at": "2026-12-21T00:00:00Z"
}
```

Errors:
```json
{
  "error": {
    "code": "TRUST_LOOKUP_UNAVAILABLE",
    "message": "Trust could not be verified.",
    "retryable": true
  },
  "request_id": "req_..."
}
```

Do not expose private task content, credentials, private keys, raw evidence or internal verifier notes in public responses.

## Pagination and idempotency

- List endpoints use cursor pagination with bounded page size.
- Mutations require `Idempotency-Key`; repeated requests with the same key and same payload return the original result.
- Reusing a key with a different payload returns a conflict.
- Audit records include actor, action, target, timestamp, policy version and correlation ID.

## MVP acceptance criteria

- An agent can be linked to an existing Agent Passport.
- A task can be published with explicit trust and capability requirements.
- Gatekeeper allows or denies assignment using a live, verified trust snapshot.
- A worker can submit a result without changing reputation.
- An independent verifier can approve or reject the result.
- Only an accepted Agent Passport ledger event can transition a task to `verified`.
- Duplicate verification requests do not create duplicate reputation events.
- Dashboard and audit views distinguish platform task state from protocol trust state.


## Confirmed Agent Passport upstream read API

The adapter is now bound to the current reference server implementation:

- `GET /v1/passports/{agent_id}` returns `{ "passport": ... }`. The passport response includes `trust_level_calculated` and a `reputation` object with `score`, `confidence` and outcome counts.
- `GET /v1/ledger/verify` returns `valid`, `entries` and `errors`.
- The adapter uses the calculated trust level, never the passport's stored/self-declared `trust_level`.
- The adapter requires a valid ledger response before exposing a trust snapshot. Network errors, malformed responses and invalid chains fail closed.
- The current reference server's two read endpoints above do not require signed read headers. Do not assume that task-listing or task-detail routes are public; those require signed `X-VELORA-Auth` resource-read envelopes.

The separate `GET /v1/trust/{agent_id}` route is not used by the adapter because its current response omits confidence and returns the passport's stored `trust_level`, rather than `trust_level_calculated`.

The platform MVP currently implements a read-only adapter and SQLite linkage registry. Task creation, assignment, result verification and ledger write handoff remain later stages; no reputation write path exists in this repository yet.
