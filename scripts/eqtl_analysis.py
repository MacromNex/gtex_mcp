#!/usr/bin/env python3
"""
Script: eqtl_analysis.py
Description: Analyze eQTL (expression Quantitative Trait Loci) associations from GTEx Portal

Original Use Case: examples/use_case_3_eqtl_analysis.py
Dependencies Removed: pandas (unused)

Usage:
    python scripts/eqtl_analysis.py --gene <gene_id> --tissues <tissue_list> --output <output_file>

Example:
    python scripts/eqtl_analysis.py --gene ENSG00000012048.20 --tissues Liver --output results/eqtl_results.json
"""

# ==============================================================================
# Minimal Imports (only essential packages)
# ==============================================================================
import argparse
import json
import sys
from pathlib import Path
from typing import Union, Optional, Dict, Any, List, Tuple
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
try:
    from lib.utils import flatten_config
except ImportError:  # when imported as scripts.<module>
    from scripts.lib.utils import flatten_config
import re

# ==============================================================================
# Configuration (extracted from use case)
# ==============================================================================
DEFAULT_CONFIG = {
    "api_base_url": "https://gtexportal.org/api/v2",
    "default_dataset": "gtex_v8",
    "timeout": 30,
    "user_agent": "GTEx-MCP-Python/1.0",
    "significance_threshold": 5e-8,
    "max_eqtls_display": 10,
    "min_pvalue": 1e-100,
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

    def _get_paginated(
        self,
        url: str,
        params: Dict[str, Any],
        timeout: int = None
    ) -> Dict[str, Any]:
        """Fetch all pages from a GTEx association endpoint."""
        all_data = []
        page = 0
        total_items = None

        while True:
            request_params = {
                **params,
                'page': page,
                'itemsPerPage': DEFAULT_CONFIG["items_per_page"]
            }

            try:
                response = self.session.get(
                    url,
                    params=request_params,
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
                    'error': 'Unexpected association response format',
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

    def get_single_tissue_eqtls(
        self,
        gene_id: str,
        tissue_id: str,
        dataset_id: str = None,
        timeout: int = None
    ) -> Dict[str, Any]:
        """Get single-tissue eQTL results for a gene"""

        url = f"{self.base_url}/association/singleTissueEqtl"

        params = {
            'gencodeId': gene_id,
            'tissueSiteDetailId': tissue_id,
            'datasetId': dataset_id or DEFAULT_CONFIG["default_dataset"],
            'format': 'json'
        }

        return self._get_paginated(url, params, timeout)

    def get_multi_tissue_eqtls(
        self,
        gene_id: str,
        dataset_id: str = None,
        timeout: int = None
    ) -> Dict[str, Any]:
        """Get multi-tissue eQTL meta-analysis results"""

        url = f"{self.base_url}/association/metasoft"

        params = {
            'gencodeId': gene_id,
            'datasetId': dataset_id or DEFAULT_CONFIG["default_dataset"],
            'format': 'json'
        }

        return self._get_paginated(url, params, timeout)

    def get_eqtl_genes_in_region(
        self,
        chromosome: str,
        start: int,
        end: int,
        dataset_id: str = None,
        tissue_ids: Optional[List[str]] = None,
        timeout: int = None
    ) -> Dict[str, Any]:
        """Get genes with eQTLs in a genomic region"""

        url = f"{self.base_url}/association/singleTissueEqtlByLocation"

        params = {
            'chromosome': chromosome,
            'start': start,
            'end': end,
            'datasetId': dataset_id or DEFAULT_CONFIG["default_dataset"],
            'format': 'json'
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

# ==============================================================================
# Utility Functions (inlined from use case)
# ==============================================================================
def parse_genomic_region(region_str: str) -> Tuple[str, int, int]:
    """Parse genomic region string (e.g., 'chr17:43000000-43200000')"""
    try:
        if ':' not in region_str or '-' not in region_str:
            raise ValueError("Invalid format")

        chrom, coords = region_str.split(':')
        start, end = coords.split('-')

        chrom = chrom.strip()
        start = int(start.strip())
        end = int(end.strip())

        # Validate chromosome format
        if not chrom.startswith('chr'):
            chrom = f'chr{chrom}'

        if not re.match(r'^chr([1-9]|1\d|2[0-2]|X|Y)$', chrom):
            raise ValueError(f"Invalid chromosome: {chrom}")

        if start >= end or start < 0:
            raise ValueError(f"Invalid coordinates: {start}-{end}")

        return chrom, start, end

    except (ValueError, IndexError) as e:
        raise ValueError(f"Invalid genomic region format '{region_str}'. Expected format: chr:start-end (e.g., chr17:43000000-43200000)")

def format_tissue_name(tissue_id: str) -> str:
    """Convert tissue ID to readable format"""
    return tissue_id.replace('_', ' ').title()

def format_pvalue(pvalue: float) -> str:
    """Format p-value for display"""
    if pvalue == 0 or pvalue < DEFAULT_CONFIG["min_pvalue"]:
        return f"< {DEFAULT_CONFIG['min_pvalue']:.0e}"
    elif pvalue < 0.001:
        return f"{pvalue:.2e}"
    else:
        return f"{pvalue:.6f}"

def parse_variant_alleles(variant_id: str) -> Tuple[str, str]:
    """Extract reference and alternate alleles from a GTEx variant ID."""
    parts = str(variant_id).split('_')
    if len(parts) >= 5:
        return parts[-3], parts[-2]
    return 'Unknown', 'Unknown'

def load_gene_list(file_path: Union[str, Path]) -> List[str]:
    """Load gene list from file (one gene per line)"""
    file_path = Path(file_path)
    if not file_path.exists():
        raise FileNotFoundError(f"Gene list file not found: {file_path}")

    with open(file_path) as f:
        # Support '#' full-line and inline comments (see examples/data/*.txt)
        genes = [line.split('#', 1)[0].strip() for line in f]

    return [gene for gene in genes if gene]

def load_region_list(file_path: Union[str, Path]) -> List[str]:
    """Load genomic region list from file (one region per line)"""
    file_path = Path(file_path)
    if not file_path.exists():
        raise FileNotFoundError(f"Region list file not found: {file_path}")

    with open(file_path) as f:
        # Support '#' full-line and inline comments (see examples/data/*.txt)
        regions = [line.split('#', 1)[0].strip() for line in f]

    return [region for region in regions if region]

def save_results(data: Dict[str, Any], file_path: Union[str, Path]) -> None:
    """Save results to JSON file"""
    file_path = Path(file_path)
    file_path.parent.mkdir(parents=True, exist_ok=True)

    with open(file_path, 'w') as f:
        json.dump(data, f, indent=2)

# ==============================================================================
# Core Function (main logic extracted from use case)
# ==============================================================================
def run_eqtl_analysis(
    gene_id: Optional[str] = None,
    tissue_ids: Optional[Union[List[str], str]] = None,
    genomic_region: Optional[str] = None,
    dataset_id: Optional[str] = None,
    include_multi_tissue: bool = True,
    include_regional: bool = False,
    output_file: Optional[Union[str, Path]] = None,
    config: Optional[Dict[str, Any]] = None,
    **kwargs
) -> Dict[str, Any]:
    """
    Analyze eQTL associations from GTEx Portal.

    Args:
        gene_id: Gene ID (GENCODE format preferred, e.g., ENSG00000012048.20)
        tissue_ids: List of tissue IDs or comma-separated string
        genomic_region: Genomic region (format: chr:start-end)
        dataset_id: GTEx dataset ID (uses default if not provided)
        include_multi_tissue: Whether to include multi-tissue meta-analysis
        include_regional: Whether to include regional eQTL analysis
        output_file: Path to save output (optional)
        config: Configuration dict (uses DEFAULT_CONFIG if not provided)
        **kwargs: Override specific config parameters

    Returns:
        Dict containing:
            - success: Boolean indicating success
            - data: Analysis results with eQTL associations
            - summary: Execution metadata
            - output_file: Path to output file (if saved)

    Example:
        >>> result = run_eqtl_analysis(
        ...     gene_id="ENSG00000012048.20",
        ...     tissue_ids=["Liver", "Brain_Cortex"],
        ...     output_file="results/eqtl_results.json"
        ... )
        >>> print(result['summary']['total_eqtls_found'])
    """
    # Setup configuration
    config = {**DEFAULT_CONFIG, **flatten_config(config), **kwargs}

    # Parse inputs
    if isinstance(tissue_ids, str):
        tissue_ids = [t.strip() for t in tissue_ids.split(',') if t.strip()]

    # Validation
    if not gene_id and not genomic_region:
        return {
            'success': False,
            'error': 'Either gene_id or genomic_region is required',
            'data': None
        }

    # A genomic region is itself a request for regional analysis.
    if genomic_region:
        include_regional = True

    # Initialize API client
    api = GTExAPIClient(
        base_url=config.get("api_base_url"),
        user_agent=config.get("user_agent")
    )

    analysis_results = {}
    total_eqtls = 0
    analysis_errors = []

    # Gene-based eQTL analysis
    if gene_id:
        gene_results = {}

        # Single-tissue eQTL analysis
        if tissue_ids:
            single_tissue_results = {}

            for tissue_id in tissue_ids:
                result = api.get_single_tissue_eqtls(
                    gene_id=gene_id,
                    tissue_id=tissue_id,
                    dataset_id=dataset_id or config["default_dataset"],
                    timeout=config["timeout"]
                )

                if result['success']:
                    # Parse response - GTEx API returns data in 'data' field
                    api_response = result['data']
                    eqtls = api_response.get('data', []) if isinstance(api_response, dict) else []

                    # Process eQTLs
                    processed_eqtls = []
                    for eqtl in eqtls:
                        variant_id = eqtl.get('variantId', 'Unknown')
                        ref_allele, alt_allele = parse_variant_alleles(variant_id)
                        processed_eqtl = {
                            'snp_id': eqtl.get('snpId', 'Unknown'),
                            'variant_id': variant_id,
                            'chromosome': eqtl.get('chromosome', 'Unknown'),
                            'position': eqtl.get('pos', 0),
                            'ref_allele': ref_allele,
                            'alt_allele': alt_allele,
                            'pvalue': eqtl.get('pValue', eqtl.get('pvalue', 1.0)),
                            'effect_size': eqtl.get('nes', eqtl.get('beta', 0.0)),
                            'effect_size_metric': 'NES'
                        }
                        processed_eqtls.append(processed_eqtl)

                    # Sort by p-value
                    processed_eqtls.sort(key=lambda x: x['pvalue'])

                    single_tissue_results[tissue_id] = {
                        'tissue_name': format_tissue_name(tissue_id),
                        'eqtls_found': len(processed_eqtls),
                        'eqtls': processed_eqtls[:config.get("max_eqtls_display", 10)]
                    }

                    total_eqtls += len(processed_eqtls)

                else:
                    analysis_errors.append({
                        'scope': f'single_tissue:{tissue_id}',
                        'error': result['error']
                    })
                    single_tissue_results[tissue_id] = {
                        'tissue_name': format_tissue_name(tissue_id),
                        'error': result['error'],
                        'eqtls_found': 0,
                        'eqtls': []
                    }

            gene_results['single_tissue'] = single_tissue_results

        # Multi-tissue eQTL meta-analysis (if requested and available)
        if include_multi_tissue:
            multi_result = api.get_multi_tissue_eqtls(
                gene_id=gene_id,
                dataset_id=dataset_id or config["default_dataset"],
                timeout=config["timeout"]
            )

            if multi_result['success']:
                api_response = multi_result['data']
                multi_eqtls = api_response.get('data', []) if isinstance(api_response, dict) else []

                processed_multi_eqtls = []
                for eqtl in multi_eqtls:
                    meta_pvalue = eqtl.get('metaP', 1.0)
                    tissue_results = {}
                    for tissue_id, tissue_stats in eqtl.get('tissues', {}).items():
                        if not isinstance(tissue_stats, dict):
                            continue
                        mvalue = tissue_stats.get('mValue')
                        pvalue = tissue_stats.get('pValue')
                        standard_error = tissue_stats.get('se')
                        effect_size = tissue_stats.get('nes')
                        tissue_results[tissue_id] = {
                            'mvalue': mvalue if isinstance(mvalue, (int, float)) else 0.0,
                            'pvalue': pvalue if isinstance(pvalue, (int, float)) else 1.0,
                            'standard_error': (
                                standard_error
                                if isinstance(standard_error, (int, float))
                                else None
                            ),
                            'effect_size': (
                                effect_size
                                if isinstance(effect_size, (int, float))
                                else 0.0
                            ),
                            'effect_size_metric': 'NES'
                        }

                    mvalues = [
                        stats['mvalue']
                        for stats in tissue_results.values()
                    ]
                    processed_eqtl = {
                        'variant_id': eqtl.get('variantId', 'Unknown'),
                        'pvalue': meta_pvalue,
                        'meta_pvalue': meta_pvalue,
                        'tissues_analyzed': len(tissue_results),
                        'max_mvalue': max(mvalues) if mvalues else 0.0,
                        'tissues': tissue_results
                    }
                    processed_multi_eqtls.append(processed_eqtl)

                # Sort by p-value
                processed_multi_eqtls.sort(key=lambda x: x['pvalue'])

                gene_results['multi_tissue'] = {
                    'eqtls_found': len(processed_multi_eqtls),
                    'eqtls': processed_multi_eqtls[:config.get("max_eqtls_display", 10)]
                }

                total_eqtls += len(processed_multi_eqtls)

            else:
                analysis_errors.append({
                    'scope': 'multi_tissue',
                    'error': multi_result['error']
                })
                gene_results['multi_tissue'] = {
                    'error': multi_result['error'],
                    'eqtls_found': 0,
                    'eqtls': []
                }

        analysis_results['gene_based'] = {
            'gene_id': gene_id,
            'results': gene_results
        }

    # Regional eQTL analysis
    if include_regional and genomic_region:
        try:
            chromosome, start, end = parse_genomic_region(genomic_region)

            regional_result = api.get_eqtl_genes_in_region(
                chromosome=chromosome,
                start=start,
                end=end,
                dataset_id=dataset_id or config["default_dataset"],
                tissue_ids=tissue_ids,
                timeout=config["timeout"]
            )

            if regional_result['success']:
                api_response = regional_result['data']
                regional_eqtls = (
                    api_response.get('singleTissueEqtl', [])
                    if isinstance(api_response, dict)
                    else []
                )

                # Process regional results
                processed_regional = []
                for eqtl in regional_eqtls:
                    processed_eqtl = {
                        'gene_id': eqtl.get('gencodeId', 'Unknown'),
                        'gene_symbol': eqtl.get('geneSymbol', 'Unknown'),
                        'variant_id': eqtl.get('variantId', 'Unknown'),
                        'tissue_id': eqtl.get('tissueSiteDetailId', 'Unknown'),
                        'pvalue': eqtl.get('pValue', eqtl.get('pvalue', 1.0)),
                        'effect_size': eqtl.get('nes', eqtl.get('beta', 0.0)),
                        'effect_size_metric': 'NES'
                    }
                    processed_regional.append(processed_eqtl)

                # Sort by p-value
                processed_regional.sort(key=lambda x: x['pvalue'])

                analysis_results['regional'] = {
                    'region': genomic_region,
                    'chromosome': chromosome,
                    'start': start,
                    'end': end,
                    'eqtls_found': len(processed_regional),
                    'eqtls': processed_regional[:config.get("max_eqtls_display", 10)]
                }

                total_eqtls += len(processed_regional)

            else:
                analysis_errors.append({
                    'scope': 'regional',
                    'error': regional_result['error']
                })
                analysis_results['regional'] = {
                    'region': genomic_region,
                    'error': regional_result['error'],
                    'eqtls_found': 0,
                    'eqtls': []
                }

        except ValueError as e:
            analysis_errors.append({
                'scope': 'regional',
                'error': str(e)
            })
            analysis_results['regional'] = {
                'region': genomic_region,
                'error': str(e),
                'eqtls_found': 0,
                'eqtls': []
            }

    # Prepare final result
    final_result = {
        'success': not analysis_errors,
        'data': analysis_results,
        'summary': {
            'total_eqtls_found': total_eqtls,
            'analysis_types': list(analysis_results.keys()),
            'query': {
                'gene_id': gene_id,
                'tissue_ids': tissue_ids,
                'genomic_region': genomic_region,
                'dataset': dataset_id or config["default_dataset"]
            }
        }
    }
    if analysis_errors:
        final_result['error'] = f'{len(analysis_errors)} eQTL request(s) failed'
        final_result['errors'] = analysis_errors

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
  %(prog)s --gene ENSG00000012048.20 --tissues Liver
  %(prog)s --gene BRCA1 --tissues Brain_Cortex,Heart_Left_Ventricle
  %(prog)s --region chr17:43000000-43200000 --tissues Liver --regional
  %(prog)s --input-genes examples/data/sample_genes.txt --output results/eqtl_results.json
  %(prog)s --gene ENSG00000012048.20 --config configs/eqtl_config.json
        """
    )

    parser.add_argument('--gene', '-g',
                        help='Gene ID or symbol (GENCODE IDs preferred)')
    parser.add_argument('--input-genes',
                        help='File with gene list (one per line)')
    parser.add_argument('--tissues', '-t',
                        help='Comma-separated list of tissue IDs')
    parser.add_argument('--region', '-r',
                        help='Genomic region (format: chr:start-end)')
    parser.add_argument('--input-regions',
                        help='File with genomic regions (one per line)')
    parser.add_argument('--dataset', '-d',
                        help='Dataset ID (default: gtex_v8)')
    parser.add_argument('--no-multi-tissue', action='store_true',
                        help='Skip multi-tissue meta-analysis')
    parser.add_argument('--regional', action='store_true',
                        help='Include regional eQTL analysis')
    parser.add_argument('--output', '-o',
                        help='Output file path for JSON results')
    parser.add_argument('--config', '-c',
                        help='Config file (JSON)')

    args = parser.parse_args()

    # Validate input
    if not any([args.gene, args.input_genes, args.region, args.input_regions]):
        parser.error("One of --gene, --input-genes, --region, or --input-regions must be provided")

    # Load genes if from file
    gene_id = args.gene
    if args.input_genes:
        try:
            gene_list = load_gene_list(args.input_genes)
            if not gene_list:
                print("Error: No genes found in input file")
                sys.exit(1)
            gene_id = gene_list[0]  # Use first gene
        except FileNotFoundError as e:
            print(f"Error: {e}")
            sys.exit(1)

    # Load regions if from file
    genomic_region = args.region
    if args.input_regions:
        try:
            region_list = load_region_list(args.input_regions)
            if not region_list:
                print("Error: No regions found in input file")
                sys.exit(1)
            genomic_region = region_list[0]  # Use first region
        except FileNotFoundError as e:
            print(f"Error: {e}")
            sys.exit(1)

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
        result = run_eqtl_analysis(
            gene_id=gene_id,
            tissue_ids=args.tissues,
            genomic_region=genomic_region,
            dataset_id=args.dataset,
            include_multi_tissue=not args.no_multi_tissue,
            include_regional=args.regional,
            output_file=args.output,
            config=config
        )

        if result['success']:
            print(f"✅ eQTL analysis completed successfully!")
            print(f"Total eQTLs found: {result['summary']['total_eqtls_found']}")
            print(f"Analysis types: {', '.join(result['summary']['analysis_types'])}")
            if result.get('output_file'):
                print(f"Results saved to: {result['output_file']}")
        else:
            print(f"❌ Analysis failed: {result.get('error', 'Unknown error')}")
            for error in result.get('errors', []):
                print(f"  - {error['scope']}: {error['error']}")
            sys.exit(1)

    except KeyboardInterrupt:
        print("\neQTL analysis interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()
