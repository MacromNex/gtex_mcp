#!/usr/bin/env python3
"""
Script: tissue_specific_genes.py
Description: Discover tissue-specific genes and calculate tissue specificity scores from GTEx Portal

Original Use Case: examples/use_case_2_tissue_specific_genes.py
Dependencies Removed: pandas (unused)

Usage:
    python scripts/tissue_specific_genes.py --tissue <tissue_id> --output <output_file>

Example:
    python scripts/tissue_specific_genes.py --tissue Brain_Cortex --limit 20 --output results/brain_markers.json
"""

# ==============================================================================
# Minimal Imports (only essential packages)
# ==============================================================================
import argparse
import json
import math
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
    "default_limit": 50,
    "timeout": 30,
    "user_agent": "GTEx-MCP-Python/1.0",
    "filter_mt_genes": True,
    "sort_by": "median",
    "sort_direction": "desc",
    "specificity_threshold": 2.0,
    "min_expression": 1.0,
    "items_per_page": 250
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

    def get_top_expressed_genes(
        self,
        tissue_id: str,
        dataset_id: str = None,
        filter_mt_genes: bool = None,
        limit: int = None,
        timeout: int = None
    ) -> Dict[str, Any]:
        """Get top expressed genes in a specific tissue"""

        url = f"{self.base_url}/expression/topExpressedGene"

        params = {
            'tissueSiteDetailId': tissue_id,
            'datasetId': dataset_id or DEFAULT_CONFIG["default_dataset"],
            'filterMtGene': 'true' if (filter_mt_genes if filter_mt_genes is not None else DEFAULT_CONFIG["filter_mt_genes"]) else 'false',
            'sortBy': DEFAULT_CONFIG["sort_by"],
            'sortDirection': DEFAULT_CONFIG["sort_direction"],
            'itemsPerPage': limit or DEFAULT_CONFIG["default_limit"],
            'format': 'json'
        }

        try:
            response = self.session.get(
                url,
                params=params,
                timeout=timeout or DEFAULT_CONFIG["timeout"]
            )
            response.raise_for_status()
            return {
                'success': True,
                'data': response.json(),
                'status_code': response.status_code
            }
        except requests.RequestException as e:
            return {
                'success': False,
                'error': str(e),
                'data': None
            }

    def get_median_gene_expression(
        self,
        gene_ids: List[str],
        dataset_id: str = None,
        tissue_ids: Optional[List[str]] = None,
        timeout: int = None
    ) -> Dict[str, Any]:
        """Get median gene expression across tissues"""

        url = f"{self.base_url}/expression/medianGeneExpression"

        all_data = []
        page = 0
        total_items = None

        while True:
            params = {
                'gencodeId': gene_ids,
                'datasetId': dataset_id or DEFAULT_CONFIG["default_dataset"],
                'format': 'json',
                'page': page,
                'itemsPerPage': DEFAULT_CONFIG["items_per_page"]
            }

            if tissue_ids:
                params['tissueSiteDetailId'] = tissue_ids

            try:
                response = self.session.get(
                    url,
                    params=params,
                    timeout=timeout or DEFAULT_CONFIG["timeout"]
                )
                response.raise_for_status()
                payload = response.json()
            except (requests.RequestException, ValueError) as e:
                return {
                    'success': False,
                    'error': str(e),
                    'data': None
                }

            page_data = payload.get('data', []) if isinstance(payload, dict) else []
            if not isinstance(page_data, list):
                return {
                    'success': False,
                    'error': 'Unexpected median expression response format',
                    'data': None
                }

            all_data.extend(page_data)

            paging_info = payload.get('paging_info', {}) if isinstance(payload, dict) else {}
            number_of_pages = paging_info.get('numberOfPages', 0)
            total_items = paging_info.get('totalNumberOfItems', len(all_data))

            page += 1
            if page >= number_of_pages:
                break

        return {
            'success': True,
            'data': {
                'data': all_data,
                'paging_info': {
                    'numberOfPages': page,
                    'page': 0,
                    'totalNumberOfItems': total_items
                }
            },
            'status_code': response.status_code
        }

    def get_available_tissues(
        self,
        dataset_id: str = None,
        timeout: int = None
    ) -> Dict[str, Any]:
        """Get all available tissue site details for a dataset."""
        url = f"{self.base_url}/dataset/tissueSiteDetail"
        all_data = []
        page = 0
        total_items = None

        while True:
            params = {
                'datasetId': dataset_id or DEFAULT_CONFIG["default_dataset"],
                'format': 'json',
                'page': page,
                'itemsPerPage': DEFAULT_CONFIG["items_per_page"]
            }

            try:
                response = self.session.get(
                    url,
                    params=params,
                    timeout=timeout or DEFAULT_CONFIG["timeout"]
                )
                response.raise_for_status()
                payload = response.json()
            except (requests.RequestException, ValueError) as e:
                return {
                    'success': False,
                    'error': str(e),
                    'data': None
                }

            page_data = payload.get('data', []) if isinstance(payload, dict) else []
            if not isinstance(page_data, list):
                return {
                    'success': False,
                    'error': 'Unexpected tissue response format',
                    'data': None
                }

            all_data.extend(page_data)
            paging_info = payload.get('paging_info', {}) if isinstance(payload, dict) else {}
            number_of_pages = paging_info.get('numberOfPages', 0)
            total_items = paging_info.get('totalNumberOfItems', len(all_data))

            page += 1
            if page >= number_of_pages:
                break

        return {
            'success': True,
            'data': {
                'data': all_data,
                'paging_info': {
                    'numberOfPages': page,
                    'page': 0,
                    'totalNumberOfItems': total_items
                }
            },
            'status_code': response.status_code
        }

