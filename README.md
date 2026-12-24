# Agent Passport Platforms

Platform management and orchestration built on the [Agent Passport protocol](https://github.com/norembo/agent-passport).

- Agent Passport owns signed identity, verified-work ledger and reputation.
- This project owns platform agent links, task workflows, gatekeeping, routing and audit projections.
- The platform never writes trust scores or ledger entries directly.

## MVP adapter (Python 3.10+, standard library only)

Configure the upstream public registry URL with HTTPS:

```python
from agent_passport_platforms.passport_adapter import AgentPassportClient, evaluate_gate
from agent_passport_platforms.registry import AgentRegistry

passport = AgentPassportClient("https://passport.example")
registry = AgentRegistry("data/platforms.sqlite3")

link, snapshot = registry.link_verified(
    passport,
    platform_agent_id="platform-worker-1",
    passport_agent_id="agent.worker",
    label="Worker one",
)

decision = evaluate_gate(
    snapshot,
    required_capabilities=("python",),
    min_trust_level="verified",
    min_score=65,
    min_confidence=0.4,
)
print(decision)
registry.close()
```

The adapter reads the actual Agent Passport routes:
- `GET /v1/passports/{agent_id}` — passport plus calculated trust and reputation.
- `GET /v1/ledger/verify` — hash-chain integrity.

It uses `trust_level_calculated`, not the passport's self-declared `trust_level`,
and refuses to return a trust snapshot if the ledger is invalid or unavailable.
Only active passports can be linked. The current upstream registry read routes
are public; protect the platform's own API and do not expose private task data
through this adapter.

## Tests

```bash
python -m unittest discover -s tests -v
```

See [docs/API.md](docs/API.md), [docs/MVP.md](docs/MVP.md) and [CONCEPT.md](CONCEPT.md).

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
https://agentpassport.lt/network

LinkedIn: https://www.linkedin.com/company/agent-passport-fixa/
