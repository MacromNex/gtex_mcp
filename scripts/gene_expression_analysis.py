#!/usr/bin/env python3
"""
Script: gene_expression_analysis.py
Description: Query and analyze gene expression data from GTEx Portal API

Original Use Case: examples/use_case_1_gene_expression.py
Dependencies Removed: pandas (unused)

Usage:
    python scripts/gene_expression_analysis.py --input <gene_list> --output <output_file>

Example:
    python scripts/gene_expression_analysis.py --genes ENSG00000012048.20,ENSG00000141510.16 --tissues Brain_Cortex,Heart_Left_Ventricle --output results/expression.json
"""

# ==============================================================================
# Minimal Imports (only essential packages)
# ==============================================================================
import argparse
import json
import sys
from pathlib import Path
from typing import Union, Optional, Dict, Any, List
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
try:
    from lib.utils import flatten_config
except ImportError:  # when imported as scripts.<module>
    from scripts.lib.utils import flatten_config

# ==============================================================================
# Configuration (extracted from use case)
# ==============================================================================
DEFAULT_CONFIG = {
    "api_base_url": "https://gtexportal.org/api/v2",
    "default_dataset": "gtex_v8",
    "max_genes": 60,
    "timeout": 30,
    "user_agent": "GTEx-MCP-Python/1.0",
    "items_per_page": 250,
    "page": 0
}

def create_retrying_session(user_agent: str) -> requests.Session:
    """Create a requests session with retries for transient GTEx failures."""
    session = requests.Session()
    retry = Retry(
        total=4,
        connect=4,
        read=4,
        status=4,
        backoff_factor=0.5,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=frozenset(["GET"]),
        respect_retry_after_header=True
    )
    adapter = HTTPAdapter(max_retries=retry)
    session.mount("https://", adapter)
    session.headers.update({"User-Agent": user_agent})
    return session

# ==============================================================================
# Core API Client (simplified from use case)
# ==============================================================================
class GTExAPIClient:
    """Simple client for GTEx Portal API v2"""

    def __init__(self, base_url: str = None, user_agent: str = None):
        self.base_url = base_url or DEFAULT_CONFIG["api_base_url"]
        self.session = create_retrying_session(
            user_agent or DEFAULT_CONFIG["user_agent"]
        )

    def resolve_gene_ids(
        self,
        gene_ids: List[str],
        timeout: int = None
    ) -> Dict[str, Any]:
        """Resolve gene symbols or GENCODE IDs to versioned GENCODE IDs."""
        if not gene_ids:
            return {'success': True, 'gene_ids': []}

        try:
            response = self.session.get(
                f"{self.base_url}/reference/gene",
                params={'geneId': gene_ids},
                timeout=timeout or DEFAULT_CONFIG["timeout"]
            )
            response.raise_for_status()
            payload = response.json()
        except (requests.RequestException, ValueError) as e:
            return {
                'success': False,
                'error': f"Failed to resolve gene IDs: {e}",
                'gene_ids': []
            }

        genes = payload.get('data', []) if isinstance(payload, dict) else []
        by_symbol = {}
        by_gencode = {}

        for gene in genes:
            if not isinstance(gene, dict):
                continue

            gencode_id = gene.get('gencodeId')
            symbol = gene.get('geneSymbol')
            if not gencode_id:
                continue

            by_gencode[gencode_id.upper()] = gencode_id
            by_gencode[gencode_id.split('.', 1)[0].upper()] = gencode_id
            if symbol:
                by_symbol[symbol.upper()] = gencode_id

        resolved = []
        unresolved = []
        seen = set()

        for gene_id in gene_ids:
            query = str(gene_id).strip()
            query_upper = query.upper()
            gencode_id = (
                by_symbol.get(query_upper)
                or by_gencode.get(query_upper)
                or by_gencode.get(query_upper.split('.', 1)[0])
            )

            if not gencode_id:
                unresolved.append(query)
                continue

            if gencode_id not in seen:
                resolved.append(gencode_id)
                seen.add(gencode_id)

        if unresolved:
            return {
                'success': False,
                'error': f"Could not resolve gene ID(s): {', '.join(unresolved)}",
                'gene_ids': []
            }

        return {'success': True, 'gene_ids': resolved}

    def get_gene_expression(
        self,
        gene_ids: List[str],
        dataset_id: str = None,
        tissue_ids: Optional[List[str]] = None,
        page: int = None,
        items_per_page: int = None,
        timeout: int = None
    ) -> Dict[str, Any]:
        """Get gene expression data across tissues.

        Follows the response's ``paging_info`` so that gene/tissue matrices
        larger than one page (itemsPerPage) are returned in full instead of
        being silently truncated to the first page.
        """

        url = f"{self.base_url}/expression/geneExpression"
        per_page = items_per_page or DEFAULT_CONFIG["items_per_page"]
        current_page = page or DEFAULT_CONFIG["page"]

        base_params = {
            'gencodeId': gene_ids,
            'datasetId': dataset_id or DEFAULT_CONFIG["default_dataset"],
            'itemsPerPage': per_page,
            'format': 'json'
        }

        if tissue_ids:
            base_params['tissueSiteDetailId'] = tissue_ids

        all_rows = []
        paging_info = {}
        try:
            while True:
                params = dict(base_params, page=current_page)
                response = self.session.get(
                    url,
                    params=params,
                    timeout=timeout or DEFAULT_CONFIG["timeout"]
                )
                response.raise_for_status()
                payload = response.json()
                rows = payload.get('data', []) if isinstance(payload, dict) else []
                all_rows.extend(rows)
                paging_info = (payload.get('paging_info') or {}) if isinstance(payload, dict) else {}
                total_pages = paging_info.get('numberOfPages', 1) or 1
                current_page += 1
                if current_page >= total_pages or not rows:
                    break
        except requests.RequestException as e:
            return {
                'success': False,
                'error': str(e),
                'data': None
            }

        return {
            'success': True,
            'data': {'data': all_rows, 'paging_info': paging_info},
            'status_code': response.status_code
        }

