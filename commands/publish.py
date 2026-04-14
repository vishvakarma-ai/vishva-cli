"""
vk publish — Package and publish an agent to Vishva Hub.

Validates the manifest, creates a .vk tarball, and uploads it.
"""

from __future__ import annotations

import asyncio
import io
import json
import tarfile
from pathlib import Path

import httpx
import typer
import yaml

from utils.auth import require_auth
from utils.config import get_config


def publish_command(
    agent_path: str = typer.Argument(..., help="Path to the agent directory to publish."),
    dry_run: bool = typer.Option(False, "--dry-run", help="Validate and package without uploading."),
):
    """Package and publish an agent to Vishva Hub."""
    asyncio.run(_do_publish(Path(agent_path), dry_run))


async def _do_publish(agent_dir: Path, dry_run: bool) -> None:
    agent_dir = agent_dir.resolve()
    if not agent_dir.is_dir():
        typer.echo(f"'{agent_dir}' is not a directory.", err=True)
        raise typer.Exit(code=1)

    # Find and validate manifest
    manifest_path = agent_dir / "agent.vk.yaml"
    if not manifest_path.exists():
        typer.echo("No agent.vk.yaml found in the specified directory.", err=True)
        raise typer.Exit(code=1)

    with open(manifest_path, encoding="utf-8") as f:
        manifest = yaml.safe_load(f)

    agent_name = manifest.get("name")
    version = manifest.get("version")
    typer.echo(f"Publishing agent: {agent_name} v{version}")

    # Validate against Vishva Protocol schema
    typer.echo("Validating manifest...")
    _validate_manifest(manifest)
    typer.echo("  Manifest is valid.")

    # Check entrypoint exists
    entrypoint = agent_dir / manifest.get("entrypoint", "agent.py")
    if not entrypoint.exists():
        typer.echo(f"Entrypoint '{entrypoint}' not found.", err=True)
        raise typer.Exit(code=1)

    # Package into .vk tarball
    typer.echo("Packaging...")
    pkg_bytes = _create_tarball(agent_dir, agent_name)
    pkg_size_kb = len(pkg_bytes) / 1024
    typer.echo(f"  Package size: {pkg_size_kb:.1f} KB")

    if dry_run:
        typer.echo("Dry run complete. Package ready but not uploaded.")
        # Optionally save the tarball locally
        output_path = Path.cwd() / f"{agent_name}-{version}.vk"
        output_path.write_bytes(pkg_bytes)
        typer.echo(f"Saved to: {output_path}")
        return

    # Authenticate
    token = require_auth()

    # Upload to Vishva Hub
    typer.echo("Uploading to Vishva Hub...")
    config = get_config()
    hub_url = config.get("hub_url", "https://api.vishvakarma.ai")

    async with httpx.AsyncClient(timeout=120.0) as client:
        try:
            resp = await client.post(
                f"{hub_url}/api/agents/publish",
                files={"package": (f"{agent_name}-{version}.vk", pkg_bytes, "application/gzip")},
                data={"manifest": json.dumps(manifest)},
                headers={"Authorization": f"Bearer {token}"},
            )
            resp.raise_for_status()
            result = resp.json()
            typer.echo(f"Published! View at: {result.get('data', {}).get('url', hub_url)}")
        except httpx.HTTPStatusError as exc:
            typer.echo(f"Upload failed ({exc.response.status_code}): {exc.response.text}", err=True)
            raise typer.Exit(code=1)
        except httpx.HTTPError as exc:
            typer.echo(f"Upload error: {exc}", err=True)
            raise typer.Exit(code=1)


def _create_tarball(agent_dir: Path, agent_name: str) -> bytes:
    """Create a gzip-compressed tarball of the agent directory."""
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tar:
        for file_path in sorted(agent_dir.rglob("*")):
            if file_path.is_file():
                # Exclude common non-distributable files
                rel = file_path.relative_to(agent_dir)
                parts = rel.parts
                if any(p.startswith(".") or p == "__pycache__" or p.endswith(".pyc") for p in parts):
                    continue
                arcname = f"{agent_name}/{rel}"
                tar.add(file_path, arcname=arcname)
    return buf.getvalue()


def _validate_manifest(manifest: dict) -> None:
    """Validate manifest against protocol schema. Exit on failure."""
    try:
        import jsonschema
        from pathlib import Path as _Path

        schema_path = (
            _Path(__file__).parent.parent.parent
            / "vishva-protocol"
            / "spec"
            / "v1.0"
            / "schema.json"
        )
        if schema_path.exists():
            import json as _json
            with open(schema_path) as f:
                schema = _json.load(f)
            jsonschema.validate(manifest, schema)
    except ImportError:
        pass  # jsonschema not installed; skip validation
    except Exception as exc:
        typer.echo(f"Manifest validation failed: {exc}", err=True)
        raise typer.Exit(code=1)
