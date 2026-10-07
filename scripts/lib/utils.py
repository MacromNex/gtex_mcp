"""
General utility functions for GTEx MCP scripts.

These are extracted and simplified from original use case code.
"""

import re
from typing import List, Optional

def format_tissue_name(tissue_id: str) -> str:
    """Convert tissue ID to readable format.

    Args:
        tissue_id: GTEx tissue ID (e.g., 'Brain_Cortex')

    Returns:
        Human-readable tissue name (e.g., 'Brain Cortex')

    Example:
        >>> format_tissue_name("Brain_Cortex")
        'Brain Cortex'
    """
    return tissue_id.replace('_', ' ').title()

def validate_gene_id(gene_id: str) -> bool:
    """Validate gene ID format.

    Accepts both gene symbols (e.g., BRCA1) and GENCODE IDs (e.g., ENSG00000012048.20).

    Args:
        gene_id: Gene identifier

    Returns:
        True if format appears valid

    Example:
        >>> validate_gene_id("BRCA1")
        True
        >>> validate_gene_id("ENSG00000012048.20")
        True
    """
    if not gene_id or not isinstance(gene_id, str):
        return False

    gene_id = gene_id.strip()

    # GENCODE ID format: ENSG########.##
    if re.match(r'^ENSG\d{11}\.\d+$', gene_id):
        return True

    # Gene symbol format: 1-50 alphanumeric characters, hyphens, underscores
    if re.match(r'^[A-Za-z0-9_-]{1,50}$', gene_id):
        return True

    return False

def validate_tissue_id(tissue_id: str) -> bool:
    """Validate tissue ID format.

    Args:
        tissue_id: GTEx tissue identifier

    Returns:
        True if format appears valid

    Example:
        >>> validate_tissue_id("Brain_Cortex")
        True
        >>> validate_tissue_id("Heart_Left_Ventricle")
        True
    """
    if not tissue_id or not isinstance(tissue_id, str):
        return False

    tissue_id = tissue_id.strip()

    # GTEx tissue format: letters, numbers, underscores, hyphens
    if re.match(r'^[A-Za-z0-9_-]{3,50}$', tissue_id):
        return True

    return False

def parse_comma_separated(value: str, validator: Optional[callable] = None) -> List[str]:
    """Parse comma-separated string into list.

    Args:
        value: Comma-separated string
        validator: Optional function to validate each item

    Returns:
        List of parsed values

    Example:
        >>> genes = parse_comma_separated("BRCA1,TP53,EGFR")
        >>> print(genes)
        ['BRCA1', 'TP53', 'EGFR']
    """
    if not value:
        return []

    items = [item.strip() for item in value.split(',') if item.strip()]

    if validator:
        validated_items = []
        for item in items:
            if validator(item):
                validated_items.append(item)
            else:
                raise ValueError(f"Invalid item: {item}")
        return validated_items

    return items

def format_pvalue(pvalue: float, min_pvalue: float = 1e-100) -> str:
    """Format p-value for display.

    Args:
        pvalue: P-value to format
        min_pvalue: Minimum displayable p-value

    Returns:
        Formatted p-value string

    Example:
        >>> format_pvalue(0.00001)
        '1.00e-05'
        >>> format_pvalue(0.05)
        '0.050000'
    """
    if pvalue == 0 or pvalue < min_pvalue:
        return f"< {min_pvalue:.0e}"
    elif pvalue < 0.001:
        return f"{pvalue:.2e}"
    else:
        return f"{pvalue:.6f}"

def calculate_statistics(values: List[float]) -> dict:
    """Calculate basic statistics for a list of values.

    Args:
        values: List of numerical values

    Returns:
        Dictionary with basic statistics

    Example:
        >>> stats = calculate_statistics([1.0, 2.0, 3.0, 4.0, 5.0])
        >>> print(stats['mean'])
        3.0
    """
    if not values:
        return {
            'count': 0,
            'mean': 0.0,
            'median': 0.0,
            'min': 0.0,
            'max': 0.0,
            'non_zero_count': 0,
            'non_zero_percent': 0.0
        }

    sorted_values = sorted(values)
    n = len(values)
    non_zero_count = len([v for v in values if v > 0])

    return {
        'count': n,
        'mean': sum(values) / n,
        'median': sorted_values[n // 2],
        'min': min(values),
        'max': max(values),
        'non_zero_count': non_zero_count,
        'non_zero_percent': (non_zero_count / n) * 100 if n > 0 else 0.0
    }
def flatten_config(config: Optional[dict]) -> dict:
    """Flatten the documented nested config layout into the scripts' flat keys.

    The shipped ``configs/*.json`` (and the README "Config Example") are nested,
    e.g. ``{"api": {"base_url": ..., "timeout": 30}, "gtex": {"max_genes": 60}}``,
    while the scripts read flat keys (``api_base_url``, ``timeout``,
    ``max_genes``). This converts that documented shape so
    ``--config configs/xxx_config.json`` actually takes effect. Already-flat
    keys are passed through unchanged.
    """
    if not config:
        return {}
    flat = {}
    for key, value in config.items():
        if isinstance(value, dict):
            for sub_key, sub_value in value.items():
                flat_key = "api_base_url" if (key == "api" and sub_key == "base_url") else sub_key
                flat[flat_key] = sub_value
        else:
            flat[key] = value
    return flat
