"""Clients LLM interchangeables. Le LLM ne voit que du FRANÇAIS.

Supporte :
- Comptabilisation exacte des tokens (prompt / completion / total)
- Liaison par compte utilisateur : si l'utilisateur a lié sa propre clé API
  (OpenRouter, Groq, Gemini), celle-ci est utilisée en priorité avant la cascade serveur.
"""

from __future__ import annotations

import logging
import re
from abc import ABC, abstractmethod

from app.core.config import Settings

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
log = logging.getLogger("kouma")


class LLMUnavailable(Exception):
    """Le LLM n'a pas pu répondre (panne, quota, réseau...). Traduite en HTTP 503 par l'API."""


def _estimate_usage(
    provider: str, model: str, history_fr: list[dict], system_prompt: str, reply_text: str
) -> dict:
    in_chars = len(system_prompt) + sum(len(t.get("content", "")) for t in history_fr)
    out_chars = len(reply_text or "")
    p_tok = max(1, in_chars // 4)
    c_tok = max(1, out_chars // 4)
    return {
        "provider": provider,
        "model": model,
        "prompt_tokens": p_tok,
        "completion_tokens": c_tok,
        "total_tokens": p_tok + c_tok,
    }


class LLMClient(ABC):
    name: str = "abstract"

    @abstractmethod
    def reply(self, history_fr: list[dict], system_prompt: str) -> str:
        """history_fr : [{"role": "user"|"assistant", "content": "..."}], dernier = user."""

    def reply_with_usage(
        self,
        history_fr: list[dict],
        system_prompt: str,
        api_keys: dict[str, str] | None = None,
    ) -> tuple[str, dict]:
        text = self.reply(history_fr, system_prompt)
        return text, _estimate_usage(
            self.name, getattr(self, "model", self.name), history_fr, system_prompt, text
        )


class StubLLM(LLMClient):
    name = "stub"

    def reply(self, history_fr: list[dict], system_prompt: str) -> str:
        last = history_fr[-1]["content"] if history_fr else ""
        return f"Réponse de test. Vous avez dit : {last}"


class GeminiLLM(LLMClient):
    name = "gemini"

    def __init__(self, settings: Settings, api_key_override: str | None = None) -> None:
        key = api_key_override or settings.gemini_api_key
        if not key:
            raise RuntimeError("GEMINI_API_KEY absente : impossible d'utiliser KOUMA_LLM=gemini.")
        from google import genai
        from google.genai import types

        self._types = types
        self.client = genai.Client(api_key=key)
        self.model = settings.gemini_model
        self.settings = settings

    def reply(self, history_fr: list[dict], system_prompt: str) -> str:
        text, _ = self.reply_with_usage(history_fr, system_prompt)
        return text

    def reply_with_usage(
        self,
        history_fr: list[dict],
        system_prompt: str,
        api_keys: dict[str, str] | None = None,
    ) -> tuple[str, dict]:
        if api_keys and api_keys.get("gemini"):
            custom = GeminiLLM(self.settings, api_key_override=api_keys["gemini"])
            return custom.reply_with_usage(history_fr, system_prompt, api_keys=None)

        types = self._types
        contents = [
            types.Content(
                role="model" if turn["role"] == "assistant" else "user",
                parts=[types.Part(text=turn["content"])],
            )
            for turn in history_fr
        ]
        try:
            response = self.client.models.generate_content(
                model=self.model,
                contents=contents,
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt, temperature=0.3, max_output_tokens=512
                ),
            )
        except Exception as exc:
            raise LLMUnavailable(f"Gemini indisponible : {exc}") from exc

        try:
            text = response.text
        except Exception:
            text = None

        if not text:
            try:
                text = response.candidates[0].content.parts[0].text
            except Exception:
                text = None

        if not text:
            finish_reason = "inconnu"
            try:
                finish_reason = str(response.candidates[0].finish_reason)
            except Exception:
                pass
            raise LLMUnavailable(
                f"Gemini a retourné une réponse vide (finish_reason={finish_reason}). "
                "Essayez de reformuler votre message."
            )

        clean = text.strip()
        meta = getattr(response, "usage_metadata", None)
        if meta is not None:
            p_tok = int(getattr(meta, "prompt_token_count", 0) or 0)
            c_tok = int(getattr(meta, "candidates_token_count", 0) or 0)
            t_tok = int(getattr(meta, "total_token_count", 0) or (p_tok + c_tok))
            usage = {
                "provider": "gemini",
                "model": self.model,
                "prompt_tokens": p_tok,
                "completion_tokens": c_tok,
                "total_tokens": t_tok,
            }
        else:
            usage = _estimate_usage("gemini", self.model, history_fr, system_prompt, clean)
        return clean, usage


class OpenRouterLLM(LLMClient):
    name = "openrouter"

    def __init__(self, settings: Settings, api_key_override: str | None = None) -> None:
        key = api_key_override or settings.openrouter_api_key
        if not key:
            raise RuntimeError(
                "OPENROUTER_API_KEY absente : impossible d'utiliser KOUMA_LLM=openrouter."
            )

        from openai import OpenAI

        self.client = OpenAI(
            api_key=key,
            base_url=OPENROUTER_BASE_URL,
            timeout=settings.llm_timeout_seconds,
            max_retries=0,
        )
        self.model = settings.openrouter_model
        self.max_tokens = settings.llm_max_tokens
        self.settings = settings

    def reply(self, history_fr: list[dict], system_prompt: str) -> str:
        text, _ = self.reply_with_usage(history_fr, system_prompt)
        return text

    def reply_with_usage(
        self,
        history_fr: list[dict],
        system_prompt: str,
        api_keys: dict[str, str] | None = None,
    ) -> tuple[str, dict]:
        if api_keys and api_keys.get("openrouter"):
            custom = OpenRouterLLM(self.settings, api_key_override=api_keys["openrouter"])
            return custom.reply_with_usage(history_fr, system_prompt, api_keys=None)

        messages = [{"role": "system", "content": system_prompt}]
        messages.extend(
            {"role": turn["role"], "content": turn["content"]} for turn in history_fr
        )
        kwargs = {
            "model": self.model,
            "messages": messages,
            "max_tokens": self.max_tokens,
        }

        def create_completion(payload: dict) -> object:
            try:
                return self.client.chat.completions.create(**payload)
            except Exception as exc:
                if "max_completion_tokens" not in str(exc):
                    raise
                compatible = dict(payload)
                token_limit = compatible.pop("max_tokens", self.max_tokens)
                compatible["max_completion_tokens"] = token_limit
                return self.client.chat.completions.create(**compatible)

        try:
            response = create_completion(kwargs)
        except Exception as exc:
            err_str = str(exc)
            affordable_match = re.search(r"can only afford\s+(\d+)", err_str, re.IGNORECASE)
            affordable_tokens = int(affordable_match.group(1)) if affordable_match else 0
            lower_err = err_str.lower()
            credit_limited = (
                "openrouter_credits" in lower_err
                or "available credits" in lower_err
                or "weight_exceeds_budget" in lower_err
            )
            if affordable_tokens:
                retry_limit = (
                    min(self.max_tokens - 1, affordable_tokens - 80)
                    if affordable_tokens < self.max_tokens
                    else 0
                )
            elif credit_limited and self.max_tokens > 250:
                retry_limit = 250
            else:
                retry_limit = 0
            if 128 <= retry_limit < self.max_tokens:
                # OpenRouter estime le coût avec le plafond demandé. Réessayer sous le
                # budget disponible évite de basculer inutilement vers un autre fournisseur.
                retry_kwargs = dict(kwargs)
                retry_kwargs["max_tokens"] = retry_limit
                log.warning(
                    "OpenRouter réduit max_tokens après une limite de crédits",
                    extra={"fields": {"requested": self.max_tokens, "retry": retry_limit}},
                )
                try:
                    response = create_completion(retry_kwargs)
                except Exception as retry_exc:
                    raise LLMUnavailable(f"OpenRouter indisponible : {retry_exc}") from retry_exc
            else:
                raise LLMUnavailable(f"OpenRouter indisponible : {exc}") from exc

        content = response.choices[0].message.content
        if not content:
            raise LLMUnavailable("OpenRouter a retourné une réponse vide.")

        clean = content.strip()
        resp_usage = getattr(response, "usage", None)
        if resp_usage is not None:
            p_tok = int(getattr(resp_usage, "prompt_tokens", 0) or 0)
            c_tok = int(getattr(resp_usage, "completion_tokens", 0) or 0)
            t_tok = int(getattr(resp_usage, "total_tokens", 0) or (p_tok + c_tok))
            usage = {
                "provider": "openrouter",
                "model": self.model,
                "prompt_tokens": p_tok,
                "completion_tokens": c_tok,
                "total_tokens": t_tok,
            }
        else:
            usage = _estimate_usage("openrouter", self.model, history_fr, system_prompt, clean)
        return clean, usage


class GroqLLM(LLMClient):
    name = "groq"

    def __init__(self, settings: Settings, api_key_override: str | None = None) -> None:
        key = api_key_override or settings.groq_api_key
        if not key:
            raise RuntimeError("GROQ_API_KEY absente : impossible d'utiliser Groq.")
        from openai import OpenAI

        self.client = OpenAI(
            api_key=key,
            base_url="https://api.groq.com/openai/v1",
            timeout=settings.llm_timeout_seconds,
            max_retries=1,
        )
        self.model = settings.groq_model
        self.max_tokens = min(settings.llm_max_tokens, 500)
        self.settings = settings

    def reply(self, history_fr: list[dict], system_prompt: str) -> str:
        text, _ = self.reply_with_usage(history_fr, system_prompt)
        return text

    def reply_with_usage(
        self,
        history_fr: list[dict],
        system_prompt: str,
        api_keys: dict[str, str] | None = None,
    ) -> tuple[str, dict]:
        if api_keys and api_keys.get("groq"):
            custom = GroqLLM(self.settings, api_key_override=api_keys["groq"])
            return custom.reply_with_usage(history_fr, system_prompt, api_keys=None)

        messages = [{"role": "system", "content": system_prompt}]
        messages.extend(
            {"role": turn["role"], "content": turn["content"]} for turn in history_fr
        )
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                max_tokens=self.max_tokens,
            )
        except Exception as exc:
            raise LLMUnavailable(f"Groq indisponible : {exc}") from exc

        content = response.choices[0].message.content
        if not content:
            raise LLMUnavailable("Groq a retourné une réponse vide.")

        clean = content.strip()
        resp_usage = getattr(response, "usage", None)
        if resp_usage is not None:
            p_tok = int(getattr(resp_usage, "prompt_tokens", 0) or 0)
            c_tok = int(getattr(resp_usage, "completion_tokens", 0) or 0)
            t_tok = int(getattr(resp_usage, "total_tokens", 0) or (p_tok + c_tok))
            usage = {
                "provider": "groq",
                "model": self.model,
                "prompt_tokens": p_tok,
                "completion_tokens": c_tok,
                "total_tokens": t_tok,
            }
        else:
            usage = _estimate_usage("groq", self.model, history_fr, system_prompt, clean)
        return clean, usage


