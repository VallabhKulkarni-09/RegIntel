"""
Config router — lets users update LLM provider settings at runtime.
Changes are persisted to backend/.env and applied immediately via os.environ.
"""
import os
import re
from pathlib import Path
from fastapi import APIRouter
from pydantic import BaseModel
from typing import Optional

router = APIRouter(prefix="/config", tags=["config"])

# Known provider presets: (prefix in LLM_MODEL) → env key that holds the API key
PROVIDER_KEY_MAP = {
    "gemini":     "GEMINI_API_KEY",
    "openai":     "OPENAI_API_KEY",
    "groq":       "GROQ_API_KEY",
    "anthropic":  "ANTHROPIC_API_KEY",
    "cohere":     "COHERE_API_KEY",
    "mistral":    "MISTRAL_API_KEY",
    "ollama":     None,   # no API key required
    "blackboxai": "LLM_API_KEY",
    "huggingface": "HUGGINGFACE_API_KEY",
}

PROVIDER_DEFAULT_MODELS = {
    "gemini":     "gemini/gemini-2.5-flash",
    "openai":     "openai/gpt-4o-mini",
    "groq":       "groq/llama-3.1-70b-versatile",
    "anthropic":  "anthropic/claude-3-5-sonnet-20241022",
    "cohere":     "cohere/command-r-plus",
    "mistral":    "mistral/mistral-large-latest",
    "ollama":     "ollama/llama3",
    "blackboxai": "blackboxai/moonshotai/kimi-k2.6",
    "huggingface": "huggingface/meta-llama/Llama-3.1-8B-Instruct",
}

_backend_dir = Path(__file__).resolve().parent.parent
_env_path = _backend_dir / ".env"


class LLMConfig(BaseModel):
    llm_model: str
    provider: str
    api_key_configured: bool   # True if the relevant API key env var is non-empty
    api_base: Optional[str] = None


class LLMConfigUpdate(BaseModel):
    llm_model: str
    api_key: Optional[str] = None       # written to the provider-specific env var
    api_base: Optional[str] = None      # optional custom base URL (Ollama, proxies)


def _detect_provider(model: str) -> str:
    """Extract provider prefix from a LiteLLM model string like 'gemini/gemini-2.5-flash'."""
    if "/" in model:
        return model.split("/")[0].lower()
    return "openai"  # bare model names (e.g. 'gpt-4o') default to openai


def _api_key_env_var(provider: str) -> Optional[str]:
    return PROVIDER_KEY_MAP.get(provider, "LLM_API_KEY")


def _read_env_file() -> dict[str, str]:
    """Parse the .env file into a dict."""
    env: dict[str, str] = {}
    if not _env_path.exists():
        return env
    for line in _env_path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if "=" in stripped:
            k, _, v = stripped.partition("=")
            env[k.strip()] = v.strip()
    return env


def _write_env_file(env: dict[str, str]) -> None:
    """Rewrite the .env file from a dict, preserving comment blocks."""
    lines = []
    if _env_path.exists():
        existing = _env_path.read_text(encoding="utf-8").splitlines()
    else:
        existing = []

    written_keys: set[str] = set()

    for line in existing:
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            lines.append(line)
            continue
        if "=" in stripped:
            k = stripped.split("=", 1)[0].strip()
            if k in env:
                lines.append(f"{k}={env[k]}")
                written_keys.add(k)
            else:
                lines.append(line)  # keep unknown keys unchanged
        else:
            lines.append(line)

    # Append any new keys that weren't already in the file
    for k, v in env.items():
        if k not in written_keys:
            lines.append(f"{k}={v}")

    _env_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


@router.get("", response_model=LLMConfig)
async def get_config():
    """Return the current LLM provider configuration."""
    model = os.environ.get("LLM_MODEL", "")
    provider = _detect_provider(model) if model else "unknown"
    key_var = _api_key_env_var(provider)
    has_key = bool(key_var and os.environ.get(key_var, "").strip()) or \
              provider == "ollama"
    return LLMConfig(
        llm_model=model,
        provider=provider,
        api_key_configured=has_key,
        api_base=os.environ.get("LLM_API_BASE") or None,
    )


@router.post("", response_model=LLMConfig)
async def update_config(update: LLMConfigUpdate):
    """
    Update LLM provider configuration.
    Persists to .env AND applies to the running process immediately —
    no restart required.
    """
    provider = _detect_provider(update.llm_model)
    key_var = _api_key_env_var(provider)

    env = _read_env_file()

    # Always update the model
    env["LLM_MODEL"] = update.llm_model
    os.environ["LLM_MODEL"] = update.llm_model

    # Write the API key to the correct provider-specific variable
    if update.api_key is not None and update.api_key.strip():
        if key_var:
            env[key_var] = update.api_key.strip()
            os.environ[key_var] = update.api_key.strip()
        # Also set generic LLM_API_KEY as fallback
        env["LLM_API_KEY"] = update.api_key.strip()
        os.environ["LLM_API_KEY"] = update.api_key.strip()

    # Write/clear custom base URL
    if update.api_base is not None:
        if update.api_base.strip():
            env["LLM_API_BASE"] = update.api_base.strip()
            os.environ["LLM_API_BASE"] = update.api_base.strip()
        else:
            env.pop("LLM_API_BASE", None)
            os.environ.pop("LLM_API_BASE", None)

    _write_env_file(env)

    # Re-read the saved state to return ground truth
    has_key = bool(key_var and os.environ.get(key_var, "").strip()) or \
              provider == "ollama"
    return LLMConfig(
        llm_model=update.llm_model,
        provider=provider,
        api_key_configured=has_key,
        api_base=os.environ.get("LLM_API_BASE") or None,
    )


@router.get("/providers")
async def list_providers():
    """Return supported providers and their default model strings."""
    return {
        "providers": [
            {
                "id": provider,
                "label": label,
                "default_model": PROVIDER_DEFAULT_MODELS.get(provider, ""),
                "key_env_var": PROVIDER_KEY_MAP.get(provider),
                "needs_api_key": PROVIDER_KEY_MAP.get(provider) is not None,
            }
            for provider, label in {
                "gemini":      "Google Gemini",
                "openai":      "OpenAI",
                "groq":        "Groq (Free)",
                "anthropic":   "Anthropic Claude",
                "mistral":     "Mistral AI",
                "cohere":      "Cohere",
                "ollama":      "Ollama (Local)",
                "blackboxai":  "Blackbox AI",
                "huggingface": "Hugging Face",
            }.items()
        ]
    }
