"""The host's settings (SPEC 5b): which brain the DM uses and how each provider is reached, and which voice engine
speaks. Kept in <data>/settings.json (git-ignored, owner-only permission); the data root is injected (tests:
tmp_path). Nothing is written until something changes.

    Settings(data_root, env=None, kokoro_ready=lambda: True)
    brain() -> provider id             provider(id) -> {"model", "address", "key", "typed"}
    voice() -> engine id               eleven() -> {"key", "model"}
    provider_ready(id), voice_ready(id) -> bool
    change({"brain": {"chosen"?, "provider"?: {"id", "model"?, "address"?, "key"?}},
            "voice": {"chosen"?, "key"?, "model"?}})    checked whole, then kept; SettingsError says why not

Defaults come from the environment: each provider's key (ZAI_API_KEY, ANTHROPIC_API_KEY, OPENAI_API_KEY,
GEMINI_API_KEY, ELEVENLABS_API_KEY), GLM's model (DM_MODEL), the voice (VOICE). A key typed here wins over the
environment's; an empty typed key goes back to it. VOICE=off and DM_BRAIN=<id> in the environment hold for that run
over the file (a playthrough never spends on the host's paid engine or brain); the host may still change them then.
The view never gets a key from here: only provider(id) and eleven() hold one, for the code that calls out.
"""

import copy
import json
import logging
import os
import threading
import urllib.parse
from collections.abc import Callable, Mapping
from pathlib import Path

from game.dm import providers

log = logging.getLogger("game.settings")

FILE = "settings.json"
BROKEN = "settings.json.broken"
ENGINES = {"kokoro": "Kokoro", "elevenlabs": "ElevenLabs", "off": "Off"}
ELEVEN_ENV = "ELEVENLABS_API_KEY"
ELEVEN_MODEL = "eleven_v4_turbo"  # the old game's model for every character: 0.5 credit a character

LONGEST = {"model": 200, "address": 500, "key": 500}


class SettingsError(ValueError):
    """Why a change of the settings does not hold, in words for the host."""


def empty() -> dict:
    return {"brain": {"chosen": None, "providers": {}}, "voice": {"chosen": None, "key": "", "model": ""}}


