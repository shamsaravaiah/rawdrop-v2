#!/usr/bin/env python3
"""
LLM Client for Receipt Processing Worker System
Extracts receipt fields and returns raw JSON string for Pydantic validation
"""

import os
import json
import asyncio
from pathlib import Path
import google.generativeai as genai
from google.generativeai.types import HarmCategory, HarmBlockThreshold
import uuid
import re
from datetime import datetime

def normalize_date(date_str: str) -> str:
    """Normalize various Nordic date formats to strict YYYY-MM-DD"""
    if not date_str:
        return None

    # Common separators
    date_str = date_str.strip().replace("/", "-").replace(".", "-")

    # Try strict ISO first
    try:
        return datetime.strptime(date_str, "%Y-%m-%d").strftime("%Y-%m-%d")
    except ValueError:
        pass

    # Try DD-MM-YYYY
    try:
        return datetime.strptime(date_str, "%d-%m-%Y").strftime("%Y-%m-%d")
    except ValueError:
        pass

    # Try DD-MM-YY (assume 20YY, Nordic convention)
    try:
        d = datetime.strptime(date_str, "%d-%m-%y")
        if d.year < 2020:  # fix if LLM interpreted wrong century
            d = d.replace(year=d.year + 2000)
        return d.strftime("%Y-%m-%d")
    except ValueError:
        pass

    print(f"[WARNING] Could not normalize date: {date_str}, fallback to today")
    return datetime.now().strftime("%Y-%m-%d")







def setup_gemini_client(api_key=None):
    """Initialize Gemini client"""
    if not api_key:
        api_key = os.getenv("GEMINI_API_KEY", "AIzaSyB5rkb4rNHwNkekn0mXDqB0eWS3fQDXntI")

    genai.configure(api_key=api_key)
    return genai.GenerativeModel("gemini-1.5-flash")


