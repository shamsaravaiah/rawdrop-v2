# processor.py
import asyncio
import backoff
from datetime import date
from schemas import ParsedResult
from llm_client import extract_with_llm
from db import ParsedResults

@backoff.on_exception(backoff.expo, Exception, max_tries=3)
async def process_job(job, Session):
    file_id = job["file_id"]
    file_path = job["path"]

    print(f"[Worker] Starting job {file_id} for {file_path}")

    try:
        # Step 1: LLM call
        raw_json = await extract_with_llm(file_path)
        print(f"[Worker] Raw JSON from LLM: {raw_json}")

        # Step 2: Validate with Pydantic
        parsed = ParsedResult.parse_raw(raw_json)
        print(f"[Worker] Parsed result: {parsed}")

        # ✅ Step 2.5: Ensure safe defaults
        vendor = parsed.vendor if parsed.vendor else "Unknown Vendor"
        purchase_date = parsed.purchase_date if parsed.purchase_date else date.today()
        amount = parsed.amount if parsed.amount else 0.0
        vat = parsed.vat if parsed.vat is not None else 0.0

        # Step 3: Store in DB
        async with Session() as session:
            async with session.begin():
                session.add(ParsedResults(
                    file_id=file_id,
                    purchase_date=purchase_date,
                    vendor=vendor,
                    amount=amount,
                    vat=vat,
                    file_path=file_path
                ))
        print(f"[Worker] ✅ Job {file_id} inserted into DB")

    except Exception as e:
        print(f"[Worker] ❌ Job {file_id} failed: {e}")
        raise

async def process_batch(jobs, Session, max_concurrent=5):
    sem = asyncio.Semaphore(max_concurrent)

    async def sem_job(job):
        async with sem:
            await process_job(job, Session)

    await asyncio.gather(*(sem_job(job) for job in jobs))