# ==============================================================================
# Utility Functions (inlined from use case)
# ==============================================================================
def format_tissue_name(tissue_id: str) -> str:
    """Convert tissue ID to readable format"""
    return tissue_id.replace('_', ' ').title()

def calculate_tissue_specificity(
    target_expression: float,
    other_expressions: List[float],
    min_expression: float = None
) -> float:
    """Calculate tissue specificity score"""
    min_expr = min_expression or DEFAULT_CONFIG["min_expression"]

    if target_expression < min_expr:
        return 0.0

    if not other_expressions:
        return float('inf')

    max_other = max(other_expressions)
    if max_other < min_expr:
        return float('inf')

    return target_expression / max_other

def load_tissue_list(file_path: Union[str, Path]) -> List[str]:
    """Load tissue list from file (one tissue per line)"""
    file_path = Path(file_path)
    if not file_path.exists():
        raise FileNotFoundError(f"Tissue list file not found: {file_path}")

    with open(file_path) as f:
        # Support '#' full-line and inline comments (see examples/data/*.txt)
        tissues = [line.split('#', 1)[0].strip() for line in f]

    return [tissue for tissue in tissues if tissue]

def save_results(data: Dict[str, Any], file_path: Union[str, Path]) -> None:
    """Save results to JSON file"""
    file_path = Path(file_path)
    file_path.parent.mkdir(parents=True, exist_ok=True)

    def normalize_non_finite(value: Any) -> Any:
        if isinstance(value, float) and not math.isfinite(value):
            return None
        if isinstance(value, dict):
            return {key: normalize_non_finite(item) for key, item in value.items()}
        if isinstance(value, list):
            return [normalize_non_finite(item) for item in value]
        return value

    with open(file_path, 'w') as f:
        json.dump(normalize_non_finite(data), f, indent=2, allow_nan=False)

