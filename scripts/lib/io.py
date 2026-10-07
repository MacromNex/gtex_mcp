"""
Shared I/O functions for GTEx MCP scripts.

These are extracted and simplified from original use case code to minimize dependencies.
"""

import json
from pathlib import Path
from typing import Union, Any, List

def load_json(file_path: Union[str, Path]) -> dict:
    """Load JSON file."""
    file_path = Path(file_path)
    if not file_path.exists():
        raise FileNotFoundError(f"JSON file not found: {file_path}")

    try:
        with open(file_path) as f:
            return json.load(f)
    except json.JSONDecodeError as e:
        raise ValueError(f"Invalid JSON in file {file_path}: {e}")

def save_json(data: dict, file_path: Union[str, Path]) -> None:
    """Save data to JSON file."""
    file_path = Path(file_path)
    file_path.parent.mkdir(parents=True, exist_ok=True)

    with open(file_path, 'w') as f:
        json.dump(data, f, indent=2)

def load_text_lines(file_path: Union[str, Path], strip_empty: bool = True) -> List[str]:
    """Load text file as list of lines.

    Args:
        file_path: Path to text file
        strip_empty: Whether to remove empty lines (default: True)

    Returns:
        List of lines from the file

    Example:
        >>> genes = load_text_lines("genes.txt")
        >>> print(genes[0])  # First gene
    """
    file_path = Path(file_path)
    if not file_path.exists():
        raise FileNotFoundError(f"Text file not found: {file_path}")

    with open(file_path) as f:
        # Support '#' full-line and inline comments (see examples/data/*.txt)
        lines = [line.split('#', 1)[0].strip() for line in f]

    if strip_empty:
        lines = [line for line in lines if line]

    return lines

def ensure_directory(file_path: Union[str, Path]) -> Path:
    """Ensure the parent directory of a file path exists.

    Args:
        file_path: Path to file

    Returns:
        Path object with guaranteed parent directory
    """
    file_path = Path(file_path)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    return file_path