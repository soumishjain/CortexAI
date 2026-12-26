import json
import re

from langchain_core.messages import HumanMessage, SystemMessage


async def extract_memories(llm, message: str) -> list[dict]:
    prompt = """
You are a long-term memory extraction system.

Extract only explicit, useful and relatively stable facts about the user.

Categories:
- preference
- project
- goal
- personal_fact
- instruction

Rules:
1. Never invent facts.
2. Ignore temporary questions and ordinary conversation.
3. Extract only facts explicitly stated by the user.
4. Return an empty list if there is nothing worth remembering.
5. If a user corrects an earlier fact, return the updated value.
6. Keep keys short and specific.

Return ONLY valid JSON in this exact format:
{
  "memories": [
    {
      "category": "project",
      "key": "CortexAI tech stack",
      "value": "FastAPI and PostgreSQL"
    }
  ]
}
"""

    response = await llm.ainvoke([
        SystemMessage(content=prompt),
        HumanMessage(content=message),
    ])

    content = response.content

    if isinstance(content, list):
        content = "".join(
            item.get("text", "")
            for item in content
            if isinstance(item, dict)
        )

    content = str(content).strip()
    content = re.sub(r"^```(?:json)?\s*", "", content)
    content = re.sub(r"\s*```$", "", content)

    try:
        data = json.loads(content)
    except json.JSONDecodeError:
        return []

    memories = data.get("memories", [])

    if not isinstance(memories, list):
        return []

    valid_categories = {
        "preference",
        "project",
        "goal",
        "personal_fact",
        "instruction",
    }

    cleaned = []

    for item in memories:
        if not isinstance(item, dict):
            continue

        category = item.get("category")
        key = item.get("key")
        value = item.get("value")

        if (
            category in valid_categories
            and isinstance(key, str)
            and isinstance(value, str)
            and key.strip()
            and value.strip()
        ):
            cleaned.append({
                "category": category,
                "key": key.strip()[:150],
                "value": value.strip(),
            })

    return cleaned