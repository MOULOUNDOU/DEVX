"""Identités locales de DEVX. Aucune donnée d'authentification dans les projets."""

import hashlib
import hmac
import os
import re
import secrets
import sqlite3
import time
from contextlib import closing, contextmanager
from pathlib import Path
from uuid import uuid4

from pydantic import BaseModel, Field, field_validator


class Account(BaseModel):
    id: str = ""
    version: int = 0
    first: str = "Invité"
    last: str = ""
    email: str = ""
    school: str = ""
    track: str = ""
    level: str = ""
    avatar: str = Field(default="", repr=False)
    notify: bool = True
    resume: bool = True
    line_numbers: bool = True

    @property
    def name(self) -> str:
        return f"{self.first} {self.last}".strip()

    @property
    def initials(self) -> str:
        return (self.first[:1] + self.last[:1]).upper()

    @field_validator("first", "last", "track", "school", "level")
    @classmethod
    def short_text(cls, value: str) -> str:
        if len(value) > 100:
            raise ValueError("Champ trop long.")
        return value.strip()


class AccountError(ValueError):
    """Message pouvant être affiché sans exposer de données privées."""


class ConflictError(Exception):
    """Le contenu enregistré a changé depuis la lecture."""


@contextmanager
def connection():
    path = Path(os.getenv("DEVX_DB_PATH") or Path.home() / ".devx" / "devx.sqlite3")
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    with closing(sqlite3.connect(path, timeout=5)) as db, db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        db.execute("""CREATE TABLE IF NOT EXISTS accounts (
            id TEXT PRIMARY KEY, email TEXT UNIQUE NOT NULL, profile TEXT NOT NULL,
            salt BLOB NOT NULL, digest BLOB NOT NULL, recovery BLOB NOT NULL,
            version INTEGER NOT NULL DEFAULT 1, failures INTEGER NOT NULL DEFAULT 0,
            blocked_until INTEGER NOT NULL DEFAULT 0
        )""")
        db.execute("""CREATE TABLE IF NOT EXISTS projects (
            owner TEXT NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
            id TEXT NOT NULL, body TEXT NOT NULL, revision INTEGER NOT NULL DEFAULT 1,
            seen INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(owner, id)
        )""")
        yield db


def _email(value: str) -> str:
    email = value.strip().casefold()
    if len(email) > 254 or not re.fullmatch(
        r"[^@\s<>]+@[^@\s<>.]+(?:\.[^@\s<>.]+)+", email
    ):
        raise AccountError("Saisissez une adresse e-mail valide.")
    return email


def _password(value: str, salt: bytes) -> bytes:
    return hashlib.scrypt(
        value.encode(), salt=salt, n=2**15, r=8, p=3, maxmem=64 * 1024 * 1024, dklen=32
    )


def _credentials(password: str) -> tuple[bytes, bytes, str]:
    if not 10 <= len(password) <= 256 or not password.strip():
        raise AccountError("Utilisez un mot de passe de 10 à 256 caractères.")
    salt = secrets.token_bytes(16)
    return salt, _password(password, salt), secrets.token_urlsafe(18)


def _hash_code(code: str) -> bytes:
    return hashlib.sha256(code.strip().encode()).digest()


def _profile(account: Account) -> str:
    if not all((account.first.strip(), account.last.strip(), account.school.strip())):
        raise AccountError("Renseignez votre prénom, votre nom et votre établissement.")
    return account.model_dump_json(exclude={"id", "version", "email"})


def register(profile: Account, password: str) -> tuple[Account, str]:
    email = _email(profile.email)
    body = _profile(profile)
    salt, digest, code = _credentials(password)
    uid = uuid4().hex
    with connection() as db:
        try:
            db.execute(
                """INSERT INTO accounts (id, email, profile, salt, digest, recovery)
                          VALUES (?, ?, ?, ?, ?, ?)""",
                (uid, email, body, salt, digest, _hash_code(code)),
            )
        except sqlite3.IntegrityError as exc:
            raise AccountError(
                "Cette adresse est déjà utilisée. Connectez-vous ou récupérez votre compte."
            ) from exc
    return profile.model_copy(update={"id": uid, "email": email, "version": 1}), code


def authenticate(email: str, password: str) -> Account:
    email = _email(email)
    invalid = AccountError("Adresse e-mail ou mot de passe incorrect.")
    if not password or len(password) > 256:
        raise invalid
    with connection() as db:
        row = db.execute("SELECT * FROM accounts WHERE email=?", (email,)).fetchone()
        if row and row["blocked_until"] > time.time():
            raise AccountError("Trop de tentatives. Réessayez dans une minute.")
        digest = _password(password, row["salt"] if row else bytes(16))
        if row and hmac.compare_digest(digest, row["digest"]):
            db.execute(
                "UPDATE accounts SET failures=0, blocked_until=0 WHERE id=?",
                (row["id"],),
            )
            return Account.model_validate_json(row["profile"]).model_copy(
                update={"email": email, "version": row["version"], "id": row["id"]}
            )
        if row:
            db.execute(
                """UPDATE accounts SET failures=(failures+1)%5,
                          blocked_until=CASE WHEN failures>=4 THEN ? ELSE 0 END WHERE id=?""",
                (int(time.time()) + 60, row["id"]),
            )
    raise invalid


def is_current(account: Account) -> bool:
    with connection() as db:
        return (
            db.execute(
                "SELECT 1 FROM accounts WHERE id=? AND version=?",
                (account.id, account.version),
            ).fetchone()
            is not None
        )


def save_profile(account: Account) -> Account:
    email = _email(account.email)
    with connection() as db:
        try:
            result = db.execute(
                """UPDATE accounts SET email=?, profile=?
                                   WHERE id=? AND version=?""",
                (email, _profile(account), account.id, account.version),
            )
        except sqlite3.IntegrityError as exc:
            raise AccountError("Cette adresse est déjà utilisée.") from exc
        if not result.rowcount:
            raise AccountError("Session expirée. Reconnectez-vous.")
    return account.model_copy(update={"email": email})


def reset_password(email: str, code: str, password: str) -> str:
    """Le nouveau code remplace l'ancien dans la même transaction."""
    salt, digest, replacement = _credentials(password)
    with connection() as db:
        updated = db.execute(
            """UPDATE accounts SET salt=?, digest=?, recovery=?, version=version+1,
                                failures=0, blocked_until=0 WHERE email=? AND recovery=?""",
            (salt, digest, _hash_code(replacement), _email(email), _hash_code(code)),
        )
        if not updated.rowcount:
            raise AccountError("Adresse ou code de récupération incorrect.")
    return replacement


def change_password(account: Account, old: str, password: str) -> Account:
    identity = authenticate(account.email, old)
    if identity.id != account.id or identity.version != account.version:
        raise AccountError("Session expirée. Reconnectez-vous.")
    salt, digest, _ = _credentials(password)
    with connection() as db:
        updated = db.execute(
            """UPDATE accounts SET salt=?, digest=?, version=version+1
                                WHERE id=? AND version=?""",
            (salt, digest, account.id, account.version),
        )
        if not updated.rowcount:
            raise AccountError("Session expirée. Reconnectez-vous.")
    return account.model_copy(update={"version": account.version + 1})
