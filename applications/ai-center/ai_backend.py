"""AI Center — logique sans interface : client Ollama (API HTTP locale), fournisseurs cloud,
stockage des clés (Secret Service uniquement) et historique de discussion.

Règles :
- local par défaut ; toute requête cloud est explicitement marquée comme telle ;
- les clés d'API ne sont stockées QUE via `keyring` (Secret Service / KWallet). Si `keyring`
  n'est pas importable, on refuse de stocker et on l'explique ; jamais de fichier en clair ;
- aucune clé n'apparaît dans un message d'erreur, un journal ou l'historique.
"""
from __future__ import annotations

import json
import threading
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterator

OLLAMA_URL = "http://127.0.0.1:11434"
KEYRING_SERVICE = "org.sunflower.ai"


# ---------------------------------------------------------------------------------------------
# HTTP minimal (stdlib)
# ---------------------------------------------------------------------------------------------
class HttpError(Exception):
    pass


def _request(url: str, method: str = "GET", body: dict | None = None, headers: dict | None = None,
             timeout: float = 30.0):
    data = json.dumps(body).encode() if body is not None else None
    h = {"Content-Type": "application/json", "Accept": "application/json", "User-Agent": "SunflowerOS-AICenter"}
    h.update(headers or {})
    req = urllib.request.Request(url, data=data, method=method, headers=h)
    return urllib.request.urlopen(req, timeout=timeout)  # noqa: S310 (URL fixées par ce module)


def _json(url, method="GET", body=None, headers=None, timeout=30.0) -> dict:
    try:
        with _request(url, method, body, headers, timeout) as r:
            raw = r.read()
            return json.loads(raw) if raw.strip() else {}
    except urllib.error.HTTPError as e:
        detail = ""
        try:
            detail = e.read().decode(errors="replace")[:400]
        except OSError:
            pass
        finally:
            e.close()
        raise HttpError(f"HTTP {e.code} {detail}".strip()) from None
    except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as e:
        raise HttpError(str(getattr(e, "reason", e))) from None


def _ndjson(url, body, stop: threading.Event | None = None, timeout=600.0) -> Iterator[dict]:
    """Flux JSON ligne par ligne (format de streaming d'Ollama)."""
    try:
        with _request(url, "POST", body, timeout=timeout) as r:
            for line in r:
                if stop is not None and stop.is_set():
                    return
                line = line.strip()
                if line:
                    yield json.loads(line)
    except urllib.error.HTTPError as e:
        raise HttpError(f"HTTP {e.code} {e.read().decode(errors='replace')[:300]}") from None
    except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as e:
        raise HttpError(str(getattr(e, "reason", e))) from None


# ---------------------------------------------------------------------------------------------
# Ollama
# ---------------------------------------------------------------------------------------------
class Ollama:
    def __init__(self, base: str = OLLAMA_URL):
        self.base = base.rstrip("/")

    def version(self, timeout: float = 1.5) -> str | None:
        """Version si le service répond, None sinon (service arrêté ou absent)."""
        try:
            return _json(f"{self.base}/api/version", timeout=timeout).get("version", "?")
        except HttpError:
            return None

    def tags(self) -> list[dict]:
        d = _json(f"{self.base}/api/tags", timeout=5)
        return [{"name": m.get("name", ""), "size": int(m.get("size", 0) or 0),
                 "modified": m.get("modified_at", ""),
                 "family": (m.get("details") or {}).get("family", ""),
                 "params": (m.get("details") or {}).get("parameter_size", ""),
                 "quant": (m.get("details") or {}).get("quantization_level", "")}
                for m in d.get("models", [])]

    def pull(self, name: str, on_progress: Callable[[str, float], None], stop: threading.Event | None = None):
        """Télécharge un modèle ; on_progress(statut, fraction 0..1 ou -1 si inconnue)."""
        for ev in _ndjson(f"{self.base}/api/pull", {"model": name, "stream": True}, stop):
            if "error" in ev:
                raise HttpError(ev["error"])
            total, done = ev.get("total"), ev.get("completed")
            frac = (done / total) if total and done is not None else -1.0
            on_progress(ev.get("status", ""), frac)

    def delete(self, name: str) -> None:
        _json(f"{self.base}/api/delete", "DELETE", {"model": name}, timeout=30)

    def chat(self, model: str, messages: list[dict], on_chunk: Callable[[str], None],
             stop: threading.Event | None = None) -> str:
        out = []
        for ev in _ndjson(f"{self.base}/api/chat", {"model": model, "messages": messages, "stream": True}, stop):
            if "error" in ev:
                raise HttpError(ev["error"])
            piece = (ev.get("message") or {}).get("content", "")
            if piece:
                out.append(piece)
                on_chunk(piece)
            if ev.get("done"):
                break
        return "".join(out)


