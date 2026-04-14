"""
Authentication Utility

Manages authentication with the Vishva Hub cloud platform.
Stores and retrieves JWT tokens (not API keys) from the local config file.
"""

from __future__ import annotations

import httpx
import typer

from utils.config import get_config, set_config


def get_auth_token() -> str | None:
    """Return the stored Vishva Hub JWT token, or None."""
    return get_config().get("auth_token")


def save_auth_token(token: str) -> None:
    """Persist the auth token to local config."""
    set_config("auth_token", token)


def clear_auth_token() -> None:
    """Remove the stored auth token (logout)."""
    set_config("auth_token", None)


async def login(email: str, password: str) -> bool:
    """
    Authenticate with Vishva Hub and store the JWT token.

    Returns True on success, False on failure.
    """
    config = get_config()
    hub_url = config.get("hub_url", "https://api.vishvakarma.ai")

    async with httpx.AsyncClient(timeout=15.0) as client:
        try:
            resp = await client.post(
                f"{hub_url}/api/auth/login",
                json={"email": email, "password": password},
            )
            resp.raise_for_status()
            data = resp.json()
            token = data.get("data", {}).get("access_token")
            if token:
                save_auth_token(token)
                return True
            return False
        except httpx.HTTPError:
            return False


def require_auth() -> str:
    """Return the auth token or exit with an error message."""
    token = get_auth_token()
    if not token:
        typer.echo(
            "Not logged in. Run `vk config login` to authenticate with Vishva Hub.",
            err=True,
        )
        raise typer.Exit(code=1)
    return token
