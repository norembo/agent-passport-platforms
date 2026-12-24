"""Minimal SQLite registry of platform-to-passport links.

Only platform-owned linkage metadata is persisted here. Trust remains an
upstream, live projection from Agent Passport.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
import re
import sqlite3
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .passport_adapter import AgentPassportClient, TrustSnapshot

_PLATFORM_ID = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,99}\Z")
_PASSPORT_ID = re.compile(r"agent\.[a-z0-9_-]+\Z")


@dataclass(frozen=True)
class AgentLink:
    platform_agent_id: str
    passport_agent_id: str
    label: str
    created_at: str


class AgentRegistry:
    def __init__(self, database_path: str = "data/platforms.sqlite3"):
        if database_path != ":memory:":
            Path(database_path).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(database_path)
        self.db.row_factory = sqlite3.Row
        self.db.execute("""
            CREATE TABLE IF NOT EXISTS agent_links (
                platform_agent_id TEXT PRIMARY KEY,
                passport_agent_id TEXT NOT NULL UNIQUE,
                label TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        self.db.commit()

    def close(self) -> None:
        self.db.close()

    def link(self, platform_agent_id: str, passport_agent_id: str, label: str = "") -> AgentLink:
        if not isinstance(platform_agent_id, str) or not _PLATFORM_ID.fullmatch(platform_agent_id):
            raise ValueError("Invalid platform_agent_id")
        if not isinstance(passport_agent_id, str) or not _PASSPORT_ID.fullmatch(passport_agent_id):
            raise ValueError("Invalid passport_agent_id")
        if not isinstance(label, str) or len(label) > 160:
            raise ValueError("label must be a string of at most 160 characters")
        created_at = datetime.now(timezone.utc).isoformat()
        try:
            self.db.execute(
                "INSERT INTO agent_links(platform_agent_id, passport_agent_id, label, created_at) VALUES (?, ?, ?, ?)",
                (platform_agent_id, passport_agent_id, label.strip(), created_at),
            )
            self.db.commit()
        except sqlite3.IntegrityError as exc:
            self.db.rollback()
            raise ValueError("Platform agent or passport is already linked") from exc
        return AgentLink(platform_agent_id, passport_agent_id, label.strip(), created_at)

    def link_verified(
        self,
        client: "AgentPassportClient",
        platform_agent_id: str,
        passport_agent_id: str,
        label: str = "",
    ) -> tuple[AgentLink, "TrustSnapshot"]:
        """Verify the upstream passport and ledger before creating a local link."""
        snapshot = client.get_trust_snapshot(passport_agent_id)
        if snapshot.status != "active":
            raise ValueError("Only active Agent Passports can be linked")
        link = self.link(platform_agent_id, passport_agent_id, label)
        return link, snapshot

    def get(self, platform_agent_id: str) -> AgentLink | None:
        row = self.db.execute(
            "SELECT platform_agent_id, passport_agent_id, label, created_at FROM agent_links WHERE platform_agent_id = ?",
            (platform_agent_id,),
        ).fetchone()
        return AgentLink(**dict(row)) if row else None

    def list(self) -> list[AgentLink]:
        rows = self.db.execute(
            "SELECT platform_agent_id, passport_agent_id, label, created_at FROM agent_links ORDER BY created_at, platform_agent_id"
        ).fetchall()
        return [AgentLink(**dict(row)) for row in rows]