def human_size(n: int) -> str:
    return f"{n / 1e9:.1f} Go" if n >= 1e9 else f"{n / 1e6:.0f} Mo"


# ---------------------------------------------------------------------------------------------
# Fournisseurs cloud
# ---------------------------------------------------------------------------------------------
@dataclass(frozen=True)
class Provider:
    id: str
    name: str
    kind: str            # "openai" (compatible), "anthropic", "gemini"
    chat_url: str
    models_url: str
    model_hint: str
    console: str


PROVIDERS: dict[str, Provider] = {p.id: p for p in [
    Provider("openai", "OpenAI", "openai", "https://api.openai.com/v1/chat/completions",
             "https://api.openai.com/v1/models", "ex. gpt-4o-mini", "https://platform.openai.com/api-keys"),
    Provider("anthropic", "Anthropic", "anthropic", "https://api.anthropic.com/v1/messages",
             "https://api.anthropic.com/v1/models", "ex. claude-…", "https://console.anthropic.com/"),
    Provider("gemini", "Google Gemini", "gemini", "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
             "https://generativelanguage.googleapis.com/v1beta/models", "ex. gemini-…", "https://aistudio.google.com/apikey"),
    Provider("mistral", "Mistral AI", "openai", "https://api.mistral.ai/v1/chat/completions",
             "https://api.mistral.ai/v1/models", "ex. mistral-small-latest", "https://console.mistral.ai/"),
    Provider("openrouter", "OpenRouter", "openai", "https://openrouter.ai/api/v1/chat/completions",
             "https://openrouter.ai/api/v1/models", "ex. fournisseur/modèle", "https://openrouter.ai/keys"),
]}


def _auth_headers(p: Provider, key: str) -> dict:
    if p.kind == "anthropic":
        return {"x-api-key": key, "anthropic-version": "2023-06-01"}
    if p.kind == "gemini":
        return {"x-goog-api-key": key}          # en-tête, jamais dans l'URL (pas de fuite dans les journaux)
    return {"Authorization": f"Bearer {key}"}


def scrub(text: str, secret: str | None) -> str:
    return text.replace(secret, "<clé masquée>") if secret else text


def build_cloud_request(p: Provider, model: str, messages: list[dict]) -> tuple[str, dict]:
    msgs = [m for m in messages if m["role"] in ("user", "assistant", "system")]
    if p.kind == "anthropic":
        system = "\n".join(m["content"] for m in msgs if m["role"] == "system")
        body = {"model": model, "max_tokens": 1024,
                "messages": [{"role": m["role"], "content": m["content"]} for m in msgs if m["role"] != "system"]}
        if system:
            body["system"] = system
        return p.chat_url, body
    if p.kind == "gemini":
        body = {"contents": [{"role": "model" if m["role"] == "assistant" else "user", "parts": [{"text": m["content"]}]}
                             for m in msgs if m["role"] != "system"]}
        return p.chat_url.format(model=model), body
    return p.chat_url, {"model": model, "messages": [{"role": m["role"], "content": m["content"]} for m in msgs]}


