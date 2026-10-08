#!/usr/bin/env python3
"""
GTEx Tissue-Specific Gene Discovery
===================================

This script identifies genes with high expression in specific tissues,
useful for finding tissue-specific markers and understanding tissue biology.

Use Case: Find tissue-specific genes and expression patterns
Priority: High
Complexity: Medium

Example usage:
    python use_case_2_tissue_specific_genes.py --tissue Brain_Cortex --limit 20
    python use_case_2_tissue_specific_genes.py --tissue Heart_Left_Ventricle --no-filter-mt --output heart_genes.json
"""

import requests
import json
import argparse
import sys
from typing import List, Dict, Any, Optional
import pandas as pd

try:
    from _gtex_common import create_retrying_session, get_paged_rows
except ImportError:  # imported as examples.<module>
    from examples._gtex_common import create_retrying_session, get_paged_rows


class GTExAPI:
    """Simple client for GTEx Portal API v2"""

    def __init__(self, base_url: str = "https://gtexportal.org/api/v2"):
        self.base_url = base_url
        self.session = create_retrying_session()

    def get_top_expressed_genes(
        self,
        tissue_id: str,
        dataset_id: str = "gtex_v8",
        filter_mt_genes: bool = True,
        limit: int = 50
    ) -> Dict[str, Any]:
        """Get top expressed genes in a specific tissue"""

        url = f"{self.base_url}/expression/topExpressedGene"

        params = {
            'tissueSiteDetailId': tissue_id,
            'datasetId': dataset_id,
            'filterMtGene': 'true' if filter_mt_genes else 'false',
            'sortBy': 'median',
            'sortDirection': 'desc',
            'itemsPerPage': limit,
            'format': 'json'
        }

        try:
            response = self.session.get(url, params=params, timeout=30)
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
        dataset_id: str = "gtex_v8",
        tissue_ids: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """Get median gene expression across tissues"""

        url = f"{self.base_url}/expression/medianGeneExpression"

        params = {
            'gencodeId': gene_ids,
            'datasetId': dataset_id,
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


def format_tissue_name(tissue_id: str) -> str:
    """Convert tissue ID to readable format"""
    return tissue_id.replace('_', ' ').title()


def calculate_tissue_specificity_score(
    target_expression: float,
    other_expressions: List[float]
) -> float:
    """Calculate a simple tissue specificity score"""
    if not other_expressions:
        return 1.0

    max_other = max(other_expressions) if other_expressions else 0.0
    if max_other == 0:
        return 1.0

    # Simple ratio-based specificity score
    specificity = target_expression / max_other
    return min(specificity, 10.0)  # Cap at 10x


def analyze_tissue_specific_genes(
    tissue_id: str,
    dataset_id: str = "gtex_v8",
    filter_mt_genes: bool = True,
    limit: int = 50,
    calculate_specificity: bool = True,
    output_file: Optional[str] = None
) -> Dict[str, Any]:
    """Main function to find tissue-specific genes"""

    # Initialize API client
    api = GTExAPI()

    tissue_name = format_tissue_name(tissue_id)
    print(f"Finding top expressed genes in {tissue_name}...")
    print(f"Dataset: {dataset_id}")
    print(f"Filter mitochondrial genes: {filter_mt_genes}")
    print(f"Limit: {limit} genes")

    # Get top expressed genes in the tissue
    result = api.get_top_expressed_genes(
        tissue_id=tissue_id,
        dataset_id=dataset_id,
        filter_mt_genes=filter_mt_genes,
        limit=limit
    )

    if not result['success']:
        print(f"Error: {result['error']}")
        return {'success': False, 'error': result['error']}

    # GTEx API returns data in 'data' field, not 'topExpressedGene'
    api_response = result['data']
    top_genes = api_response.get('data', []) if isinstance(api_response, dict) else []

    if not top_genes:
        print("No gene expression data found for the specified tissue.")
        return {'success': False, 'data': [], 'error': 'No gene expression data found for the specified tissue'}

    print(f"Found {len(top_genes)} top expressed genes")

    # Analyze expression levels
    gene_analysis = []
    expressions = [gene['median'] for gene in top_genes]

    expression_stats = {
        'highest': max(expressions) if expressions else 0,
        'lowest': min(expressions) if expressions else 0,
        'mean': sum(expressions) / len(expressions) if expressions else 0,
        'median': sorted(expressions)[len(expressions) // 2] if expressions else 0
    }

    print(f"\n### Expression Statistics for {tissue_name}")
    print(f"Highest expression: {expression_stats['highest']:.3f} TPM")
    print(f"Lowest expression: {expression_stats['lowest']:.3f} TPM")
    print(f"Mean expression: {expression_stats['mean']:.3f} TPM")
    print(f"Median expression: {expression_stats['median']:.3f} TPM")

    # Optionally calculate tissue specificity for top genes
    if calculate_specificity and len(top_genes) > 0:
        print(f"\n### Calculating tissue specificity for top 10 genes...")

        # Get top 10 genes for specificity analysis
        top_genes_for_specificity = top_genes[:10]
        gene_ids = [gene['gencodeId'] for gene in top_genes_for_specificity]

        # Get median expression across all tissues for these genes
        median_result = api.get_median_gene_expression(
            gene_ids=gene_ids,
            dataset_id=dataset_id
        )

        if median_result['success']:
            # GTEx API returns data in 'data' field
            median_api_response = median_result['data']
            all_medians = median_api_response.get('data', []) if isinstance(median_api_response, dict) else []

            # Group by gene
            gene_medians = {}
            for median_data in all_medians:
                gene_id = median_data['gencodeId']
                if gene_id not in gene_medians:
                    gene_medians[gene_id] = {}
                gene_medians[gene_id][median_data['tissueSiteDetailId']] = median_data['median']

            # Calculate specificity scores
            for gene in top_genes_for_specificity:
                gene_id = gene['gencodeId']
                target_expr = gene['median']

                if gene_id in gene_medians:
                    tissue_expressions = gene_medians[gene_id]
                    other_expressions = [
                        expr for tissue, expr in tissue_expressions.items()
                        if tissue != tissue_id
                    ]
                    specificity_score = calculate_tissue_specificity_score(
                        target_expr, other_expressions
                    )
                else:
                    specificity_score = 1.0

                gene_analysis.append({
                    'gene_symbol': gene['geneSymbol'],
                    'gene_id': gene['gencodeId'],
                    'expression': target_expr,
                    'unit': gene.get('unit', 'TPM'),
                    'rank': len(gene_analysis) + 1,
                    'specificity_score': specificity_score,
                    'is_tissue_specific': specificity_score > 2.0
                })

    else:
        # Simple analysis without specificity calculation
        for i, gene in enumerate(top_genes):
            gene_analysis.append({
                'gene_symbol': gene['geneSymbol'],
                'gene_id': gene['gencodeId'],
                'expression': gene['median'],
                'unit': gene.get('unit', 'TPM'),
                'rank': i + 1,
                'specificity_score': None,
                'is_tissue_specific': None
            })

    # Display results
    print(f"\n### Top Expressed Genes in {tissue_name}")
    for gene in gene_analysis[:20]:  # Show top 20
        specificity_text = ""
        if gene['specificity_score'] is not None:
            if gene['is_tissue_specific']:
                specificity_text = f" (Specificity: {gene['specificity_score']:.1f}x - Tissue-specific)"
            else:
                specificity_text = f" (Specificity: {gene['specificity_score']:.1f}x)"

        print(f"{gene['rank']:2d}. {gene['gene_symbol']} ({gene['gene_id']})")
        print(f"    Expression: {gene['expression']:.3f} {gene['unit']}{specificity_text}")

    # Count tissue-specific genes
    if calculate_specificity:
        tissue_specific_count = sum(1 for g in gene_analysis if g.get('is_tissue_specific', False))
        print(f"\nTissue-specific genes identified: {tissue_specific_count}")

    # Save results if requested
    if output_file:
        output_data = {
            'query': {
                'tissue': tissue_id,
                'tissue_name': tissue_name,
                'dataset': dataset_id,
                'filter_mt_genes': filter_mt_genes,
                'limit': limit
            },
            'expression_statistics': expression_stats,
            'genes': gene_analysis
        }

        with open(output_file, 'w') as f:
            json.dump(output_data, f, indent=2)
        print(f"\nResults saved to: {output_file}")

    return {
        'success': True,
        'data': gene_analysis,
        'statistics': expression_stats,
        'summary': {
            'tissue': tissue_name,
            'genes_analyzed': len(gene_analysis),
            'tissue_specific_count': sum(1 for g in gene_analysis if g.get('is_tissue_specific', False))
        }
    }


def main():
    parser = argparse.ArgumentParser(
        description="Find tissue-specific genes using GTEx Portal",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s --tissue Brain_Cortex --limit 20
  %(prog)s --tissue Heart_Left_Ventricle --no-filter-mt
  %(prog)s --tissue Muscle_Skeletal --no-specificity --output muscle_genes.json

Available tissues include:
  Brain_Cortex, Heart_Left_Ventricle, Liver, Muscle_Skeletal,
  Lung, Skin_Not_Sun_Exposed_Suprapubic, and many others.
        """
    )

    parser.add_argument('--tissue', '-t', required=True,
                        help='Tissue ID (e.g., Brain_Cortex, Heart_Left_Ventricle)')
    parser.add_argument('--dataset', '-d', default='gtex_v8',
                        help='Dataset ID (default: gtex_v8)')
    parser.add_argument('--limit', '-l', type=int, default=50,
                        help='Number of top genes to retrieve (default: 50)')
    parser.add_argument('--no-filter-mt', action='store_true',
                        help='Include mitochondrial genes (default: filter out)')
    parser.add_argument('--no-specificity', action='store_true',
                        help='Skip tissue specificity calculation (faster)')
    parser.add_argument('--output', '-o',
                        help='Output file path for JSON results (optional)')

    args = parser.parse_args()

    # Run analysis
    try:
        result = analyze_tissue_specific_genes(
            tissue_id=args.tissue,
            dataset_id=args.dataset,
            filter_mt_genes=not args.no_filter_mt,
            limit=args.limit,
            calculate_specificity=not args.no_specificity,
            output_file=args.output
        )

        if result['success']:
            print(f"\nAnalysis completed successfully!")
            summary = result.get('summary', {})
            print(f"Tissue: {summary.get('tissue', 'Unknown')}")
            print(f"Genes analyzed: {summary.get('genes_analyzed', 0)}")
            if 'tissue_specific_count' in summary:
                print(f"Tissue-specific genes: {summary['tissue_specific_count']}")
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