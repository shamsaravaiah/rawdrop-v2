


import os
import requests
from PyPDF2 import PdfReader, PdfWriter
from pdf2image import convert_from_path
from PIL import Image


file_path = "/Users/sham_sara/Downloads/kvitto2 (1).pdf"


# ==== CONFIG ====
API_KEY = "AIzaSyB5rkb4rNHwNkekn0mXDqB0eWS3fQDXntI"
ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent"

INPUT_PDF = file_path = "/Users/sham_sara/Downloads/kvitto2 (1).pdf"
OUTPUT_FOLDER = "files"
os.makedirs(OUTPUT_FOLDER, exist_ok=True)


def extract_verification_code(image_path):
    """Send image to Gemini API and extract handwritten verification code."""
    with open(image_path, "rb") as f:
        img_bytes = f.read()

    # Gemini API expects multipart for images
    headers = {"Authorization": f"Bearer {API_KEY}"}
    files = {
        "file": ("page.png", img_bytes, "image/png"),
    }
    data = {
        "contents": [
            {
                "parts": [
                    {"text": "You are given a page from a scanned document. "
                             "Extract ONLY the handwritten verification code "
                             "written at the top-right corner. "
                             "Return just the code, nothing else."}
                ]
            }
        ]
    }

    response = requests.post(
        ENDPOINT,
        headers=headers,
        params={"key": API_KEY},
        json=data,
    )

    if response.status_code != 200:
        print("Gemini API error:", response.text)
        return None

    try:
        result = response.json()
        return result["candidates"][0]["content"]["parts"][0]["text"].strip()
    except Exception as e:
        print("Parse error:", e, response.text)
        return None


def split_and_rename(input_pdf, output_folder):
    reader = PdfReader(input_pdf)
    total_pages = len(reader.pages)

    print(f"Total pages found: {total_pages}")

    for i in range(total_pages):
        # Save single page PDF
        writer = PdfWriter()
        writer.add_page(reader.pages[i])
        temp_pdf = os.path.join(output_folder, f"temp_page_{i+1}.pdf")
        with open(temp_pdf, "wb") as f:
            writer.write(f)

        # Convert to image
        images = convert_from_path(temp_pdf)
        page_img = images[0]
        img_path = os.path.join(output_folder, f"temp_page_{i+1}.png")
        page_img.save(img_path, "PNG")

        # Extract code with Gemini
        code = extract_verification_code(img_path)
        if not code:
            code = f"page_{i+1}"  # fallback
        print(f"Page {i+1}: Extracted code = {code}")

        # Rename final PDF
        final_pdf = os.path.join(output_folder, f"{code}.pdf")
        os.rename(temp_pdf, final_pdf)

        # Cleanup image
        os.remove(img_path)


if __name__ == "__main__":
    split_and_rename(INPUT_PDF, OUTPUT_FOLDER)
    print("✅ Splitting and renaming complete.")
