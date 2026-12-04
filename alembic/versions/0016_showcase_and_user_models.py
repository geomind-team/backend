"""Showcase projects anyone may read, a read-only guest, and each user's own model key.

Revision ID: 0016
Revises: 0015
"""

import secrets
from collections.abc import Sequence

import sqlalchemy as sa
from pwdlib import PasswordHash

from alembic import op

revision: str = "0016"
down_revision: str | Sequence[str] | None = "0015"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

GUEST_ID = "00000000-0000-4000-8000-000000000001"


def upgrade() -> None:
    op.add_column(
        "projects",
        sa.Column("showcase", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.add_column("users", sa.Column("llm_provider", sa.String(32), nullable=True))
    op.add_column("users", sa.Column("llm_model", sa.String(255), nullable=True))
    op.add_column("users", sa.Column("llm_secret", sa.Text(), nullable=True))
    # The guest has a password nobody knows: it signs in only through /authn/guest.
    unusable = PasswordHash.recommended().hash(secrets.token_urlsafe(48))
    op.execute(
        sa.text(
            "INSERT INTO users (id, email, name, role, password_hash, active, created_at) "
            "VALUES (CAST(:id AS uuid), 'guest@geomind.team', 'Guest', 'guest', :hash, true, now()) "
            "ON CONFLICT (id) DO NOTHING"
        ).bindparams(id=GUEST_ID, hash=unusable)
    )


def downgrade() -> None:
    op.execute(sa.text("DELETE FROM users WHERE id = CAST(:id AS uuid)").bindparams(id=GUEST_ID))
    op.drop_column("users", "llm_secret")
    op.drop_column("users", "llm_model")
    op.drop_column("users", "llm_provider")
    op.drop_column("projects", "showcase")
