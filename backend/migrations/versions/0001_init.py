"""create rfqs, bids and activity logs

Revision ID: 0001
Revises:
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB


revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

money = sa.Numeric(12, 2)
stamp = sa.DateTime(timezone=True)
uuid = sa.Uuid()


def upgrade():
    op.execute("create sequence rfq_ref_seq start 1001")
    op.create_table(
        "rfqs",
        sa.Column("id", uuid, primary_key=True, server_default=sa.func.gen_random_uuid()),
        sa.Column("ref", sa.String, nullable=False, unique=True, server_default=sa.text("'RFQ-' || nextval('rfq_ref_seq')")),
        sa.Column("name", sa.String, nullable=False),
        sa.Column("start_at", stamp, nullable=False),
        sa.Column("original_close", stamp, nullable=False),
        sa.Column("close_at", stamp, nullable=False),
        sa.Column("forced_close_at", stamp, nullable=False),
        sa.Column("pickup_date", sa.Date, nullable=False),
        sa.Column("trigger_window", sa.Integer, nullable=False),
        sa.Column("extension", sa.Integer, nullable=False),
        sa.Column("trigger", sa.Enum("bid", "rank_change", "l1_change", name="trigger_type"), nullable=False),
        sa.Column("min_decrement", money, nullable=False, server_default="0"),
        sa.Column("status", sa.Enum("open", "closed", "force_closed", name="rfq_status"), nullable=False, server_default="open"),
        sa.Column("created_at", stamp, nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("start_at < original_close", name="start_before_close"),
        sa.CheckConstraint("original_close < forced_close_at", name="forced_after_close"),
        sa.CheckConstraint("close_at >= original_close and close_at <= forced_close_at", name="close_in_range"),
        sa.CheckConstraint("trigger_window >= 1 and extension >= 1", name="window_and_extension"),
        sa.CheckConstraint("min_decrement >= 0", name="decrement_not_negative"),
    )
    op.create_table(
        "bids",
        sa.Column("id", uuid, primary_key=True, server_default=sa.func.gen_random_uuid()),
        sa.Column("rfq_id", uuid, sa.ForeignKey("rfqs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("carrier", sa.String, nullable=False),
        sa.Column("carrier_key", sa.String, sa.Computed("lower(btrim(carrier))", persisted=True), nullable=False),
        sa.Column("freight", money, nullable=False),
        sa.Column("origin", money, nullable=False),
        sa.Column("destination", money, nullable=False),
        sa.Column("total", money, sa.Computed("freight + origin + destination", persisted=True), nullable=False),
        sa.Column("transit_days", sa.Integer, nullable=False),
        sa.Column("valid_until", sa.Date, nullable=False),
        sa.Column("created_at", stamp, nullable=False),
        sa.CheckConstraint("freight >= 0 and origin >= 0 and destination >= 0", name="charges_not_negative"),
        sa.CheckConstraint("freight + origin + destination > 0", name="total_positive"),
        sa.CheckConstraint("transit_days >= 1", name="transit_at_least_a_day"),
        sa.CheckConstraint("carrier_key <> ''", name="carrier_not_empty"),
    )
    op.create_table(
        "activity_logs",
        sa.Column("id", uuid, primary_key=True, server_default=sa.func.gen_random_uuid()),
        sa.Column("rfq_id", uuid, sa.ForeignKey("rfqs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("kind", sa.Enum("bid", "extended", "capped", "closed", "force_closed", name="log_kind"), nullable=False),
        sa.Column("message", sa.String, nullable=False),
        sa.Column("meta", JSONB, nullable=False, server_default="{}"),
        sa.Column("created_at", stamp, nullable=False, server_default=sa.func.clock_timestamp()),
    )
    op.create_index("rfqs_open", "rfqs", ["close_at"], postgresql_where=sa.text("status = 'open'"))
    op.create_index("bids_latest", "bids", ["rfq_id", "carrier_key", sa.text("created_at desc")])
    op.create_index("logs_by_rfq", "activity_logs", ["rfq_id", sa.text("created_at desc")])


def downgrade():
    op.drop_table("activity_logs")
    op.drop_table("bids")
    op.drop_table("rfqs")
    op.execute("drop type log_kind, rfq_status, trigger_type")
    op.execute("drop sequence rfq_ref_seq")
