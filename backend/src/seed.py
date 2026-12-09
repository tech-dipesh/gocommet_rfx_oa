import asyncio
from datetime import timedelta
from decimal import Decimal

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from src.infra.db import clock, engine
from src.rfqs.models import Bid, Kind, Log, Rfq, Status, Trigger
from src.rfqs.schema import IST
from src.rfqs.service import ist


async def fill(db: AsyncSession):
    await db.execute(text("truncate activity_logs, bids, rfqs"))
    await db.execute(text("alter sequence rfq_ref_seq restart"))
    now = await clock(db)
    at = lambda minutes: now + timedelta(minutes=minutes)
    day = lambda days: (now + timedelta(days=days)).astimezone(IST).date()
    rfqs = [
        Rfq(name="Nhava Sheva to Ludhiana, 2 x 40ft", start_at=at(-90), original_close=at(40), close_at=at(40), forced_close_at=at(60), pickup_date=day(4), trigger_window=10, extension=5, trigger=Trigger.rank_change, min_decrement=Decimal(500)),
        Rfq(name="Chennai to Bengaluru, 32ft FTL", start_at=at(-45), original_close=at(8), close_at=at(8), forced_close_at=at(23), pickup_date=day(2), trigger_window=10, extension=5, trigger=Trigger.bid, min_decrement=Decimal(250)),
        Rfq(name="Pune to Kolkata, 18 pallets", start_at=at(180), original_close=at(300), close_at=at(300), forced_close_at=at(330), pickup_date=day(6), trigger_window=15, extension=10, trigger=Trigger.l1_change),
        Rfq(name="Mundra to Delhi ICD, reefer 20ft", start_at=at(-1500), original_close=at(-1440), close_at=at(-1432), forced_close_at=at(-1432), pickup_date=day(1), trigger_window=10, extension=5, trigger=Trigger.bid, min_decrement=Decimal(300), status=Status.force_closed),
        Rfq(name="Ahmedabad to Hyderabad, 9 tonnes", start_at=at(-2950), original_close=at(-2880), close_at=at(-2880), forced_close_at=at(-2860), pickup_date=day(1), trigger_window=5, extension=5, trigger=Trigger.l1_change, status=Status.closed),
        Rfq(name="Kolkata to Guwahati, 14ft LCV", start_at=at(-4400), original_close=at(-4320), close_at=at(-4320), forced_close_at=at(-4300), pickup_date=day(1), trigger_window=10, extension=5, trigger=Trigger.bid, status=Status.closed),
    ]
    for rfq in rfqs: rfq.created_at = min(rfq.start_at, now)
    db.add_all(rfqs)
    await db.flush()
    bids = [
        (0, "Shree Ganesh Roadways", "41850", "2400", "1950", 6, -70),
        (0, "Konkan Cargo Movers", "40990", "2650", "1800", 7, -52),
        (0, "Northline Freight", "42300", "2100", "1750", 5, -31),
        (0, "Shree Ganesh Roadways", "40100", "2400", "1950", 6, -18),
        (1, "Vayu Express Logistics", "18750", "900", "650", 2, -30),
        (1, "Deccan Road Carriers", "18200", "1100", "700", 2, -20),
        (1, "Vayu Express Logistics", "17900", "900", "650", 2, -12),
        (3, "Kutch Coldchain", "63400", "3200", "2900", 3, -1490),
        (3, "Northline Freight", "64150", "2800", "2750", 3, -1462),
        (3, "Kutch Coldchain", "62700", "3200", "2900", 3, -1443),
        (3, "Northline Freight", "62200", "2800", "2750", 3, -1437),
        (4, "Deccan Road Carriers", "27350", "1500", "1200", 3, -2930),
        (4, "Konkan Cargo Movers", "26890", "1650", "1100", 4, -2905),
    ]
    for index, carrier, freight, origin, destination, transit, minutes in bids:
        rfq = rfqs[index]
        total = Decimal(freight) + Decimal(origin) + Decimal(destination)
        db.add(Bid(rfq_id=rfq.id, carrier=carrier, freight=Decimal(freight), origin=Decimal(origin), destination=Decimal(destination), transit_days=transit, valid_until=rfq.pickup_date + timedelta(days=7), created_at=at(minutes)))
        db.add(Log(rfq_id=rfq.id, kind=Kind.bid, message=f"{carrier} bid {total:,.2f}", meta={"carrier": carrier, "total": str(total)}, created_at=at(minutes)))
    reefer, ftl, empty = rfqs[3], rfqs[4], rfqs[5]
    db.add_all([
        Log(rfq_id=reefer.id, kind=Kind.extended, message=f"Extended by 5 min to {ist(at(-1435))}, bid received in the trigger window", meta={"old_close": at(-1440).isoformat(), "new_close": at(-1435).isoformat(), "trigger": "bid"}, created_at=at(-1443)),
        Log(rfq_id=reefer.id, kind=Kind.capped, message=f"Extended to the forced close, {ist(at(-1432))}, bid received in the trigger window", meta={"old_close": at(-1435).isoformat(), "new_close": at(-1432).isoformat(), "trigger": "bid"}, created_at=at(-1437)),
        Log(rfq_id=reefer.id, kind=Kind.force_closed, message=f"Force closed at {ist(at(-1432))}, L1 is Northline Freight at 67,750.00", meta={"close_at": at(-1432).isoformat(), "l1_carrier": "Northline Freight", "l1_total": "67750.00"}, created_at=at(-1432)),
        Log(rfq_id=ftl.id, kind=Kind.closed, message=f"Closed at {ist(at(-2880))}, L1 is Konkan Cargo Movers at 29,640.00", meta={"close_at": at(-2880).isoformat(), "l1_carrier": "Konkan Cargo Movers", "l1_total": "29640.00"}, created_at=at(-2880)),
        Log(rfq_id=empty.id, kind=Kind.closed, message=f"Closed at {ist(at(-4320))}, no bids were placed", meta={"close_at": at(-4320).isoformat()}, created_at=at(-4320)),
    ])


async def run():
    async with AsyncSession(engine) as db, db.begin():
        await fill(db)
    await engine.dispose()


def main():
    asyncio.run(run())
    print("seeded 6 rfqs")
