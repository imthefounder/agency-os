"""Configuration + provider auto-detection. Zero dependencies (stdlib only)."""
from __future__ import annotations

import json
import os
import pathlib

import threading as _threading

_WRITE_LOCK = _threading.RLock()

PROVIDER_PRESETS = {
    # name: (base_url, key_env, style)
    "openai": ("https://api.openai.com/v1", "OPENAI_API_KEY", "openai"),
    "anthropic": ("https://api.anthropic.com/v1", "ANTHROPIC_API_KEY", "anthropic"),
    "deepseek": ("https://api.deepseek.com/v1", "DEEPSEEK_API_KEY", "openai"),
    "nvidia": ("https://integrate.api.nvidia.com/v1", "NVIDIA_API_KEY", "openai"),
    "groq": ("https://api.groq.com/openai/v1", "GROQ_API_KEY", "openai"),
    "openrouter": ("https://openrouter.ai/api/v1", "OPENROUTER_API_KEY", "openai"),
    "cerebras": ("https://api.cerebras.ai/v1", "CEREBRAS_API_KEY", "openai"),
    "moonshot": ("https://api.moonshot.ai/v1", "KIMI_API_KEY", "openai"),
    "gemini": ("https://generativelanguage.googleapis.com/v1beta/openai", "GEMINI_API_KEY", "openai"),
    "ollama": ("http://127.0.0.1:11434/v1", None, "openai"),
    "custom": (None, "AGENCY_API_KEY", "openai"),
}

# Order matters: first provider with a key present wins.
DETECT_ORDER = [
    "anthropic", "openai", "openrouter", "deepseek", "nvidia",
    "groq", "cerebras", "moonshot", "gemini", "ollama",
]

DEFAULT_MODELS = {
    "openai": "gpt-4o-mini",
    "anthropic": "claude-sonnet-4-5",
    "deepseek": "deepseek-chat",
    "nvidia": "meta/llama-3.3-70b-instruct",
    "groq": "llama-3.3-70b-versatile",
    "openrouter": "anthropic/claude-sonnet-4.5",
    "cerebras": "llama-3.3-70b",
    "moonshot": "kimi-k2-0905-preview",
    "gemini": "gemini-2.5-flash",
    "ollama": "llama3.2",
    "custom": "local-model",
}

BUILTIN_DEFAULTS = {
    # a fresh clone is wide enough to be useful before she changes anything
    "max_parallel": 36,
    "throttle": {"enabled": True, "rate_per_sec": 6, "burst": 12,
                 "global_rate_per_sec": 24, "max_wait_s": 45},
}
CONFIG_NAME = "agency.json"


def _parse_env_file(path):
    """Tiny .env parser (no python-dotenv needed)."""
    out = {}
    try:
        raw = pathlib.Path(path).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return out
    for line in raw.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        if line.lower().startswith("export "):
            line = line[7:]
        key, _, val = line.partition("=")
        val = val.strip().strip('"').strip("'")
        out[key.strip()] = val
    return out


def mask_secret(value):
    """`sk-1234...cdef` - enough to tell two keys apart, useless to anyone else."""
    value = str(value or "")
    if not value:
        return ""
    if len(value) <= 10:
        return value[:2] + "*" * 4
    return value[:6] + "..." + value[-4:]

def _grant_rows(raw):
    """Folders a human granted, as [{"path", "mode"}]. Never raises: a malformed
    grant must not take the settings page down with it, or she loses the very
    screen she needs to see what went wrong."""
    try:
        from .tools import ToolBox
        grants = ToolBox.load_grants(raw)
    except Exception:                       # noqa: BLE001
        return []
    return [{"path": path, "mode": mode} for path, mode in sorted(grants.items())]


