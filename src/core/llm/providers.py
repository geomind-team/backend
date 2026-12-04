"""The model providers a user may bring their own key for, and the client a run calls.

GeoMind holds no model key of its own: each user picks a provider and a model and gives their
key; every agent of their runs then calls that model with that key. Every provider here speaks
the OpenAI chat completions protocol with streaming and tools, which geomind's OpenRouter client
speaks, so one client serves them all; only OpenRouter takes its routing and usage extras.
"""

from dataclasses import dataclass
from typing import Any

import geomind as gd
import httpx

from src.core.errors import AppError


@dataclass(frozen=True)
class Provider:
    id: str
    name: str
    base_url: str
    key_url: str
    """Where the user creates a key."""


PROVIDERS: dict[str, Provider] = {
    p.id: p
    for p in (
        Provider(
            "openrouter",
            "OpenRouter",
            "https://openrouter.ai/api/v1",
            "https://openrouter.ai/settings/keys",
        ),
        Provider(
            "openai",
            "OpenAI",
            "https://api.openai.com/v1",
            "https://platform.openai.com/api-keys",
        ),
        Provider(
            "anthropic",
            "Anthropic",
            "https://api.anthropic.com/v1",
            "https://console.anthropic.com/settings/keys",
        ),
        Provider(
            "google",
            "Google Gemini",
            "https://generativelanguage.googleapis.com/v1beta/openai",
            "https://aistudio.google.com/apikey",
        ),
        Provider(
            "deepseek",
            "DeepSeek",
            "https://api.deepseek.com/v1",
            "https://platform.deepseek.com/api_keys",
        ),
        Provider(
            "mistral",
            "Mistral",
            "https://api.mistral.ai/v1",
            "https://console.mistral.ai/api-keys",
        ),
        Provider(
            "groq",
            "Groq",
            "https://api.groq.com/openai/v1",
            "https://console.groq.com/keys",
        ),
        Provider("xai", "xAI", "https://api.x.ai/v1", "https://console.x.ai"),
    )
}


class ProviderUnreachableError(AppError):
    status_code = 422
    code = "llm_key_rejected"


def provider_of(provider_id: str) -> Provider:
    found = PROVIDERS.get(provider_id)
    if found is None:
        raise ProviderUnreachableError(f"Unknown provider: {provider_id}")
    return found


async def list_models(provider_id: str, api_key: str) -> list[str]:
    """Return the model ids the key may call; a refused key raises ``llm_key_rejected``.

    The provider's ``/models`` costs no tokens, so this also proves the key.
    """
    provider = provider_of(provider_id)
    headers = {"Authorization": f"Bearer {api_key}"}
    if provider.id == "anthropic":
        headers = {"x-api-key": api_key, "anthropic-version": "2023-06-01"}
    url = f"{provider.base_url}/models"
    if provider.id == "anthropic":
        url += "?limit=1000"
    try:
        async with httpx.AsyncClient(timeout=20) as client:
            response = await client.get(url, headers=headers)
            if provider.id == "openrouter" and response.status_code == 200:
                # the list is public; prove the key on the key endpoint
                check = await client.get(f"{provider.base_url}/key", headers=headers)
                if check.status_code != 200:
                    raise ProviderUnreachableError("OpenRouter refused the key")
    except httpx.HTTPError as error:
        raise ProviderUnreachableError(
            f"{provider.name} could not be reached"
        ) from error
    if response.status_code in (401, 403):
        raise ProviderUnreachableError(f"{provider.name} refused the key")
    if response.status_code != 200:
        raise ProviderUnreachableError(
            f"{provider.name} answered {response.status_code} for the model list"
        )
    data = response.json()
    items = data.get("data", data.get("models", [])) if isinstance(data, dict) else data
    ids = []
    for item in items or []:
        name = item.get("id") if isinstance(item, dict) else None
        if isinstance(name, str) and name:
            ids.append(name.removeprefix("models/"))
    return sorted(set(ids))


class UserModel:
    """The LLM of one user's run: their provider, their key, their model for every agent.

    geomind asks for each agent's configured model; the user's model answers instead, and the
    completion carries the user's model id, so usage is booked under the model that ran.
    """

    needs_models = True

    def __init__(self, provider_id: str, model: str, api_key: str) -> None:
        provider = provider_of(provider_id)
        self.provider = provider
        self.model = model
        self.client = _Client(api_key=api_key, base_url=provider.base_url)
        self.client.openrouter = provider.id == "openrouter"

    @property
    def secrets(self) -> tuple[str, ...]:
        return self.client.secrets

    async def complete(self, messages, tools, *, model, settings, on_text=None):  # noqa: ANN001
        return await self.client.complete(
            messages, tools, model=self.model, settings=settings, on_text=on_text
        )


class _Client(gd.providers.OpenRouter):
    """geomind's client, without OpenRouter's extras for every other provider."""

    openrouter = True

    def _body(self, messages: Any, tools: Any, model: str, settings: dict) -> dict:
        body = super()._body(messages, tools, model, settings)
        if not self.openrouter:
            body.pop("provider", None)
            body.pop("usage", None)
            body["stream_options"] = {"include_usage": True}
        return body
