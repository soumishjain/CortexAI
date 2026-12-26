import ast
import asyncio
import math
import operator
from uuid import UUID

from langchain_core.tools import tool
from src.mcp.client import (
    load_mcp_tools,
    load_github_tools,
)

from src.agents.web_research import web_search
from src.agents.rag.retrieval import retrieve_document_chunks


OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}


def evaluate_expression(node):
    if isinstance(node, ast.Constant):
        if type(node.value) not in (int, float):
            raise ValueError("Only numeric values are supported.")

        result = node.value

    elif isinstance(node, ast.BinOp):
        operation = OPERATORS.get(type(node.op))

        if operation is None:
            raise ValueError("Unsupported operation.")

        left = evaluate_expression(node.left)
        right = evaluate_expression(node.right)

        if isinstance(node.op, ast.Pow) and abs(right) > 100:
            raise ValueError("Exponent limit exceeded.")

        result = operation(left, right)

    elif isinstance(node, ast.UnaryOp):
        operation = OPERATORS.get(type(node.op))

        if operation is None:
            raise ValueError("Unsupported operation.")

        result = operation(evaluate_expression(node.operand))

    else:
        raise ValueError("Invalid mathematical expression.")

    if type(result) not in (int, float):
        raise ValueError("Invalid numeric result.")

    if abs(result) > 10**100 or not math.isfinite(result):
        raise ValueError("Numeric limit exceeded.")

    return result


def build_tools(document_id: UUID | None = None):

    @tool
    async def search_web(query: str) -> dict:
        """Search the internet for current information,
        research, companies, jobs, news and external facts."""

        if not query.strip() or len(query) > 1000:
            raise ValueError("Invalid search query.")

        results = await web_search.ainvoke({"query": query})

        if not isinstance(results, list):
            raise RuntimeError("Web search failed.")

        sources = []

        for item in results:
            if not isinstance(item, dict):
                continue

            if item.get("url") and item.get("content"):
                sources.append({
                    "url": item["url"],
                    "content": item["content"][:4000],
                })

        return {"results": sources}

    @tool
    def calculator(expression: str) -> dict:
        """Evaluate arithmetic expressions accurately.
        Supports addition, subtraction, multiplication,
        division, modulo and exponentiation using **."""

        if len(expression) > 200:
            raise ValueError("Expression too long.")

        tree = ast.parse(expression, mode="eval")

        return {
            "expression": expression,
            "result": evaluate_expression(tree.body),
        }

    @tool
    async def search_document(query: str) -> dict:
        """Retrieve relevant information from the user's
        currently attached PDF document."""

        if document_id is None:
            raise ValueError("No document is attached.")

        if not query.strip() or len(query) > 1000:
            raise ValueError("Invalid document query.")

        chunks = await asyncio.to_thread(
            retrieve_document_chunks,
            query=query,
            document_id=document_id,
            k=5,
        )

        return {"results": chunks}

    tools = [search_web, calculator]

    if document_id is not None:
        tools.append(search_document)

    return tools

async def build_all_tools(
    document_id: UUID | None = None,
):
    native_tools = build_tools(document_id)

    mcp_tools, github_tools = await asyncio.gather(
        load_mcp_tools(),
        load_github_tools(),
    )

    registry = {
        tool.name: tool
        for tool in native_tools
    }

    for tool in [*mcp_tools, *github_tools]:
        if tool.name not in registry:
            registry[tool.name] = tool

    return list(registry.values())