# ==============================================================================
# Core Function (main logic extracted from use case)
# ==============================================================================
def run_tissue_specific_analysis(
    tissue_id: str,
    limit: Optional[int] = None,
    filter_mt_genes: Optional[bool] = None,
    calculate_specificity: bool = True,
    specificity_limit: Optional[int] = None,
    dataset_id: Optional[str] = None,
    output_file: Optional[Union[str, Path]] = None,
    config: Optional[Dict[str, Any]] = None,
    **kwargs
) -> Dict[str, Any]:
    """
    Discover tissue-specific genes and calculate specificity scores.

    Args:
        tissue_id: GTEx tissue identifier (e.g., 'Brain_Cortex')
        limit: Number of top expressed genes to retrieve
        filter_mt_genes: Whether to filter out mitochondrial genes
        calculate_specificity: Whether to calculate tissue specificity scores
        specificity_limit: Number of top genes for specificity analysis
        dataset_id: GTEx dataset ID (uses default if not provided)
        output_file: Path to save output (optional)
        config: Configuration dict (uses DEFAULT_CONFIG if not provided)
        **kwargs: Override specific config parameters

    Returns:
        Dict containing:
            - success: Boolean indicating success
            - data: Analysis results with top genes and specificity scores
            - summary: Execution metadata
            - output_file: Path to output file (if saved)

    Example:
        >>> result = run_tissue_specific_analysis(
        ...     tissue_id="Brain_Cortex",
        ...     limit=20,
        ...     calculate_specificity=True,
        ...     output_file="results/brain_markers.json"
        ... )
        >>> print(result['summary']['genes_found'])
    """
    # Setup configuration
    config = {**DEFAULT_CONFIG, **flatten_config(config), **kwargs}

    # Validation
    if not tissue_id:
        return {
            'success': False,
            'error': 'Tissue ID is required',
            'data': None
        }

    # Initialize API client
    api = GTExAPIClient(
        base_url=config.get("api_base_url"),
        user_agent=config.get("user_agent")
    )

    # Get top expressed genes in the tissue
    result = api.get_top_expressed_genes(
        tissue_id=tissue_id,
        dataset_id=dataset_id or config["default_dataset"],
        filter_mt_genes=filter_mt_genes if filter_mt_genes is not None else config["filter_mt_genes"],
        limit=limit or config["default_limit"],
        timeout=config["timeout"]
    )

    if not result['success']:
        return {
            'success': False,
            'error': f"Failed to get top expressed genes: {result['error']}",
            'data': None
        }

    # Parse top expressed genes - GTEx API returns data in 'data' field
    api_response = result['data']
    top_genes = api_response.get('data', []) if isinstance(api_response, dict) else []

    if not top_genes:
        return {
            'success': True,
            'data': {'top_genes': [], 'specificity_scores': []},
            'message': f'No genes found for tissue: {tissue_id}',
            'summary': {'genes_found': 0, 'tissue': tissue_id}
        }

    # Process top genes results
    processed_genes = []
    for gene in top_genes:
        processed_gene = {
            'gene_symbol': gene.get('geneSymbol', 'Unknown'),
            'gencode_id': gene.get('gencodeId', 'Unknown'),
            'median_expression': gene.get('median', 0.0),
            'unit': gene.get('unit', 'TPM'),
            'description': gene.get('description', 'No description')
        }
        processed_genes.append(processed_gene)

    analysis_results = {
        'tissue': {
            'id': tissue_id,
            'name': format_tissue_name(tissue_id)
        },
        'top_genes': processed_genes
    }

    # Calculate tissue specificity if requested
    if calculate_specificity and processed_genes:
        specificity_genes = processed_genes[:specificity_limit or min(10, len(processed_genes))]
        gene_ids = [g['gencode_id'] for g in specificity_genes]

        # Get median expression across all tissues for specificity calculation
        median_result = api.get_median_gene_expression(
            gene_ids=gene_ids,
            dataset_id=dataset_id or config["default_dataset"],
            timeout=config["timeout"]
        )

        if median_result['success']:
            median_api_response = median_result['data']
            median_data = median_api_response.get('data', []) if isinstance(median_api_response, dict) else []

            # Calculate specificity scores
            specificity_results = []
            for gene_info in specificity_genes:
                gene_id = gene_info['gencode_id']
                target_expression = gene_info['median_expression']

                # Find median expressions for this gene in other tissues
                other_expressions = []
                for median_entry in median_data:
                    if median_entry.get('gencodeId') == gene_id and median_entry.get('tissueSiteDetailId') != tissue_id:
                        other_expressions.append(median_entry.get('median', 0.0))

                specificity_score = calculate_tissue_specificity(
                    target_expression,
                    other_expressions,
                    config.get("min_expression")
                )

                specificity_entry = {
                    **gene_info,
                    'specificity_score': specificity_score,
                    'other_tissues_max': max(other_expressions) if other_expressions else 0.0,
                    'other_tissues_count': len(other_expressions)
                }
                specificity_results.append(specificity_entry)

            # Sort by specificity score
            specificity_results.sort(key=lambda x: x['specificity_score'], reverse=True)
            analysis_results['specificity_scores'] = specificity_results

    # Prepare final result
    final_result = {
        'success': True,
        'data': analysis_results,
        'summary': {
            'tissue': tissue_id,
            'genes_found': len(processed_genes),
            'specificity_analyzed': len(analysis_results.get('specificity_scores', [])),
            'query': {
                'tissue_id': tissue_id,
                'limit': limit or config["default_limit"],
                'filter_mt_genes': filter_mt_genes if filter_mt_genes is not None else config["filter_mt_genes"],
                'dataset': dataset_id or config["default_dataset"]
            }
        }
    }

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
  %(prog)s --tissue Brain_Cortex --limit 20
  %(prog)s --tissue Heart_Left_Ventricle --no-filter-mt --limit 50
  %(prog)s --input examples/data/sample_tissues.txt --output results/tissue_markers.json
  %(prog)s --tissue Brain_Cortex --config configs/tissue_specific_config.json
        """
    )

    parser.add_argument('--tissue', '-t',
                        help='GTEx tissue identifier (e.g., Brain_Cortex)')
    parser.add_argument('--input', '-i',
                        help='File with tissue ID (first line used)')
    parser.add_argument('--limit', '-l', type=int,
                        help='Number of top expressed genes to retrieve')
    parser.add_argument('--no-filter-mt', action='store_true',
                        help='Include mitochondrial genes (default: filter out)')
    parser.add_argument('--no-specificity', action='store_true',
                        help='Skip tissue specificity calculation')
    parser.add_argument('--specificity-limit', type=int,
                        help='Number of top genes for specificity analysis')
    parser.add_argument('--dataset', '-d',
                        help='Dataset ID (default: gtex_v8)')
    parser.add_argument('--output', '-o',
                        help='Output file path for JSON results')
    parser.add_argument('--config', '-c',
                        help='Config file (JSON)')

    args = parser.parse_args()

    # Validate input
    if not args.tissue and not args.input:
        parser.error("Either --tissue or --input must be provided")

    # Load tissue ID
    if args.input:
        try:
            tissue_list = load_tissue_list(args.input)
            if not tissue_list:
                print("Error: No tissue found in input file")
                sys.exit(1)
            tissue_id = tissue_list[0]  # Use first tissue
        except FileNotFoundError as e:
            print(f"Error: {e}")
            sys.exit(1)
    else:
        tissue_id = args.tissue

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
        result = run_tissue_specific_analysis(
            tissue_id=tissue_id,
            limit=args.limit,
            filter_mt_genes=not args.no_filter_mt,
            calculate_specificity=not args.no_specificity,
            specificity_limit=args.specificity_limit,
            dataset_id=args.dataset,
            output_file=args.output,
            config=config
        )

        if result['success']:
            print(f"✅ Analysis completed successfully!")
            print(f"Tissue: {result['summary']['tissue']}")
            print(f"Genes found: {result['summary']['genes_found']}")
            if 'specificity_analyzed' in result['summary']:
                print(f"Specificity analyzed: {result['summary']['specificity_analyzed']}")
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
