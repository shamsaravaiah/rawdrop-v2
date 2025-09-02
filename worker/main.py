import asyncio
from job_queue import get_jobs_from_redis
from processor import process_batch
from db import init_db

async def worker_loop(batch_size=100, max_concurrent=10, poll_interval=2):
    Session = await init_db()

    while True:
        jobs = await get_jobs_from_redis(batch_size=batch_size)
        if jobs:
            print(f"[WorkerLoop] Got {len(jobs)} jobs from Redis")
            try:
                await process_batch(jobs, Session, max_concurrent=max_concurrent)
            except Exception as e:
                print(f"[WorkerLoop] ❌ Error while processing batch: {e}")
        else:
            print("[WorkerLoop] No jobs, sleeping...")
            await asyncio.sleep(poll_interval)

if __name__ == "__main__":
    asyncio.run(worker_loop())
