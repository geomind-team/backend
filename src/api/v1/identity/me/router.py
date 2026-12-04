from typing import Annotated

from fastapi import APIRouter, Depends, status
from src.api.v1.identity.me import schemas, services
from src.core.clients.postgres.repositories.user import (
    UserRepository,
    get_user_repository,
)
from src.core.security.access import CurrentUser
from src.core.security.schemas import UserResponse

router = APIRouter(prefix="/me", tags=["Me"])

UserRepositoryDependency = Annotated[UserRepository, Depends(get_user_repository)]


@router.get("", response_model=UserResponse)
async def get_me(user: CurrentUser) -> UserResponse:
    return user


@router.post("/password", status_code=status.HTTP_204_NO_CONTENT)
async def change_password(
    payload: schemas.ChangePassword,
    user: CurrentUser,
    repository: UserRepositoryDependency,
) -> None:
    await services.change_password(user, payload, repository)


@router.get("/llm", response_model=schemas.LlmSettings)
async def get_llm(user: CurrentUser) -> schemas.LlmSettings:
    """The user's own provider and model; every agent of their runs calls it."""
    return services.llm_settings(user)


@router.put("/llm", response_model=schemas.LlmSettings)
async def put_llm(
    payload: schemas.LlmUpdate,
    user: CurrentUser,
    repository: UserRepositoryDependency,
) -> schemas.LlmSettings:
    return await services.set_llm(user, payload, repository)


@router.delete("/llm", status_code=status.HTTP_204_NO_CONTENT)
async def delete_llm(user: CurrentUser, repository: UserRepositoryDependency) -> None:
    await services.clear_llm(user, repository)


@router.post("/llm/models", response_model=schemas.LlmModels)
async def llm_models(
    payload: schemas.LlmModelsRequest, user: CurrentUser
) -> schemas.LlmModels:
    """List the models a key may call, which also proves the key; costs no tokens."""
    return await services.models(user, payload)
