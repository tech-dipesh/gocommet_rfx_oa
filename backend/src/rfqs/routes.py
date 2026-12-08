from uuid import UUID

from fastapi import APIRouter

from src.infra.db import Db
from src.rfqs import service
from src.rfqs.schema import BidIn, RfqIn


router = APIRouter(prefix="/rfqs")


@router.post("", status_code=201)
async def create(body: RfqIn, db: Db): return await service.create(db, body)


@router.get("")
async def listing(db: Db): return await service.listing(db)


@router.get("/{rfq_id}")
async def details(rfq_id: UUID, db: Db): return await service.details(db, rfq_id)


@router.post("/{rfq_id}/bids", status_code=201)
async def bid(rfq_id: UUID, body: BidIn, db: Db): return await service.place_bid(db, rfq_id, body)
