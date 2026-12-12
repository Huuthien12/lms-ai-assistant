from pathlib import Path

import pytest

from backend.services.ai.deeptutor_provider import DeepTutorProvider
from backend.services.ai.learning_provider import build_learning_generation_orchestrator
from backend.services.ai.fallback_provider import FallbackAIProvider
from backend.services.ai.ollama_provider import OllamaProvider


def test_learning_provider_defaults_to_existing_ollama_model():
    orchestrator=build_learning_generation_orchestrator(Path("DeepTutor"),{})
    assert isinstance(orchestrator.default_provider,OllamaProvider)
    assert orchestrator.default_provider.model=="qwen2.5:3b"


def test_learning_provider_can_opt_into_groq_fallback():
    orchestrator = build_learning_generation_orchestrator(Path("DeepTutor"), {
        "LEARNING_GENERATION_PROVIDER": "ollama",
        "LEARNING_GENERATION_FALLBACK_PROVIDER": "groq",
        "LEARNING_GENERATION_FALLBACK_MODEL": "groq-model-from-config",
    })
    chain = orchestrator.default_provider
    assert isinstance(chain, FallbackAIProvider)
    assert isinstance(chain.primary_provider, OllamaProvider)
    assert chain.primary_provider.model == "qwen2.5:3b"
    assert isinstance(chain.fallback_provider, DeepTutorProvider)
    assert chain.fallback_provider.provider == "groq"
    assert chain.fallback_provider.model == "groq-model-from-config"
    assert chain.fallback_provider.config.api_key_env == "GROQ_API_KEY"


def test_learning_provider_rejects_unknown_fallback():
    with pytest.raises(ValueError, match="must be groq or none"):
        build_learning_generation_orchestrator(Path("DeepTutor"), {
            "LEARNING_GENERATION_FALLBACK_PROVIDER": "other",
        })


@pytest.mark.asyncio
async def test_groq_requires_explicit_selection_and_environment_key(monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY",raising=False)
    orchestrator=build_learning_generation_orchestrator(Path("DeepTutor"),{
        "LEARNING_GENERATION_PROVIDER":"groq",
        "LEARNING_GENERATION_MODEL":"qwen/qwen3.8-27b",
    })
    assert isinstance(orchestrator.default_provider,DeepTutorProvider)
    result=await orchestrator.default_provider.generate(
        "document",response_format={"type":"json_object"})
    assert result.error_code=="PROVIDER_UNCONFIGURED"


def test_learning_provider_rejects_unknown_provider():
    with pytest.raises(ValueError,match="ollama or groq"):
        build_learning_generation_orchestrator(Path("DeepTutor"),{
            "LEARNING_GENERATION_PROVIDER":"unknown",
        })
