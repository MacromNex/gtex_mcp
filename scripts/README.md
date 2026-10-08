# GTEx MCP Scripts

Clean, self-contained scripts extracted from verified use cases for MCP tool wrapping.

## Design Principles

1. **Minimal Dependencies**: Only essential packages imported (requests, json, argparse, sys, typing)
2. **Self-Contained**: All functions are inlined where possible; no external repo dependencies
3. **Configurable**: Parameters externalized to config files, not hardcoded
4. **MCP-Ready**: Each script has a main function ready for MCP wrapping

## Scripts

| Script | Description | Dependencies | Config File |
|--------|-------------|--------------|-------------|
| `gene_expression_analysis.py` | Query gene expression data from GTEx | requests, json, argparse | `configs/gene_expression_config.json` |
| `tissue_specific_genes.py` | Discover tissue-specific genes | requests, json, argparse | `configs/tissue_specific_config.json` |
| `eqtl_analysis.py` | Analyze eQTL associations | requests, json, argparse | `configs/eqtl_config.json` |

## Dependencies

**All scripts share identical minimal dependencies:**
- **Essential**: `requests` (HTTP API calls), `json` (data processing), `argparse` (CLI), `sys` (system)
- **Typing**: `typing.List`, `typing.Dict`, `typing.Any`, `typing.Optional`
- **Removed**: `pandas` (was imported but unused in original scripts)
- **No repo dependencies**: All scripts are fully self-contained

## Usage

### Environment Setup
```bash
# Activate environment (prefer mamba over conda)
mamba activate ./env  # or: conda activate ./env
# or use Python directly:
./env/bin/python scripts/script_name.py
```

### Script Examples

#### Gene Expression Analysis
```bash
# Using gene IDs and tissue IDs directly
python scripts/gene_expression_analysis.py \
  --genes ENSG00000012048.20,ENSG00000141510.16 \
  --tissues Brain_Cortex,Heart_Left_Ventricle \
  --output results/expression.json

# Using input files
python scripts/gene_expression_analysis.py \
  --input examples/data/sample_genes.txt \
  --output results/expression.json

# With custom config
python scripts/gene_expression_analysis.py \
  --genes ENSG00000012048.20 \
  --config configs/gene_expression_config.json \
  --output results/expression.json
```

#### Tissue-Specific Gene Discovery
```bash
# Find top expressed genes in a tissue
python scripts/tissue_specific_genes.py \
  --tissue Brain_Cortex \
  --limit 20 \
  --output results/brain_markers.json

# Include mitochondrial genes and skip specificity calculation
python scripts/tissue_specific_genes.py \
  --tissue Heart_Left_Ventricle \
  --no-filter-mt \
  --no-specificity \
  --limit 50 \
  --output results/heart_genes.json
```

#### eQTL Analysis
```bash
# Single tissue eQTL analysis
python scripts/eqtl_analysis.py \
  --gene ENSG00000012048.20 \
  --tissues Liver \
  --output results/eqtl_results.json

# Multi-tissue analysis (if available)
python scripts/eqtl_analysis.py \
  --gene ENSG00000012048.20 \
  --tissues Brain_Cortex,Heart_Left_Ventricle,Liver \
  --output results/multi_eqtl.json

# Regional eQTL analysis
python scripts/eqtl_analysis.py \
  --region chr17:43000000-43200000 \
  --tissues Liver \
  --regional \
  --output results/regional_eqtl.json
```

## MCP Server Integration

This repository includes a complete MCP (Model Context Protocol) server that wraps all scripts for use with Claude Code and other MCP-compatible clients.

### Installation

#### Prerequisites
```bash
# Ensure fastmcp and loguru are installed
pip install fastmcp loguru
```

#### Claude Code (Recommended)

```bash
# Navigate to the MCP directory
cd /path/to/gtex_mcp

# Add MCP server to Claude Code
claude mcp add GTEx-MCP-Server -- $(pwd)/env/bin/python $(pwd)/src/server.py

# Verify installation
claude mcp list
# Should show: GTEx-MCP-Server: ... - ✔ Connected
```

