"""
vk serve — Start the Vishva Kernel server.

Starts the FastAPI kernel as a subprocess and opens the browser UI.
"""

from __future__ import annotations

import asyncio
import os
import subprocess
import sys
import time
import webbrowser
from pathlib import Path

import typer

from utils.api_client import is_kernel_running

UI_URL = "http://localhost:3000"
KERNEL_URL = "http://localhost:8000"


def serve_command(
    host: str = typer.Option("127.0.0.1", help="Kernel bind host."),
    port: int = typer.Option(8000, help="Kernel bind port."),
    reload: bool = typer.Option(False, help="Enable auto-reload (development mode)."),
    no_browser: bool = typer.Option(False, help="Do not open the browser automatically."),
):
    """Start the Vishva Kernel at localhost:8000 and open the UI."""
    # Find kernel main.py
    kernel_path = _find_kernel()
    if not kernel_path:
        typer.echo(
            "Could not locate vishva-kernel. "
            "Ensure vishvakarma is installed correctly or run from the repo root.",
            err=True,
        )
        raise typer.Exit(code=1)

    # Check if already running
    if asyncio.run(is_kernel_running()):
        typer.echo(f"Vishva Kernel is already running at {KERNEL_URL}")
        if not no_browser:
            webbrowser.open(UI_URL)
        return

    typer.echo(f"Starting Vishva Kernel on {host}:{port}...")

    cmd = [
        sys.executable, "-m", "uvicorn", "main:app",
        "--host", host,
        "--port", str(port),
    ]
    if reload:
        cmd.append("--reload")

    env = os.environ.copy()

    proc = subprocess.Popen(
        cmd,
        cwd=str(kernel_path),
        env=env,
    )

    # Wait for kernel to become ready (up to 15 seconds)
    typer.echo("Waiting for kernel to start...", nl=False)
    for _ in range(30):
        time.sleep(0.5)
        typer.echo(".", nl=False)
        if asyncio.run(is_kernel_running()):
            break
    typer.echo()

    if not asyncio.run(is_kernel_running()):
        typer.echo("Kernel failed to start. Check logs above.", err=True)
        proc.terminate()
        raise typer.Exit(code=1)

    typer.echo(f"Vishva Kernel is running at {KERNEL_URL}")
    typer.echo(f"API docs: {KERNEL_URL}/api/docs")

    if not no_browser:
        typer.echo(f"Opening browser at {UI_URL}...")
        webbrowser.open(UI_URL)

    typer.echo("Press Ctrl+C to stop the kernel.")
    try:
        proc.wait()
    except KeyboardInterrupt:
        typer.echo("\nStopping Vishva Kernel...")
        proc.terminate()
        proc.wait()
        typer.echo("Kernel stopped.")


def _find_kernel() -> Path | None:
    """Locate the vishva-kernel directory."""
    # 1. Sibling directory (monorepo layout)
    candidates = [
        Path(__file__).parent.parent.parent / "vishva-kernel",
        Path.cwd() / "vishva-kernel",
        Path.cwd().parent / "vishva-kernel",
    ]
    for p in candidates:
        if (p / "main.py").exists():
            return p

    # 2. Check if kernel is installed as a package
    try:
        import importlib.util
        spec = importlib.util.find_spec("vishva_kernel")
        if spec and spec.origin:
            return Path(spec.origin).parent
    except Exception:
        pass

    return None
