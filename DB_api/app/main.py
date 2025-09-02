from fastapi import FastAPI, Query, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, text
from typing import Optional
from .db import get_session, ParsedResults
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="Reciva API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/vendors", response_model=list[str])
async def get_vendors(session: AsyncSession = Depends(get_session)):
    """
    Return distinct vendor names from the receipts table.
    """
    result = await session.execute(
        select(ParsedResults.vendor).distinct().order_by(ParsedResults.vendor)
    )
    vendors = [v for (v,) in result.all() if v]  # unpack tuples safely
    return vendors


@app.get("/results")
async def get_results(
    vendor: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    min_amount: Optional[float] = None,
    max_amount: Optional[float] = None,
    sort: Optional[str] = None,
    session: AsyncSession = Depends(get_session)
):
    query = select(ParsedResults)
    filters = []

    if vendor:
        filters.append(ParsedResults.vendor == vendor)
    if start_date and end_date:
        filters.append(ParsedResults.purchase_date.between(start_date, end_date))
    if min_amount:
        filters.append(ParsedResults.amount >= min_amount)
    if max_amount:
        filters.append(ParsedResults.amount <= max_amount)

    if filters:
        query = query.where(and_(*filters))

    # Sorting
    if sort == "amount_asc":
        query = query.order_by(ParsedResults.amount.asc())
    elif sort == "amount_desc":
        query = query.order_by(ParsedResults.amount.desc())
    elif sort == "date_asc":
        query = query.order_by(ParsedResults.purchase_date.asc())
    elif sort == "date_desc":
        query = query.order_by(ParsedResults.purchase_date.desc())

    rows = (await session.execute(query)).scalars().all()
    return [
        {
            "file_id": r.file_id,
            "purchase_date": str(r.purchase_date),
            "vendor": r.vendor,
            "amount": r.amount,
            "vat": r.vat,
            "file_path": r.file_path,
        }
        for r in rows
    ]


@app.delete("/results/clear")
async def clear_results(session: AsyncSession = Depends(get_session)):
    """
    Delete all rows from ParsedResults table.
    """
    try:
        await session.execute(text(f"DELETE FROM {ParsedResults.__tablename__}"))
        await session.commit()
        return {"status": "success", "message": "All results cleared"}
    except Exception as e:
        await session.rollback()
        return {"status": "error", "message": str(e)}
