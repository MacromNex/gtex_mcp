#!/bin/bash
# Quick setup script for GTEx MCP
# Access to GTEx gene expression database

set -e
cd "$(dirname "$0")"

echo "Setting up GTEx MCP..."

# Create conda/mamba environment with Python 3.11
(command -v mamba >/dev/null 2>&1 && mamba create -p ./env python=3.11 -y) || \
(command -v conda >/dev/null 2>&1 && conda create -p ./env python=3.11 -y) || \
(echo "Warning: Neither mamba nor conda found, creating venv instead" && python3 -m venv ./env)

# Install Python dependencies
./env/bin/pip install loguru click pandas numpy requests tqdm fastapi uvicorn aiohttp

# Install MCP package
./env/bin/pip install mcp

# Install MCP dependencies
./env/bin/pip install --ignore-installed fastmcp

echo "Setup complete for GTEx MCP!"
echo "To activate: conda activate ./env"
