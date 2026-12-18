"""Base de données SQLite persistante pour Kouman AI.

Gère la persistance complète :
- Utilisateurs (Google Auth & profils locaux) et solde de tokens
- Comptes liés (Google, clés API Kouman, OpenRouter, Groq, Gemini)
- Sessions de conversation (historique LLM + messages UI multi-appareils)
- Journaux de consommation de tokens par utilisateur et fournisseur
- Cache audio TTS pour accélérer le Mode Live
"""

from __future__ import annotations

import hashlib
import json
import secrets
import sqlite3
import threading
import time
from pathlib import Path
from typing import Any


def _mask_secret(raw: str | None) -> str:
    if not raw:
        return ""
    if len(raw) <= 10:
        return "***"
    return f"{raw[:6]}...{raw[-4:]}"


class KoumanDatabase:
    def __init__(self, db_path: Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, check_same_thread=False, timeout=15.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA foreign_keys=ON;")
        return conn

    def _init_schema(self) -> None:
        with self._lock, self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id TEXT PRIMARY KEY,
                    email TEXT UNIQUE,
                    name TEXT NOT NULL,
                    picture TEXT,
                    auth_provider TEXT NOT NULL DEFAULT 'local',
                    password_hash TEXT NOT NULL DEFAULT '',
                    token_balance INTEGER NOT NULL DEFAULT 50000,
                    tokens_used INTEGER NOT NULL DEFAULT 0,
                    created_at REAL NOT NULL,
                    last_login_at REAL NOT NULL
                );

                CREATE TABLE IF NOT EXISTS linked_accounts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    provider TEXT NOT NULL,
                    account_label TEXT NOT NULL DEFAULT '',
                    external_id TEXT NOT NULL DEFAULT '',
                    token_value TEXT NOT NULL DEFAULT '',
                    token_hash TEXT NOT NULL DEFAULT '',
                    is_active INTEGER NOT NULL DEFAULT 1,
                    created_at REAL NOT NULL,
                    UNIQUE(user_id, provider, external_id)
                );

                CREATE INDEX IF NOT EXISTS idx_linked_token_hash
                    ON linked_accounts(token_hash);

                CREATE TABLE IF NOT EXISTS sessions (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    session_id TEXT NOT NULL,
                    title TEXT NOT NULL DEFAULT 'Nouvelle discussion',
                    lang TEXT NOT NULL DEFAULT 'dyu',
                    tgt_lang TEXT,
                    history_fr_json TEXT NOT NULL DEFAULT '[]',
                    messages_json TEXT NOT NULL DEFAULT '[]',
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL
                );

                CREATE INDEX IF NOT EXISTS idx_sessions_user
                    ON sessions(user_id, updated_at DESC);

                CREATE TABLE IF NOT EXISTS token_usage_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id TEXT NOT NULL,
                    session_id TEXT NOT NULL DEFAULT '',
                    provider TEXT NOT NULL,
                    model TEXT NOT NULL DEFAULT '',
                    prompt_tokens INTEGER NOT NULL DEFAULT 0,
                    completion_tokens INTEGER NOT NULL DEFAULT 0,
                    total_tokens INTEGER NOT NULL DEFAULT 0,
                    action TEXT NOT NULL DEFAULT 'chat',
                    created_at REAL NOT NULL
                );

                CREATE INDEX IF NOT EXISTS idx_usage_user
                    ON token_usage_logs(user_id, created_at DESC);

                CREATE TABLE IF NOT EXISTS tts_cache (
                    cache_key TEXT PRIMARY KEY,
                    text TEXT NOT NULL,
                    wav_bytes BLOB NOT NULL,
                    duration_s REAL NOT NULL,
                    sampling_rate INTEGER NOT NULL,
                    created_at REAL NOT NULL
                );

                CREATE TABLE IF NOT EXISTS translation_cache (
                    cache_key TEXT PRIMARY KEY,
                    src TEXT NOT NULL,
                    tgt TEXT NOT NULL,
                    translation TEXT NOT NULL,
                    created_at REAL NOT NULL
                );

                CREATE TABLE IF NOT EXISTS agency_tickets (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id TEXT NOT NULL DEFAULT 'anonyme',
                    session_id TEXT NOT NULL DEFAULT '',
                    category TEXT NOT NULL DEFAULT 'general',
                    summary_fr TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'resolu',
                    lang TEXT NOT NULL DEFAULT 'dyu',
                    created_at REAL NOT NULL
                );
                """
            )
            user_columns = {row[1] for row in conn.execute("PRAGMA table_info(users)")}
            if "password_hash" not in user_columns:
                conn.execute(
                    "ALTER TABLE users ADD COLUMN password_hash TEXT NOT NULL DEFAULT ''"
                )

    # ------------------------------------------------------------------ #
    # Utilisateurs & Authentification Google / Locale                    #
    # ------------------------------------------------------------------ #
    def register_email_user(
        self,
        email: str,
        name: str,
        password_hash: str,
        initial_balance: int = 50000,
    ) -> dict[str, Any] | None:
        now = time.time()
        clean_email = email.strip().lower()
        user_id = "email_" + secrets.token_hex(12)
        with self._lock, self._connect() as conn:
            if conn.execute(
                "SELECT 1 FROM users WHERE lower(email) = ?", (clean_email,)
            ).fetchone():
                return None
            try:
                conn.execute(
                    """INSERT INTO users
                       (id, email, name, picture, auth_provider, password_hash,
                        token_balance, tokens_used, created_at, last_login_at)
                       VALUES (?, ?, ?, '', 'email', ?, ?, 0, ?, ?)""",
                    (user_id, clean_email, name, password_hash, initial_balance, now, now),
                )
            except sqlite3.IntegrityError:
                return None
            return dict(conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone())

    def get_email_user(self, email: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM users WHERE lower(email) = ?", (email.strip().lower(),)
            ).fetchone()
        return dict(row) if row else None

    def mark_user_login(self, user_id: str) -> None:
        with self._lock, self._connect() as conn:
            conn.execute(
                "UPDATE users SET last_login_at = ? WHERE id = ?", (time.time(), user_id)
            )

    def upsert_google_user(
        self,
        sub: str,
        email: str,
        name: str,
        picture: str | None = None,
        initial_balance: int = 50000,
    ) -> dict[str, Any]:
        now = time.time()
        user_id = f"google_{sub}"
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM users WHERE id = ? OR (email IS NOT NULL AND email = ?)",
                (user_id, email),
            ).fetchone()

            if row is None:
                conn.execute(
                    """INSERT INTO users
                       (id, email, name, picture, auth_provider, token_balance, tokens_used, created_at, last_login_at)
                       VALUES (?, ?, ?, ?, 'google', ?, 0, ?, ?)""",
                    (user_id, email, name or email.split("@")[0], picture or "", initial_balance, now, now),
                )
            else:
                user_id = row["id"]
                conn.execute(
                    """UPDATE users
                       SET email = ?, name = COALESCE(NULLIF(?, ''), name),
                           picture = COALESCE(NULLIF(?, ''), picture),
                           auth_provider = 'google',
                           last_login_at = ?
                       WHERE id = ?""",
                    (email, name, picture or "", now, user_id),
                )

            conn.execute(
                """INSERT INTO linked_accounts
                   (user_id, provider, account_label, external_id, is_active, created_at)
                   VALUES (?, 'google', ?, ?, 1, ?)
                   ON CONFLICT(user_id, provider, external_id)
                   DO UPDATE SET account_label = excluded.account_label, is_active = 1""",
                (user_id, email, sub, now),
            )

            updated = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
            return dict(updated)

    def upsert_local_user(
        self, user_id: str, name: str, initial_balance: int = 50000
    ) -> dict[str, Any]:
        now = time.time()
        clean_id = user_id.strip() or f"local_{hashlib.sha1(name.encode()).hexdigest()[:12]}"
        with self._lock, self._connect() as conn:
            row = conn.execute("SELECT * FROM users WHERE id = ?", (clean_id,)).fetchone()
            if row is None:
                conn.execute(
                    """INSERT INTO users
                       (id, email, name, picture, auth_provider, token_balance, tokens_used, created_at, last_login_at)
                       VALUES (?, NULL, ?, '', 'local', ?, 0, ?, ?)""",
                    (clean_id, name or "Invité", initial_balance, now, now),
                )
            else:
                conn.execute(
                    "UPDATE users SET last_login_at = ?, name = COALESCE(NULLIF(?, ''), name) WHERE id = ?",
                    (now, name, clean_id),
                )
            updated = conn.execute("SELECT * FROM users WHERE id = ?", (clean_id,)).fetchone()
            return dict(updated)

    def get_user(self, user_id: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
            return dict(row) if row else None

    def merge_local_into_user(self, local_user_id: str, target_user_id: str) -> dict[str, Any]:
        """Lie un profil local existant vers un compte Google (transfert sessions & historique)."""
        if not local_user_id or local_user_id == target_user_id:
            return {"merged_sessions": 0}
        now = time.time()
        with self._lock, self._connect() as conn:
            local_row = conn.execute("SELECT * FROM users WHERE id = ?", (local_user_id,)).fetchone()
            cur = conn.execute(
                "UPDATE sessions SET user_id = ?, updated_at = ? WHERE user_id = ?",
                (target_user_id, now, local_user_id),
            )
            merged_sessions = cur.rowcount

            # Transférer également les comptes/tokens liés
            conn.execute(
                """UPDATE OR IGNORE linked_accounts
                   SET user_id = ?
                   WHERE user_id = ? AND provider != 'google'""",
                (target_user_id, local_user_id),
            )

            if local_row:
                conn.execute(
                    """INSERT OR IGNORE INTO linked_accounts
                       (user_id, provider, account_label, external_id, is_active, created_at)
                       VALUES (?, 'local_profile', ?, ?, 1, ?)""",
                    (target_user_id, local_row["name"], local_user_id, now),
                )
            return {"merged_sessions": merged_sessions}

    # ------------------------------------------------------------------ #
    # Liaison de comptes & Tokens (Kouman API / OpenRouter / Groq / Gemini) #
    # ------------------------------------------------------------------ #
    def link_provider_account(
        self,
        user_id: str,
        provider: str,
        account_label: str,
        token_value: str,
        external_id: str | None = None,
    ) -> dict[str, Any]:
        now = time.time()
        clean_provider = provider.strip().lower()
        clean_token = token_value.strip()
        tok_hash = hashlib.sha256(clean_token.encode("utf-8")).hexdigest() if clean_token else ""
        ext_id = external_id or (tok_hash[:16] if tok_hash else f"{clean_provider}_{int(now)}")

        with self._lock, self._connect() as conn:
            conn.execute(
                """INSERT INTO linked_accounts
                   (user_id, provider, account_label, external_id, token_value, token_hash, is_active, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, 1, ?)
                   ON CONFLICT(user_id, provider, external_id)
                   DO UPDATE SET account_label = excluded.account_label,
                                 token_value = excluded.token_value,
                                 token_hash = excluded.token_hash,
                                 is_active = 1""",
                (
                    user_id,
                    clean_provider,
                    account_label or clean_provider.upper(),
                    ext_id,
                    clean_token,
                    tok_hash,
                    now,
                ),
            )
            row = conn.execute(
                """SELECT id, user_id, provider, account_label, external_id, token_value, is_active, created_at
                   FROM linked_accounts
                   WHERE user_id = ? AND provider = ? AND external_id = ?""",
                (user_id, clean_provider, ext_id),
            ).fetchone()
            data = dict(row)
            data["token_preview"] = _mask_secret(data.pop("token_value", ""))
            return data

    def unlink_provider_account(self, user_id: str, account_id: int) -> bool:
        with self._lock, self._connect() as conn:
            cur = conn.execute(
                "DELETE FROM linked_accounts WHERE id = ? AND user_id = ?",
                (account_id, user_id),
            )
            return cur.rowcount > 0

    def list_linked_accounts(self, user_id: str) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """SELECT id, user_id, provider, account_label, external_id, token_value, is_active, created_at
                   FROM linked_accounts
                   WHERE user_id = ?
                   ORDER BY created_at DESC""",
                (user_id,),
            ).fetchall()
        result = []
        for r in rows:
            d = dict(r)
            d["token_preview"] = _mask_secret(d.pop("token_value", ""))
            result.append(d)
        return result

    def get_user_provider_keys(self, user_id: str) -> dict[str, str]:
        """Retourne les clés actives liées par l'utilisateur pour chaque fournisseur LLM."""
        if not user_id:
            return {}
        with self._connect() as conn:
            rows = conn.execute(
                """SELECT provider, token_value
                   FROM linked_accounts
                   WHERE user_id = ? AND is_active = 1 AND token_value != ''
                   ORDER BY created_at DESC""",
                (user_id,),
            ).fetchall()
        keys: dict[str, str] = {}
        for r in rows:
            prov = r["provider"]
            if prov not in keys and prov in {"openrouter", "groq", "gemini"}:
                keys[prov] = r["token_value"]
        return keys

    def lookup_user_by_api_key(self, raw_key: str) -> dict[str, Any] | None:
        if not raw_key:
            return None
        tok_hash = hashlib.sha256(raw_key.encode("utf-8")).hexdigest()
        with self._connect() as conn:
            row = conn.execute(
                """SELECT u.* FROM users u
                   JOIN linked_accounts la ON la.user_id = u.id
                   WHERE la.token_hash = ? AND la.provider = 'kouman_api' AND la.is_active = 1""",
                (tok_hash,),
            ).fetchone()
        return dict(row) if row else None

    # ------------------------------------------------------------------ #
    # Comptabilisation des Tokens                                        #
    # ------------------------------------------------------------------ #
    def record_token_usage(
        self,
        user_id: str,
        session_id: str,
        provider: str,
        model: str,
        prompt_tokens: int,
        completion_tokens: int,
        total_tokens: int,
        action: str = "chat",
    ) -> None:
        if not user_id:
            return
        now = time.time()
        total = max(0, int(total_tokens or (prompt_tokens + completion_tokens)))
        with self._lock, self._connect() as conn:
            conn.execute(
                """INSERT INTO token_usage_logs
                   (user_id, session_id, provider, model, prompt_tokens, completion_tokens, total_tokens, action, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    user_id,
                    session_id or "",
                    provider,
                    model or "",
                    max(0, int(prompt_tokens)),
                    max(0, int(completion_tokens)),
                    total,
                    action,
                    now,
                ),
            )
            conn.execute(
                """UPDATE users
                   SET tokens_used = tokens_used + ?,
                       token_balance = MAX(0, token_balance - ?)
                   WHERE id = ?""",
                (total, total, user_id),
            )

    def get_token_stats(self, user_id: str) -> dict[str, Any]:
        with self._connect() as conn:
            user = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
            logs = conn.execute(
                """SELECT provider, model, prompt_tokens, completion_tokens, total_tokens, action, created_at
                   FROM token_usage_logs
                   WHERE user_id = ?
                   ORDER BY created_at DESC LIMIT 25""",
                (user_id,),
            ).fetchall()
            by_provider = conn.execute(
                """SELECT provider, SUM(total_tokens) as total
                   FROM token_usage_logs
                   WHERE user_id = ?
                   GROUP BY provider""",
                (user_id,),
            ).fetchall()
        return {
            "token_balance": user["token_balance"] if user else 0,
            "tokens_used": user["tokens_used"] if user else 0,
            "by_provider": {r["provider"]: r["total"] for r in by_provider},
            "recent_logs": [dict(r) for r in logs],
        }

    # ------------------------------------------------------------------ #
    # Persistance des sessions & messages UI                             #
    # ------------------------------------------------------------------ #
    def list_user_sessions(self, user_id: str) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """SELECT session_id, title, lang, tgt_lang, messages_json, created_at, updated_at
                   FROM sessions
                   WHERE user_id = ?
                   ORDER BY updated_at DESC""",
                (user_id,),
            ).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            try:
                d["messages"] = json.loads(d.pop("messages_json") or "[]")
            except Exception:
                d["messages"] = []
            out.append(d)
        return out

    def save_ui_session(
        self,
        user_id: str,
        session_id: str,
        title: str,
        lang: str,
        tgt_lang: str | None,
        messages: list[dict[str, Any]],
    ) -> dict[str, Any]:
        now = time.time()
        composite_id = f"{user_id}:{session_id}"
        msg_json = json.dumps(messages, ensure_ascii=False)
        with self._lock, self._connect() as conn:
            existing = conn.execute(
                "SELECT id, created_at FROM sessions WHERE id = ?", (composite_id,)
            ).fetchone()
            if existing is None:
                conn.execute(
                    """INSERT INTO sessions
                       (id, user_id, session_id, title, lang, tgt_lang, history_fr_json, messages_json, created_at, updated_at)
                       VALUES (?, ?, ?, ?, ?, ?, '[]', ?, ?, ?)""",
                    (composite_id, user_id, session_id, title, lang, tgt_lang, msg_json, now, now),
                )
            else:
                conn.execute(
                    """UPDATE sessions
                       SET title = ?, lang = ?, tgt_lang = ?, messages_json = ?, updated_at = ?
                       WHERE id = ?""",
                    (title, lang, tgt_lang, msg_json, now, composite_id),
                )
        return {"session_id": session_id, "updated_at": now}

    def delete_user_session(self, user_id: str, session_id: str) -> bool:
        composite_id = f"{user_id}:{session_id}"
        with self._lock, self._connect() as conn:
            cur = conn.execute(
                "DELETE FROM sessions WHERE id = ? OR (user_id = ? AND session_id = ?)",
                (composite_id, user_id, session_id),
            )
            return cur.rowcount > 0

    # ------------------------------------------------------------------ #
    # Cache audio TTS (Mode Live ultra-rapide sur répétitions)           #
    # ------------------------------------------------------------------ #
    def get_tts_cache(self, cache_key: str) -> tuple[bytes, float, int] | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT wav_bytes, duration_s, sampling_rate FROM tts_cache WHERE cache_key = ?",
                (cache_key,),
            ).fetchone()
        if not row:
            return None
        return bytes(row["wav_bytes"]), float(row["duration_s"]), int(row["sampling_rate"])

    def set_tts_cache(
        self,
        cache_key: str,
        text: str,
        wav_bytes: bytes,
        duration_s: float,
        sampling_rate: int,
    ) -> None:
        now = time.time()
        with self._lock, self._connect() as conn:
            conn.execute(
                """INSERT OR REPLACE INTO tts_cache
                   (cache_key, text, wav_bytes, duration_s, sampling_rate, created_at)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (cache_key, text, wav_bytes, duration_s, sampling_rate, now),
            )

    # ------------------------------------------------------------------ #
    # Cache de traduction NLLB                                           #
    # ------------------------------------------------------------------ #
    def get_translation_cache(self, cache_key: str) -> str | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT translation FROM translation_cache WHERE cache_key = ?",
                (cache_key,),
            ).fetchone()
        return str(row["translation"]) if row else None

    def set_translation_cache(self, cache_key: str, src: str, tgt: str, translation: str) -> None:
        now = time.time()
        with self._lock, self._connect() as conn:
            conn.execute(
                """INSERT OR REPLACE INTO translation_cache
                   (cache_key, src, tgt, translation, created_at)
                   VALUES (?, ?, ?, ?, ?)""",
                (cache_key, src, tgt, translation, now),
            )

    # ------------------------------------------------------------------ #
    # Tickets Mode Agence Orange                                         #
    # ------------------------------------------------------------------ #
    def create_agency_ticket(
        self,
        user_id: str,
        session_id: str,
        category: str,
        summary_fr: str,
        status: str = "resolu",
        lang: str = "dyu",
    ) -> dict[str, Any]:
        now = time.time()
        with self._lock, self._connect() as conn:
            cur = conn.execute(
                """INSERT INTO agency_tickets
                   (user_id, session_id, category, summary_fr, status, lang, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (user_id or "anonyme", session_id or "", category or "general", summary_fr, status, lang, now),
            )
            ticket_id = cur.lastrowid
            row = conn.execute("SELECT * FROM agency_tickets WHERE id = ?", (ticket_id,)).fetchone()
        return dict(row)

    def list_agency_tickets(self, limit: int = 30) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM agency_tickets ORDER BY created_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [dict(r) for r in rows]
