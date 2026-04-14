# Vishva CLI (`vk`)

> The command-line interface for Vishvakarma AI Agent OS.

## Installation

```bash
pip install vishvakarma
```

## Commands

```bash
vk serve              # Start the Vishva Kernel at localhost:8000
vk install <agent>    # Install an agent from Vishva Hub
vk remove <agent>     # Remove an installed agent
vk update <agent>     # Update an agent to latest version
vk update --all       # Update all installed agents
vk run <agent>        # Run an agent interactively in the terminal
vk list               # List all installed agents
vk search <query>     # Search agents on Vishva Hub
vk publish <path>     # Publish an agent to Vishva Hub
vk status             # Show kernel status
vk config show        # Show CLI configuration
vk config set <k> <v> # Set a config value
vk config login       # Log in to Vishva Hub
vk config logout      # Log out from Vishva Hub
vk config whoami      # Show logged-in user
```

## Quick Start

```bash
# 1. Start the kernel
vk serve

# 2. Install an agent
vk install web-researcher

# 3. Run the agent
vk run web-researcher --prompt "What is LangGraph?"

# 4. Or run interactively
vk run web-researcher
```

## Running Agents in the Terminal

When running `vk run`, the CLI reads your API key from environment variables:

```bash
export OPENAI_API_KEY=sk-...
vk run my-agent --prompt "Hello!"
```

Or if the environment variable is not set, it will prompt you securely.

**API keys are handled locally in the CLI process only. They are passed to the
kernel via the `X-LLM-API-Key` header and never stored anywhere.**

## Configuration

Settings are stored in `~/.vishvakarma/config.json`:

```bash
vk config set kernel_url http://localhost:8000
vk config set hub_url https://api.vishvakarma.ai
```

## Publishing Agents

```bash
# Validate and package (dry run)
vk publish ./my-agent --dry-run

# Publish to Vishva Hub (requires login)
vk config login
vk publish ./my-agent
```

## Project Structure

```
vishva-cli/
├── main.py              # Typer CLI app
├── commands/
│   ├── serve.py         # vk serve
│   ├── install.py       # vk install / remove / update
│   ├── run.py           # vk run / list
│   ├── search.py        # vk search
│   ├── publish.py       # vk publish
│   ├── config.py        # vk config
│   └── status.py        # vk status
├── utils/
│   ├── api_client.py    # HTTP client for kernel API
│   ├── auth.py          # Vishva Hub JWT auth
│   └── config.py        # Local config manager
├── requirements.txt
└── README.md
```
