# queues/schemas.py
from pydantic import BaseModel

class OCRJob(BaseModel):
    file_id: str
    path: str
