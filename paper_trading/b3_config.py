"""Backend-only settings. No secrets in repr, public status, CLI args or URLs."""
import os
import stat
from dataclasses import dataclass, field
from pathlib import Path
from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[1]

@dataclass(frozen=True)
class Settings:
    token: str = field(default='', repr=False)
    enabled: bool = False
    audit: bool = False
    error: str | None = None

def load_settings(root=ROOT, environ=None):
    env = os.environ if environ is None else environ
    path = Path(root) / '.env'
    values = {}
    if path.exists():
        # Fail closed rather than silently exposing a credential in a broad-mode file.
        if path.is_symlink() or stat.S_IMODE(path.stat().st_mode) != 0o600:
            return Settings(error='ENV_FILE_PERMISSIONS_REQUIRE_0600')
        values = dotenv_values(path, interpolate=False)
    def get(key, default=''):
        return env.get(key, values.get(key, default)) or default
    token = get('UPSTOX_ACCESS_TOKEN').strip()
    if any(c.isspace() for c in token):
        return Settings(error='INVALID_TOKEN_CONFIGURATION')
    mode = get('UPSTOX_DATA_MODE', 'live' if token else 'synthetic')
    return Settings(token=token, enabled=bool(token) and mode == 'live',
                    audit=get('UPSTOX_AUDIT_RECORDING') == '1' and get('UPSTOX_AUDIT_PERMISSION_CONFIRMED') == '1',
                    error=None if token else 'TOKEN_MISSING')

def silence_upstream_logs():
    # Protocol DEBUG logs include signed URLs and Authorization headers. Never
    # permit these third-party loggers to render upstream request data.
    import logging
    roots=('httpx', 'httpcore', 'websockets')
    names=set(roots)|{'websockets.client'}|{n for n in logging.Logger.manager.loggerDict if any(n.startswith(r+'.') for r in roots)}
    for name in names:
        logger = logging.getLogger(name)
        logger.disabled = True
        logger.setLevel(logging.CRITICAL+1)
        logger.propagate=False
        logger.handlers[:]=[logging.NullHandler()]
        logger.addFilter(lambda record: False)
