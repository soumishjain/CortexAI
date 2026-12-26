from typing import Literal
from uuid import UUID

from typing_extensions import TypedDict
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import END, START, StateGraph

from src.agents.router import route_query, answer_llm
from src.agents.web_research import research_web
from src.agents.rag.answer import answer_from_document
from src.agents.vision import answer_image_question
from src.agents.react_agent import run_react_agent
from src.agents.planner import run_planner_executor


class AgentState(TypedDict):
    query: str
    route: Literal[
        "auto",
        "direct",
        "web_research",
        "document_rag",
        "image_understanding",
        "react",
    ]
    reason: str
    answer: str
    context: list
    sources: list[dict[str, str]]
    document_id: str | None
    image_bytes: bytes | None
    image_mime_type: str | None
    steps: list[dict]
    plan : dict
    mode : str
    workflow_completed: bool | None
    tool_calls_used: int


async def router_node(state: AgentState) -> dict:

    if state.get("image_bytes"):
        return {
            "route": "image_understanding",
            "reason": "Image supplied with request.",
        }

    provided_route = state.get("route")

    if provided_route in {
        "direct",
        "web_research",
        "document_rag",
        "image_understanding",
    }:
        return {
            "route": provided_route,
            "reason": "Explicitly selected route.",
        }

    return {
        "route": "react",
        "reason": "Dynamic agentic tool orchestration.",
    }

async def direct_answer_node(state: AgentState) -> dict:
    """Answer general questions using conversation context."""

    messages = [
        SystemMessage(
            content=(
                "You are CortexAI, an AI research and knowledge assistant. "
                "Use the supplied conversation context to answer follow-up "
                "questions. Do not claim to have searched the web or read "
                "documents unless that actually happened."
            )
        )
    ]

    messages.extend(state.get("context", []))
    messages.append(HumanMessage(content=state["query"]))

    response = await answer_llm.ainvoke(messages)
    answer = response.content

    if isinstance(answer, str):
        answer = answer.strip()
    elif isinstance(answer, list):
        answer = "\n".join(
            block["text"]
            for block in answer
            if isinstance(block, dict)
            and block.get("type") == "text"
            and isinstance(block.get("text"), str)
        ).strip()
    else:
        answer = str(answer).strip()

    if not answer:
        raise RuntimeError("The AI returned an empty response.")

    return {
        "answer": answer,
        "sources": [],
    }


async def web_research_node(state: AgentState) -> dict:
    """Research the web and generate a sourced answer."""

    result = await research_web(state["query"])

    return {
        "answer": result["answer"],
        "sources": result.get("sources", []),
    }


async def document_rag_node(state: AgentState) -> dict:
    """Answer questions using retrieved PDF content."""

    raw_document_id = state.get("document_id")

    try:
        document_id = (
            UUID(raw_document_id)
            if raw_document_id
            else None
        )
    except ValueError as exc:
        raise ValueError("Invalid document_id format.") from exc

    result = await answer_from_document(
        query=state["query"],
        document_id=document_id,
    )

    return {
        "answer": result["answer"],
        "sources": result.get("sources", []),
    }


async def image_understanding_node(state: AgentState) -> dict:
    """Analyze an image and answer the user's question."""

    image_bytes = state.get("image_bytes")
    mime_type = state.get("image_mime_type")

    if not image_bytes:
        raise ValueError(
            "Image data is required for image understanding."
        )

    if not mime_type:
        raise ValueError(
            "Image MIME type is required for image understanding."
        )

    answer = await answer_image_question(
        image_bytes=image_bytes,
        mime_type=mime_type,
        question=state["query"],
    )

    return {
        "answer": answer,
        "sources": [],
    }

async def react_agent_node(state: AgentState) -> dict:

    raw_document_id = state.get("document_id")

    document_id = (
        UUID(str(raw_document_id))
        if raw_document_id
        else None
    )

    result = await run_planner_executor(
        query=state["query"],
        context=state.get("context", []),
        document_id=document_id,
    )

    return {
        "answer": result["answer"],
        "sources": result.get("sources", []),
        "steps": result.get("steps", []),
        "plan": result.get("plan", {}),
        "mode": result.get("mode", "direct"),
        "workflow_completed": result.get("workflow_completed", None),
        "tool_calls_used": result.get("tool_calls_used", 0),
    }

def select_route(
    state: AgentState,
) -> Literal[
    "direct",
    "web_research",
    "document_rag",
    "image_understanding",
    "react"
]:
    """Select the next node based on the routing decision."""

    return state["route"]


builder = StateGraph(AgentState)

# Register nodes.
builder.add_node("router", router_node)
builder.add_node("direct_answer", direct_answer_node)
builder.add_node("web_research", web_research_node)
builder.add_node("document_rag", document_rag_node)
builder.add_node("image_understanding", image_understanding_node)
builder.add_node("react", react_agent_node)
# Start with routing.
builder.add_edge(START, "router")

# Route to the selected workflow.
builder.add_conditional_edges(
    "router",
    select_route,
    {
        "direct": "direct_answer",
        "web_research": "web_research",
        "document_rag": "document_rag",
        "image_understanding": "image_understanding",
        "react": "react",
    },
)

# End each workflow after generating its response.
builder.add_edge("direct_answer", END)
builder.add_edge("web_research", END)
builder.add_edge("document_rag", END)
builder.add_edge("image_understanding", END)
builder.add_edge("react", END)

agent_graph = builder.compile()
