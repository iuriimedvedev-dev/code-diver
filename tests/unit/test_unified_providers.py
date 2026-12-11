from __future__ import annotations


from code_diver.config import AppConfig
from code_diver.config.generation_config import GenerationConfig
from code_diver.generation.generation_provider_factory import create_generation_provider
from code_diver.providers.provider_factory import create_embedding_provider
from code_diver.runtime.hf_downloader import is_huggingface_repo_id
from code_diver.settings import (
    Defaults,
    EmbeddingProviderId,
    GenerationProviderId,
    ProviderResolver,
)


def test_is_huggingface_repo_id() -> None:
    assert is_huggingface_repo_id("mlx-community/Qwen3-Embedding-0.6B-4bit-DWQ") is True
    assert is_huggingface_repo_id("google/embeddinggemma-300m") is True
    assert is_huggingface_repo_id("gemini-embedding-2") is False
    assert is_huggingface_repo_id("http://localhost:8000/model") is False
    assert is_huggingface_repo_id("") is False


def test_provider_resolver_litellm(monkeypatch) -> None:
    monkeypatch.delenv("LITELLM_BASE_URL", raising=False)
    monkeypatch.delenv("LITELLM_URL", raising=False)
    monkeypatch.delenv("LITELLM_API_URL", raising=False)
    monkeypatch.setenv("LITE_LLM_KEY", "custom_litellm_key")
    gen_res = ProviderResolver.resolve_generation("litellm")
    assert gen_res.url == "http://localhost:4000/v1/chat/completions"
    assert gen_res.api_key == "custom_litellm_key"
    assert gen_res.headers["Authorization"] == "Bearer custom_litellm_key"

    emb_res = ProviderResolver.resolve_embedding("litellm")
    assert emb_res.url == "http://localhost:4000/v1/embeddings"
    assert emb_res.api_key == "custom_litellm_key"


def test_provider_resolver_litellm_base_url_override(monkeypatch) -> None:
    monkeypatch.setenv("LITELLM_BASE_URL", "http://my-proxy.local:4000")
    monkeypatch.setenv("LITELLM_API_KEY", "proxy_key")

    gen_res = ProviderResolver.resolve_generation("litellm", model="my-model")
    assert gen_res.url == "http://my-proxy.local:4000/v1/chat/completions"
    assert gen_res.api_key == "proxy_key"
    assert gen_res.model == "my-model"

    emb_res = ProviderResolver.resolve_embedding("litellm")
    assert emb_res.url == "http://my-proxy.local:4000/v1/embeddings"


def test_provider_resolver_local() -> None:
    gen_res = ProviderResolver.resolve_generation("local")
    assert gen_res.url == "http://127.0.0.1:8012/v1/chat/completions"
    assert gen_res.api_key == "local"

    emb_res = ProviderResolver.resolve_embedding("local")
    assert emb_res.url == "http://127.0.0.1:8012/v1/embeddings"
    assert emb_res.api_key == "local"


def test_provider_resolver_openai(monkeypatch) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "test_openai_key")
    gen_res = ProviderResolver.resolve_generation("openai")
    assert gen_res.url == Defaults.OPENAI_RESPONSES_URL
    assert gen_res.api_key == "test_openai_key"

    emb_res = ProviderResolver.resolve_embedding("openai")
    assert emb_res.url == Defaults.OPENAI_EMBEDDINGS_URL
    assert emb_res.api_key == "test_openai_key"


def test_create_generation_provider_unified(monkeypatch) -> None:
    monkeypatch.setenv("LITELLM_BASE_URL", "http://localhost:4000/v1")
    monkeypatch.setenv("LITELLM_API_KEY", "proxy_key")

    config = AppConfig(
        generation=GenerationConfig(
            provider=GenerationProviderId.LITELLM.value,
            model="gpt-5",
        )
    )
    provider = create_generation_provider(config)
    assert provider is not None


def test_create_embedding_provider_unified(monkeypatch) -> None:
    monkeypatch.setenv("LITELLM_BASE_URL", "http://localhost:4000/v1")
    monkeypatch.setenv("LITELLM_API_KEY", "proxy_key")

    emb = create_embedding_provider(
        provider=EmbeddingProviderId.LITELLM.value,
        model="text-embedding-3-small",
    )
    assert emb is not None
    assert emb.url == "http://localhost:4000/v1/embeddings"
    assert emb.api_key == "proxy_key"