class FallbackChainLLM(LLMClient):
    """Enchaîne plusieurs fournisseurs LLM avec bascule automatique transparente."""

    name = "cascade"

    def __init__(self, clients: list[LLMClient], settings: Settings | None = None) -> None:
        if not clients:
            raise ValueError("Au moins un client LLM est requis pour la chaîne de bascule.")
        self.clients = clients
        self.active_client = clients[0]
        self.settings = settings

    @property
    def model(self) -> str:
        return getattr(self.active_client, "model", self.active_client.name)

    def reply(self, history_fr: list[dict], system_prompt: str) -> str:
        text, _ = self.reply_with_usage(history_fr, system_prompt)
        return text

    def reply_with_usage(
        self,
        history_fr: list[dict],
        system_prompt: str,
        api_keys: dict[str, str] | None = None,
    ) -> tuple[str, dict]:
        errors = []
        # Si l'utilisateur a lié sa propre clé, prioriser les fournisseurs liés
        ordered = list(self.clients)
        if api_keys:
            prioritized = [c for c in ordered if c.name in api_keys]
            others = [c for c in ordered if c.name not in api_keys]
            ordered = prioritized + others

        for idx, client in enumerate(ordered):
            try:
                user_key_dict = (
                    {client.name: api_keys[client.name]}
                    if api_keys and client.name in api_keys
                    else None
                )
                res, usage = client.reply_with_usage(
                    history_fr, system_prompt, api_keys=user_key_dict
                )
                if res:
                    self.active_client = client
                    if idx > 0:
                        log.info(
                            "Bascule automatique réussie sur le LLM de secours : %s (%s)",
                            client.name,
                            getattr(client, "model", ""),
                        )
                    return res, usage
            except Exception as exc:
                err_msg = f"{client.name} ({getattr(client, 'model', '')}): {exc}"
                log.warning("Échec LLM %s -> Bascule sur le modèle de secours...", err_msg)
                errors.append(err_msg)
                continue

        raise LLMUnavailable(f"Tous les fournisseurs LLM ont échoué : {' | '.join(errors)}")


