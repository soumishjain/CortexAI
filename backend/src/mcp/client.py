import asyncio
import logging
import sys
from src.core.config import settings

from pathlib import Path
from langchain_mcp_adapters.client import (
    MultiServerMCPClient,
)

logger = logging.getLogger(__name__)

SERVER_PATH = Path(__file__).resolve().parent / "server.py"

mcp_client = MultiServerMCPClient(
    {
        "cortexai": {
            "command": sys.executable,
            "args": [str(SERVER_PATH)],
            "transport": "stdio",
        },
    }
)

ALLOWED_MCP_TOOLS = {
    "get_current_datetime",
    "analyze_text",
}

GITHUB_ALLOWED_TOOLS = {
    "search_repositories",
    "get_file_contents",
    "list_commits",
    "list_branches",
    "search_code",
}

github_client = None

if (
    settings.GITHUB_MCP_ENABLED
    and settings.GITHUB_MCP_TOKEN
):
    github_client = MultiServerMCPClient(
        {
            "github": {
                "url": (
                    "https://api.githubcopilot.com/mcp/"
                ),
                "transport": "streamable_http",
                "headers": {
                    "Authorization": (
                        f"Bearer {settings.GITHUB_MCP_TOKEN}"
                    ),
                    "X-MCP-Readonly": "true",
                },
            },
        }
    )


async def load_github_tools():

    if github_client is None:
        return []

    try:
        discovered_tools = await asyncio.wait_for(
            github_client.get_tools(),
            timeout=20,
        )

        tools = [
            tool
            for tool in discovered_tools
            if tool.name in GITHUB_ALLOWED_TOOLS
        ]

        logger.info(
            "GitHub MCP tools: %s",
            [tool.name for tool in tools],
        )

        return tools

    except Exception as exc:
        logger.warning(
            "GitHub MCP discovery failed: %s",
            type(exc).__name__,
        )

        return []


async def load_mcp_tools():
    try:
        discovered_tools = await asyncio.wait_for(
            mcp_client.get_tools(),
            timeout=20,
        )

        tools = [
            tool
            for tool in discovered_tools
            if tool.name in ALLOWED_MCP_TOOLS
        ]

        logger.info(
            "Discovered MCP tools: %s",
            [tool.name for tool in tools],
        )

        return tools

    except Exception as exc:
        logger.warning(
            "MCP discovery failed: %s",
            type(exc).__name__,
        )

        return []