#!/usr/bin/env python3
"""
GTEx eQTL Analysis
==================

This script demonstrates eQTL (expression Quantitative Trait Loci) analysis
using the GTEx Portal API. It finds genetic variants that affect gene expression.

Use Case: eQTL analysis and genetic associations with gene expression
Priority: High
Complexity: Medium

Example usage:
    python use_case_3_eqtl_analysis.py --gene BRCA1 --tissues Brain_Cortex,Heart_Left_Ventricle
    python use_case_3_eqtl_analysis.py --region chr17:43000000-43200000 --output eqtl_results.json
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

    def get_single_tissue_eqtls(
        self,
        gene_id: str,
        tissue_id: str,
        dataset_id: str = "gtex_v8"
    ) -> Dict[str, Any]:
        """Get single-tissue eQTL results for a gene"""

        url = f"{self.base_url}/association/singleTissueEqtl"

        params = {
            'gencodeId': gene_id,
            'tissueSiteDetailId': tissue_id,
            'datasetId': dataset_id,
            'format': 'json'
        }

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

    def get_multi_tissue_eqtls(
        self,
        gene_id: str,
        dataset_id: str = "gtex_v8"
    ) -> Dict[str, Any]:
        """Get multi-tissue eQTL meta-analysis results"""

        url = f"{self.base_url}/association/multiTissueEqtl"

        params = {
            'gencodeId': gene_id,
            'datasetId': dataset_id,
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

    def get_eqtl_genes_in_region(
        self,
        chromosome: str,
        start: int,
        end: int,
        dataset_id: str = "gtex_v8",
        tissue_ids: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """Get genes with eQTLs in a genomic region"""

        url = f"{self.base_url}/association/singleTissueEqtlByLocation"

        params = {
            'chromosome': chromosome,
            'start': start,
            'end': end,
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


def parse_genomic_region(region_str: str) -> tuple:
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

        if start >= end:
            raise ValueError("Start position must be less than end position")

        return chrom, start, end

    except (ValueError, TypeError) as e:
        raise ValueError(f"Invalid genomic region format. Use 'chr17:43000000-43200000' format. Error: {e}")


def format_tissue_name(tissue_id: str) -> str:
    """Convert tissue ID to readable format"""
    return tissue_id.replace('_', ' ').title()


def format_pvalue(pval: float) -> str:
    """Format p-value for display"""
    if pval < 1e-10:
        return f"{pval:.2e}"
    elif pval < 1e-5:
        return f"{pval:.1e}"
    else:
        return f"{pval:.6f}"


def analyze_gene_eqtls(
    gene_id: str,
    tissue_ids: Optional[List[str]] = None,
    dataset_id: str = "gtex_v8",
    include_multi_tissue: bool = True,
    output_file: Optional[str] = None
) -> Dict[str, Any]:
    """Analyze eQTLs for a specific gene"""

    api = GTExAPI()
    results = {}

    # The eQTL endpoints need versioned GENCODE ids, so resolve symbols first.
    try:
        resolved, unresolved = resolve_gene_ids(api.session, [gene_id], base_url=api.base_url)
    except requests.RequestException as e:
        print(f"Error: failed to resolve gene ID: {e}")
        return {'success': False, 'error': f"Failed to resolve gene ID: {e}"}
    if unresolved:
        print(f"Error: Could not resolve gene ID: {', '.join(unresolved)}")
        return {'success': False, 'error': f"Could not resolve gene ID: {', '.join(unresolved)}"}
    gene_id = resolved[0]

    print(f"Analyzing eQTLs for gene: {gene_id}")
    print(f"Dataset: {dataset_id}")

    # Single-tissue eQTL analysis
    if tissue_ids:
        print(f"Analyzing single-tissue eQTLs for {len(tissue_ids)} tissue(s)...")

        tissue_eqtls = {}
        for tissue_id in tissue_ids:
            tissue_name = format_tissue_name(tissue_id)
            print(f"\n  Querying {tissue_name}...")

            result = api.get_single_tissue_eqtls(
                gene_id=gene_id,
                tissue_id=tissue_id,
                dataset_id=dataset_id
            )

            if result['success']:
                # GTEx API returns data in 'data' field
                api_response = result['data']
                eqtls = api_response.get('data', []) if isinstance(api_response, dict) else []
                print(f"    Found {len(eqtls)} eQTL associations")

                if eqtls:
                    # Sort by significance
                    eqtls_sorted = sorted(eqtls, key=lambda x: float(x.get('pValue', 1)))

                    tissue_eqtls[tissue_id] = {
                        'tissue_name': tissue_name,
                        'eqtl_count': len(eqtls),
                        'top_eqtls': eqtls_sorted[:10],  # Top 10 most significant
                        'all_eqtls': eqtls_sorted
                    }

                    # Show top eQTLs
                    print(f"    Top eQTL: {eqtls_sorted[0].get('variantId', 'Unknown')} "
                          f"(p = {format_pvalue(float(eqtls_sorted[0].get('pValue', 1)))})")
                else:
                    tissue_eqtls[tissue_id] = {
                        'tissue_name': tissue_name,
                        'eqtl_count': 0,
                        'top_eqtls': [],
                        'all_eqtls': []
                    }
            else:
                print(f"    Error: {result['error']}")
                tissue_eqtls[tissue_id] = {
                    'tissue_name': tissue_name,
                    'error': result['error']
                }

        results['single_tissue'] = tissue_eqtls

    # Multi-tissue eQTL analysis
    if include_multi_tissue:
        print(f"\nAnalyzing multi-tissue eQTLs...")

        result = api.get_multi_tissue_eqtls(
            gene_id=gene_id,
            dataset_id=dataset_id
        )

        if result['success']:
            # GTEx API returns data in 'data' field
            api_response = result['data']
            multi_eqtls = api_response.get('data', []) if isinstance(api_response, dict) else []
            print(f"Found {len(multi_eqtls)} multi-tissue eQTL associations")

            if multi_eqtls:
                # Sort by significance
                multi_eqtls_sorted = sorted(multi_eqtls, key=lambda x: float(x.get('pValue', 1)))

                results['multi_tissue'] = {
                    'eqtl_count': len(multi_eqtls),
                    'top_eqtls': multi_eqtls_sorted[:10],
                    'all_eqtls': multi_eqtls_sorted
                }

                # Show top multi-tissue eQTL
                top_eqtl = multi_eqtls_sorted[0]
                print(f"Top multi-tissue eQTL: {top_eqtl.get('variantId', 'Unknown')} "
                      f"(p = {format_pvalue(float(top_eqtl.get('pValue', 1)))})")
            else:
                results['multi_tissue'] = {'eqtl_count': 0}
        else:
            print(f"Multi-tissue eQTL error: {result['error']}")
            results['multi_tissue'] = {'error': result['error']}

    # Save results if requested
    if output_file:
        output_data = {
            'query': {
                'gene_id': gene_id,
                'tissues': tissue_ids,
                'dataset': dataset_id
            },
            'results': results
        }

        with open(output_file, 'w') as f:
            json.dump(output_data, f, indent=2)
        print(f"\nResults saved to: {output_file}")

    return {
        'success': True,
        'data': results,
        'summary': {
            'gene_id': gene_id,
            'tissues_analyzed': len(tissue_ids) if tissue_ids else 0,
            'has_multi_tissue': include_multi_tissue
        }
    }


def analyze_region_eqtls(
    chromosome: str,
    start: int,
    end: int,
    tissue_ids: Optional[List[str]] = None,
    dataset_id: str = "gtex_v8",
    output_file: Optional[str] = None
) -> Dict[str, Any]:
    """Analyze eQTLs in a genomic region"""

    api = GTExAPI()

    region_str = f"{chromosome}:{start:,}-{end:,}"
    print(f"Analyzing eQTLs in region: {region_str}")
    if not tissue_ids:
        message = ("Region-based eQTL analysis requires --tissues (e.g. --tissues Liver); "
                   "the GTEx endpoint rejects region queries without a tissue.")
        print(f"Error: {message}")
        return {'success': False, 'error': message}
    print(f"Tissues: {', '.join(tissue_ids)}")

    result = api.get_eqtl_genes_in_region(
        chromosome=chromosome,
        start=start,
        end=end,
        tissue_ids=tissue_ids,
        dataset_id=dataset_id
    )

    if not result['success']:
        print(f"Error: {result['error']}")
        return {'success': False, 'error': result['error']}

    # GTEx API returns data in 'data' field
    api_response = result['data']
    eqtl_genes = api_response.get('data', []) if isinstance(api_response, dict) else []
    print(f"Found {len(eqtl_genes)} genes with eQTLs in this region")

    if not eqtl_genes:
        return {'success': True, 'data': [], 'message': 'No eQTL genes found in region'}

    # Analyze results
    gene_summary = {}
    for eqtl in eqtl_genes:
        gene_id = eqtl.get('gencodeId', 'Unknown')
        gene_symbol = eqtl.get('geneSymbol', 'Unknown')
        tissue = eqtl.get('tissueSiteDetailId', 'Unknown')
        pvalue = float(eqtl.get('pValue', 1))

        key = f"{gene_symbol} ({gene_id})"
        if key not in gene_summary:
            gene_summary[key] = {
                'gene_id': gene_id,
                'gene_symbol': gene_symbol,
                'tissues': [],
                'min_pvalue': pvalue,
                'eqtl_count': 0
            }

        gene_summary[key]['tissues'].append({
            'tissue_id': tissue,
            'tissue_name': format_tissue_name(tissue),
            'pvalue': pvalue,
            'variant': eqtl.get('variantId', 'Unknown')
        })

        gene_summary[key]['eqtl_count'] += 1
        if pvalue < gene_summary[key]['min_pvalue']:
            gene_summary[key]['min_pvalue'] = pvalue

    # Sort by significance
    sorted_genes = sorted(gene_summary.items(), key=lambda x: x[1]['min_pvalue'])

    print(f"\n### Genes with eQTLs in {region_str}")
    for gene_key, gene_data in sorted_genes[:20]:  # Show top 20
        print(f"\n{gene_key}")
        print(f"  Best p-value: {format_pvalue(gene_data['min_pvalue'])}")
        print(f"  Tissues with eQTLs: {len(set(t['tissue_name'] for t in gene_data['tissues']))}")

        # Show top tissues
        tissue_list = sorted(gene_data['tissues'], key=lambda x: x['pvalue'])[:3]
        for tissue in tissue_list:
            print(f"    {tissue['tissue_name']}: p = {format_pvalue(tissue['pvalue'])}")

    # Save results if requested
    if output_file:
        output_data = {
            'query': {
                'chromosome': chromosome,
                'start': start,
                'end': end,
                'tissues': tissue_ids,
                'dataset': dataset_id
            },
            'results': dict(sorted_genes)
        }

        with open(output_file, 'w') as f:
            json.dump(output_data, f, indent=2)
        print(f"\nResults saved to: {output_file}")

    return {
        'success': True,
        'data': dict(sorted_genes),
        'summary': {
            'region': region_str,
            'genes_with_eqtls': len(sorted_genes),
            'total_associations': len(eqtl_genes)
        }
    }


def main():
    parser = argparse.ArgumentParser(
        description="Analyze eQTLs using GTEx Portal",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Gene-based eQTL analysis
  %(prog)s --gene BRCA1 --tissues Brain_Cortex,Heart_Left_Ventricle
  %(prog)s --gene ENSG00000012048.20 --no-multi-tissue

  # Region-based eQTL analysis
  %(prog)s --region chr17:43000000-43200000
  %(prog)s --region chr1:1000000-2000000 --tissues Brain_Cortex
        """
    )

    # Main analysis options
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--gene', '-g',
                       help='Gene ID or symbol for gene-based eQTL analysis')
    group.add_argument('--region', '-r',
                       help='Genomic region (format: chr17:43000000-43200000)')

    # Common options
    parser.add_argument('--tissues', '-t',
                        help='Comma-separated list of tissue IDs (optional)')
    parser.add_argument('--dataset', '-d', default='gtex_v8',
                        help='Dataset ID (default: gtex_v8)')
    parser.add_argument('--output', '-o',
                        help='Output file path for JSON results (optional)')

    # Gene-specific options
    parser.add_argument('--no-multi-tissue', action='store_true',
                        help='Skip multi-tissue eQTL analysis (gene mode only)')

    args = parser.parse_args()

    # Parse tissues
    tissue_ids = [t.strip() for t in args.tissues.split(',')] if args.tissues else None

    try:
        if args.gene:
            # Gene-based analysis
            result = analyze_gene_eqtls(
                gene_id=args.gene,
                tissue_ids=tissue_ids,
                dataset_id=args.dataset,
                include_multi_tissue=not args.no_multi_tissue,
                output_file=args.output
            )
        else:
            # Region-based analysis
            chrom, start, end = parse_genomic_region(args.region)
            result = analyze_region_eqtls(
                chromosome=chrom,
                start=start,
                end=end,
                tissue_ids=tissue_ids,
                dataset_id=args.dataset,
                output_file=args.output
            )

        if result['success']:
            print(f"\neQTL analysis completed successfully!")
            if 'summary' in result:
                summary = result['summary']
                for key, value in summary.items():
                    print(f"{key.replace('_', ' ').title()}: {value}")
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