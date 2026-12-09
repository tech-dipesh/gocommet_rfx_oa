from datetime import UTC, date, datetime, timedelta, timezone
from decimal import Decimal
from typing import Annotated

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    ValidationInfo,
    field_validator,
)

from src.rfqs.models import Trigger

IST = timezone(timedelta(hours=5, minutes=30))
Money = Annotated[Decimal, Field(ge=0, max_digits=12, decimal_places=2)]


class RfqIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    name: str = Field(min_length=3, max_length=120)
    start_at: AwareDatetime
    close_at: AwareDatetime
    forced_close_at: AwareDatetime
    pickup_date: date
    trigger_window: int = Field(ge=1)
    extension: int = Field(ge=1)
    trigger: Trigger
    min_decrement: Money = Decimal(0)

    @field_validator("start_at")
    @classmethod
    def not_past(cls, start: datetime) -> datetime:
        if start < datetime.now(UTC) - timedelta(minutes=1): raise ValueError("Please enter a start time that isn't in the past")
        return start

    @field_validator("close_at")
    @classmethod
    def after_start(cls, close: datetime, info: ValidationInfo) -> datetime:
        start = info.data.get("start_at")
        if start and close <= start: raise ValueError("Please enter a close time after the start time")
        return close

    @field_validator("forced_close_at")
    @classmethod
    def after_close(cls, forced: datetime, info: ValidationInfo) -> datetime:
        close = info.data.get("close_at")
        if close and forced <= close: raise ValueError("Please enter a forced close time later than the close time")
        return forced

    @field_validator("pickup_date")
    @classmethod
    def after_forced(cls, pickup: date, info: ValidationInfo) -> date:
        forced = info.data.get("forced_close_at")
        if forced and pickup < forced.astimezone(IST).date(): raise ValueError("Please enter a pickup date on or after the forced close date")
        return pickup


class BidIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    carrier: str = Field(min_length=2, max_length=80)
    freight: Money
    origin: Money
    destination: Money
    transit_days: int = Field(ge=1)
    valid_until: date

    @field_validator("destination")
    @classmethod
    def total_above_zero(cls, destination: Decimal, info: ValidationInfo) -> Decimal:
        if info.data.get("freight", 1) + info.data.get("origin", 0) + destination <= 0: raise ValueError("Please enter charges that add up to more than zero")
        return destination
