"""
Vishva CLI — vk command entry point

The vk CLI is the primary interface for managing the Vishva Kernel and
installed agents from the terminal.

Usage:
    vk serve              # Start the kernel
    vk install <agent>    # Install an agent
    vk remove <agent>     # Remove an agent
    vk run <agent>        # Run an agent in terminal
    vk list               # List installed agents
    vk update <agent>     # Update an agent
    vk publish <path>     # Publish agent to Vishva Hub
    vk search <query>     # Search agents on Vishva Hub
    vk config             # Manage settings
    vk status             # Show kernel status
"""

from __future__ import annotations

import typer

from commands.config import config_app
from commands.install import install_command, remove_command, update_command
from commands.publish import publish_command
from commands.run import run_command, list_command
from commands.search import search_command
from commands.serve import serve_command
from commands.status import status_command

app = typer.Typer(
    name="vk",
    help="Vishvakarma AI Agent OS — CLI",
    no_args_is_help=True,
    pretty_exceptions_enable=False,
)

# Register commands
app.command("serve", help="Start the Vishva Kernel server.")(serve_command)
app.command("install", help="Install an agent from Vishva Hub.")(install_command)
app.command("remove", help="Remove an installed agent.")(remove_command)
app.command("update", help="Update an installed agent (or all with --all).")(update_command)
app.command("run", help="Run an agent interactively in the terminal.")(run_command)
app.command("list", help="List all installed agents.")(list_command)
app.command("search", help="Search agents on Vishva Hub.")(search_command)
app.command("publish", help="Package and publish an agent to Vishva Hub.")(publish_command)
app.command("status", help="Show Vishva Kernel status.")(status_command)

# Config sub-command group
app.add_typer(config_app, name="config", help="Manage API keys and settings.")

if __name__ == "__main__":
    app()
