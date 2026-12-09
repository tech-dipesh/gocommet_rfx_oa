from datetime import datetime
from uuid import UUID

from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from src.infra.db import clock
from src.infra.errors import AppError
from src.rfqs.models import Bid, Kind, Log, Rfq, Status
from src.rfqs.rules import ceiling, in_window, live_status, next_close, reason
from src.rfqs.schema import IST, BidIn, RfqIn

RANKING = text("""
    with latest as (
        select distinct on (carrier_key) * from bids
        where rfq_id = :id
        order by carrier_key, created_at desc
    )
    select *, row_number() over (order by total, created_at) as rank
    from latest
    order by rank
""")

SWEEP = text("""
    update rfqs
    set status = (case when close_at >= forced_close_at then 'force_closed' else 'closed' end)::rfq_status
    where id in (
        select id from rfqs
        where status = 'open' and close_at <= clock_timestamp()
        for update skip locked
    )
    returning id, status, close_at
""")

BLOCKED = {"scheduled": "Bidding hasn't started yet", "closed": "Bidding is closed for this auction", "force_closed": "Bidding is closed, the auction hit its forced close"}


def ist(at: datetime) -> str:
    return at.astimezone(IST).strftime("%d %b, %I:%M %p IST")


def as_dict(rfq: Rfq, at: datetime) -> dict:
    return {**{col.key: getattr(rfq, col.key) for col in Rfq.__table__.columns}, "status": live_status(rfq, at)}


def log(db: AsyncSession, rfq_id: UUID, kind: Kind, message: str, **meta: str):
    db.add(Log(rfq_id=rfq_id, kind=kind, message=message, meta=meta))


async def ranking(db: AsyncSession, rfq_id: UUID) -> list[dict]:
    rows = (await db.execute(RANKING, {"id": rfq_id})).mappings().all()
    return [dict(row) for row in rows]


async def find(db: AsyncSession, rfq_id: UUID, lock: bool = False) -> Rfq:
    query = select(Rfq).where(Rfq.id == rfq_id)
    rfq = await db.scalar(query.with_for_update() if lock else query)
    if not rfq: raise AppError(404, "rfq not found")
    return rfq


async def create(db: AsyncSession, body: RfqIn) -> dict:
    rfq = Rfq(**body.model_dump(), original_close=body.close_at)
    db.add(rfq)
    await db.flush()
    await db.refresh(rfq)
    return as_dict(rfq, await clock(db))


async def listing(db: AsyncSession) -> list[dict]:
    lowest = select(func.min(Bid.total)).where(Bid.rfq_id == Rfq.id).scalar_subquery()
    rows = await db.execute(select(Rfq, lowest.label("lowest")).order_by(Rfq.created_at.desc(), Rfq.ref.desc()))
    at = await clock(db)
    return [{**as_dict(rfq, at), "lowest": low} for rfq, low in rows]


async def details(db: AsyncSession, rfq_id: UUID) -> dict:
    rfq = await find(db, rfq_id)
    logs = await db.scalars(select(Log).where(Log.rfq_id == rfq_id).order_by(Log.created_at.desc()))
    entries = [{"kind": entry.kind, "message": entry.message, "meta": entry.meta, "created_at": entry.created_at} for entry in logs]
    return {"rfq": as_dict(rfq, await clock(db)), "ranking": await ranking(db, rfq_id), "logs": entries}


async def place_bid(db: AsyncSession, rfq_id: UUID, body: BidIn) -> dict:
    rfq = await find(db, rfq_id, lock=True)
    at = await clock(db)
    status = live_status(rfq, at)
    if status != "active": raise AppError(409, BLOCKED[status])
    if body.valid_until < rfq.pickup_date: raise AppError(422, {"valid_until": f"Please enter a quote validity on or after the pickup date, {rfq.pickup_date}"})
    before = await ranking(db, rfq_id)
    previous = next((row for row in before if row["carrier_key"] == body.carrier.lower()), None)
    total = body.freight + body.origin + body.destination
    limit = previous and ceiling(previous["total"], rfq.min_decrement)
    if limit is not None and total > limit: raise AppError(422, {"total": f"Please enter a total of {limit:,.2f} or less, your last bid was {previous['total']:,.2f}"})
    db.add(Bid(rfq_id=rfq_id, created_at=at, **body.model_dump()))
    log(db, rfq_id, Kind.bid, f"{body.carrier} bid {total:,.2f}", carrier=body.carrier, total=str(total))
    await db.flush()
    after = await ranking(db, rfq_id)
    why = in_window(rfq, at) and rfq.close_at < rfq.forced_close_at and reason(rfq.trigger, before, after)
    if why:
        old, new = rfq.close_at, next_close(rfq)
        capped = new == rfq.forced_close_at
        rfq.close_at = new
        message = f"Extended to the forced close, {ist(new)}, {why}" if capped else f"Extended by {rfq.extension} min to {ist(new)}, {why}"
        log(db, rfq_id, Kind.capped if capped else Kind.extended, message, old_close=old.isoformat(), new_close=new.isoformat(), trigger=rfq.trigger)
    return {"extended": bool(why), "close_at": rfq.close_at, "ranking": after}


async def sweep(db: AsyncSession) -> int:
    rows = (await db.execute(SWEEP)).mappings().all()
    for row in rows:
        top = await ranking(db, row["id"])
        winner = f"L1 is {top[0]['carrier']} at {top[0]['total']:,.2f}" if top else "no bids were placed"
        label = "Force closed" if row["status"] == Status.force_closed else "Closed"
        meta = {"close_at": row["close_at"].isoformat(), "l1_carrier": top[0]["carrier"], "l1_total": str(top[0]["total"])} if top else {"close_at": row["close_at"].isoformat()}
        log(db, row["id"], Kind(row["status"]), f"{label} at {ist(row['close_at'])}, {winner}", **meta)
    return len(rows)
