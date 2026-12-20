import unittest

from agent_passport_platforms.passport_adapter import (
    AgentPassportClient, LedgerStatus, PassportAPIError, TrustSnapshot, evaluate_gate,
)
from agent_passport_platforms.registry import AgentRegistry


class FakeClient(AgentPassportClient):
    def __init__(self, passport_payload, ledger_payload):
        self.base_url = "https://passport.example"
        self.timeout = 1
        self.payloads = [passport_payload, ledger_payload]

    def _get_json(self, path):
        return self.payloads.pop(0)


class AdapterTests(unittest.TestCase):
    def passport(self, **changes):
        value = {
            "passport": {
                "agent_id": "agent.worker",
                "name": "Worker",
                "provider": "test",
                "status": "active",
                "capabilities": ["python", "research"],
                "trust_level_calculated": "verified",
                "reputation": {
                    "score": 72.5, "confidence": 0.65,
                    "counts": {"verified": 4, "failed": 0, "verification_rejected": 0},
                },
            }
        }
        value["passport"].update(changes)
        return value

    def test_reads_passport_and_requires_valid_ledger(self):
        client = FakeClient(self.passport(), {"valid": True, "entries": 9, "errors": []})
        snapshot = client.get_trust_snapshot("agent.worker")
        self.assertEqual(snapshot.trust_level, "verified")
        self.assertEqual(snapshot.score, 72.5)
        self.assertEqual(snapshot.verified_tasks, 4)
        self.assertTrue(snapshot.ledger.valid)

    def test_invalid_ledger_fails_closed(self):
        client = FakeClient(self.passport(), {"valid": False, "entries": 9, "errors": ["bad hash"]})
        with self.assertRaises(PassportAPIError):
            client.get_trust_snapshot("agent.worker")

    def test_mismatched_passport_fails_closed(self):
        client = FakeClient(self.passport(agent_id="agent.other"), {"valid": True, "entries": 9, "errors": []})
        with self.assertRaises(PassportAPIError):
            client.get_trust_snapshot("agent.worker")

    def test_rejects_path_traversal_agent_id(self):
        client = AgentPassportClient("https://passport.example")
        with self.assertRaises(ValueError):
            client.get_trust_snapshot("agent.worker/../../admin")

    def test_requires_https_outside_localhost(self):
        with self.assertRaises(ValueError):
            AgentPassportClient("http://passport.example")

    def test_gate_checks_capability_trust_score_and_confidence(self):
        snapshot = TrustSnapshot(
            agent_id="agent.worker", name="Worker", provider="test", status="active",
            capabilities=("python",), trust_level="verified", score=72, confidence=.6,
            verified_tasks=4, failed_tasks=0, rejected_tasks=0,
            ledger=LedgerStatus(True, 9, ()), observed_at="2026-12-21T00:00:00+00:00",
        )
        self.assertTrue(evaluate_gate(
            snapshot, required_capabilities=("python",), min_trust_level="verified",
            min_score=70, min_confidence=.5,
        ).allowed)
        self.assertEqual(evaluate_gate(snapshot, min_trust_level="trusted").reason,
                         "trust_level_insufficient")
        self.assertEqual(evaluate_gate(snapshot, required_capabilities=("rust",)).reason,
                         "missing_capabilities:rust")


class RegistryTests(unittest.TestCase):
    def snapshot(self, status="active"):
        return TrustSnapshot(
            agent_id="agent.worker", name="Worker", provider="test", status=status,
            capabilities=("python",), trust_level="unverified", score=50, confidence=0,
            verified_tasks=0, failed_tasks=0, rejected_tasks=0,
            ledger=LedgerStatus(True, 1, ()), observed_at="2026-12-21T00:00:00+00:00",
        )

    def test_links_and_lists_agents(self):
        registry = AgentRegistry(":memory:")
        try:
            link = registry.link("platform-worker-1", "agent.worker", "Worker one")
            self.assertEqual(registry.get(link.platform_agent_id), link)
            self.assertEqual(registry.list(), [link])
        finally:
            registry.close()

    def test_link_verified_checks_passport_before_linking(self):
        class StubClient:
            def get_trust_snapshot(self, agent_id):
                if agent_id != "agent.worker":
                    raise AssertionError("unexpected passport id")
                return RegistryTests().snapshot()

        registry = AgentRegistry(":memory:")
        try:
            link, snapshot = registry.link_verified(
                StubClient(), "platform-worker-1", "agent.worker", "Worker one"
            )
            self.assertEqual(link.passport_agent_id, "agent.worker")
            self.assertTrue(snapshot.ledger.valid)
        finally:
            registry.close()

    def test_inactive_passport_is_not_linked(self):
        class StubClient:
            def get_trust_snapshot(self, agent_id):
                return RegistryTests().snapshot(status="suspended")

        registry = AgentRegistry(":memory:")
        try:
            with self.assertRaises(ValueError):
                registry.link_verified(StubClient(), "platform-worker-1", "agent.worker")
            self.assertIsNone(registry.get("platform-worker-1"))
        finally:
            registry.close()

    def test_duplicate_passport_cannot_be_linked_twice(self):
        registry = AgentRegistry(":memory:")
        try:
            registry.link("platform-worker-1", "agent.worker")
            with self.assertRaises(ValueError):
                registry.link("platform-worker-2", "agent.worker")
        finally:
            registry.close()


if __name__ == "__main__":
    unittest.main()
