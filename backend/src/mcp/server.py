from datetime import datetime, timezone
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("CortexAI Tools")


@mcp.tool()
def get_current_datetime() -> dict:
    """Get the current date and time in UTC."""

    now = datetime.now(timezone.utc)

    return {
        "date": now.strftime("%Y-%m-%d"),
        "time": now.strftime("%H:%M:%S"),
        "timezone": "UTC",
        "day": now.strftime("%A"),
    }


@mcp.tool()
def analyze_text(text: str) -> dict:
    """Calculate word, character, line and paragraph counts."""

    if len(text) > 50000:
        raise ValueError("Text exceeds maximum allowed length.")

    return {
        "characters": len(text),
        "words": len(text.split()),
        "lines": len(text.splitlines()),
        "paragraphs": len([
            p for p in text.split("\n\n")
            if p.strip()
        ]),
    }


if __name__ == "__main__":
    mcp.run(transport="stdio")