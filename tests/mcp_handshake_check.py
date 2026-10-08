#!/usr/bin/env python3
"""Fail-loud MCP handshake check.

Launches src/server.py over stdio with the project interpreter, performs the
MCP initialize + tools/list handshake and asserts all expected tools are
advertised. Exits non-zero on any failure.

`claude mcp list` has been observed to report a false "Connected" for a server
that cannot actually start, so prefer this check when验收 MCP registration.
"""

import asyncio
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parent.parent
EXPECTED_TOOLS = {
    "analyze_gene_expression",
    "find_tissue_specific_genes",
    "analyze_eqtls",
    "validate_gene_ids",
    "list_available_tissues",
    "submit_gene_expression_analysis",
    "submit_tissue_analysis",
    "submit_eqtl_analysis",
    "get_job_status",
    "get_job_result",
    "get_job_log",
    "cancel_job",
    "list_jobs",
}


async def _run() -> int:
    params = StdioServerParameters(
        command=str(ROOT / "env" / "bin" / "python"),
        args=[str(ROOT / "src" / "server.py")],
    )
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.list_tools()

    names = {tool.name for tool in result.tools}
    print(f"handshake ok: {len(names)} tools")
    missing = EXPECTED_TOOLS - names
    extra = names - EXPECTED_TOOLS
    if missing:
        print(f"FAIL: missing tools: {sorted(missing)}")
        return 1
    if extra:
        print(f"FAIL: unexpected tools: {sorted(extra)}")
        return 1
    print("MCP HANDSHAKE CHECK PASSED")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(asyncio.run(_run()))
    except Exception as exc:  # noqa: BLE001 - surface any transport/import error
        print(f"HANDSHAKE FAILED: {type(exc).__name__}: {exc}")
        sys.exit(1)
