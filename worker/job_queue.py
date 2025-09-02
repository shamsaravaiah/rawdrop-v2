import redis.asyncio as redis
import json
import yaml

with open("config.yaml") as f:
    settings = yaml.safe_load(f)

REDIS_ADDR = settings["redis"]["addr"]
QUEUE_NAME = settings["redis"]["queue"]

async def get_jobs_from_redis(batch_size=10):
    client = redis.from_url(REDIS_ADDR)
    jobs = []
    for _ in range(batch_size):
        job = await client.lpop(QUEUE_NAME)
        if not job:
            break
        jobs.append(json.loads(job))
    return jobs
