
from typing import Literal
import re

from pydantic import BaseModel, Field
from langchain_google_genai import ChatGoogleGenerativeAI

from src.core.config import settings


answer_llm = ChatGoogleGenerativeAI(
    model=settings.GEMINI_MODEL,
    google_api_key=settings.GOOGLE_API_KEY,
    temperature=0,
    max_output_tokens=settings.MAX_OUTPUT_TOKENS,
)


class RouteDecision(BaseModel):
    """Structured routing decision for CortexAI."""

    route: Literal[
        "direct",
        "web_research",
        "document_rag",
    ] = Field(
        description=(
            "Choose direct for general questions and personal memory, "
            "web_research for current or externally researched information, "
            "and document_rag for questions about user-provided documents."
        )
    )

    reason: str = Field(
        description="Brief explanation for selecting this route."
    )


router_llm = ChatGoogleGenerativeAI(
    model=settings.GEMINI_MODEL,
    google_api_key=settings.GOOGLE_API_KEY,
    temperature=0,
).with_structured_output(RouteDecision)


async def route_query(query: str) -> RouteDecision:
    """Classify a user query into one of CortexAI's routes."""

    normalized_query = query.lower().strip()

    personal_follow_up_patterns = [
        r"\bwhat(?:'s| is) my name\b",
        r"\bdo you remember my name\b",
        r"\bwhat did i (?:say|tell you)\b",
        r"\bwhat were we discussing\b",
        r"\bwhat did we discuss\b",
        r"\bwhat do you remember about me\b",
        r"\bwhat are my preferences\b",
        r"\bwhat is my goal\b",
        r"\bwhat project am i working on\b",
        r"\bwhat tech stack am i using\b",
        r"\bwhich language do i prefer\b",
        r"\bremember my\b",
    ]

    if any(
        re.search(pattern, normalized_query)
        for pattern in personal_follow_up_patterns
    ):
        return RouteDecision(
            route="direct",
            reason="The query asks about personal or conversation memory.",
        )

    prompt = f"""
You are the routing component of CortexAI.

Select exactly one route:

- direct: general questions, conversational follow-ups,
  and questions about stored personal memory.
- web_research: current information or external web research.
- document_rag: questions requiring retrieval from user-provided documents.

Rules:
1. Do not choose document_rag unless the request concerns
   user-provided documents.
2. Do not choose web_research unless external research is needed.
3. Personal memory questions must use direct.

User query:
{query}
"""

    return await router_llm.ainvoke(prompt)
