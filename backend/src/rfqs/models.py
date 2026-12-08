from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    Computed,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Numeric,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Trigger(StrEnum):
    bid = "bid"
    rank_change = "rank_change"
    l1_change = "l1_change"


class Status(StrEnum):
    open = "open"
    closed = "closed"
    force_closed = "force_closed"


class Kind(StrEnum):
    bid = "bid"
    extended = "extended"
    capped = "capped"
    closed = "closed"
    force_closed = "force_closed"


class Base(DeclarativeBase):
    type_annotation_map = {datetime: DateTime(timezone=True), Decimal: Numeric(12, 2)}


class Rfq(Base):
    __tablename__ = "rfqs"
    __table_args__ = (
        CheckConstraint("start_at < original_close", name="start_before_close"),
        CheckConstraint("original_close < forced_close_at", name="forced_after_close"),
        CheckConstraint("close_at >= original_close and close_at <= forced_close_at", name="close_in_range"),
        CheckConstraint("trigger_window >= 1 and extension >= 1", name="window_and_extension"),
        CheckConstraint("min_decrement >= 0", name="decrement_not_negative"),
    )
    id: Mapped[UUID] = mapped_column(primary_key=True, server_default=func.gen_random_uuid())
    ref: Mapped[str] = mapped_column(unique=True, server_default=text("'RFQ-' || nextval('rfq_ref_seq')"))
    name: Mapped[str]
    start_at: Mapped[datetime]
    original_close: Mapped[datetime]
    close_at: Mapped[datetime]
    forced_close_at: Mapped[datetime]
    pickup_date: Mapped[date]
    trigger_window: Mapped[int]
    extension: Mapped[int]
    trigger: Mapped[Trigger] = mapped_column(Enum(Trigger, name="trigger_type"))
    min_decrement: Mapped[Decimal] = mapped_column(server_default="0")
    status: Mapped[Status] = mapped_column(Enum(Status, name="rfq_status"), server_default="open")
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class Bid(Base):
    __tablename__ = "bids"
    __table_args__ = (
        CheckConstraint("freight >= 0 and origin >= 0 and destination >= 0", name="charges_not_negative"),
        CheckConstraint("freight + origin + destination > 0", name="total_positive"),
        CheckConstraint("transit_days >= 1", name="transit_at_least_a_day"),
        CheckConstraint("carrier_key <> ''", name="carrier_not_empty"),
    )
    id: Mapped[UUID] = mapped_column(primary_key=True, server_default=func.gen_random_uuid())
    rfq_id: Mapped[UUID] = mapped_column(ForeignKey("rfqs.id", ondelete="CASCADE"))
    carrier: Mapped[str]
    carrier_key: Mapped[str] = mapped_column(Computed("lower(btrim(carrier))", persisted=True))
    freight: Mapped[Decimal]
    origin: Mapped[Decimal]
    destination: Mapped[Decimal]
    total: Mapped[Decimal] = mapped_column(Computed("freight + origin + destination", persisted=True))
    transit_days: Mapped[int]
    valid_until: Mapped[date]
    created_at: Mapped[datetime]


class Log(Base):
    __tablename__ = "activity_logs"
    id: Mapped[UUID] = mapped_column(primary_key=True, server_default=func.gen_random_uuid())
    rfq_id: Mapped[UUID] = mapped_column(ForeignKey("rfqs.id", ondelete="CASCADE"))
    kind: Mapped[Kind] = mapped_column(Enum(Kind, name="log_kind"))
    message: Mapped[str]
    meta: Mapped[dict[str, str]] = mapped_column(JSONB, server_default="{}")
    created_at: Mapped[datetime] = mapped_column(server_default=func.clock_timestamp())


Index("rfqs_open", Rfq.close_at, postgresql_where=text("status = 'open'"))
Index("bids_latest", Bid.rfq_id, Bid.carrier_key, Bid.created_at.desc())
Index("logs_by_rfq", Log.rfq_id, Log.created_at.desc())
