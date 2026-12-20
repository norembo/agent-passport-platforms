"""Read-only adapter for the Agent Passport public registry API.

The platform never calculates or writes protocol reputation. It reads the
passport projection and requires a healthy upstream ledger before trusting it.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import json
import re
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlsplit
from urllib.request import Request, urlopen

_AGENT_ID = re.compile(r"agent\.[a-z0-9_-]+\Z")
_TRUST_RANK = {"unverified": 0, "verified": 1, "trusted": 2}


class PassportAPIError(RuntimeError):
    """Upstream API error; callers must fail closed on this exception."""

    def __init__(self, message: str, *, status: int | None = None):
        super().__init__(message)
        self.status = status


@dataclass(frozen=True)
class LedgerStatus:
    valid: bool
    entries: int
    errors: tuple[str, ...]


@dataclass(frozen=True)
class TrustSnapshot:
    agent_id: str
    name: str
    provider: str
    status: str
    capabilities: tuple[str, ...]
    trust_level: str
    score: float
    confidence: float
    verified_tasks: int
    failed_tasks: int
    rejected_tasks: int
    ledger: LedgerStatus
    observed_at: str


@dataclass(frozen=True)
class GateDecision:
    allowed: bool
    reason: str
    agent_id: str
    trust_level: str | None = None
    score: float | None = None
    confidence: float | None = None
    observed_at: str | None = None


class AgentPassportClient:
    """Small stdlib-only client for Agent Passport's read-only endpoints."""

    def __init__(self, base_url: str, *, timeout: float = 5.0):
        parsed = urlsplit(base_url.strip())
        local_hosts = {"localhost", "127.0.0.1", "::1"}
        if parsed.scheme != "https" and not (
            parsed.scheme == "http" and parsed.hostname in local_hosts
        ):
            raise ValueError("Agent Passport URL must use HTTPS (HTTP is allowed only on localhost)")
        if not parsed.netloc or parsed.username or parsed.password:
            raise ValueError("Invalid Agent Passport base URL")
        if parsed.query or parsed.fragment:
            raise ValueError("Base URL must not contain query or fragment")
        if timeout <= 0:
            raise ValueError("timeout must be positive")
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    @staticmethod
    def _agent_path(agent_id: str) -> str:
        if not isinstance(agent_id, str) or not _AGENT_ID.fullmatch(agent_id):
            raise ValueError("agent_id must match agent.<lowercase-id>")
        return quote(agent_id, safe="")

    def _get_json(self, path: str) -> dict[str, Any]:
        request = Request(
            self.base_url + path,
            headers={"Accept": "application/json", "User-Agent": "agent-passport-platforms/0.1"},
            method="GET",
        )
        try:
            with urlopen(request, timeout=self.timeout) as response:
                raw = response.read(1_048_577)
                if len(raw) > 1_048_576:
                    raise PassportAPIError("Agent Passport response exceeds 1 MiB")
        except HTTPError as exc:
            raise PassportAPIError(
                f"Agent Passport returned HTTP {exc.code}", status=exc.code
            ) from exc
        except (URLError, TimeoutError, OSError) as exc:
            raise PassportAPIError("Agent Passport is unavailable") from exc

        try:
            payload = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise PassportAPIError("Agent Passport returned invalid JSON") from exc
        if not isinstance(payload, dict):
            raise PassportAPIError("Agent Passport returned an unexpected response")
        return payload

    def verify_ledger(self) -> LedgerStatus:
        payload = self._get_json("/v1/ledger/verify")
        valid = payload.get("valid")
        entries = payload.get("entries")
        errors = payload.get("errors", [])
        if (
            not isinstance(valid, bool)
            or isinstance(entries, bool)
            or not isinstance(entries, int)
            or entries < 0
            or not isinstance(errors, list)
            or not all(isinstance(item, str) for item in errors)
        ):
            raise PassportAPIError("Malformed ledger verification response")
        status = LedgerStatus(valid=valid, entries=entries, errors=tuple(errors))
        if not status.valid:
            raise PassportAPIError("Agent Passport ledger integrity check failed")
        return status

    def get_trust_snapshot(self, agent_id: str) -> TrustSnapshot:
        encoded_id = self._agent_path(agent_id)
        payload = self._get_json(f"/v1/passports/{encoded_id}")
        passport = payload.get("passport")
        if not isinstance(passport, dict) or passport.get("agent_id") != agent_id:
            raise PassportAPIError("Passport response does not match requested agent")

        reputation = passport.get("reputation")
        if not isinstance(reputation, dict):
            raise PassportAPIError("Passport reputation projection is missing")
        trust_level = passport.get("trust_level_calculated")
        if trust_level not in _TRUST_RANK:
            raise PassportAPIError("Calculated trust level is missing or invalid")

        score = reputation.get("score")
        confidence = reputation.get("confidence")
        counts = reputation.get("counts")
        capabilities = passport.get("capabilities")
        if (
            isinstance(score, bool) or not isinstance(score, (int, float))
            or not 0 <= score <= 100
            or isinstance(confidence, bool) or not isinstance(confidence, (int, float))
            or not 0 <= confidence <= 1
            or not isinstance(counts, dict)
            or not isinstance(capabilities, list)
            or not all(isinstance(item, str) for item in capabilities)
        ):
            raise PassportAPIError("Passport reputation or capabilities are malformed")

        ledger = self.verify_ledger()
        return TrustSnapshot(
            agent_id=agent_id,
            name=str(passport.get("name") or agent_id),
            provider=str(passport.get("provider") or "unknown"),
            status=str(passport.get("status") or "pending"),
            capabilities=tuple(capabilities),
            trust_level=trust_level,
            score=float(score),
            confidence=float(confidence),
            verified_tasks=_count(counts, "verified"),
            failed_tasks=_count(counts, "failed"),
            rejected_tasks=_count(counts, "verification_rejected"),
            ledger=ledger,
            observed_at=datetime.now(timezone.utc).isoformat(),
        )


