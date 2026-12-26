import asyncio

from src.core.events import emit_event


def extract_chunk_text(chunk):

    content = chunk.content

    if isinstance(content, str):
        return content

    if isinstance(content, list):

        return "".join(
            block["text"]
            for block in content
            if isinstance(block, dict)
            and block.get("type") == "text"
            and isinstance(block.get("text"), str)
        )

    return ""


async def stream_final_answer(
    model,
    messages,
    timeout=60,
):

    parts = []

    await emit_event(
        "answer_started",
        message="Generating final response.",
    )

    async with asyncio.timeout(timeout):

        async for chunk in model.astream(messages):

            text = extract_chunk_text(chunk)

            if not text:
                continue

            parts.append(text)

            await emit_event(
                "answer_delta",
                text=text,
            )

    answer = "".join(parts).strip()

    if not answer:
        raise RuntimeError("Model returned an empty response.")

    await emit_event("answer_completed")

    return answer