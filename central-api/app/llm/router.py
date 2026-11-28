import json
import re
from typing import Any, Dict, List, Optional, Tuple
from openai import AsyncOpenAI
from sqlmodel import Session, select

from app.config import settings
from app.models import LLMProviderConfig, utcnow


PROVIDER_PRESETS: Dict[str, Dict[str, Any]] = {
    "openrouter": {
        "label": "OpenRouter",
        "base_url": "https://openrouter.ai/api/v1",
        "default_model": "meta-llama/llama-3.3-70b-instruct",
        "extra_headers": {
            "HTTP-Referer": "https://qostec.local",
            "X-Title": "QOS Tec NOC Postos",
        },
    },
    "nvidia": {
        "label": "NVIDIA NIM",
        "base_url": "https://integrate.api.nvidia.com/v1",
        "default_model": "meta/llama-3.1-70b-instruct",
        "extra_headers": {},
    },
    "opencode": {
        "label": "OpenCode (Zen / OpenAI-Compatible)",
        "base_url": "https://opencode.ai/zen/v1",
        "default_model": "claude-3-5-sonnet",
        "extra_headers": {},
    },
    "gemini": {
        "label": "Google Gemini (OpenAI-Compatible)",
        "base_url": "https://generativelanguage.googleapis.com/v1beta/openai/",
        "default_model": "gemini-2.5-flash",
        "extra_headers": {},
    },
    "openai": {
        "label": "OpenAI",
        "base_url": "https://api.openai.com/v1",
        "default_model": "gpt-4o-mini",
        "extra_headers": {},
    },
    "custom": {
        "label": "Custom OpenAI-Compatible (Ollama / Groq / vLLM)",
        "base_url": "http://localhost:11434/v1",
        "default_model": "llama3.1",
        "extra_headers": {},
    },
}


def resolve_base_url(provider_type: str, custom_url: str = "") -> str:
    if custom_url and custom_url.strip():
        return custom_url.strip()
    preset = PROVIDER_PRESETS.get(provider_type.lower(), PROVIDER_PRESETS["custom"])
    return preset["base_url"]


def extract_json_object(text: str) -> Dict[str, Any]:
    """Robustly parse JSON returned by diverse LLM models (including markdown code fences)."""
    cleaned = text.strip()
    fence_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", cleaned, re.DOTALL)
    if fence_match:
        cleaned = fence_match.group(1)
    else:
        brace_start = cleaned.find("{")
        brace_end = cleaned.rfind("}")
        if brace_start != -1 and brace_end != -1 and brace_end > brace_start:
            cleaned = cleaned[brace_start : brace_end + 1]
    return json.loads(cleaned)


class LLMRouter:
    """Multi-provider OpenAI-compatible router supporting OpenRouter, NVIDIA NIM, OpenCode, Gemini, OpenAI, and Custom endpoints."""

    async def _call_provider(
        self,
        provider_type: str,
        base_url: str,
        api_key: str,
        model_name: str,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.1,
    ) -> Dict[str, Any]:
        resolved_url = resolve_base_url(provider_type, base_url)
        preset = PROVIDER_PRESETS.get(provider_type.lower(), {})
        extra_headers = preset.get("extra_headers", {})

        client = AsyncOpenAI(
            api_key=api_key or "not-needed-for-local",
            base_url=resolved_url,
            default_headers=extra_headers if extra_headers else None,
            timeout=25.0,
            max_retries=1,
        )
        completion = await client.chat.completions.create(
            model=model_name,
            temperature=temperature,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        )
        content = completion.choices[0].message.content or "{}"
        return extract_json_object(content)

    def _get_candidate_configs(self, session: Optional[Session]) -> List[Tuple[str, str, str, str, float]]:
        candidates: List[Tuple[str, str, str, str, float]] = []
        if session is not None:
            configs = session.exec(
                select(LLMProviderConfig).where(LLMProviderConfig.enabled == True)  # noqa: E712
            ).all()
            primaries = [c for c in configs if c.is_primary and (c.api_key or c.provider_type == "custom")]
            fallbacks = [c for c in configs if c.is_fallback and not c.is_primary and (c.api_key or c.provider_type == "custom")]
            others = [
                c
                for c in configs
                if not c.is_primary and not c.is_fallback and (c.api_key or c.provider_type == "custom")
            ]
            for cfg in primaries + fallbacks + others:
                candidates.append(
                    (cfg.provider_type, cfg.base_url, cfg.api_key, cfg.model_name, cfg.temperature)
                )

        if settings.llm_api_key:
            candidates.append(
                (
                    settings.llm_provider,
                    settings.llm_base_url,
                    settings.llm_api_key,
                    settings.llm_model,
                    0.1,
                )
            )
        if settings.llm_fallback_provider and settings.llm_fallback_api_key:
            candidates.append(
                (
                    settings.llm_fallback_provider,
                    settings.llm_fallback_base_url,
                    settings.llm_fallback_api_key,
                    settings.llm_fallback_model,
                    0.1,
                )
            )
        return candidates

    async def complete_json(
        self,
        system_prompt: str,
        user_prompt: str,
        session: Optional[Session] = None,
    ) -> Tuple[Optional[Dict[str, Any]], str]:
        """Try primary and fallback LLM providers; return (parsed_json, provider_label) or (None, 'rule_based')."""
        candidates = self._get_candidate_configs(session)
        for provider_type, base_url, api_key, model_name, temp in candidates:
            if provider_type == "rule_based":
                continue
            try:
                parsed = await self._call_provider(
                    provider_type=provider_type,
                    base_url=base_url,
                    api_key=api_key,
                    model_name=model_name,
                    system_prompt=system_prompt,
                    user_prompt=user_prompt,
                    temperature=temp,
                )
                return parsed, f"{provider_type}:{model_name}"
            except Exception:
                continue
        return None, "rule_based"

    async def test_config(self, cfg: LLMProviderConfig, session: Optional[Session] = None) -> Tuple[bool, str]:
        if cfg.provider_type == "rule_based":
            msg = "Motor especialista determinístico ativo localmente (sem custo de API)."
            cfg.last_test_status = "OK"
            cfg.last_test_message = msg
            cfg.updated_at = utcnow()
            if session:
                session.add(cfg)
                session.commit()
            return True, msg

        if not cfg.api_key and cfg.provider_type != "custom":
            msg = "Informe a API Key para testar este provedor."
            cfg.last_test_status = "ERROR"
            cfg.last_test_message = msg
            cfg.updated_at = utcnow()
            if session:
                session.add(cfg)
                session.commit()
            return False, msg

        try:
            result = await self._call_provider(
                provider_type=cfg.provider_type,
                base_url=cfg.base_url,
                api_key=cfg.api_key,
                model_name=cfg.model_name,
                system_prompt="Responda estritamente em JSON puro.",
                user_prompt='Retorne {"status": "ok", "provider": "' + cfg.provider_type + '"}',
                temperature=0.0,
            )
            ok = str(result.get("status", "")).lower() == "ok" or bool(result)
            msg = f"Conexão validada com sucesso ({cfg.provider_type} / {cfg.model_name})."
            cfg.last_test_status = "OK" if ok else "ERROR"
            cfg.last_test_message = msg
        except Exception as exc:
            ok = False
            msg = f"Falha na conexão: {str(exc)[:220]}"
            cfg.last_test_status = "ERROR"
            cfg.last_test_message = msg

        cfg.updated_at = utcnow()
        if session:
            session.add(cfg)
            session.commit()
        return ok, msg


llm_router = LLMRouter()
