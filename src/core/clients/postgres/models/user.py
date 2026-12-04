from datetime import datetime
from typing import Literal
from uuid import UUID, uuid4

from sqlalchemy import Boolean, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from src.core.clients.postgres.client import Base, UtcDateTime, utc_now

Role = Literal["admin", "member", "guest"]

GUEST_ID = UUID("00000000-0000-4000-8000-000000000001")
"""The read-only guest every visitor without an account browses as (migration 0016)."""


class User(Base):
    __tablename__ = "users"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(16), default="member")
    password_hash: Mapped[str] = mapped_column(String(255))
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    tokens_valid_after: Mapped[datetime | None] = mapped_column(UtcDateTime)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, default=utc_now)
    auto_approve: Mapped[bool | None] = mapped_column(
        Boolean, nullable=True, default=None
    )
    """The user's answer for new chats' auto-approve; ``None`` until asked once (QA-292)."""
    llm_provider: Mapped[str | None] = mapped_column(String(32), nullable=True)
    """The provider the user's own key belongs to; ``None`` until the user adds one."""
    llm_model: Mapped[str | None] = mapped_column(String(255), nullable=True)
    """The model every agent of the user's runs calls."""
    llm_secret: Mapped[str | None] = mapped_column(Text, nullable=True)
    """The user's API key, sealed (``src.core.secrets``); never sent back."""
