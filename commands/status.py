"""
vk status — Show Vishva Kernel status.
"""

from __future__ import annotations

import asyncio

import typer

from utils.api_client import get, is_kernel_running


def status_command():
    """Show the current status of the Vishva Kernel."""
    asyncio.run(_do_status())


async def _do_status() -> None:
    running = await is_kernel_running()

    if not running:
        typer.echo("Vishva Kernel: STOPPED")
        typer.echo("Run `vk serve` to start the kernel.")
        raise typer.Exit(code=1)

    try:
        result = await get("/api/health")
        data = result.get("data", {})
        kernel_data = data.get("kernel", {})

        typer.echo(f"Vishva Kernel: RUNNING")
        typer.echo(f"  Version      : {data.get('version', 'unknown')}")
        typer.echo(f"  Agents loaded: {kernel_data.get('agents_loaded', 0)}")
        typer.echo(f"  Agents dir   : {kernel_data.get('agents_dir', 'unknown')}")
        typer.echo(f"  API docs     : http://localhost:8000/api/docs")
    except Exception as exc:
        typer.echo(f"Could not fetch status: {exc}", err=True)
        raise typer.Exit(code=1)