# ==============================================================================
# Utility Functions (inlined from use case)
# ==============================================================================
def calculate_expression_stats(expression_values: List[float]) -> Dict[str, float]:
    """Calculate basic statistics for expression data"""
    if not expression_values:
        return {
            'mean': 0.0, 'median': 0.0, 'min': 0.0, 'max': 0.0,
            'non_zero_count': 0, 'non_zero_percent': 0.0
        }

    sorted_values = sorted(expression_values)
    n = len(expression_values)
    non_zero_count = len([v for v in expression_values if v > 0])

    return {
        'mean': sum(expression_values) / n,
        'median': sorted_values[n // 2],
        'min': min(expression_values),
        'max': max(expression_values),
        'non_zero_count': non_zero_count,
        'non_zero_percent': (non_zero_count / n) * 100
    }

def format_tissue_name(tissue_id: str) -> str:
    """Convert tissue ID to readable format"""
    return tissue_id.replace('_', ' ').title()

def load_gene_list(file_path: Union[str, Path]) -> List[str]:
    """Load gene list from file (one gene per line)"""
    file_path = Path(file_path)
    if not file_path.exists():
        raise FileNotFoundError(f"Gene list file not found: {file_path}")

    with open(file_path) as f:
        # Support '#' full-line and inline comments (see examples/data/*.txt)
        genes = [line.split('#', 1)[0].strip() for line in f]

    return [gene for gene in genes if gene]

def save_results(data: Dict[str, Any], file_path: Union[str, Path]) -> None:
    """Save results to JSON file"""
    file_path = Path(file_path)
    file_path.parent.mkdir(parents=True, exist_ok=True)

    with open(file_path, 'w') as f:
        json.dump(data, f, indent=2)

# ==============================================================================
# Core Function (main logic extracted from use case)
# ==============================================================================
def run_gene_expression_analysis(
    gene_ids: Union[List[str], str],
    tissue_ids: Optional[Union[List[str], str]] = None,
    dataset_id: Optional[str] = None,
    output_file: Optional[Union[str, Path]] = None,
    config: Optional[Dict[str, Any]] = None,
    **kwargs
) -> Dict[str, Any]:
    """
    Analyze gene expression from GTEx Portal.

    Args:
        gene_ids: List of gene IDs/symbols or comma-separated string
        tissue_ids: List of tissue IDs or comma-separated string (optional)
        dataset_id: GTEx dataset ID (uses default if not provided)
        output_file: Path to save output (optional)
        config: Configuration dict (uses DEFAULT_CONFIG if not provided)
        **kwargs: Override specific config parameters

    Returns:
        Dict containing:
            - success: Boolean indicating success
            - data: Analysis results
            - summary: Execution metadata
            - output_file: Path to output file (if saved)

    Example:
        >>> result = run_gene_expression_analysis(
        ...     ["ENSG00000012048.20", "ENSG00000141510.16"],
        ...     ["Brain_Cortex", "Heart_Left_Ventricle"],
        ...     output_file="results/expression.json"
        ... )
        >>> print(result['summary']['genes_analyzed'])
    """
    # Setup configuration
    config = {**DEFAULT_CONFIG, **flatten_config(config), **kwargs}

    # Parse inputs
    if isinstance(gene_ids, str):
        gene_ids = [g.strip() for g in gene_ids.split(',') if g.strip()]

    if isinstance(tissue_ids, str):
        tissue_ids = [t.strip() for t in tissue_ids.split(',') if t.strip()]

    # Validation
    if not gene_ids:
        return {
            'success': False,
            'error': 'At least one gene ID is required',
            'data': None
        }

    if len(gene_ids) > config["max_genes"]:
        return {
            'success': False,
            'error': f'Maximum {config["max_genes"]} genes can be processed at once',
            'data': None
        }

    # Initialize API client
    api = GTExAPIClient(
        base_url=config.get("api_base_url"),
        user_agent=config.get("user_agent")
    )

    # Resolve symbols and unversioned IDs to the GENCODE IDs required by GTEx.
    requested_gene_ids = list(gene_ids)
    resolution = api.resolve_gene_ids(
        gene_ids=gene_ids,
        timeout=config["timeout"]
    )
    if not resolution['success']:
        return {
            'success': False,
            'error': resolution['error'],
            'data': None
        }
    gene_ids = resolution['gene_ids']

    # Query expression data
    result = api.get_gene_expression(
        gene_ids=gene_ids,
        tissue_ids=tissue_ids,
        dataset_id=dataset_id or config["default_dataset"],
        timeout=config["timeout"]
    )

    if not result['success']:
        return {
            'success': False,
            'error': result['error'],
            'data': None
        }

    # Parse results - GTEx API returns data in 'data' field
    api_response = result['data']
    expressions = api_response.get('data', []) if isinstance(api_response, dict) else []
    no_expression_data = not expressions

    # Group by gene and tissue
    gene_groups = {}
    for expr in expressions:
        gene_key = f"{expr.get('geneSymbol', 'Unknown')} ({expr.get('gencodeId', 'Unknown')})"
        if gene_key not in gene_groups:
            gene_groups[gene_key] = []
        gene_groups[gene_key].append(expr)

    # Analyze each gene
    analysis_results = {}

    for gene_key, gene_expressions in gene_groups.items():
        tissue_results = {}

        for expr in gene_expressions:
            tissue_name = format_tissue_name(expr.get('tissueSiteDetailId', 'Unknown'))
            expression_data = expr.get('data', [])

            if expression_data:
                stats = calculate_expression_stats(expression_data)
                tissue_results[tissue_name] = {
                    'samples': len(expression_data),
                    'statistics': stats,
                    'unit': expr.get('unit', 'TPM')
                }

        analysis_results[gene_key] = tissue_results

    # Prepare final result
    final_result = {
        'success': True,
        'data': analysis_results,
        'summary': {
            'genes_analyzed': len(gene_groups),
            'total_expressions': len(expressions),
            'query': {
                'genes': requested_gene_ids,
                'resolved_gencode_ids': gene_ids,
                'tissues': tissue_ids,
                'dataset': dataset_id or config["default_dataset"]
            }
        }
    }

    if no_expression_data:
        error_message = 'No expression data found for the specified parameters.'
        final_result['success'] = False
        final_result['error'] = error_message

    # Save output if requested
    if output_file:
        output_path = Path(output_file)
        save_results(final_result, output_path)
        final_result['output_file'] = str(output_path)

    return final_result

# ==============================================================================
# CLI Interface
# ==============================================================================
def main():
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s --genes BRCA1,TP53
  %(prog)s --genes ENSG00000012048.20 --tissues Brain_Cortex,Heart_Left_Ventricle
  %(prog)s --input examples/data/sample_genes.txt --output results/expression.json
  %(prog)s --genes BRCA1 --dataset gtex_v8 --config configs/gene_expression_config.json
        """
    )

    parser.add_argument('--genes', '-g',
                        help='Comma-separated list of gene IDs or symbols')
    parser.add_argument('--input', '-i',
                        help='File with gene list (one per line)')
    parser.add_argument('--tissues', '-t',
                        help='Comma-separated list of tissue IDs (optional)')
    parser.add_argument('--dataset', '-d',
                        help='Dataset ID (default: gtex_v8)')
    parser.add_argument('--output', '-o',
                        help='Output file path for JSON results')
    parser.add_argument('--config', '-c',
                        help='Config file (JSON)')

    args = parser.parse_args()

    # Validate input
    if not args.genes and not args.input:
        parser.error("Either --genes or --input must be provided")

    # Load genes
    if args.input:
        try:
            gene_ids = load_gene_list(args.input)
        except FileNotFoundError as e:
            print(f"Error: {e}")
            sys.exit(1)
    else:
        gene_ids = args.genes

    # Load config if provided
    config = None
    if args.config:
        try:
            with open(args.config) as f:
                config = json.load(f)
        except FileNotFoundError:
            print(f"Error: Config file not found: {args.config}")
            sys.exit(1)
        except json.JSONDecodeError:
            print(f"Error: Invalid JSON in config file: {args.config}")
            sys.exit(1)

    # Run analysis
    try:
        result = run_gene_expression_analysis(
            gene_ids=gene_ids,
            tissue_ids=args.tissues,
            dataset_id=args.dataset,
            output_file=args.output,
            config=config
        )

        if result['success']:
            print(f"✅ Analysis completed successfully!")
            print(f"Genes analyzed: {result['summary']['genes_analyzed']}")
            print(f"Total expressions: {result['summary']['total_expressions']}")
            if result.get('output_file'):
                print(f"Results saved to: {result['output_file']}")
        else:
            print(f"❌ Analysis failed: {result.get('error', 'Unknown error')}")
            sys.exit(1)

    except KeyboardInterrupt:
        print("\nAnalysis interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()
