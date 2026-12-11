from __future__ import annotations

import json
import logging
import os
from dataclasses import dataclass
from pathlib import Path

from .defaults import Defaults
from .environment import EnvironmentVariable

logger = logging.getLogger(__name__)


def resolve_litellm_base_url() -> str:
    raw = (
        os.environ.get(EnvironmentVariable.LITELLM_BASE_URL.value)
        or os.environ.get(EnvironmentVariable.LITELLM_URL.value)
        or os.environ.get("LITELLM_API_URL")
        or Defaults.LITELLM_BASE_URL
    )
    url = raw.strip().rstrip("/")
    if not url.endswith("/v1"):
        url = f"{url}/v1"
    return url


def resolve_litellm_key(repo_root: Path | None = None) -> str | None:
    # 1. Environment variables
    for env_var in (
        EnvironmentVariable.LITELLM_API_KEY.value,
        EnvironmentVariable.LITE_LLM_KEY.value,
    ):
        val = os.environ.get(env_var)
        if val and val.strip():
            return val.strip()

    # 2. Candidate .env files
    candidates: list[Path] = []
    if repo_root:
        candidates.append(repo_root / ".env")
    candidates.append(Path.cwd() / ".env")
    candidates.append(Path.home() / ".config" / "opencode" / ".env")
    candidates.append(Path.home() / ".env")

    for path in candidates:
        if not path.is_file():
            continue
        try:
            for line in path.read_text(encoding="utf-8").splitlines():
                stripped = line.strip()
                if not stripped or stripped.startswith("#") or "=" not in stripped:
                    continue
                k, v = stripped.split("=", 1)
                k = k.strip()
                v = v.strip().strip("'\"")
                if k in ("LITE_LLM_KEY", "LITELLM_API_KEY") and v:
                    return v
        except OSError:
            continue

    # 3. ~/.config/opencode/ config files
    for config_name in ("opencode.json", "opencode.jsonc"):
        cfg_path = Path.home() / ".config" / "opencode" / config_name
        if not cfg_path.is_file():
            continue
        try:
            content = cfg_path.read_text(encoding="utf-8")
            cleaned_lines = [
                line for line in content.splitlines() if not line.strip().startswith("//")
            ]
            data = json.loads("\n".join(cleaned_lines))
            provider_cfg = data.get("provider", {}).get("litellm", {})
            candidate = (
                provider_cfg.get("apiKey")
                or provider_cfg.get("api_key")
                or provider_cfg.get("options", {}).get("apiKey")
                or provider_cfg.get("options", {}).get("api_key")
            )
            if candidate and isinstance(candidate, str) and candidate.strip():
                return candidate.strip()
        except (OSError, json.JSONDecodeError, KeyError, TypeError) as exc:
            logger.debug("Failed reading litellm config from %s: %s", cfg_path, exc)
            continue

    return None


@dataclass(frozen=True, slots=True)
class ResolvedEndpoint:
    url: str
    api_key: str | None
    headers: dict[str, str]
    model: str | None


