"""
Shared GTEx API client for MCP scripts.

This is the common API client extracted from all use cases to eliminate duplication.
"""

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from typing import List, Dict, Any, Optional

class GTExAPIClient:
    """Unified client for GTEx Portal API v2.

    This client provides access to all GTEx API endpoints used by the MCP scripts.
    It includes common error handling and response formatting.

    Example:
        >>> client = GTExAPIClient()
        >>> result = client.get_gene_expression(["ENSG00000012048.20"], ["Brain_Cortex"])
        >>> if result['success']:
        ...     print(f"Found {len(result['data']['data'])} expression records")
    """

    def __init__(
        self,
        base_url: str = "https://gtexportal.org/api/v2",
        user_agent: str = "GTEx-MCP-Python/1.0",
        timeout: int = 30
    ):
        """Initialize API client.

        Args:
            base_url: GTEx API base URL
            user_agent: User agent string for requests
            timeout: Default request timeout in seconds
        """
        self.base_url = base_url
        self.timeout = timeout
        self.session = requests.Session()
        retry = Retry(
            total=4, connect=4, read=4, status=4,
            backoff_factor=0.5,
            status_forcelist=(429, 500, 502, 503, 504),
            allowed_methods=frozenset(["GET"]),
            respect_retry_after_header=True,
        )
        self.session.mount("https://", HTTPAdapter(max_retries=retry))
        self.session.headers.update({
            'User-Agent': user_agent
        })

    def _make_request(self, url: str, params: dict) -> Dict[str, Any]:
        """Make API request with common error handling.

        Args:
            url: API endpoint URL
            params: Query parameters

        Returns:
            Dictionary with success flag, data, and error information
        """
        try:
            all_rows = []
            paging_info = {}
            current_page = params.get('page', 0)
            while True:
                request_params = dict(params, page=current_page)
                response = self.session.get(url, params=request_params, timeout=self.timeout)
                response.raise_for_status()
                payload = response.json()
                if not (isinstance(payload, dict) and isinstance(payload.get('data'), list)):
                    # Non-paginated endpoint: return as-is.
                    return {
                        'success': True,
                        'data': payload,
                        'status_code': response.status_code
                    }
                all_rows.extend(payload['data'])
                paging_info = payload.get('paging_info') or {}
                total_pages = paging_info.get('numberOfPages', 1) or 1
                current_page += 1
                if current_page >= total_pages or not payload['data']:
                    break
            return {
                'success': True,
                'data': {'data': all_rows, 'paging_info': paging_info},
                'status_code': response.status_code
            }
        except requests.RequestException as e:
            return {
                'success': False,
                'error': str(e),
                'data': None,
                'status_code': getattr(e.response, 'status_code', None) if hasattr(e, 'response') else None
            }

    def get_gene_expression(
        self,
        gene_ids: List[str],
        tissue_ids: Optional[List[str]] = None,
        dataset_id: str = "gtex_v8",
        page: int = 0,
        items_per_page: int = 250
    ) -> Dict[str, Any]:
        """Get gene expression data across tissues.

        Args:
            gene_ids: List of gene IDs (GENCODE IDs preferred)
            tissue_ids: Optional list of tissue IDs to filter
            dataset_id: GTEx dataset ID
            page: Page number for pagination
            items_per_page: Items per page

        Returns:
            API response with expression data
        """
        url = f"{self.base_url}/expression/geneExpression"

        params = {
            'gencodeId': gene_ids,
            'datasetId': dataset_id,
            'page': page,
            'itemsPerPage': items_per_page,
            'format': 'json'
        }

        if tissue_ids:
            params['tissueSiteDetailId'] = tissue_ids

        return self._make_request(url, params)

    def get_top_expressed_genes(
        self,
        tissue_id: str,
        dataset_id: str = "gtex_v8",
        filter_mt_genes: bool = True,
        limit: int = 50
    ) -> Dict[str, Any]:
        """Get top expressed genes in a specific tissue.

        Args:
            tissue_id: GTEx tissue identifier
            dataset_id: GTEx dataset ID
            filter_mt_genes: Whether to filter out mitochondrial genes
            limit: Number of top genes to return

        Returns:
            API response with top expressed genes
        """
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

        return self._make_request(url, params)

    def get_median_gene_expression(
        self,
        gene_ids: List[str],
        dataset_id: str = "gtex_v8",
        tissue_ids: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """Get median gene expression across tissues.

        Args:
            gene_ids: List of gene IDs
            dataset_id: GTEx dataset ID
            tissue_ids: Optional list of tissue IDs to filter

        Returns:
            API response with median expression data
        """
        url = f"{self.base_url}/expression/medianGeneExpression"

        params = {
            'gencodeId': gene_ids,
            'datasetId': dataset_id,
            'format': 'json'
        }

        if tissue_ids:
            params['tissueSiteDetailId'] = tissue_ids

        return self._make_request(url, params)

    def get_single_tissue_eqtls(
        self,
        gene_id: str,
        tissue_id: str,
        dataset_id: str = "gtex_v8"
    ) -> Dict[str, Any]:
        """Get single-tissue eQTL results for a gene.

        Args:
            gene_id: Gene ID (GENCODE ID preferred)
            tissue_id: GTEx tissue identifier
            dataset_id: GTEx dataset ID

        Returns:
            API response with eQTL associations
        """
        url = f"{self.base_url}/association/singleTissueEqtl"

        params = {
            'gencodeId': gene_id,
            'tissueSiteDetailId': tissue_id,
            'datasetId': dataset_id,
            'format': 'json'
        }

        return self._make_request(url, params)

    def get_multi_tissue_eqtls(
        self,
        gene_id: str,
        dataset_id: str = "gtex_v8"
    ) -> Dict[str, Any]:
        """Get multi-tissue eQTL meta-analysis results.

        Args:
            gene_id: Gene ID (GENCODE ID preferred)
            dataset_id: GTEx dataset ID

        Returns:
            API response with multi-tissue eQTL meta-analysis
        """
        url = f"{self.base_url}/association/multiTissueEqtl"

        params = {
            'gencodeId': gene_id,
            'datasetId': dataset_id,
            'format': 'json'
        }

        return self._make_request(url, params)

    def get_eqtl_genes_in_region(
        self,
        chromosome: str,
        start: int,
        end: int,
        dataset_id: str = "gtex_v8",
        tissue_ids: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """Get genes with eQTLs in a genomic region.

        Args:
            chromosome: Chromosome (e.g., 'chr17')
            start: Start position
            end: End position
            dataset_id: GTEx dataset ID
            tissue_ids: Optional list of tissue IDs to filter

        Returns:
            API response with regional eQTL data
        """
        url = f"{self.base_url}/association/dyneqtl"

        params = {
            'chromosome': chromosome,
            'start': start,
            'end': end,
            'datasetId': dataset_id,
            'format': 'json'
        }

        if tissue_ids:
            params['tissueSiteDetailId'] = tissue_ids

        return self._make_request(url, params)