async def extract_with_llm(file_path, api_key=None, file_id=None):
    """
    Extract receipt fields using LLM - main function called by processor
    Returns raw JSON string ready for Pydantic validation
    """
    if not file_id:
        file_id = str(uuid.uuid4())

    try:
        # Check if file exists
        if not Path(file_path).exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        # Init Gemini (sync call wrapped in thread pool)
        loop = asyncio.get_event_loop()
        model = await loop.run_in_executor(None, setup_gemini_client, api_key)

        # Upload file
        uploaded_file = await loop.run_in_executor(None, genai.upload_file, file_path)

        # Prompt
        prompt = """
Extract the following information from this receipt/invoice and return ONLY JSON:

{
  "vendor": "string (never null, must guess a name from header/logo or issuer)",
  "purchase_date": "string YYYY-MM-DD (never null, choose the most likely invoice/transaction date)",
  "amount": "float",
  "vat": "float or null"
}

Rules for purchase_date (CRITICAL - Nordic Region Context):
- Always return dates in strict ISO 8601: YYYY-MM-DD
- Current year is 2025. We are in Sweden/Nordic region.
- For 2-digit years (YY), assume 20YY format (e.g., 25 = 2025, 24 = 2024, 23 = 2023)
- For ambiguous formats like "25-05-06" or "06-05-25":
  * In Nordic countries, DD-MM-YY format is standard
  * So "25-05-06" = 25th May 2006 becomes 2025-05-06 (6th May 2025)
  * So "06-05-25" = 6th May 2025 becomes 2025-05-06
- Common Nordic date patterns to recognize:
  * DD-MM-YYYY or DD/MM/YYYY or DD.MM.YYYY
  * DD-MM-YY or DD/MM/YY or DD.MM.YY
  * YYYY-MM-DD (ISO format, use as-is)
- Date field priority (choose in this order):
  1. "Faktureringsdatum" (Invoice Date - Swedish)
  2. "Fakturadatum" (Invoice Date - Swedish) 
  3. "Datum" (Date - Swedish/Norwegian)
  4. "Invoice Date" / "Purchase Date" / "Transaction Date"
  5. Any date that appears to be a transaction/purchase date
- NEVER use "Förfallodatum" (Due Date), "Leveransdatum" (Delivery Date), "Skatteperiod" (Tax Period)
- If multiple transaction dates exist, choose the EARLIEST one
- If no clear date exists, use current date (2025-08-28) as fallback
- Year validation: if parsed year is before 2020 or after 2025, reconsider the format interpretation

Rules:
- Vendor must always be filled. If unclear, use the most prominent brand or header text.
- Purchase_date must always be filled and in YYYY-MM-DD format.
- Amount must always be numeric (total amount including VAT if present).
- VAT can be null only if no tax information is present.
- Return ONLY the JSON object, no text or markdown.

Examples of Nordic date interpretation:
- "25-05-06" → "2025-05-06" (6th May 2025)
- "06.05.25" → "2025-05-06" (6th May 2025)  
- "19/05/24" → "2024-05-19" (19th May 2024)
- "2025-05-06" → "2025-05-06" (already correct ISO format)
"""

        # Generate response
        response = await loop.run_in_executor(
            None,
            lambda: model.generate_content(
                [prompt, uploaded_file],
                safety_settings={
                    HarmCategory.HARM_CATEGORY_HATE_SPEECH: HarmBlockThreshold.BLOCK_NONE,
                    HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT: HarmBlockThreshold.BLOCK_NONE,
                    HarmCategory.HARM_CATEGORY_SEXUALLY_EXPLICIT: HarmBlockThreshold.BLOCK_NONE,
                    HarmCategory.HARM_CATEGORY_HARASSMENT: HarmBlockThreshold.BLOCK_NONE,
                },
            ),
        )

        # Clean up uploaded file
        try:
            await loop.run_in_executor(None, genai.delete_file, uploaded_file.name)
        except Exception:
            pass

        # --- SAFE RESPONSE EXTRACTION ---
        response_text = getattr(response, "text", None)

        if not response_text and getattr(response, "candidates", None):
            try:
                parts = response.candidates[0].content.parts
                for p in parts:
                    if hasattr(p, "text") and p.text:
                        response_text = p.text
                        break
            except Exception:
                raise ValueError("Gemini response has no usable text content")

        if not response_text:
            raise ValueError("Gemini returned an empty response")

        response_text = response_text.strip()

        # Remove markdown formatting if present
        if response_text.startswith("```json"):
            response_text = response_text.replace("```json", "").replace("```", "").strip()
        elif response_text.startswith("```"):
            response_text = response_text.replace("```", "").strip()

        # --- JSON VALIDATION ---
        try:
            parsed = json.loads(response_text)
        except json.JSONDecodeError:
            raise ValueError(f"LLM returned invalid JSON: {response_text}")

        # Basic date validation
        purchase_date = parsed.get("purchase_date")
        if purchase_date:
            # Check if date follows YYYY-MM-DD format and year is reasonable
            try:
                year = int(purchase_date.split('-')[0])
                if year < 2020 or year > 2025:
                    print(f"[WARNING] Unusual year detected: {year} in date {purchase_date}")
            except (ValueError, IndexError):
                print(f"[WARNING] Invalid date format: {purchase_date}")

        # Ensure result has metadata
        result = {
            "file_id": file_id,
            "file_path": file_path,
            "vendor": parsed.get("vendor"),
            "purchase_date": parsed.get("purchase_date"),
            "amount": parsed.get("amount"),
            "vat": parsed.get("vat"),
        }

        return json.dumps(result)

    except Exception as e:
        print(f"[LLM Client] Error processing {file_path}: {e}")
        raise


# Legacy sync wrapper
def extract_receipt_fields(file_id, file_path, api_key=None):
    try:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        raw_json = loop.run_until_complete(extract_with_llm(file_path, api_key, file_id))

        return {
            "file_id": file_id,
            "file_path": file_path,
            "success": True,
            "error": None,
            "raw_json": raw_json,
        }
    except Exception as e:
        return {
            "file_id": file_id,
            "file_path": file_path,
            "success": False,
            "error": str(e),
            "raw_json": None,
        }
    finally:
        loop.close()


# CLI test
async def main():
    import sys

    if len(sys.argv) < 2:
        print("Usage: python llm_client.py <file_path>")
        sys.exit(1)

    file_path = sys.argv[1]

    try:
        raw_json = await extract_with_llm(file_path)
        print("Raw JSON output:")
        print(raw_json)

        parsed = json.loads(raw_json)
        print("\nParsed structure:")
        print(json.dumps(parsed, indent=2))

    except Exception as e:
        print(f"Error: {e}")


if __name__ == "__main__":
    asyncio.run(main())