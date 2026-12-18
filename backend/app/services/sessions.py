"""Sessions de conversation persistantes (cache mémoire + SQLite KoumanDatabase).

L'historique LLM est stocké EN FRANÇAIS dans `sessions.history_fr_json` afin de
survivre aux redémarrages du serveur et d'être partagé entre appareils pour un
même utilisateur authentifié.
"""

from __future__ import annotations

import json
import threading
import time
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.core.database import KoumanDatabase


@dataclass
class Session:
    lang: str
    history_fr: list[dict] = field(default_factory=list)
    last_seen: float = field(default_factory=time.monotonic)
    tgt_lang: str | None = None


class SessionStore:
    def __init__(
        self, ttl_seconds: int, max_turns: int, db: KoumanDatabase | None = None
    ) -> None:
        self.ttl = ttl_seconds
        self.max_turns = max_turns
        self.db = db
        self._sessions: dict[str, Session] = {}
        self._lock = threading.Lock()

    def _purge(self, now: float) -> None:
        expired = [k for k, s in self._sessions.items() if now - s.last_seen > self.ttl]
        for k in expired:
            del self._sessions[k]

    def _load_from_db(self, key: str, default_lang: str) -> Session | None:
        if self.db is None:
            return None
        try:
            with self.db._connect() as conn:
                row = conn.execute(
                    "SELECT lang, tgt_lang, history_fr_json FROM sessions WHERE id = ?",
                    (key,),
                ).fetchone()
            if row is None:
                return None
            history = json.loads(row["history_fr_json"] or "[]")
            if not isinstance(history, list):
                history = []
            return Session(
                lang=row["lang"] or default_lang,
                history_fr=history[-2 * self.max_turns :],
                tgt_lang=row["tgt_lang"],
            )
        except Exception:
            return None

    def _save_history_to_db(self, key: str, session: Session) -> None:
        if self.db is None or not key:
            return
        try:
            user_id, _, raw_session_id = key.partition(":")
            if not raw_session_id:
                raw_session_id = key
                user_id = "anonyme"
            now = time.time()
            hist_json = json.dumps(session.history_fr, ensure_ascii=False)
            with self.db._lock, self.db._connect() as conn:
                existing = conn.execute(
                    "SELECT id FROM sessions WHERE id = ?", (key,)
                ).fetchone()
                if existing is None:
                    conn.execute(
                        """INSERT INTO sessions
                           (id, user_id, session_id, title, lang, tgt_lang, history_fr_json, messages_json, created_at, updated_at)
                           VALUES (?, ?, ?, ?, ?, ?, ?, '[]', ?, ?)""",
                        (
                            key,
                            user_id,
                            raw_session_id,
                            "Nouvelle discussion",
                            session.lang,
                            session.tgt_lang,
                            hist_json,
                            now,
                            now,
                        ),
                    )
                else:
                    conn.execute(
                        """UPDATE sessions
                           SET lang = ?, tgt_lang = ?, history_fr_json = ?, updated_at = ?
                           WHERE id = ?""",
                        (session.lang, session.tgt_lang, hist_json, now, key),
                    )
        except Exception:
            pass

    def get(self, key: str, lang: str, keep_history: bool = False) -> Session:
        now = time.monotonic()
        with self._lock:
            self._purge(now)
            session = self._sessions.get(key)
            if session is None:
                session = self._load_from_db(key, lang)
                if session is not None:
                    self._sessions[key] = session
            if session is None or (session.lang != lang and not keep_history):
                session = Session(lang=lang)
                self._sessions[key] = session
            elif session.lang != lang:
                session.lang = lang
            session.last_seen = now
            return session

    def append(
        self, session: Session, user_fr: str, assistant_fr: str, key: str | None = None
    ) -> None:
        with self._lock:
            session.history_fr.append({"role": "user", "content": user_fr})
            session.history_fr.append({"role": "assistant", "content": assistant_fr})
            # Un tour = 2 messages ; on garde les N derniers tours.
            session.history_fr[:] = session.history_fr[-2 * self.max_turns :]
        if key:
            self._save_history_to_db(key, session)

    def __len__(self) -> int:
        return len(self._sessions)
