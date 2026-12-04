"""Gemini transport. Only validated, finite presentation choices leave this module."""
import asyncio
from dataclasses import dataclass, field
import json
import math
import os
import sys

import httpx

MODELS = ("gemini-3.1-flash-lite", "gemini-3.5-flash", "gemini-3.5-flash-lite")
STYLES = ("shift", "brief")
ORDERS = ("readings_first", "reports_first")
FALLBACK = {"style": "shift", "order": "readings_first"}


@dataclass(frozen=True)
class Settings:
    keys: tuple[str, ...] = field(repr=False)
    models: tuple[str, ...] = MODELS
    mode: str = "race"
    timeout: float = 10.0

    @classmethod
    def load(cls):
        raw = os.getenv("GEMINI_API_KEYS") or os.getenv("GEMINI_API_KEY", "")
        if not raw and sys.platform == "win32":
            try:
                import keyring
                raw = keyring.get_password("NeuraHack-WaterOps", "gemini-keys") or ""
            except Exception:
                raw = ""
        keys = tuple(dict.fromkeys(part.split()[-1] for part in raw.split(",") if part.strip()))
        models = tuple(dict.fromkeys(x.strip() for x in os.getenv("GEMINI_MODELS", ",".join(MODELS)).split(",") if x.strip()))
        mode = os.getenv("GEMINI_MODE", "race").strip().lower()
        if mode not in {"race", "single", "off"} or not models or not all(m in MODELS for m in models):
            raise ValueError("Invalid Gemini mode or model selection")
        raw_timeout = float(os.getenv("GEMINI_TIMEOUT_SECONDS", 10))
        if not math.isfinite(raw_timeout):
            raise ValueError("Invalid Gemini timeout")
        return cls(keys[:7], models, mode, min(30, max(1, raw_timeout)))

    def targets(self):
        if self.mode == "off":
            return []
        targets = [(k, m) for k in self.keys for m in self.models]
        return targets[:1] if self.mode == "single" else targets


async def generate(client, key, model, context):
    schema = {"type": "object", "properties": {
        "style": {"type": "string", "enum": list(STYLES)},
        "order": {"type": "string", "enum": list(ORDERS)}},
        "required": ["style", "order"], "additionalProperties": False}
    response = await client.post(
        f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
        headers={"x-goog-api-key": key}, json={
            "contents": [{"parts": [{"text": "Select a bilingual shift handoff layout. Prefer reports_first for report-driven callbacks, readings_first for telemetry. Choose brief for routine cases. Facts: " + json.dumps(context)}]}],
            "generationConfig": {"responseMimeType": "application/json", "responseJsonSchema": schema,
                                 "temperature": 0, "maxOutputTokens": 256}})
    response.raise_for_status()
    payload = response.json()
    candidate = payload["candidates"][0]
    if not isinstance(candidate, dict) or candidate.get("finishReason") != "STOP":
        raise ValueError("Incomplete response")
    parts = candidate["content"]["parts"]
    if not isinstance(parts, list):
        raise ValueError("Malformed response parts")
    return json.loads("".join(p.get("text", "") for p in parts if isinstance(p, dict) and not p.get("thought")))


async def choose_layout(context, settings=None, sender=generate):
    cfg = settings or Settings.load()
    targets = cfg.targets()
    fallback = {"layout": FALLBACK, "source": "template", "model": None, "attempts": len(targets)}
    if not targets:
        return fallback
    async with httpx.AsyncClient(timeout=cfg.timeout, follow_redirects=False) as client:
        async def attempt(key, model):
            try:
                result = await sender(client, key, model, context)
                if (isinstance(result, dict) and set(result) == {"style", "order"}
                        and result["style"] in STYLES and result["order"] in ORDERS):
                    return {"layout": result, "source": "gemini", "model": model, "attempts": len(targets)}
            except (httpx.HTTPError, KeyError, IndexError, ValueError, TypeError, AttributeError, asyncio.TimeoutError):
                pass
        tasks = [asyncio.create_task(attempt(key, model)) for key, model in targets]
        try:
            for done in asyncio.as_completed(tasks, timeout=cfg.timeout):
                result = await done
                if result:
                    return result
        except asyncio.TimeoutError:
            pass
        finally:
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
    return fallback
