"""
Shared utilities library for GTEx MCP scripts.

This library contains common functions extracted from the original use cases
to minimize dependencies and code duplication across scripts.
"""

__version__ = "1.0.0"
__author__ = "GTEx MCP"

# Import main utilities for convenience
from .io import load_json, save_json, load_text_lines
from .api import GTExAPIClient
from .utils import format_tissue_name, validate_gene_id, validate_tissue_id

__all__ = [
    'load_json',
    'save_json',
    'load_text_lines',
    'GTExAPIClient',
    'format_tissue_name',
    'validate_gene_id',
    'validate_tissue_id'
]