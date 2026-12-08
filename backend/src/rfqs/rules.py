from datetime import datetime, timedelta
from decimal import Decimal

from src.rfqs.models import Rfq, Status, Trigger


def live_status(rfq: Rfq, at: datetime) -> str:
    if rfq.status != Status.open: return rfq.status
    if at < rfq.start_at: return "scheduled"
    if at < rfq.close_at: return "active"
    return "force_closed" if rfq.close_at >= rfq.forced_close_at else "closed"


def ceiling(previous: Decimal, decrement: Decimal) -> Decimal:
    return previous - max(decrement, Decimal("0.01"))


def in_window(rfq: Rfq, at: datetime) -> bool:
    return rfq.close_at - timedelta(minutes=rfq.trigger_window) <= at < rfq.close_at


def reason(trigger: Trigger, before: list[dict], after: list[dict]) -> str | None:
    old = {row["carrier_key"]: row["rank"] for row in before}
    match trigger:
        case Trigger.bid:
            return "bid received in the trigger window"
        case Trigger.rank_change:
            pushed = next((row for row in after if row["carrier_key"] in old and row["rank"] > old[row["carrier_key"]]), None)
            return pushed and f"rank changed, {pushed['carrier']} moved from L{old[pushed['carrier_key']]} to L{pushed['rank']}"
        case Trigger.l1_change:
            changed = before and after[0]["carrier_key"] != before[0]["carrier_key"]
            return f"L1 changed, {after[0]['carrier']} took it from {before[0]['carrier']}" if changed else None


def next_close(rfq: Rfq) -> datetime:
    return min(rfq.close_at + timedelta(minutes=rfq.extension), rfq.forced_close_at)