class ProviderResolver:
    """Unified resolver for URLs, authentication keys and models across providers.

    Supported provider kinds:
    - `vertex`: Native GCP Vertex AI
    - `openai`: Official OpenAI API (api.openai.com)
    - `litellm`: LiteLLM proxy gateway
    - `local` / `openai_compatible`: Local or self-hosted OpenAI-compatible server (vLLM, Ollama, MLX)
    """

    @classmethod
    def resolve_generation(
        cls,
        provider: str,
        *,
        model: str | None = None,
        url: str | None = None,
        api_key: str | None = None,
    ) -> ResolvedEndpoint:
        p = provider.lower().strip()

        if p == "litellm":
            target_url = url or f"{resolve_litellm_base_url()}/chat/completions"
            resolved_key = (
                api_key
                or resolve_litellm_key()
                or os.environ.get(EnvironmentVariable.OPENAI_API_KEY.value)
            )
            return ResolvedEndpoint(
                url=target_url,
                api_key=resolved_key,
                headers={"Authorization": f"Bearer {resolved_key}"} if resolved_key else {},
                model=model,
            )

        if p == "local":
            target_url = url or f"{Defaults.LOCAL_OPENAI_BASE_URL}/chat/completions"
            resolved_key = api_key or "local"
            return ResolvedEndpoint(
                url=target_url,
                api_key=resolved_key,
                headers={"Authorization": f"Bearer {resolved_key}"} if resolved_key else {},
                model=model,
            )

        if p == "openai_compatible":
            target_url = url or f"{Defaults.LOCAL_OPENAI_BASE_URL}/chat/completions"
            resolved_key = (
                api_key
                or os.environ.get(EnvironmentVariable.LITE_LLM_KEY.value)
                or os.environ.get(EnvironmentVariable.OPENAI_API_KEY.value)
                or "local"
            )
            return ResolvedEndpoint(
                url=target_url,
                api_key=resolved_key,
                headers={"Authorization": f"Bearer {resolved_key}"} if resolved_key else {},
                model=model,
            )

        if p == "openai":
            target_url = url or Defaults.OPENAI_RESPONSES_URL
            resolved_key = api_key or os.environ.get(EnvironmentVariable.OPENAI_API_KEY.value)
            return ResolvedEndpoint(
                url=target_url,
                api_key=resolved_key,
                headers={"Authorization": f"Bearer {resolved_key}"} if resolved_key else {},
                model=model or Defaults.OPENAI_GENERATION_MODEL,
            )

        # Defaults for other generation providers
        return ResolvedEndpoint(
            url=url or "",
            api_key=api_key,
            headers={"Authorization": f"Bearer {api_key}"} if api_key else {},
            model=model,
        )

    @classmethod
    def resolve_embedding(
        cls,
        provider: str,
        *,
        model: str | None = None,
        url: str | None = None,
        api_key: str | None = None,
    ) -> ResolvedEndpoint:
        p = provider.lower().strip()

        if p == "litellm":
            target_url = url or f"{resolve_litellm_base_url()}/embeddings"
            resolved_key = (
                api_key
                or resolve_litellm_key()
                or os.environ.get(EnvironmentVariable.OPENAI_API_KEY.value)
            )
            return ResolvedEndpoint(
                url=target_url,
                api_key=resolved_key,
                headers={"Authorization": f"Bearer {resolved_key}"} if resolved_key else {},
                model=model,
            )

        if p == "local":
            target_url = url or f"{Defaults.LOCAL_OPENAI_BASE_URL}/embeddings"
            resolved_key = api_key or "local"
            return ResolvedEndpoint(
                url=target_url,
                api_key=resolved_key,
                headers={"Authorization": f"Bearer {resolved_key}"} if resolved_key else {},
                model=model,
            )

        if p == "openai_compatible":
            target_url = url or f"{Defaults.LOCAL_OPENAI_BASE_URL}/embeddings"
            resolved_key = (
                api_key
                or os.environ.get(EnvironmentVariable.LITE_LLM_KEY.value)
                or os.environ.get(EnvironmentVariable.OPENAI_API_KEY.value)
                or "local"
            )
            return ResolvedEndpoint(
                url=target_url,
                api_key=resolved_key,
                headers={"Authorization": f"Bearer {resolved_key}"} if resolved_key else {},
                model=model,
            )

        if p == "openai":
            target_url = url or Defaults.OPENAI_EMBEDDINGS_URL
            resolved_key = api_key or os.environ.get(EnvironmentVariable.OPENAI_API_KEY.value)
            return ResolvedEndpoint(
                url=target_url,
                api_key=resolved_key,
                headers={"Authorization": f"Bearer {resolved_key}"} if resolved_key else {},
                model=model or Defaults.OPENAI_EMBEDDING_MODEL,
            )

        return ResolvedEndpoint(
            url=url or "",
            api_key=api_key,
            headers={"Authorization": f"Bearer {api_key}"} if api_key else {},
            model=model,
        )
