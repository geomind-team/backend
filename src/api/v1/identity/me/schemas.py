from pydantic import BaseModel, Field


class ChangePassword(BaseModel):
    old_password: str = Field(max_length=128)
    new_password: str = Field(min_length=8, max_length=128)


class LlmProvider(BaseModel):
    id: str
    name: str
    key_url: str


class LlmSettings(BaseModel):
    """The user's own model: the provider, the model and whether a key is stored."""

    provider: str | None
    model: str | None
    has_key: bool
    key_hint: str | None
    """The last four characters of the stored key, to recognise it; never the key."""
    providers: list[LlmProvider]


class LlmUpdate(BaseModel):
    provider: str = Field(min_length=1, max_length=32)
    model: str = Field(min_length=1, max_length=255)
    api_key: str | None = Field(default=None, max_length=512)
    """A new key; leave it out to keep the stored key of the same provider."""


class LlmModelsRequest(BaseModel):
    provider: str = Field(min_length=1, max_length=32)
    api_key: str | None = Field(default=None, max_length=512)
    """The key to try; leave it out to use the stored key of the same provider."""


class LlmModels(BaseModel):
    models: list[str]