class LocalOpenAILLM(LLMClient):
    """Client pour serveur local compatible OpenAI (mlx_lm.server, vLLM, Ollama)."""

    name = "mlx-local"

    def __init__(self, settings: Settings) -> None:
        from openai import OpenAI

        if not settings.local_llm_url:
            raise RuntimeError("KOUMA_LOCAL_LLM_URL manquante pour KOUMA_LLM=mlx/local.")
        self.model = settings.local_llm_model
        self.max_tokens = settings.llm_max_tokens
        self.client = OpenAI(
            base_url=settings.local_llm_url.rstrip("/"),
            api_key="mlx-local",
            timeout=settings.llm_timeout_seconds,
        )

    def reply(self, history_fr: list[dict], system_prompt: str) -> str:
        text, _ = self.reply_with_usage(history_fr, system_prompt)
        return text

    def reply_with_usage(
        self,
        history_fr: list[dict],
        system_prompt: str,
        api_keys: dict[str, str] | None = None,
    ) -> tuple[str, dict]:
        messages = [{"role": "system", "content": system_prompt}]
        messages.extend(
            {"role": turn["role"], "content": turn["content"]} for turn in history_fr
        )
        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            max_tokens=self.max_tokens,
        )
        if not response.choices:
            raise RuntimeError("Réponse vide du serveur MLX/local.")
        text = (response.choices[0].message.content or "").strip()
        if not text:
            raise RuntimeError("Texte vide du serveur MLX/local.")
        usage = {
            "prompt_tokens": getattr(response.usage, "prompt_tokens", 0) or 0,
            "completion_tokens": getattr(response.usage, "completion_tokens", 0) or 0,
            "total_tokens": getattr(response.usage, "total_tokens", 0) or 0,
        }
        return text, usage


def build_llm(settings: Settings) -> LLMClient:
    if settings.llm_backend == "stub":
        return StubLLM()

    available_clients: dict[str, LLMClient] = {}

    if settings.local_llm_url:
        try:
            local_client = LocalOpenAILLM(settings)
            available_clients["local"] = local_client
            available_clients["mlx"] = local_client
        except Exception:
            pass

    if settings.openrouter_api_key:
        try:
            available_clients["openrouter"] = OpenRouterLLM(settings)
        except Exception:
            pass

    if settings.groq_api_key:
        try:
            available_clients["groq"] = GroqLLM(settings)
        except Exception:
            pass

    if settings.gemini_api_key:
        try:
            available_clients["gemini"] = GeminiLLM(settings)
        except Exception:
            pass

    if not available_clients:
        return StubLLM()

    primary = settings.llm_backend
    ordered_clients = []
    if primary in available_clients:
        ordered_clients.append(available_clients[primary])

    for _, cl in available_clients.items():
        if cl not in ordered_clients:
            ordered_clients.append(cl)

    if len(ordered_clients) == 1:
        return ordered_clients[0]

    return FallbackChainLLM(ordered_clients, settings=settings)
