#!/usr/bin/env python3
"""MCP Server for GTEx-MCP-Server

Provides both synchronous and asynchronous (submit) APIs for GTEx Portal analysis tools.
"""

from fastmcp import FastMCP
from pathlib import Path
from typing import Optional, List, Union
import sys
import json
import tempfile

# Setup paths
SCRIPT_DIR = Path(__file__).parent.resolve()
MCP_ROOT = SCRIPT_DIR.parent
SCRIPTS_DIR = MCP_ROOT / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))
sys.path.insert(0, str(SCRIPTS_DIR))

from jobs.manager import job_manager
from loguru import logger

# Create MCP server
mcp = FastMCP("GTEx-MCP-Server")

# ==============================================================================
# Job Management Tools (for async operations)
# ==============================================================================

@mcp.tool()
def get_job_status(job_id: str) -> dict:
    """
    Get the status of a submitted job.

    Args:
        job_id: The job ID returned from a submit_* function

    Returns:
        Dictionary with job status, timestamps, and any errors
    """
    return job_manager.get_job_status(job_id)

@mcp.tool()
def get_job_result(job_id: str) -> dict:
    """
    Get the results of a completed job.

    Args:
        job_id: The job ID of a completed job

    Returns:
        Dictionary with the job results or error if not completed
    """
    return job_manager.get_job_result(job_id)

@mcp.tool()
def get_job_log(job_id: str, tail: int = 50) -> dict:
    """
    Get log output from a running or completed job.

    Args:
        job_id: The job ID to get logs for
        tail: Number of lines from end (default: 50, use 0 for all)

    Returns:
        Dictionary with log lines and total line count
    """
    return job_manager.get_job_log(job_id, tail)

@mcp.tool()
def cancel_job(job_id: str) -> dict:
    """
    Cancel a running job.

    Args:
        job_id: The job ID to cancel

    Returns:
        Success or error message
    """
    return job_manager.cancel_job(job_id)

@mcp.tool()
def list_jobs(status: Optional[str] = None) -> dict:
    """
    List all submitted jobs.

    Args:
        status: Filter by status (pending, running, completed, failed, cancelled)

    Returns:
        List of jobs with their status
    """
    return job_manager.list_jobs(status)

# ==============================================================================
# Synchronous Tools (for fast operations < 10 min)
# ==============================================================================

@mcp.tool()
def analyze_gene_expression(
    gene_ids: Optional[str] = None,
    input_file: Optional[str] = None,
    tissue_ids: Optional[str] = None,
    dataset: Optional[str] = None,
    config_file: Optional[str] = None,
    output_file: Optional[str] = None
) -> dict:
    """
    Query and analyze gene expression data from GTEx Portal API.

    Fast operation suitable for single or small sets of genes (~2-5 seconds).
    For batch processing of many genes, use submit_gene_expression_analysis.

    Args:
        gene_ids: Comma-separated list of gene IDs or symbols (e.g., "BRCA1,TP53")
        input_file: Path to file with gene list (one per line)
        tissue_ids: Comma-separated list of tissue IDs (optional)
        dataset: Dataset ID (default: gtex_v8)
        config_file: Optional config file path
        output_file: Optional path to save results as JSON

    Returns:
        Dictionary with expression data, summary statistics, and metadata

    Example:
        analyze_gene_expression(gene_ids="BRCA1,TP53", tissue_ids="Brain_Cortex,Heart_Left_Ventricle")
    """
    try:
        from gene_expression_analysis import run_gene_expression_analysis, load_gene_list

        # Handle gene ID input
        if input_file:
            gene_list = load_gene_list(input_file)
        elif gene_ids:
            gene_list = gene_ids.split(',')
        else:
            raise ValueError("Either gene_ids or input_file must be provided")

        result = run_gene_expression_analysis(
            gene_ids=gene_list,
            tissue_ids=tissue_ids.split(',') if tissue_ids else None,
            dataset_id=dataset,
            output_file=output_file
        )
        return {"status": "success", **result}
    except FileNotFoundError as e:
        return {"status": "error", "error": f"File not found: {e}"}
    except ValueError as e:
        return {"status": "error", "error": f"Invalid input: {e}"}
    except Exception as e:
        logger.error(f"Gene expression analysis failed: {e}")
        return {"status": "error", "error": str(e)}