class Settings:
    def __init__(self, data_root, env: Mapping[str, str] | None = None, kokoro_ready: Callable[[], bool] | None = None):
        self.path = Path(data_root) / FILE
        self._env = os.environ if env is None else env
        self._kokoro_ready = kokoro_ready or (lambda: True)
        self._lock = threading.RLock()
        self._kept = self._load()
        self._run_voice = "off" if self._env.get("VOICE") == "off" else None
        brain = self._env.get("DM_BRAIN") or None
        self._run_brain = brain if brain in providers.PROVIDERS else None

    # ---- reads

    def brain(self) -> str:
        with self._lock:
            return self._run_brain or self._kept["brain"]["chosen"] or "glm"

    def provider(self, pid: str) -> dict:
        spec = providers.spec_of(pid)
        with self._lock:
            kept = self._kept["brain"]["providers"].get(pid, {})
            typed = kept.get("key", "")
            model = kept.get("model") or self._default_model(pid, spec)
            key = typed or (self._env.get(spec.env_key, "") if spec.env_key else "")
            return {"model": model, "address": kept.get("address", ""), "key": key, "typed": bool(typed)}

    def provider_ready(self, pid: str) -> bool:
        found = self.provider(pid)
        return providers.ready(pid, found["key"], found["model"], found["address"])

    def voice(self) -> str:
        with self._lock:
            return self._run_voice or self._kept["voice"]["chosen"] or self._default_voice()

    def eleven(self) -> dict:
        with self._lock:
            kept = self._kept["voice"]
            key = kept["key"] or self._env.get(ELEVEN_ENV, "")
            return {"key": key, "model": kept["model"] or ELEVEN_MODEL, "typed": bool(kept["key"])}

    def voice_ready(self, eid: str) -> bool:
        if eid == "elevenlabs":
            return bool(self.eleven()["key"])
        if eid == "kokoro":
            return bool(self._kokoro_ready())
        return eid in ENGINES

    # ---- the one write

    def change(self, change) -> None:
        """Apply a change from the settings page, whole or not at all (SettingsError says why not), and keep it."""
        with self._lock:
            before = self._kept
            after = checked(change, copy.deepcopy(before))
            self._kept = after
            try:
                self._refuse_unready(change)
            except SettingsError:
                self._kept = before
                raise
            self._clear_run_choices(change)
            self._save()

    def _refuse_unready(self, change: dict) -> None:
        brain = change.get("brain") or {}
        if "chosen" in brain and not self.provider_ready(brain["chosen"]):
            raise SettingsError(brain_unready(brain["chosen"]))
        voice = change.get("voice") or {}
        if "chosen" in voice and not self.voice_ready(voice["chosen"]):
            raise SettingsError(voice_unready(voice["chosen"]))

    def _clear_run_choices(self, change: dict) -> None:
        if "chosen" in (change.get("brain") or {}):
            self._run_brain = None
        if "chosen" in (change.get("voice") or {}):
            self._run_voice = None

    # ---- defaults

    def _default_model(self, pid: str, spec) -> str:
        if pid == "glm":
            return self._env.get("DM_MODEL") or spec.model
        return spec.model

    def _default_voice(self) -> str:
        voice = self._env.get("VOICE") or "kokoro"
        return voice if voice in ENGINES else "kokoro"

    # ---- the file

    def _load(self) -> dict:
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return empty()
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as broken:
            log.warning("the settings file %s cannot be read (%s): set aside, the defaults hold", self.path, broken)
            _set_aside(self.path)
            return empty()
        return from_file(raw)

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        part = self.path.with_name(FILE + ".part")
        fd = os.open(part, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        try:
            os.fchmod(fd, 0o600)
            os.write(fd, json.dumps(self._kept, indent=1, sort_keys=True).encode("utf-8"))
        finally:
            os.close(fd)
        os.replace(part, self.path)


def from_file(raw) -> dict:
    """What can be kept of a file written by any version: unknown ids and wrongly typed fields are dropped."""
    kept = empty()
    if not isinstance(raw, dict):
        return kept
    brain = raw.get("brain") if isinstance(raw.get("brain"), dict) else {}
    if brain.get("chosen") in providers.PROVIDERS:
        kept["brain"]["chosen"] = brain["chosen"]
    saved = brain.get("providers") if isinstance(brain.get("providers"), dict) else {}
    for pid, fields in saved.items():
        if pid in providers.PROVIDERS and isinstance(fields, dict):
            texts = {name: fields[name] for name in ("model", "address", "key") if isinstance(fields.get(name), str)}
            kept["brain"]["providers"][pid] = texts
    voice = raw.get("voice") if isinstance(raw.get("voice"), dict) else {}
    if voice.get("chosen") in ENGINES:
        kept["voice"]["chosen"] = voice["chosen"]
    for name in ("key", "model"):
        if isinstance(voice.get(name), str):
            kept["voice"][name] = voice[name]
    return kept


SHOWS = 4  # characters of a key shown at each end
LEAST = 12  # a shorter key shows none: four and four would give most of it away


def mask(key: str) -> str:
    """A key as the host's settings show it: its first four and last four characters ("sk-t…cdef"), so the host
    can tell which key is set; a short key shows only dots, no key nothing. The whole key never leaves the store."""
    if not key:
        return ""
    if len(key) < LEAST:
        return "••••"
    return f"{key[:SHOWS]}…{key[-SHOWS:]}"


def _set_aside(path: Path) -> None:
    try:
        os.replace(path, path.with_name(BROKEN))
    except OSError as error:
        log.warning("the broken settings file could not be set aside: %s", error)


def brain_unready(pid: str) -> str:
    name = providers.PROVIDERS[pid].name
    if pid == "custom":
        return f"{name} is not set up: it needs an address and a model."
    return f"{name} is not set up: no API key."


def voice_unready(eid: str) -> str:
    if eid == "kokoro":
        return "Kokoro is not set up: its files are not in data/kokoro."
    return f"{ENGINES[eid]} is not set up: no API key."


# ---- checking a change from the page


def checked(change, kept: dict) -> dict:
    """`kept` with the change applied, or SettingsError (nothing of a bad change is applied)."""
    _object(change, "Settings")
    _only(change, ("brain", "voice"), "")
    if "brain" in change:
        _check_brain(change["brain"], kept["brain"])
    if "voice" in change:
        _check_voice(change["voice"], kept["voice"])
    return kept


def _check_brain(brain, kept: dict) -> None:
    _object(brain, "brain")
    _only(brain, ("chosen", "provider"), "brain.")
    if "provider" in brain:
        _check_provider(brain["provider"], kept["providers"])
    if "chosen" in brain:
        kept["chosen"] = _provider_id(brain["chosen"])


def _check_provider(provider, kept: dict) -> None:
    _object(provider, "brain.provider")
    _only(provider, ("id", "model", "address", "key"), "brain.provider.")
    pid = _provider_id(provider.get("id"))
    fields = kept.setdefault(pid, {})
    if "address" in provider and pid != "custom":
        raise SettingsError("Only Custom has an address.")
    for name in ("model", "address", "key"):
        if name in provider:
            fields[name] = _text(provider[name], name)
    if fields.get("address") and not fields["address"].startswith(("http://", "https://")):
        raise SettingsError("The address must start with http:// or https://.")
    if "@" in urllib.parse.urlsplit(fields.get("address", "")).netloc:
        raise SettingsError("The address must not hold a user name or password: give the key in the key field.")


def _check_voice(voice, kept: dict) -> None:
    _object(voice, "voice")
    _only(voice, ("chosen", "key", "model"), "voice.")
    if "chosen" in voice:
        if voice["chosen"] not in ENGINES:
            raise SettingsError(f"No voice engine {voice['chosen']!r} ({', '.join(ENGINES)}).")
        kept["chosen"] = voice["chosen"]
    for name in ("key", "model"):
        if name in voice:
            kept[name] = _text(voice[name], name)


def _provider_id(pid) -> str:
    if pid not in providers.PROVIDERS:
        raise SettingsError(f"No brain provider {pid!r} ({', '.join(providers.PROVIDERS)}).")
    return pid


def _text(value, name: str) -> str:
    if not isinstance(value, str):
        raise SettingsError(f"The {name} must be text.")
    value = value.strip()
    if len(value) > LONGEST[name]:
        raise SettingsError(f"The {name} is too long ({LONGEST[name]} letters at most).")
    if any(ch.isspace() or not ch.isprintable() for ch in value) and name != "model":
        raise SettingsError(f"The {name} must be one word, with no spaces.")
    return value


def _object(value, what: str) -> None:
    if not isinstance(value, dict):
        raise SettingsError(f"{what} must be an object.")


def _only(value: dict, allowed: tuple[str, ...], prefix: str) -> None:
    for name in value:
        if name not in allowed:
            raise SettingsError(f"Unknown setting: {prefix}{name}.")
