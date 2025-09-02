# ocr_client.py
import io
import yaml
import asyncio
from google.cloud import vision

with open("config.yaml") as f:
    settings = yaml.safe_load(f)

client = vision.ImageAnnotatorClient()

async def extract_text_with_ocr(file_path: str) -> str:
    """
    Async wrapper around Google Vision OCR.
    """
    loop = asyncio.get_event_loop()

    def _run():
        with io.open(file_path, "rb") as image_file:
            content = image_file.read()
        image = vision.Image(content=content)
        response = client.document_text_detection(image=image)
        if response.error.message:
            raise RuntimeError(response.error.message)
        return response.full_text_annotation.text

    return await loop.run_in_executor(None, _run)