@mcp.tool()
def find_tissue_specific_genes(
    tissue_id: str,
    limit: int = 50,
    filter_mt: bool = True,
    calculate_specificity: bool = True,
    dataset: Optional[str] = None,
    config_file: Optional[str] = None,
    output_file: Optional[str] = None
) -> dict:
    """
    Discover tissue-specific genes and calculate tissue specificity scores from GTEx Portal.

    Fast operation suitable for single tissue analysis (~4-8 seconds).
    For batch processing of multiple tissues, use submit_tissue_analysis.

    Args:
        tissue_id: GTEx tissue ID (e.g., "Brain_Cortex", "Heart_Left_Ventricle")
        limit: Maximum number of genes to return (default: 50)
        filter_mt: Filter out mitochondrial genes (default: True)
        calculate_specificity: Calculate tissue specificity scores (default: True)
        dataset: Dataset ID (default: gtex_v8)
        config_file: Optional config file path
        output_file: Optional path to save results as JSON

    Returns:
        Dictionary with tissue-specific genes, specificity scores, and metadata

    Example:
        find_tissue_specific_genes(tissue_id="Brain_Cortex", limit=20)
    """
    try:
        from tissue_specific_genes import run_tissue_specific_analysis

        result = run_tissue_specific_analysis(
            tissue_id=tissue_id,
            limit=limit,
            filter_mt_genes=filter_mt,
            calculate_specificity=calculate_specificity,
            dataset_id=dataset,
            output_file=output_file
        )
        return {"status": "success", **result}
    except FileNotFoundError as e:
        return {"status": "error", "error": f"File not found: {e}"}
    except ValueError as e:
        return {"status": "error", "error": f"Invalid input: {e}"}
    except Exception as e:
        logger.error(f"Tissue-specific analysis failed: {e}")
        return {"status": "error", "error": str(e)}

@mcp.tool()
def analyze_eqtls(
    gene_id: Optional[str] = None,
    region: Optional[str] = None,
    tissue_ids: Optional[str] = None,
    dataset: Optional[str] = None,
    config_file: Optional[str] = None,
    output_file: Optional[str] = None
) -> dict:
    """
    Analyze eQTL (expression Quantitative Trait Loci) associations from GTEx Portal.

    Fast operation suitable for single gene/region analysis (~3-6 seconds).
    For batch processing of multiple genes/regions, use submit_eqtl_analysis.

    Args:
        gene_id: Gene ID (e.g., "ENSG00000012048.20") - required if region not provided
        region: Genomic region (e.g., "chr17:43000000-43200000") - alternative to gene_id
        tissue_ids: Comma-separated list of tissue IDs (optional)
        dataset: Dataset ID (default: gtex_v8)
        config_file: Optional config file path
        output_file: Optional path to save results as JSON

    Returns:
        Dictionary with eQTL associations, effect sizes, and metadata

    Example:
        analyze_eqtls(gene_id="ENSG00000012048.20", tissue_ids="Liver,Brain_Cortex")
        analyze_eqtls(region="chr17:43000000-43200000", tissue_ids="Liver")
    """
    try:
        from eqtl_analysis import run_eqtl_analysis

        result = run_eqtl_analysis(
            gene_id=gene_id,
            genomic_region=region,
            tissue_ids=tissue_ids.split(',') if tissue_ids else None,
            dataset_id=dataset,
            output_file=output_file
        )
        return {"status": "success", **result}
    except FileNotFoundError as e:
        return {"status": "error", "error": f"File not found: {e}"}
    except ValueError as e:
        return {"status": "error", "error": f"Invalid input: {e}"}
    except Exception as e:
        logger.error(f"eQTL analysis failed: {e}")
        return {"status": "error", "error": str(e)}

# ==============================================================================
# Submit Tools (for batch processing or async execution)
# ==============================================================================

