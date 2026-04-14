"""
vk config — Manage CLI settings and Vishva Hub authentication.

Sub-commands:
    vk config show          — Show current settings
    vk config set <k> <v>   — Set a config value
    vk config login         — Log in to Vishva Hub
    vk config logout        — Log out from Vishva Hub
    vk config whoami        — Show current logged-in user
"""

from __future__ import annotations

import asyncio

import typer

from utils.auth import clear_auth_token, get_auth_token, login
from utils.config import get_config, set_config

config_app = typer.Typer(no_args_is_help=True)


@config_app.command("show")
def show_config():
    """Display current CLI configuration."""
    config = get_config()
    typer.echo("Vishva CLI Configuration:")
    typer.echo(f"  Kernel URL    : {config.get('kernel_url')}")
    typer.echo(f"  Hub URL       : {config.get('hub_url')}")
    typer.echo(f"  Provider      : {config.get('default_provider')}")
    token = config.get("auth_token")
    typer.echo(f"  Logged in     : {'Yes' if token else 'No'}")
    typer.echo()
    typer.echo("Note: API keys are stored in browser localStorage only, never in this file.")


@config_app.command("set")
def set_config_value(
    key: str = typer.Argument(..., help="Config key to set."),
    value: str = typer.Argument(..., help="Value to set."),
):
    """Set a configuration value (e.g. kernel_url, hub_url)."""
    allowed_keys = {"kernel_url", "hub_url", "default_provider"}
    if key not in allowed_keys:
        typer.echo(f"Unknown config key '{key}'. Allowed: {', '.join(sorted(allowed_keys))}", err=True)
        raise typer.Exit(code=1)
    set_config(key, value)
    typer.echo(f"Set {key} = {value}")


@config_app.command("login")
def login_command(
    email: str = typer.Option(..., prompt=True, help="Vishva Hub email."),
    password: str = typer.Option(..., prompt=True, hide_input=True, help="Vishva Hub password."),
):
    """Log in to Vishva Hub."""
    success = asyncio.run(login(email, password))
    if success:
        typer.echo("Logged in successfully.")
    else:
        typer.echo("Login failed. Check your credentials.", err=True)
        raise typer.Exit(code=1)


@config_app.command("logout")
def logout_command():
    """Log out from Vishva Hub."""
    clear_auth_token()
    typer.echo("Logged out.")


@config_app.command("whoami")
def whoami_command():
    """Show the currently logged-in Vishva Hub user."""
    token = get_auth_token()
    if not token:
        typer.echo("Not logged in. Run `vk config login`.")
        raise typer.Exit(code=1)

    # Decode JWT payload (no verification — display only)
    import base64
    import json

    try:
        parts = token.split(".")
        if len(parts) >= 2:
            payload = parts[1]
            # Add padding
            payload += "=" * (-len(payload) % 4)
            decoded = json.loads(base64.urlsafe_b64decode(payload))
            email = decoded.get("email", decoded.get("sub", "unknown"))
            typer.echo(f"Logged in as: {email}")
        else:
            typer.echo("Token format unrecognized.")
    except Exception:
        typer.echo("Could not decode token. You may need to log in again.")
