"""init

Revision ID: 0001
Revises:
Create Date: 2026-02-10
"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "network_servers",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("country", sa.String(length=64), nullable=False),
        sa.Column("address", sa.String(length=255), nullable=False),
        sa.Column("api_port", sa.Integer(), nullable=False),
        sa.Column("username", sa.String(length=128), nullable=False),
        sa.Column("password", sa.String(length=128), nullable=False),
        sa.Column("user_limit", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("status", sa.Enum("active", "disabled", name="serverstatus"), nullable=False),
        sa.Column("last_checked_at", sa.DateTime(), nullable=True),
        sa.Column("last_check_ok", sa.Boolean(), nullable=False, server_default=sa.text("true")),
    )

    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("telegram_id", sa.String(length=64), nullable=False),
        sa.Column("registered_at", sa.DateTime(), nullable=False),
        sa.Column("subscription_status", sa.Enum("inactive", "trial", "active", "expired", name="subscriptionstatus"), nullable=False),
        sa.Column("access_until", sa.DateTime(), nullable=True),
        sa.Column("trial_used", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("server_id", sa.Integer(), sa.ForeignKey("network_servers.id"), nullable=True),
    )
    op.create_index("ix_users_telegram_id", "users", ["telegram_id"], unique=True)

    op.create_table(
        "network_client_configs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False, unique=True),
        sa.Column("server_id", sa.Integer(), sa.ForeignKey("network_servers.id"), nullable=False),
        sa.Column("config_data", sa.Text(), nullable=False),
        sa.Column("issued_at", sa.DateTime(), nullable=False),
    )

    op.create_table(
        "payment_events",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("provider", sa.String(length=64), nullable=False),
        sa.Column("provider_event_id", sa.String(length=128), nullable=False),
        sa.Column("telegram_id", sa.String(length=64), nullable=False),
        sa.Column("amount", sa.Numeric(10, 2), nullable=False),
        sa.Column("currency", sa.String(length=8), nullable=False),
        sa.Column("raw_payload", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_payment_events_provider_event_id", "payment_events", ["provider_event_id"], unique=True)

    op.create_table(
        "event_outbox",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("event_type", sa.Enum(
            "payment_success",
            "subscription_expired",
            "config_issued",
            "trial_issued",
            name="eventtype",
        ), nullable=False),
        sa.Column("telegram_id", sa.String(length=64), nullable=False),
        sa.Column("payload", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("delivered", sa.Boolean(), nullable=False, server_default=sa.text("false")),
    )
    op.create_index("ix_event_outbox_telegram_id", "event_outbox", ["telegram_id"], unique=False)


def downgrade() -> None:
    op.drop_table("event_outbox")
    op.drop_index("ix_payment_events_provider_event_id", table_name="payment_events")
    op.drop_table("payment_events")
    op.drop_table("network_client_configs")
    op.drop_index("ix_users_telegram_id", table_name="users")
    op.drop_table("users")
    op.drop_table("network_servers")