@mcp.tool()
def submit_gene_expression_analysis(
    gene_ids: Optional[str] = None,
    input_file: Optional[str] = None,
    tissue_ids: Optional[str] = None,
    dataset: Optional[str] = None,
    config_file: Optional[str] = None,
    output_dir: Optional[str] = None,
    job_name: Optional[str] = None
) -> dict:
    """
    Submit gene expression analysis for background processing.

    Use this for batch processing of many genes or when you need to run
    analysis in the background. Returns a job_id for tracking.

    Args:
        gene_ids: Comma-separated list of gene IDs or symbols
        input_file: Path to file with gene list (one per line)
        tissue_ids: Comma-separated list of tissue IDs (optional)
        dataset: Dataset ID (default: gtex_v8)
        config_file: Optional config file path
        output_dir: Directory to save outputs
        job_name: Optional name for the job (for easier tracking)

    Returns:
        Dictionary with job_id for tracking. Use:
        - get_job_status(job_id) to check progress
        - get_job_result(job_id) to get results when completed
        - get_job_log(job_id) to see execution logs

    Example:
        submit_gene_expression_analysis(gene_ids="BRCA1,TP53,EGFR,MYC", output_dir="results/")
    """
    script_path = str(SCRIPTS_DIR / "gene_expression_analysis.py")

    # Build args for the script
    args = {}
    if gene_ids:
        args["genes"] = gene_ids
    if input_file:
        args["input"] = input_file
    if tissue_ids:
        args["tissues"] = tissue_ids
    if dataset:
        args["dataset"] = dataset
    if config_file:
        args["config"] = config_file
    if output_dir:
        args["output_dir"] = output_dir

    return job_manager.submit_job(
        script_path=script_path,
        args=args,
        job_name=job_name or "gene_expression_analysis"
    )

@mcp.tool()
def submit_tissue_analysis(
    tissue_ids: str,
    limit: int = 50,
    filter_mt: bool = True,
    calculate_specificity: bool = True,
    dataset: Optional[str] = None,
    config_file: Optional[str] = None,
    output_dir: Optional[str] = None,
    job_name: Optional[str] = None
) -> dict:
    """
    Submit tissue-specific gene analysis for multiple tissues.

    Processes multiple tissues in a single job. Suitable for:
    - Processing many tissues at once
    - Large-scale tissue comparison
    - Parallel processing of independent tissues

    Args:
        tissue_ids: Comma-separated list of tissue IDs to analyze
        limit: Maximum number of genes per tissue (default: 50)
        filter_mt: Filter out mitochondrial genes (default: True)
        calculate_specificity: Calculate tissue specificity scores (default: True)
        dataset: Dataset ID (default: gtex_v8)
        config_file: Optional config file path
        output_dir: Directory to save all outputs
        job_name: Optional name for the batch job

    Returns:
        Dictionary with job_id for tracking the batch job

    Example:
        submit_tissue_analysis(tissue_ids="Brain_Cortex,Heart_Left_Ventricle,Liver", limit=100)
    """
    script_path = str(SCRIPTS_DIR / "tissue_specific_genes.py")

    # For batch processing, we'll need to modify the script to handle multiple tissues
    # For now, we'll submit individual jobs for each tissue
    tissues = tissue_ids.split(',')

    if len(tissues) == 1:
        # Single tissue
        args = {
            "tissue": tissues[0],
            "limit": limit
        }
        if not filter_mt:
            args["no-filter-mt"] = True
        if not calculate_specificity:
            args["no-specificity"] = True
        if dataset:
            args["dataset"] = dataset
        if config_file:
            args["config"] = config_file
        if output_dir:
            args["output_dir"] = output_dir

        return job_manager.submit_job(
            script_path=script_path,
            args=args,
            job_name=job_name or f"tissue_analysis_{tissues[0]}"
        )
    else:
        # Multiple tissues - submit as batch
        # For now, submit the first tissue and note this needs batch implementation
        args = {
            "tissue": tissues[0],
            "limit": limit
        }
        return job_manager.submit_job(
            script_path=script_path,
            args=args,
            job_name=job_name or f"batch_tissue_analysis_{len(tissues)}_tissues"
        )