#### Gemini CLI (Optional)

Add to `~/.gemini/settings.json`:
```json
{
  "mcpServers": {
    "GTEx-MCP-Server": {
      "command": "/absolute/path/to/gtex_mcp/env/bin/python",
      "args": ["/absolute/path/to/gtex_mcp/src/server.py"],
      "env": {
        "PYTHONPATH": "/absolute/path/to/gtex_mcp"
      }
    }
  }
}
```

### MCP Tools Available

The server provides 13 tools organized into 4 categories:

#### Job Management (5 tools)
- `get_job_status(job_id)` - Check status of submitted jobs
- `get_job_result(job_id)` - Retrieve completed results
- `get_job_log(job_id, tail=50)` - View execution logs
- `cancel_job(job_id)` - Cancel running jobs
- `list_jobs(status=None)` - List all jobs with optional filtering

#### Synchronous Analysis (3 tools)
Fast operations suitable for direct analysis (< 30 seconds):
- `analyze_gene_expression(gene_ids, tissue_ids=None, ...)` - Query GTEx expression data
- `find_tissue_specific_genes(tissue_id, limit=50, ...)` - Discover tissue-specific genes
- `analyze_eqtls(gene_id=None, region=None, tissue_ids=None, ...)` - Analyze eQTL associations

#### Background Jobs (3 tools)
Submit long-running analysis for background processing:
- `submit_gene_expression_analysis(...)` - Submit gene expression jobs
- `submit_tissue_analysis(...)` - Submit tissue analysis jobs
- `submit_eqtl_analysis(...)` - Submit eQTL analysis jobs

#### Utilities (2 tools)
- `validate_gene_ids(gene_ids)` - Validate gene ID format and existence
- `list_available_tissues()` - Get available GTEx tissue types

### Quick Start Examples

#### In Claude Code:
```
# List available tools
"What tools do you have from GTEx-MCP-Server?"

# Run a quick analysis
"Use analyze_gene_expression with gene_ids='BRCA1,TP53'"

# Submit a long-running job
"Submit gene expression analysis for genes in examples/data/sample_genes.txt"

# Check job status
"What's the status of job abc123?"
```

#### Example Workflows:
```
# Cancer gene analysis
"Analyze the cancer genes BRCA1 and TP53:
1. First validate they're valid gene IDs
2. Get their expression across tissues
3. Find tissues where they're specifically expressed
4. Look for eQTLs in brain tissue"

# Tissue comparison
"Compare gene expression between Brain_Cortex and Heart_Left_Ventricle:
1. Find tissue-specific genes for each
2. Look for common highly expressed genes
3. Summarize the differences"
```

### Troubleshooting

#### Server won't start
```bash
# Check Python environment
which python
env/bin/python --version

# Verify imports
env/bin/python -c "from src.server import mcp"

# Check dependencies
env/bin/pip list | grep -E "fastmcp|loguru"
```

#### Tools not found
```bash
# List available tools
env/bin/python -c "import asyncio; from src.server import mcp; print([t.name for t in asyncio.run(mcp.list_tools())])"
```

#### Jobs stuck in pending
```bash
# Check job directory
ls -la jobs/

# View job log
cat jobs/<job_id>/job.log
```

## Configuration Files

Each script can use a configuration file to override defaults:

- `configs/gene_expression_config.json` - Gene expression analysis settings
- `configs/tissue_specific_config.json` - Tissue-specific gene discovery settings
- `configs/eqtl_config.json` - eQTL analysis settings
- `configs/default_config.json` - Common defaults for all scripts

### Example Custom Config
```json
{
  "api": {
    "timeout": 60,
    "base_url": "https://gtexportal.org/api/v2"
  },
  "gtex": {
    "default_dataset": "gtex_v8"
  },
  "output": {
    "include_metadata": true
  }
}
```