def _count(counts: dict[str, Any], key: str) -> int:
    value = counts.get(key, 0)
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise PassportAPIError(f"Malformed reputation count: {key}")
    return value


def evaluate_gate(
    snapshot: TrustSnapshot,
    *,
    required_capabilities: tuple[str, ...] = (),
    min_trust_level: str = "unverified",
    min_score: float = 0,
    min_confidence: float = 0,
) -> GateDecision:
    """Evaluate a fresh, ledger-verified snapshot. Never accepts caller score data."""
    if min_trust_level not in _TRUST_RANK:
        raise ValueError("min_trust_level must be unverified, verified or trusted")
    if not 0 <= min_score <= 100 or not 0 <= min_confidence <= 1:
        raise ValueError("score/confidence thresholds are out of range")

    def deny(reason: str) -> GateDecision:
        return GateDecision(False, reason, snapshot.agent_id, snapshot.trust_level,
                            snapshot.score, snapshot.confidence, snapshot.observed_at)

    if not snapshot.ledger.valid:
        return deny("ledger_invalid")
    if snapshot.status != "active":
        return deny("passport_not_active")
    missing = sorted(set(required_capabilities) - set(snapshot.capabilities))
    if missing:
        return deny("missing_capabilities:" + ",".join(missing))
    if _TRUST_RANK[snapshot.trust_level] < _TRUST_RANK[min_trust_level]:
        return deny("trust_level_insufficient")
    if snapshot.score < min_score:
        return deny("score_below_minimum")
    if snapshot.confidence < min_confidence:
        return deny("confidence_below_minimum")
    return GateDecision(True, "eligible", snapshot.agent_id, snapshot.trust_level,
                        snapshot.score, snapshot.confidence, snapshot.observed_at)
