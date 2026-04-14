"""
vk search — Search agents on Vishva Hub.
"""

from __future__ import annotations

import asyncio

import typer

from utils.api_client import get, is_kernel_running


def search_command(
    query: str = typer.Argument(..., help="Search query."),
    category: str = typer.Option("", "--category", "-c", help="Filter by category."),
    limit: int = typer.Option(10, "--limit", "-n", help="Number of results to show."),
):
    """Search agents on Vishva Hub."""
    asyncio.run(_do_search(query, category, limit))


async def _do_search(query: str, category: str, limit: int) -> None:
    if not await is_kernel_running():
        typer.echo("Vishva Kernel is not running. Start it with `vk serve`.", err=True)
        raise typer.Exit(code=1)

    params: dict = {"q": query, "page_size": limit}
    if category:
        params["category"] = category

    try:
        result = await get("/api/marketplace/search", params=params)
        data = result.get("data", {})
        agents = data.get("agents", [])
        total = data.get("total", 0)
    except Exception as exc:
        typer.echo(f"Search failed: {exc}", err=True)
        raise typer.Exit(code=1)

    if not agents:
        typer.echo(f"No agents found for '{query}'.")
        return

    typer.echo(f"Found {total} result(s) for '{query}':\n")
    typer.echo(f"{'NAME':<25} {'VERSION':<12} {'AUTHOR':<20} DESCRIPTION")
    typer.echo("-" * 80)
    for agent in agents:
        name = agent.get("name", "")[:24]
        version = agent.get("version", "")[:11]
        author = agent.get("author", "")[:19]
        desc = agent.get("description", "")[:40]
        typer.echo(f"{name:<25} {version:<12} {author:<20} {desc}")

    typer.echo(f"\nInstall an agent: vk install <agent-name>")
