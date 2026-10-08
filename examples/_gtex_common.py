"""Shared helpers for the GTEx example scripts.

Keeps the examples in step with the (fixed) ``scripts/`` implementations:
* retrying HTTP session for transient GTEx SSL/timeout/5xx failures
* gene symbol / GENCODE resolution (the geneExpression endpoint needs the
  versioned GENCODE id, not a symbol)
* paging_info-aware GET so results larger than one page are not truncated
"""

from typing import Any, Dict, List, Tuple

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

DEFAULT_BASE_URL = "https://gtexportal.org/api/v2"
USER_AGENT = "GTEx-MCP-Python/1.0"


def create_retrying_session(user_agent: str = USER_AGENT) -> requests.Session:
    """Session with retries for transient GTEx failures (mirrors scripts/)."""
    session = requests.Session()
    retry = Retry(
        total=4, connect=4, read=4, status=4,
        backoff_factor=0.5,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=frozenset(["GET"]),
        respect_retry_after_header=True,
    )
    session.mount("https://", HTTPAdapter(max_retries=retry))
    session.headers.update({"User-Agent": user_agent})
    return session


def resolve_gene_ids(
    session: requests.Session,
    gene_ids: List[str],
    base_url: str = DEFAULT_BASE_URL,
    timeout: int = 30,
) -> Tuple[List[str], List[str]]:
    """Resolve symbols / unversioned ids to versioned GENCODE ids.

    Returns ``(resolved, unresolved)`` preserving input order and de-duplicating.
    """
    if not gene_ids:
        return [], []
    response = session.get(
        f"{base_url}/reference/gene",
        params={"geneId": gene_ids},
        timeout=timeout,
    )
    response.raise_for_status()
    payload = response.json()
    genes = payload.get("data", []) if isinstance(payload, dict) else []

    by_symbol: Dict[str, str] = {}
    by_gencode: Dict[str, str] = {}
    for gene in genes or []:
        if not isinstance(gene, dict):
            continue
        gencode_id = gene.get("gencodeId")
        if not gencode_id:
            continue
        symbol = gene.get("geneSymbol")
        by_gencode[gencode_id.upper()] = gencode_id
        by_gencode[gencode_id.split(".", 1)[0].upper()] = gencode_id
        if symbol:
            by_symbol[symbol.upper()] = gencode_id

    resolved: List[str] = []
    unresolved: List[str] = []
    seen = set()
    for gene_id in gene_ids:
        query = str(gene_id).strip()
        upper = query.upper()
        gencode_id = (
            by_symbol.get(upper)
            or by_gencode.get(upper)
            or by_gencode.get(upper.split(".", 1)[0])
        )
        if not gencode_id:
            unresolved.append(query)
            continue
        if gencode_id not in seen:
            resolved.append(gencode_id)
            seen.add(gencode_id)
    return resolved, unresolved


def get_paged_rows(
    session: requests.Session,
    url: str,
    params: Dict[str, Any],
    timeout: int = 30,
    max_pages: int = 200,
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """GET ``url`` following ``paging_info``; returns (all_rows, last_paging)."""
    rows_all: List[Dict[str, Any]] = []
    paging: Dict[str, Any] = {}
    page = 0
    while page < max_pages:
        request_params = dict(params, page=page)
        response = session.get(url, params=request_params, timeout=timeout)
        response.raise_for_status()
        payload = response.json()
        rows = payload.get("data", []) if isinstance(payload, dict) else []
        rows_all.extend(rows)
        paging = (payload.get("paging_info") or {}) if isinstance(payload, dict) else {}
        total_pages = paging.get("numberOfPages", 1) or 1
        page += 1
        if page >= total_pages or not rows:
            break
    return rows_all, paging
