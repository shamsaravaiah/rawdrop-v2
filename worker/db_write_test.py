# test_db_insert.py
import asyncio
from datetime import date
from db import init_db, ParsedResults

async def test():
    Session = await init_db()
    async with Session() as session:
        async with session.begin():
            session.add(ParsedResults(
                file_id="manual123",
                purchase_date=date(2025, 8, 20),  # ✅ correct type
                vendor="TestVendor",
                amount=123.45,
                vat=25.0,
                file_path="./input/test.pdf"
            ))
    print("✅ Inserted test row into DB")

asyncio.run(test())
