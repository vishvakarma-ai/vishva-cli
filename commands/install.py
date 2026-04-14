"""
vk install / vk remove / vk update — Agent package management commands.
"""

from __future__ import annotations

import asyncio
import json

import typer

from utils.api_client import delete, is_kernel_running, post, stream_sse


def install_command(
    agent_name: str = typer.Argument(..., help="Agent name to install from Vishva Hub."),
    version: str = typer.Option("latest", "--version", "-v", help="Version to install."),
):
    """Install an agent from Vishva Hub."""
    asyncio.run(_do_install(agent_name, version))


async def _do_install(agent_name: str, version: str) -> None:
    if not await is_kernel_running():
        typer.echo("Vishva Kernel is not running. Start it with `vk serve`.", err=True)
        raise typer.Exit(code=1)

    typer.echo(f"Installing agent '{agent_name}' (version: {version})...")

    try:
        async with stream_sse(
            "/api/agents/install",
            data={"agent_name": agent_name, "version": version},
        ) as events:
            async for line in events:
                if not line or line == "[DONE]":
                    continue
                try:
                    event = json.loads(line)
                    stage = event.get("stage", "")
                    message = event.get("message", "")
                    percent = event.get("percent", 0)

                    if stage == "error":
                        typer.echo(f"\nError: {message}", err=True)
                        raise typer.Exit(code=1)
                    elif stage in ("done", "complete"):
                        typer.echo(f"\n{message}")
                    else:
                        typer.echo(f"  [{percent:3d}%] {message}")
                except json.JSONDecodeError:
                    pass
    except Exception as exc:
        typer.echo(f"Install failed: {exc}", err=True)
        raise typer.Exit(code=1)


def remove_command(
    agent_name: str = typer.Argument(..., help="Agent name to remove."),
    yes: bool = typer.Option(False, "--yes", "-y", help="Skip confirmation prompt."),
):
    """Remove an installed agent."""
    asyncio.run(_do_remove(agent_name, yes))


async def _do_remove(agent_name: str, yes: bool) -> None:
    if not await is_kernel_running():
        typer.echo("Vishva Kernel is not running. Start it with `vk serve`.", err=True)
        raise typer.Exit(code=1)

    if not yes:
        confirmed = typer.confirm(f"Remove agent '{agent_name}'?")
        if not confirmed:
            typer.echo("Aborted.")
            raise typer.Exit()

    try:
        result = await delete(f"/api/agents/{agent_name}")
        if result.get("success"):
            typer.echo(f"Agent '{agent_name}' removed.")
        else:
            typer.echo(f"Failed to remove: {result.get('error')}", err=True)
            raise typer.Exit(code=1)
    except Exception as exc:
        typer.echo(f"Error: {exc}", err=True)
        raise typer.Exit(code=1)


def update_command(
    agent_name: str = typer.Argument(default="", help="Agent name to update. Leave empty with --all."),
    all_agents: bool = typer.Option(False, "--all", help="Update all installed agents."),
):
    """Update an installed agent to the latest version."""
    asyncio.run(_do_update(agent_name, all_agents))


async def _do_update(agent_name: str, all_agents: bool) -> None:
    if not await is_kernel_running():
        typer.echo("Vishva Kernel is not running. Start it with `vk serve`.", err=True)
        raise typer.Exit(code=1)

    if all_agents:
        # Get all installed agents and update each
        from utils.api_client import get
        result = await get("/api/agents")
        agents = result.get("data", [])
        if not agents:
            typer.echo("No agents installed.")
            return
        for agent in agents:
            typer.echo(f"Updating '{agent['id']}'...")
            await _do_install(agent["id"], "latest")
    elif agent_name:
        await _do_install(agent_name, "latest")
    else:
        typer.echo("Specify an agent name or use --all.", err=True)
        raise typer.Exit(code=1)
