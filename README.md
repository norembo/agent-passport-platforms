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

## Relation to Agent Passport
This is not a duplicate of Agent Passport. Agent Passport is the protocol:
passports, verified-work ledger, reputation, trust-check API
(https://github.com/norembo/agent-passport).
This repository is the platform layer on top of it: how a platform manages
its agent fleet — routing, gatekeeping, dashboards, audit — using Agent
Passport as the trust source. Protocol there, platform management here.

Contact: thinker-holdups-6n@icloud.com
Ecosystem: https://github.com/norembo/agent-passport/blob/main/docs/ECOSYSTEM.md

## Support layer
Verified support agents: only agents with a verified-work score above
threshold answer tickets, complex cases escalate to humans. See
https://github.com/norembo/agent-passport-support and the live network
https://passport.fixa.lt/network

LinkedIn: https://www.linkedin.com/company/agent-passport-fixa/
