import redis
from .schemas import OCRJob

# Connect to Redis (docker-compose service name is "redis")
r = redis.Redis(host="redis", port=6379, decode_responses=True)

def push_job(queue: str, job: OCRJob):
    """Push a job into a Redis list (queue)."""
    r.rpush(queue, job.model_dump_json())

def pop_job(queue: str, timeout: int = 5) -> OCRJob | None:
    """Block until a job arrives, then return it."""
    data = r.blpop(queue, timeout=timeout)
    if data:
        _, job_str = data
        return OCRJob.model_validate_json(job_str)
    return None