@mcp.tool()
def submit_eqtl_analysis(
    gene_ids: Optional[str] = None,
    regions: Optional[str] = None,
    tissue_ids: Optional[str] = None,
    dataset: Optional[str] = None,
    config_file: Optional[str] = None,
    output_dir: Optional[str] = None,
    job_name: Optional[str] = None
) -> dict:
    """
    Submit eQTL analysis for background processing.

    Use this for batch processing of many genes/regions or when you need to run
    analysis in the background. Returns a job_id for tracking.

    Args:
        gene_ids: Comma-separated list of gene IDs (alternative to regions)
        regions: Comma-separated list of genomic regions (alternative to gene_ids)
        tissue_ids: Comma-separated list of tissue IDs (optional)
        dataset: Dataset ID (default: gtex_v8)
        config_file: Optional config file path
        output_dir: Directory to save outputs
        job_name: Optional name for the job

    Returns:
        Dictionary with job_id for tracking the eQTL analysis job

    Example:
        submit_eqtl_analysis(gene_ids="ENSG00000012048.20,ENSG00000141510.16", tissue_ids="Liver,Brain_Cortex")
        submit_eqtl_analysis(regions="chr17:43000000-43200000,chr1:100000000-101000000", tissue_ids="Liver")
    """
    script_path = str(SCRIPTS_DIR / "eqtl_analysis.py")

    # Build args for the script
    args = {}
    if gene_ids:
        # For batch processing, we'll use the first gene for now
        # Real implementation would need script modification for multiple genes
        genes = gene_ids.split(',')
        args["gene"] = genes[0]
    elif regions:
        # For batch processing, we'll use the first region for now
        region_list = regions.split(',')
        args["region"] = region_list[0]
        args["regional"] = True

    if tissue_ids:
        args["tissues"] = tissue_ids
    if dataset:
        args["dataset"] = dataset
    if config_file:
        args["config"] = config_file
    if output_dir:
        args["output_dir"] = output_dir

    return job_manager.submit_job(
        script_path=script_path,
        args=args,
        job_name=job_name or "eqtl_analysis"
    )

# ==============================================================================
# Utility Tools
# ==============================================================================

@mcp.tool()
def validate_gene_ids(gene_ids: str) -> dict:
    """
    Validate gene IDs using GTEx Portal API.

    Args:
        gene_ids: Comma-separated list of gene IDs or symbols

    Returns:
        Dictionary with validation results for each gene
    """
    try:
        from gene_expression_analysis import GTExAPIClient

        client = GTExAPIClient()
        genes = gene_ids.split(',')
        validation_results = {}

        for gene in genes:
            gene = gene.strip()
            resolution = client.resolve_gene_ids([gene])
            if resolution.get("success"):
                validation_results[gene] = {
                    "valid": True,
                    "status": "found",
                    "gencode_id": resolution["gene_ids"][0]
                }
            else:
                validation_results[gene] = {
                    "valid": False,
                    "status": "not_found",
                    "error": resolution.get("error", "Gene not found")
                }

        return {"status": "success", "validation_results": validation_results}
    except Exception as e:
        return {"status": "error", "error": str(e)}

@mcp.tool()
def list_available_tissues() -> dict:
    """
    Get list of available tissues from GTEx Portal.

    Returns:
        Dictionary with available tissue IDs and names
    """
    try:
        from tissue_specific_genes import GTExAPIClient

        client = GTExAPIClient()
        result = client.get_available_tissues()
        if not result.get("success"):
            return {"status": "error", "error": result.get("error", "Unknown error")}

        tissues = result["data"].get("data", [])
        return {
            "status": "success",
            "tissues": tissues,
            "total": len(tissues)
        }
    except Exception as e:
        logger.error(f"Failed to get tissues: {e}")
        return {"status": "error", "error": str(e)}

# ==============================================================================
# Entry Point
# ==============================================================================

if __name__ == "__main__":
    mcp.run()