def parse_cloud_reply(p: Provider, d: dict) -> str:
    if p.kind == "anthropic":
        return "".join(b.get("text", "") for b in d.get("content", []) if b.get("type") == "text")
    if p.kind == "gemini":
        cands = d.get("candidates") or [{}]
        return "".join(part.get("text", "") for part in (cands[0].get("content") or {}).get("parts", []))
    return ((d.get("choices") or [{}])[0].get("message") or {}).get("content", "") or ""


def cloud_chat(provider_id: str, model: str, messages: list[dict], key: str) -> str:
    p = PROVIDERS[provider_id]
    url, body = build_cloud_request(p, model, messages)
    try:
        return parse_cloud_reply(p, _json(url, "POST", body, _auth_headers(p, key), timeout=120))
    except HttpError as e:
        raise HttpError(scrub(str(e), key)) from None


def cloud_models(provider_id: str, key: str) -> list[str]:
    p = PROVIDERS[provider_id]
    try:
        d = _json(p.models_url, headers=_auth_headers(p, key), timeout=30)
    except HttpError as e:
        raise HttpError(scrub(str(e), key)) from None
    if p.kind == "gemini":
        return sorted(m.get("name", "").removeprefix("models/") for m in d.get("models", []) if m.get("name"))
    return sorted(m.get("id", "") for m in d.get("data", []) if m.get("id"))


# ---------------------------------------------------------------------------------------------
# Secrets : Secret Service via keyring, sinon refus explicite
# ---------------------------------------------------------------------------------------------
class SecretStore:
    def __init__(self, backend=None):
        self._kr = backend
        self.reason = ""
        if backend is None:
            try:
                import keyring  # type: ignore
                import keyring.backends.fail  # type: ignore
                kr = keyring.get_keyring()
                if isinstance(kr, keyring.backends.fail.Keyring):
                    self.reason = "no_backend"
                else:
                    self._kr = keyring
            except ImportError:
                self.reason = "no_module"
            except Exception:  # backend cassé : on refuse plutôt que de dégrader en clair
                self.reason = "no_backend"

    @property
    def available(self) -> bool:
        return self._kr is not None

    def get(self, provider_id: str) -> str | None:
        if not self._kr:
            return None
        try:
            return self._kr.get_password(KEYRING_SERVICE, provider_id)
        except Exception:
            return None

    def set(self, provider_id: str, key: str) -> None:
        if not self._kr:
            raise RuntimeError("keyring indisponible : stockage refusé")
        self._kr.set_password(KEYRING_SERVICE, provider_id, key)

    def delete(self, provider_id: str) -> None:
        if not self._kr:
            return
        try:
            self._kr.delete_password(KEYRING_SERVICE, provider_id)
        except Exception:
            pass


# ---------------------------------------------------------------------------------------------
# Historique (contenu des messages uniquement ; jamais de clé)
# ---------------------------------------------------------------------------------------------
class History:
    def __init__(self, path: Path | None):
        self.path = path
        self.messages: list[dict] = []
        if path and path.exists():
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                self.messages = [m for m in data if isinstance(m, dict) and "role" in m and "content" in m]
            except (OSError, ValueError):
                self.messages = []

    def add(self, role: str, content: str, origin: str, model: str) -> dict:
        m = {"role": role, "content": content, "origin": origin, "model": model}
        self.messages.append(m)
        return m

    def save(self) -> None:
        if not self.path:
            return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.messages, ensure_ascii=False, indent=1), encoding="utf-8")
        tmp.chmod(0o600)
        tmp.replace(self.path)

    def clear(self) -> None:
        self.messages = []
        if self.path and self.path.exists():
            self.path.unlink()

    def for_model(self, origin: str, model: str) -> list[dict]:
        """Contexte envoyé au modèle : uniquement les échanges faits AVEC ce modèle et cette origine.
        Une conversation locale n'est donc jamais transmise à un fournisseur cloud."""
        return [{"role": m["role"], "content": m["content"]} for m in self.messages
                if m["role"] in ("user", "assistant") and m.get("origin") == origin and m.get("model") == model]
