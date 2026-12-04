from src.api.v1.identity.me import schemas
from src.core.clients.postgres.client import utc_now
from src.core.clients.postgres.models.user import User
from src.core.clients.postgres.repositories.user import UserRepository
from src.core.errors import ValidationFailedError
from src.core.llm.providers import PROVIDERS, list_models, provider_of
from src.core.secrets import seal, unseal
from src.core.security.passwords import hash_password, verify_password


async def change_password(
    user: User,
    payload: schemas.ChangePassword,
    repository: UserRepository,
) -> None:
    if not verify_password(payload.old_password, user.password_hash):
        raise ValidationFailedError({"old_password": "Password is incorrect"})
    await repository.update(
        user,
        {
            "password_hash": hash_password(payload.new_password),
            "tokens_valid_after": utc_now(),
        },
    )


def stored_key(user: User) -> str | None:
    """Return the user's key, or ``None`` when there is none or it can no longer be read."""
    return unseal(user.llm_secret) if user.llm_secret else None


def llm_settings(user: User) -> schemas.LlmSettings:
    key = stored_key(user)
    return schemas.LlmSettings(
        provider=user.llm_provider,
        model=user.llm_model,
        has_key=bool(key),
        key_hint=key[-4:] if key and len(key) > 8 else None,
        providers=[
            schemas.LlmProvider(id=p.id, name=p.name, key_url=p.key_url)
            for p in PROVIDERS.values()
        ],
    )


def key_for(user: User, provider: str, given: str | None) -> str:
    """Return the key to use: the one given, or the stored one of the same provider."""
    if given and given.strip():
        return given.strip()
    key = stored_key(user)
    if key and user.llm_provider == provider:
        return key
    raise ValidationFailedError({"api_key": "Give the API key of this provider"})


async def models(user: User, payload: schemas.LlmModelsRequest) -> schemas.LlmModels:
    provider_of(payload.provider)
    key = key_for(user, payload.provider, payload.api_key)
    return schemas.LlmModels(models=await list_models(payload.provider, key))


async def set_llm(
    user: User, payload: schemas.LlmUpdate, repository: UserRepository
) -> schemas.LlmSettings:
    provider_of(payload.provider)
    key = key_for(user, payload.provider, payload.api_key)
    # a new key is proven before it is stored: the model list costs no tokens
    if payload.api_key:
        await list_models(payload.provider, key)
    await repository.update(
        user,
        {
            "llm_provider": payload.provider,
            "llm_model": payload.model.strip(),
            "llm_secret": seal(key),
        },
    )
    return llm_settings(user)


async def clear_llm(user: User, repository: UserRepository) -> None:
    await repository.update(
        user, {"llm_provider": None, "llm_model": None, "llm_secret": None}
    )
