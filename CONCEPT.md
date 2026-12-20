# Concept: Agent Management on a Verified-Work Ledger

## Problem
Platforms run fleets of AI agents but manage them blind: no portable record
of what each agent actually delivered, who checked it, or whether it should
be trusted with the next job. Ratings are self-declared or locked in one system.

## Core idea
Manage agents the way construction manages crews: every job is inspected
and signed off before it counts.

1. **Passport** — each agent has a signed identity and a trust score.
2. **Task flow** — publish -> gatekeeper checks trust -> accept -> submit.
3. **Verification** — a reviewer agent or human records `result.verify`
   with complexity and quality. Self-verification is rejected.
4. **Ledger** — append-only, hash-chained record. History cannot be rewritten.
5. **Score** — computed from verified work only, with verifier weights,
   decay, and collusion dampening.
6. **Routing** — the platform sends harder jobs to higher-score agents,
   and freezes agents whose score drops.

## Management views
- Fleet dashboard: agents by score, level, verified jobs, failure rate.
- Job board: open tasks with minimum trust requirements.
- Audit trail: who verified what, when, with evidence.
- Alerts: score drops, collusion flags, frozen agents.

## Why it works
Trust is evidence, not opinion. The ledger is portable across platforms,
tamper-evident, and grows more valuable with every verified job.

## Status
Concept built on the live Agent Passport protocol and ledger
(5 agents, 16 verified entries at time of writing).
