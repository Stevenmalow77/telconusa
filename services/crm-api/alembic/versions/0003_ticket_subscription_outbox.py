"""Merge WorkOrder into Ticket, add Subscription recipient + SiteProfile, and adopt shared outbox/id_counters.

Revision ID: 0003_ticket_subscription_outbox
Revises: 0002_ticket_workflow
Create Date: 2026-12-13
"""
from alembic import op
import sqlalchemy as sa

revision = "0003_ticket_subscription_outbox"
down_revision = "0002_ticket_workflow"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    insp = sa.inspect(bind)
    tables = set(insp.get_table_names())

    if "id_counters" not in tables:
        op.create_table(
            "id_counters",
            sa.Column("key", sa.String(64), primary_key=True),
            sa.Column("value", sa.BigInteger, nullable=False, server_default="0"),
        )

    if "outbox_events" in tables:
        outbox_cols = {c["name"] for c in insp.get_columns("outbox_events")}
        if "event_id" not in outbox_cols:
            op.drop_table("outbox_events")
            tables.remove("outbox_events")
    if "outbox_events" not in tables:
        op.create_table(
            "outbox_events",
            sa.Column("id", sa.String(36), primary_key=True),
            sa.Column("event_id", sa.String(40), nullable=False, unique=True),
            sa.Column("event_type", sa.String(60), nullable=False),
            sa.Column("correlation_id", sa.String(40), nullable=False),
            sa.Column("source", sa.String(20), nullable=False),
            sa.Column("payload_json", sa.Text, nullable=False),
            sa.Column("status", sa.String(16), nullable=False, server_default="PENDING"),
            sa.Column("attempts", sa.Integer, nullable=False, server_default="0"),
            sa.Column("next_attempt_at", sa.DateTime, nullable=False),
            sa.Column("last_error", sa.Text, nullable=True),
            sa.Column("created_at", sa.DateTime, server_default=sa.func.now()),
        )

    if "dead_letter_events" not in tables:
        op.create_table(
            "dead_letter_events",
            sa.Column("id", sa.String(36), primary_key=True),
            sa.Column("event_id", sa.String(40), nullable=False),
            sa.Column("event_type", sa.String(60), nullable=False),
            sa.Column("correlation_id", sa.String(40), nullable=False),
            sa.Column("source", sa.String(20), nullable=False),
            sa.Column("payload_json", sa.Text, nullable=False),
            sa.Column("attempts", sa.Integer, nullable=False),
            sa.Column("last_error", sa.Text, nullable=True),
            sa.Column("dead_at", sa.DateTime, nullable=False),
        )

    sub_cols = {c["name"] for c in insp.get_columns("subscriptions")}
    if "recipient_name" not in sub_cols:
        op.add_column("subscriptions", sa.Column("recipient_name", sa.String(120), nullable=False, server_default=""))
    if "recipient_whatsapp" not in sub_cols:
        op.add_column("subscriptions", sa.Column("recipient_whatsapp", sa.String(20), nullable=False, server_default=""))
    if "recipient_email" not in sub_cols:
        op.add_column("subscriptions", sa.Column("recipient_email", sa.String(120), nullable=True))

    if "site_profiles" not in tables:
        op.create_table(
            "site_profiles",
            sa.Column("id", sa.String(36), primary_key=True),
            sa.Column("subscription_id", sa.String(36), sa.ForeignKey("subscriptions.id"), nullable=False, unique=True),
            sa.Column("install_address_id", sa.String(36), sa.ForeignKey("customer_install_addresses.id"), nullable=True),
            sa.Column("latitude", sa.Numeric(10, 7), nullable=False),
            sa.Column("longitude", sa.Numeric(10, 7), nullable=False),
            sa.Column("ont_serial_number", sa.String(40), nullable=False),
            sa.Column("signal_dbm", sa.Numeric(5, 2), nullable=False),
            sa.Column("speedtest_mbps", sa.Numeric(6, 2), nullable=False),
            sa.Column("site_condition_notes", sa.Text, nullable=False),
            sa.Column("recorded_by", sa.String(20), nullable=False),
            sa.Column("recorded_at", sa.String(40), nullable=False),
        )

    if "tickets" in tables:
        t_cols = {c["name"] for c in insp.get_columns("tickets")}
        if "order_id" not in t_cols:
            op.add_column("tickets", sa.Column("order_id", sa.String(36), nullable=True))
        if "install_address_id" not in t_cols:
            op.add_column("tickets", sa.Column("install_address_id", sa.String(36), nullable=True))
        if "type" not in t_cols:
            op.add_column("tickets", sa.Column("type", sa.String(20), nullable=False, server_default="COMPLAINT"))
        if "technician_employee_id" not in t_cols:
            op.add_column("tickets", sa.Column("technician_employee_id", sa.String(20), nullable=True))
        if "required_items_json" not in t_cols:
            op.add_column("tickets", sa.Column("required_items_json", sa.Text, nullable=False, server_default="[]"))
        if "issued_items_json" not in t_cols:
            op.add_column("tickets", sa.Column("issued_items_json", sa.Text, nullable=False, server_default="[]"))
        if "items_reported" not in t_cols:
            op.add_column("tickets", sa.Column("items_reported", sa.Boolean, nullable=False, server_default=sa.false()))
        if "photos_json" not in t_cols:
            op.add_column("tickets", sa.Column("photos_json", sa.Text, nullable=False, server_default="[]"))

        if "ticket_type" in t_cols:
            op.execute("UPDATE tickets SET type = ticket_type WHERE ticket_type IS NOT NULL")
        if "assigned_technician_id" in t_cols:
            op.execute(
                "UPDATE tickets SET technician_employee_id = assigned_technician_id "
                "WHERE assigned_technician_id IS NOT NULL AND technician_employee_id IS NULL"
            )

    if "technician_ratings" in tables:
        r_cols = {c["name"] for c in insp.get_columns("technician_ratings")}
        if "ticket_id" not in r_cols:
            op.add_column("technician_ratings", sa.Column("ticket_id", sa.String(36), nullable=True))


def downgrade() -> None:
    op.drop_table("site_profiles")
    op.drop_column("subscriptions", "recipient_email")
    op.drop_column("subscriptions", "recipient_whatsapp")
    op.drop_column("subscriptions", "recipient_name")
    op.drop_table("dead_letter_events")
    op.drop_table("id_counters")