class Config:
    """Runtime configuration: file -> env -> defaults."""

    def __init__(self, root=None, data=None):
        self.root = pathlib.Path(root or pathlib.Path.cwd()).resolve()
        self._file = {}
        cfg_path = self.root / CONFIG_NAME
        if cfg_path.exists():
            try:
                self._file = json.loads(cfg_path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                self._file = {}
        self._env_file = _parse_env_file(self.root / ".env")
        self.data = dict(BUILTIN_DEFAULTS)
        self.data.update(self._file)
        if data:
            self.data.update(data)

    # --- primitives -------------------------------------------------
    def get(self, key, default=None):
        if key in self.data and self.data[key] not in (None, ""):
            return self.data[key]
        env = os.environ.get("AGENCY_" + key.upper())
        if env not in (None, ""):
            return env
        return default

    def key_source(self, name):
        """Where a key came from: the repo .env, the machine environment, or
        agency.json. A key you did not put in .env is then visible as such."""
        if os.environ.get(name):
            return "environment"
        if self._env_file.get(name):
            return ".env"
        return "agency.json"

    def env(self, name, default=None):
        """Secret lookup: real environment wins, then .env file."""
        val = os.environ.get(name)
        if val in (None, ""):
            val = self._env_file.get(name)
        return val if val not in (None, "") else default

    # --- settings: hers to set, ours never to print ------------------

    # The only names the dashboard may write. Anything else is refused outright.
    ENV_WRITABLE = (
        "DEEPSEEK_API_KEY", "OPENAI_API_KEY", "ANTHROPIC_API_KEY", "GEMINI_API_KEY",
        "CEREBRAS_API_KEY", "GROQ_API_KEY", "OPENROUTER_API_KEY", "MISTRAL_API_KEY",
        "TOGETHER_API_KEY", "XAI_API_KEY", "NVIDIA_API_KEY", "MOONSHOT_API_KEY",
        "PERPLEXITY_API_KEY", "AGENCY_API_KEY", "OLLAMA_HOST",
        "TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID", "SMTP_HOST", "SMTP_PORT",
        "SMTP_USER", "SMTP_PASS", "SMTP_FROM", "IMAP_HOST", "IMAP_PORT", "IMAP_USER",
        "IMAP_PASS", "SLACK_WEBHOOK_URL", "CALENDAR_FILE", "MAILBOX_FILE",
        # QuickBooks needs four values, not one key: the app pair, the company,
        # and the grant. kernel/quickbooks.py owns all four.
        "QB_CLIENT_ID", "QB_CLIENT_SECRET", "QB_REALM_ID", "QB_REFRESH_TOKEN",
    )

    def env_writable(self, name):
        """Whether a name may be written to .env.

        The fixed list covers the runtime's own settings. Tool keys are the
        catalogue's derived names, so a per-tool key box in the dashboard can
        only ever write that tool's variable, and nothing else.
        """
        if name in self.ENV_WRITABLE:
            return True
        try:
            from .services import env_names
            return name in env_names()
        except Exception:
            return False

    def env_path(self):
        return self.path(".env")

    def reload(self):
        """Re-read agency.json and .env from disk.

        The dashboard edits settings while the process is running, so a write
        has to be visible immediately, not on the next launch.
        """
        try:
            path = self.path(CONFIG_NAME)
            if path.exists():
                fresh = json.loads(path.read_text(encoding="utf-8"))
                if isinstance(fresh, dict):
                    self.data.update(fresh)
        except (OSError, ValueError):
            pass
        try:
            env = self.env_path()
            if env.exists():
                parsed = {}
                for line in env.read_text(encoding="utf-8", errors="replace").splitlines():
                    line = line.strip()
                    if not line or line.startswith("#"):
                        continue
                    if line.lower().startswith("export "):
                        line = line[7:].strip()
                    if "=" not in line:
                        continue
                    name, value = line.split("=", 1)
                    parsed[name.strip()] = value.strip().strip('"').strip("'")
                if parsed:
                    self._env_file.update(parsed)
        except OSError:
            pass
        return self

    def settings_snapshot(self):
        """Every writable setting, masked. Never a value, only presence."""
        rows = []
        for name in self.ENV_WRITABLE:
            value = self.env(name)
            rows.append({
                "name": name,
                "set": bool(value),
                "masked": mask_secret(value) if value else "",
                "source": self.key_source(name) if value else "",
                "secret": any(token in name for token in
                              ("KEY", "TOKEN", "PASS", "SECRET", "WEBHOOK")),
            })
        return {
            "settings": rows,
            "agency": {
                "max_parallel": self.get("max_parallel"),
                "provider": self.get("provider"),
                "model": self.get("model"),
                "http_logs": self.get("http_logs"),
                "retention": self.get("retention"),
                "throttle": self.get("throttle"),
                "profile_name": (self.get("profile_name") or ""),
                # The two consent decisions she made about reach. Read here so the
                # dashboard can show them; the dashboard can never write them -
                # only `megha.py access grant` does, which is the whole point.
                "allow_network": bool(self.get("allow_network", True)),
                "grants": _grant_rows(self.get("granted_roots")),
            },
        }

    def write_env(self, updates):
        """Write her keys into .env. Whitelisted names only; empty clears."""
        with _WRITE_LOCK:
            path = self.env_path()
            lines = []
            if path.exists():
                lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
            written, refused, cleared = [], [], []
            for raw_name, raw_value in (updates or {}).items():
                name = str(raw_name).strip().upper()
                if name != str(raw_name).strip() or not self.env_writable(name):
                    refused.append(str(raw_name))
                    continue
                value = str(raw_value or "").strip()
                hit = None
                for index, line in enumerate(lines):
                    stripped = line.strip()
                    if stripped.startswith("export "):
                        stripped = stripped[7:]
                    if stripped.split("=", 1)[0].strip() == name:
                        hit = index
                        break
                if value:
                    entry = "%s=%s" % (name, value)
                    if hit is None:
                        lines.append(entry)
                    else:
                        lines[hit] = entry
                    written.append(name)
                elif hit is not None:
                    # keep the comment, drop the secret
                    lines[hit] = "# %s=" % name
                    cleared.append(name)
            path.write_text("\n".join(lines).rstrip("\n") + "\n", encoding="utf-8",
                            newline="\n")
            self._env_file = _parse_env_file(path)    # takes effect without a restart
            return {"written": written, "cleared": cleared, "refused": refused,
                    "env_file": str(path)}

    def write_setting(self, key, value):
        """Top-level choices (max_parallel, model, ...) into agency.json."""
        with _WRITE_LOCK:
            path = self.path("agency.json")
            data = {}
            if path.exists():
                try:
                    data = json.loads(path.read_text(encoding="utf-8"))
                except (ValueError, OSError):
                    data = {}
            data[key] = value
            path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8",
                            newline="\n")
            self.data = data
            return {key: value}

    # --- paths ------------------------------------------------------
    def path(self, *parts):
        return self.root.joinpath(*parts)

    @property
    def agents_dir(self):
        return self.path("agents")

    @property
    def skills_dir(self):
        return self.path("skills")

    @property
    def profile_dir(self):
        return self.path("profile")

    @property
    def journal_dir(self):
        return self.path("journal")

    @property
    def outbox_dir(self):
        return self.path("outbox")

    @property
    def inbox_file(self):
        return self.path("inbox", "tasks.jsonl")

    # --- provider ---------------------------------------------------
    def offline_requested(self):
        val = str(self.get("offline", "")).lower()
        env = str(os.environ.get("AGENCY_OFFLINE", "")).lower()
        return val in ("1", "true", "yes", "on") or env in ("1", "true", "yes", "on")

    def detect_provider(self):
        """Return (provider, base_url, api_key, style, model) using first match."""
        if self.offline_requested():
            return ("offline", None, None, "offline", "agency-demo")
        explicit = self.get("provider")
        order = DETECT_ORDER
        if explicit:
            order = [explicit] + [p for p in DETECT_ORDER if p != explicit]
        for name in order:
            if name not in PROVIDER_PRESETS:
                continue
            base, key_env, style = PROVIDER_PRESETS[name]
            key = self.env(key_env) if key_env else None
            if name == "custom":
                base = self.get("base_url") or base
                key = self.env("AGENCY_API_KEY") or self.get("api_key")
            if name == "ollama":
                if self.get("provider") == "ollama" or self.get("use_local"):
                    return (name, base, key or "ollama", style,
                            self.get("model") or DEFAULT_MODELS[name])
                continue
            if key or (explicit == name and name == "custom"):
                model = self.get("model") or DEFAULT_MODELS.get(name, "gpt-4o-mini")
                return (name, base, key or "", style, model)
        # No credentials anywhere -> offline demo mode (never a crash).
        return ("offline", None, None, "offline", "agency-demo")

    def lanes(self):
        """Every provider this machine could actually use, in try order.

        One dead key must never stop the work, so the LLM keeps this list and
        walks it. Only lanes with a key present are returned.
        """
        out = []
        explicit = self.get("provider")
        order = ([explicit] if explicit else []) + [p for p in DETECT_ORDER
                                                    if p != explicit]
        seen = set()
        for name in order:
            if name in seen or name not in PROVIDER_PRESETS:
                continue
            seen.add(name)
            base, key_env, style = PROVIDER_PRESETS[name]
            if name == "custom":
                base = self.get("base_url") or base
                key = self.env("AGENCY_API_KEY") or self.get("api_key")
            elif name == "ollama":
                local = self.get("provider") == "ollama" or self.get("use_local")
                key = "ollama" if local else None
            else:
                key = self.env(key_env) if key_env else None
            if not key:
                continue
            out.append({"name": name, "base_url": base, "style": style,
                        "key": mask_secret(key), "key_env": key_env or "",
                        "key_present": True,
                        "key_source": self.key_source(key_env) if key_env
                        else "agency.json",
                        "model": self.get("model") or DEFAULT_MODELS.get(name, "")})
        return out

    def lane_secret(self, name):
        """The real key for one lane. Only the LLM asks, and the value never goes
        into a lane description, a log line or a journal row."""
        base, key_env, style = PROVIDER_PRESETS.get(name, (None, None, None))
        if name == "custom":
            return self.env("AGENCY_API_KEY") or self.get("api_key")
        if name == "ollama":
            local = self.get("provider") == "ollama" or self.get("use_local")
            return "ollama" if local else None
        return self.env(key_env) if key_env else None

    def describe(self):
        p, base, key, style, model = self.detect_provider()
        self.reload()
        return {
            "provider": p,
            "base_url": base,
            "model": model,
            "key_present": bool(key) and p != "offline",
            "style": style,
            "offline": p == "offline",
        }
