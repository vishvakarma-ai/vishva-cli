"""
vk run / vk list — Run agents and list installed agents from the terminal.
"""

from __future__ import annotations

import asyncio
import json
import sys

import typer

from utils.api_client import get, is_kernel_running, stream_sse


def run_command(
    agent_name: str = typer.Argument(..., help="Agent name to run."),
    prompt: str = typer.Option("", "--prompt", "-p", help="Input prompt (skip interactive mode)."),
    provider: str = typer.Option("openai", "--provider", help="LLM provider: openai/anthropic/ollama."),
    model: str = typer.Option("", "--model", "-m", help="Model override."),
    session_id: str = typer.Option("", "--session", "-s", help="Session ID for memory continuity."),
):
    """Run an agent interactively or with a single prompt."""
    asyncio.run(_do_run(agent_name, prompt, provider, model, session_id))


async def _do_run(
    agent_name: str,
    prompt: str,
    provider: str,
    model: str,
    session_id: str,
) -> None:
    if not await is_kernel_running():
        typer.echo("Vishva Kernel is not running. Start it with `vk serve`.", err=True)
        raise typer.Exit(code=1)

    # Verify agent exists
    try:
        result = await get(f"/api/agents/{agent_name}")
        if not result.get("success"):
            typer.echo(f"Agent '{agent_name}' not found.", err=True)
            raise typer.Exit(code=1)
    except Exception as exc:
        typer.echo(f"Error: {exc}", err=True)
        raise typer.Exit(code=1)

    # Get API key from environment or prompt user
    api_key = _get_api_key(provider)

    if not prompt:
        typer.echo(f"Running agent: {agent_name}")
        typer.echo("Type your prompt (Ctrl+C to exit):\n")
        while True:
            try:
                user_input = typer.prompt(">")
            except (KeyboardInterrupt, EOFError):
                typer.echo("\nGoodbye!")
                break
            await _stream_run(agent_name, user_input, api_key, provider, model, session_id)
            typer.echo()
    else:
        await _stream_run(agent_name, prompt, api_key, provider, model, session_id)


async def _stream_run(
    agent_name: str,
    user_input: str,
    api_key: str,
    provider: str,
    model: str,
    session_id: str,
) -> None:
    data = {
        "input": user_input,
        "provider": provider,
    }
    if model:
        data["model_override"] = model
    if session_id:
        data["session_id"] = session_id

    headers = {"X-LLM-API-Key": api_key, "X-LLM-Provider": provider}

    try:
        async with stream_sse(f"/api/run/{agent_name}", data=data, headers=headers) as events:
            async for line in events:
                if not line or line == "[DONE]":
                    break
                try:
                    event = json.loads(line)
                    if "token" in event:
                        sys.stdout.write(event["token"])
                        sys.stdout.flush()
                    elif "error" in event:
                        typer.echo(f"\nError: {event['error']}", err=True)
                except json.JSONDecodeError:
                    pass
    except Exception as exc:
        typer.echo(f"\nRun error: {exc}", err=True)


def _get_api_key(provider: str) -> str:
    """Get API key from environment variables or prompt the user."""
    import os

    env_map = {
        "openai": "OPENAI_API_KEY",
        "anthropic": "ANTHROPIC_API_KEY",
    }

    if provider == "ollama":
        return ""  # Ollama doesn't need an API key

    env_key = env_map.get(provider)
    if env_key:
        key = os.environ.get(env_key, "")
        if key:
            return key

    # Prompt the user (input is hidden)
    return typer.prompt(
        f"Enter your {provider.title()} API key",
        hide_input=True,
    )


def list_command():
    """List all installed agents."""
    asyncio.run(_do_list())


async def _do_list() -> None:
    if not await is_kernel_running():
        typer.echo("Vishva Kernel is not running. Start it with `vk serve`.", err=True)
        raise typer.Exit(code=1)

    try:
        result = await get("/api/agents")
        agents = result.get("data", [])
    except Exception as exc:
        typer.echo(f"Error: {exc}", err=True)
        raise typer.Exit(code=1)

    if not agents:
        typer.echo("No agents installed. Use `vk install <agent>` to get started.")
        return

    typer.echo(f"{'NAME':<25} {'VERSION':<12} {'AUTHOR':<20} DESCRIPTION")
    typer.echo("-" * 80)
    for agent in agents:
        name = agent.get("name", "")[:24]
        version = agent.get("version", "")[:11]
        author = agent.get("author", "")[:19]
        desc = agent.get("description", "")[:40]
        typer.echo(f"{name:<25} {version:<12} {author:<20} {desc}")
