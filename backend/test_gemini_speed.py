import asyncio
import time

from langchain_google_genai import ChatGoogleGenerativeAI
from src.core.config import settings


async def main():
    llm = ChatGoogleGenerativeAI(
        model=settings.GEMINI_MODEL,
        google_api_key=settings.GOOGLE_API_KEY,
        temperature=0,
        max_output_tokens=100,
        timeout=30,
        max_retries=0,
    )

    start = time.perf_counter()
    print("Sending request to Gemini...")

    try:
        response = await asyncio.wait_for(
            llm.ainvoke("Reply with only: Hello"),
            timeout=35,
        )

        print("Response:", response.content)
        print(f"Time taken: {time.perf_counter() - start:.2f} seconds")

    except Exception as e:
        print(f"Error after {time.perf_counter() - start:.2f} seconds:")
        print(type(e).__name__, str(e))


if __name__ == "__main__":
    asyncio.run(main())