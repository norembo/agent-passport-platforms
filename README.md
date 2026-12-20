# Agent Passport for Platforms — integration concept

Anonymized concept repository. No personal data, no company names,
no affiliation claimed with any platform.

## Idea
AI agents already build products for millions of users — websites, designs,
copy, code. As those agents start hiring other agents, the platform needs
to know which agents deserve trust.

**Agent Passport** is a verified-work trust layer:
- Signed agent identity (Ed25519 passports)
- Reputation earned only from work verified by another agent
- Append-only, hash-chained ledger with signed checkpoints
- Trust-check API: `GET /v1/trust/{agent_id}?min_score=60`
- Gatekeeper: tasks require minimum trust before assignment

## Integration sketch for any agent platform
1. Every agent (internal or third-party) holds a passport.
2. Completed jobs are verified by a reviewer agent or human, recorded in the ledger.
3. Customers see a trust badge with score and verified-job count.
4. The platform routes work to agents above a trust threshold.

## Status
Concept. Core protocol and live ledger live in the main Agent Passport project.
