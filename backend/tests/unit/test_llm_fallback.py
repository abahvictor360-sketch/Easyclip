from pydantic_ai.models.fallback import FallbackModel

from src import ai
from src.config import Config

KEYS = ("GOOGLE_API_KEY", "ANTHROPIC_API_KEY", "OPENAI_API_KEY", "OPENROUTER_API_KEY",
        "OLLAMA_BASE_URL", "OLLAMA_API_KEY", "LLM", "LLM_FALLBACKS")


def _config(monkeypatch, **env):
    for key in KEYS:
        monkeypatch.delenv(key, raising=False)
    for key, value in env.items():
        monkeypatch.setenv(key, value)
    return Config()


def test_fallbacks_follow_the_keys_that_are_set(monkeypatch):
    config = _config(monkeypatch, LLM="anthropic:claude-sonnet-5-5",
                     ANTHROPIC_API_KEY="a", GOOGLE_API_KEY="g")

    assert ai._llm_chain(config) == ["anthropic:claude-sonnet-5-5", "google-gla:gemini-3-flash-preview"]


def test_explicit_fallback_list_and_none(monkeypatch):
    config = _config(monkeypatch, LLM="google-gla:gemini-3-flash-preview", GOOGLE_API_KEY="g",
                     ANTHROPIC_API_KEY="a", LLM_FALLBACKS="anthropic:claude-sonnet-5-5")
    assert config.llm_fallback_models() == ["anthropic:claude-sonnet-5-5"]

    config = _config(monkeypatch, LLM="google-gla:gemini-3-flash-preview", GOOGLE_API_KEY="g",
                     ANTHROPIC_API_KEY="a", LLM_FALLBACKS="none")
    assert ai._llm_chain(config) == ["google-gla:gemini-3-flash-preview"]


def test_models_without_a_key_are_skipped(monkeypatch):
    # The primary's key is missing, so the chain starts at the first usable model.
    config = _config(monkeypatch, LLM="openai:gpt-5.2", GOOGLE_API_KEY="g",
                     LLM_FALLBACKS="anthropic:claude-sonnet-5-5,google-gla:gemini-3-flash-preview")

    assert ai._llm_chain(config) == ["google-gla:gemini-3-flash-preview"]


def test_several_usable_models_become_one_fallback_model(monkeypatch):
    config = _config(monkeypatch, LLM="google-gla:gemini-3-flash-preview",
                     GOOGLE_API_KEY="g", ANTHROPIC_API_KEY="a")

    model, provider = ai._build_model_with_fallbacks(config)

    assert isinstance(model, FallbackModel)
    assert provider == "fallback"
    assert type(ai._structured_output_type(ai.TranscriptAnalysis, provider)).__name__ == "PromptedOutput"
