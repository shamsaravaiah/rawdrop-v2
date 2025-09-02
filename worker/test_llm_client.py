# test_llm_client.py
import asyncio
from llm_client import extract_with_llm

async def main():
    file_path = "/Users/sham_sara/Desktop/rawdrop-v2/input/ClasolsonTech.pdf"
    print(f"➡️ Sending {file_path} to Gemini...")

    try:
        result = extract_with_llm(file_path)
        print("✅ Gemini Response:")
        print(result)
    except Exception as e:
        print(f"❌ Error while calling LLM: {e}")

if __name__ == "__main__":
    asyncio.run(main())
