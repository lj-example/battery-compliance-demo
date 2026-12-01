"""Runtime settings. Secrets come from the environment, never from the repo."""

from __future__ import annotations

import logging
import os
import secrets
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

log = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class Settings:
    data_dir: Path
    site_dir: Path
    admin_username: str
    admin_password: str
    session_secret: str
    public_base_url: str
    secure_cookies: bool

    @property
    def admin_configured(self) -> bool:
        return bool(self.admin_username) and bool(self.admin_password)

    @classmethod
    def from_env(cls) -> Settings:
        load_dotenv(ROOT / ".env")
        data_dir = _resolve_dir(os.environ.get("DATA_DIR", "data"), ROOT / "data")
        site_dir = _resolve_dir(os.environ.get("SITE_DIR", "site"), ROOT / "site")
        public_base = (
            os.environ.get("PUBLIC_BASE_URL", "").strip()
            or os.environ.get("RENDER_EXTERNAL_URL", "").strip()
            or "http://127.0.0.1:8000"
        ).rstrip("/")
        session_secret = os.environ.get("SESSION_SECRET", "").strip()
        if not session_secret:
            session_secret = secrets.token_hex(32)
            log.warning(
                "SESSION_SECRET is not set; using an ephemeral secret. "
                "Admin sessions reset when the process restarts."
            )
        return cls(
            data_dir=data_dir,
            site_dir=site_dir,
            admin_username=os.environ.get("ADMIN_USERNAME", "").strip(),
            admin_password=os.environ.get("ADMIN_PASSWORD", ""),
            session_secret=session_secret,
            public_base_url=public_base,
            secure_cookies=public_base.startswith("https://"),
        )


def _resolve_dir(raw: str, default: Path) -> Path:
    text = (raw or "").strip()
    if not text:
        return default.resolve()
    path = Path(text)
    if not path.is_absolute():
        path = ROOT / path
    return path.resolve()