## Shared Library

Common functions are in `scripts/lib/`:
- `io.py`: File loading/saving utilities
- `api.py`: Unified GTEx API client
- `utils.py`: General utility functions

## Main Functions for MCP Wrapping

Each script exports a main function that can be wrapped in MCP tools:

```python
# Gene Expression Analysis
from scripts.gene_expression_analysis import run_gene_expression_analysis

@mcp.tool()
def analyze_gene_expression(gene_ids: List[str], tissue_ids: List[str] = None):
    return run_gene_expression_analysis(gene_ids, tissue_ids)

# Tissue-Specific Genes
from scripts.tissue_specific_genes import run_tissue_specific_analysis

@mcp.tool()
def find_tissue_specific_genes(tissue_id: str, limit: int = 50):
    return run_tissue_specific_analysis(tissue_id, limit)

# eQTL Analysis
from scripts.eqtl_analysis import run_eqtl_analysis

@mcp.tool()
def analyze_eqtls(gene_id: str, tissue_ids: List[str] = None):
    return run_eqtl_analysis(gene_id, tissue_ids)
```

## Input Data Formats

### Gene Lists (`examples/data/sample_genes.txt`)
One gene per line. Blank lines and `#` comments (whole-line or inline) are
ignored; gene symbols and versioned GENCODE ids are both accepted.
```
# Cancer-related genes
BRCA1
TP53
ENSG00000012048.20
```

### Tissue Lists (`examples/data/sample_tissues.txt`)
One GTEx tissue id per line (`#` comments ignored).
```
# Brain tissues
Brain_Cortex
Brain_Cerebellum
Heart_Left_Ventricle
```

### Genomic Regions (`examples/data/sample_regions.txt`)
One `chr:start-end` region per line (`#` comments ignored).
```
# BRCA1 region (chromosome 17)
chr17:43000000-43200000
chr13:32800000-33000000
```

## Output Format

All scripts return structured JSON with:
```json
{
  "success": true,
  "data": {
    // Script-specific results
  },
  "summary": {
    // Execution metadata
    "query": {},  // Input parameters
    // Script-specific summary stats
  },
  "output_file": "path/to/output.json"  // If saved
}
```

## Error Handling

Scripts handle common errors gracefully:
- Network timeouts and API errors
- Invalid input formats
- Missing files
- Invalid gene/tissue/region identifiers
- GTEx API service unavailability

## Tested Examples

All scripts have been tested with:
- ✅ Direct CLI usage with parameters
- ✅ Input files from `examples/data/`
- ✅ Configuration files from `configs/`
- ✅ Error handling with invalid inputs
- ✅ Output file generation

## Key Differences from Original Use Cases

1. **Dependencies**: Removed unused `pandas` import
2. **Structure**: Added unified configuration system
3. **API Client**: Extracted common GTEx API client to shared library
4. **Error Handling**: Enhanced error reporting and validation
5. **CLI**: Improved command-line interface with help text
6. **Output**: Standardized output format across all scripts
7. **Documentation**: Added comprehensive inline documentation

## Performance

| Script | Typical Runtime | Memory Usage | API Calls |
|--------|----------------|--------------|-----------|
| Gene Expression | 2-5 seconds | ~50MB | 1 resolve + 1 per result page |
| Tissue-Specific | 4-8 seconds | ~100MB | 1 top-expressed + 1 per page (median/specificity) |
| eQTL Analysis | 3-6 seconds | ~200MB | 1-3 per gene + 1 per result page |

All counts are approximate; pagination follows the GTEx API's `paging_info`
and transient failures are retried (4 attempts, 0.5s backoff).

## Next Steps (MCP Integration)

These scripts are ready for Step 6 MCP tool wrapping:

1. Each script has a main function (`run_*`) that can be directly wrapped
2. Input/output format is consistent and JSON-serializable
3. Error handling is robust for API failures
4. Configuration is externalized and customizable
5. Dependencies are minimal and well-defined