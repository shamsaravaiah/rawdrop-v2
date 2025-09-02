# test_llm_client_file.py
import asyncio
import os
import yaml
import httpx

# Load API key from config.yaml
with open("config.yaml") as f:
    settings = yaml.safe_load(f)

API_KEY = settings["llm"]["api_key"]
ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent"


async def call_llm_with_file(file_path: str):
    # If text file, read contents, else fake some text
    if file_path.endswith(".txt"):
        with open(file_path, "r") as f:
            file_text = f.read()
    else:
        file_text = f"This is a placeholder text for file: {os.path.basename(file_path)}"

    system_prompt = """
    You are a receipt parser.
    Extract the following fields from the provided receipt text:
    - date (YYYY-MM-DD)
    - vendor
    - amount
    - vat

    Respond ONLY with JSON.
    """

    request_body = {
        "contents": [
            {"parts": [{"text": system_prompt}]},
            {"parts": [{"text": file_text}]}
        ]
    }

    async with httpx.AsyncClient(timeout=60.0) as client:
        resp = await client.post(
            ENDPOINT,
            params={"key": API_KEY},
            headers={"Content-Type": "application/json"},
            json=request_body,
        )
        resp.raise_for_status()
        return resp.json()


async def main():
    file_path = "../input/ClasolsonTech.pdf"  # change if needed
    print(f"➡️ Sending {file_path} (as text fallback) to Gemini...")
    try:
        result = await call_llm_with_file(file_path)
        print("✅ Got response from Gemini:")
        print(result)
    except Exception as e:
        print(f"❌ Error while calling LLM: {e}")


if __name__ == "__main__":
    asyncio.run(main())
