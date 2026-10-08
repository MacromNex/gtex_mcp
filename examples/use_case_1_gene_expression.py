#!/usr/bin/env python3
"""
GTEx Gene Expression Analysis
=============================

This script demonstrates how to query gene expression data from the GTEx Portal API.
It retrieves gene expression levels across tissues for specific genes.

Use Case: Gene expression patterns and tissue specificity
Priority: High
Complexity: Simple

Example usage:
    python use_case_1_gene_expression.py --genes BRCA1,TP53 --tissues Brain_Cortex,Heart_Left_Ventricle
    python use_case_1_gene_expression.py --genes ENSG00000012048.20 --output results.json
"""

import requests
import json
import argparse
import sys
from typing import List, Dict, Any, Optional
import pandas as pd

try:
    from _gtex_common import create_retrying_session, get_paged_rows, resolve_gene_ids
except ImportError:  # imported as examples.<module>
    from examples._gtex_common import create_retrying_session, get_paged_rows, resolve_gene_ids


class GTExAPI:
    """Simple client for GTEx Portal API v2"""

    def __init__(self, base_url: str = "https://gtexportal.org/api/v2"):
        self.base_url = base_url
        self.session = create_retrying_session()

    def get_gene_expression(
        self,
        gene_ids: List[str],
        dataset_id: str = "gtex_v8",
        tissue_ids: Optional[List[str]] = None,
        page: int = 0,
        items_per_page: int = 250
    ) -> Dict[str, Any]:
        """Get gene expression data across tissues (follows paging_info)."""

        url = f"{self.base_url}/expression/geneExpression"
        params = {
            'gencodeId': gene_ids,
            'datasetId': dataset_id,
            'itemsPerPage': items_per_page,
            'format': 'json'
        }

        if tissue_ids:
            params['tissueSiteDetailId'] = tissue_ids

        try:
            rows, paging = get_paged_rows(self.session, url, params, timeout=30)
            return {
                'success': True,
                'data': {'data': rows, 'paging_info': paging},
            }
        except requests.RequestException as e:
            return {
                'success': False,
                'error': str(e),
                'data': None
            }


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


def analyze_gene_expression(
    gene_ids: List[str],
    tissue_ids: Optional[List[str]] = None,
    dataset_id: str = "gtex_v8",
    output_file: Optional[str] = None
) -> Dict[str, Any]:
    """Main function to analyze gene expression"""

    # Initialize API client
    api = GTExAPI()

    print(f"Querying gene expression for {len(gene_ids)} gene(s)...")
    if tissue_ids:
        print(f"Filtering for {len(tissue_ids)} tissue(s): {', '.join(tissue_ids)}")

    # The geneExpression endpoint needs versioned GENCODE ids, so resolve symbols first.
    try:
        resolved, unresolved = resolve_gene_ids(api.session, gene_ids, base_url=api.base_url)
    except requests.RequestException as e:
        print(f"Error: failed to resolve gene IDs: {e}")
        return {'success': False, 'error': f"Failed to resolve gene IDs: {e}"}
    if unresolved:
        print(f"Error: Could not resolve gene ID(s): {', '.join(unresolved)}")
        return {'success': False, 'error': f"Could not resolve gene ID(s): {', '.join(unresolved)}"}
    gene_ids = resolved

    # Query expression data
    result = api.get_gene_expression(
        gene_ids=gene_ids,
        tissue_ids=tissue_ids,
        dataset_id=dataset_id
    )

    if not result['success']:
        print(f"Error: {result['error']}")
        return {'success': False, 'error': result['error']}

    # Parse results
    # GTEx API returns data in 'data' field, not 'geneExpression'
    api_response = result['data']
    expressions = api_response.get('data', []) if isinstance(api_response, dict) else []
    print(f"API Response structure: {list(api_response.keys()) if isinstance(api_response, dict) else 'Not a dict'}")

    if not expressions:
        print("No expression data found for the specified parameters.")
        return {'success': False, 'data': [], 'error': 'No expression data found for the specified parameters'}

    print(f"Found {len(expressions)} expression results")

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
        print(f"\n### {gene_key}")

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

                print(f"  {tissue_name}:")
                print(f"    Samples: {stats['non_zero_count']}/{len(expression_data)} expressing")
                print(f"    Mean: {stats['mean']:.3f} {expr.get('unit', 'TPM')}")
                print(f"    Median: {stats['median']:.3f} {expr.get('unit', 'TPM')}")
                print(f"    Range: {stats['min']:.3f} - {stats['max']:.3f} {expr.get('unit', 'TPM')}")

        analysis_results[gene_key] = tissue_results

    # Save results if requested
    if output_file:
        with open(output_file, 'w') as f:
            json.dump({
                'query': {
                    'genes': gene_ids,
                    'tissues': tissue_ids,
                    'dataset': dataset_id
                },
                'results': analysis_results
            }, f, indent=2)
        print(f"\nResults saved to: {output_file}")

    return {
        'success': True,
        'data': analysis_results,
        'summary': {
            'genes_analyzed': len(gene_groups),
            'total_expressions': len(expressions)
        }
    }


def main():
    parser = argparse.ArgumentParser(
        description="Query gene expression data from GTEx Portal",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s --genes BRCA1,TP53
  %(prog)s --genes ENSG00000012048.20 --tissues Brain_Cortex,Heart_Left_Ventricle
  %(prog)s --genes BRCA1 --dataset gtex_v8 --output results.json
        """
    )

    parser.add_argument('--genes', '-g', required=True,
                        help='Comma-separated list of gene IDs or symbols (max 60)')
    parser.add_argument('--tissues', '-t',
                        help='Comma-separated list of tissue IDs (optional)')
    parser.add_argument('--dataset', '-d', default='gtex_v8',
                        help='Dataset ID (default: gtex_v8)')
    parser.add_argument('--output', '-o',
                        help='Output file path for JSON results (optional)')

    args = parser.parse_args()

    # Parse input parameters
    gene_ids = [g.strip() for g in args.genes.split(',') if g.strip()]
    tissue_ids = [t.strip() for t in args.tissues.split(',')] if args.tissues else None

    if len(gene_ids) > 60:
        print("Error: Maximum 60 genes can be processed at once")
        sys.exit(1)

    if not gene_ids:
        print("Error: At least one gene ID is required")
        sys.exit(1)

    # Run analysis
    try:
        result = analyze_gene_expression(
            gene_ids=gene_ids,
            tissue_ids=tissue_ids,
            dataset_id=args.dataset,
            output_file=args.output
        )

        if result['success']:
            print(f"\nAnalysis completed successfully!")
            print(f"Genes analyzed: {result.get('summary', {}).get('genes_analyzed', 0)}")
        else:
            print(f"Analysis failed: {result.get('error', 'Unknown error')}")
            sys.exit(1)

    except KeyboardInterrupt:
        print("\nAnalysis interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()