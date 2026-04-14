"""
Kernel API Client

Async HTTP client for communicating with the Vishva Kernel (localhost:8000).
Used by all CLI commands that need to interact with the running kernel.
"""

from __future__ import annotations

import json
from contextlib import asynccontextmanager
from typing import Any, AsyncGenerator

import httpx

from utils.config import get_config

DEFAULT_KERNEL_URL = "http://localhost:8000"


def _kernel_url() -> str:
    config = get_config()
    return config.get("kernel_url", DEFAULT_KERNEL_URL).rstrip("/")


async def get(path: str, params: dict | None = None) -> dict:
    """Make a GET request to the kernel API."""
    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.get(f"{_kernel_url()}{path}", params=params)
        resp.raise_for_status()
        return resp.json()


async def post(path: str, data: dict | None = None, headers: dict | None = None) -> dict:
    """Make a POST request to the kernel API."""
    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.post(
            f"{_kernel_url()}{path}",
            json=data,
            headers=headers or {},
        )
        resp.raise_for_status()
        return resp.json()


async def delete(path: str) -> dict:
    """Make a DELETE request to the kernel API."""
    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.delete(f"{_kernel_url()}{path}")
        resp.raise_for_status()
        return resp.json()


@asynccontextmanager
async def stream_sse(
    path: str,
    data: dict | None = None,
    headers: dict | None = None,
) -> AsyncGenerator[AsyncGenerator[str, None], None]:
    """
    Open an SSE stream from the kernel API.

    Usage:
        async with stream_sse("/api/run/my-agent", data={"input": "..."}) as events:
            async for line in events:
                print(line)
    """
    async with httpx.AsyncClient(timeout=None) as client:
        async with client.stream(
            "POST",
            f"{_kernel_url()}{path}",
            json=data,
            headers=headers or {},
        ) as resp:
            resp.raise_for_status()

            async def _lines() -> AsyncGenerator[str, None]:
                async for line in resp.aiter_lines():
                    if line.startswith("data: "):
                        yield line[6:]  # Strip "data: " prefix

            yield _lines()


async def is_kernel_running() -> bool:
    """Check if the kernel is reachable."""
    try:
        result = await get("/api/health")
        return result.get("success", False)
    except (httpx.ConnectError, httpx.TimeoutException):
        return False
