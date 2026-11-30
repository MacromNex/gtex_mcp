# GTEx-MCP-Server

> Model Context Protocol (MCP) server providing access to GTEx Portal database for gene expression analysis, tissue-specific gene discovery, and eQTL analysis.

## Table of Contents
- [Overview](#overview)
- [Installation](#installation)
- [Local Usage (Scripts)](#local-usage-scripts)
- [MCP Server Installation](#mcp-server-installation)
- [Using with Claude Code](#using-with-claude-code)
- [Using with Gemini CLI](#using-with-gemini-cli)
- [Available Tools](#available-tools)
- [Examples](#examples)
- [Troubleshooting](#troubleshooting)

## Overview

GTEx-MCP-Server is a Model Context Protocol (MCP) server that provides programmatic access to the GTEx Portal database through both standalone Python scripts and an integrated MCP server. It enables researchers to query gene expression data, discover tissue-specific genes, and analyze expression quantitative trait loci (eQTLs) from the comprehensive GTEx Portal dataset.

### Features
- **Gene Expression Analysis**: Query expression levels across tissues for specific genes
- **Tissue-Specific Gene Discovery**: Identify genes with high tissue specificity
- **eQTL Analysis**: Analyze expression quantitative trait loci associations
- **Dual Interface**: Use as standalone scripts or MCP tools in Claude Code/Gemini CLI
- **Comprehensive API**: Both synchronous (fast) and asynchronous (batch) operations
- **Production Ready**: Robust error handling, validation, and logging

### Directory Structure
```
./
├── README.md               # This file
├── env/                    # Conda environment
├── src/
│   ├── server.py           # MCP server (FastMCP)
│   ├── jobs/               # Background job management
│   └── tools/              # Package placeholder (no tool code yet)
├── scripts/
│   ├── gene_expression_analysis.py  # Gene expression queries
│   ├── tissue_specific_genes.py     # Tissue-specific gene discovery
│   ├── eqtl_analysis.py             # eQTL association analysis
│   └── lib/                         # Shared utilities
├── examples/
│   ├── use_case_1_gene_expression.py
│   ├── use_case_2_tissue_specific_genes.py
│   ├── use_case_3_eqtl_analysis.py
│   └── data/               # Demo data files
├── configs/                # Configuration files
├── patches/                # Historical fix notes
├── tests/                  # Integration tests
└── reports/                # Documentation from development
```

---

## Installation

### Prerequisites
- Conda or Mamba (mamba recommended for faster installation)
- Python 3.10+
- Internet access for GTEx Portal API calls

### Quick Setup

The easiest way to set up the environment is using the provided setup script:

```bash
cd gtex_mcp
bash quick_setup.sh
```

This will automatically create the environment and install all dependencies including the MCP framework.

### Manual Installation (Alternative)

If you prefer manual installation:

```bash
# Create conda environment
mamba create -p ./env python=3.11 -y
mamba activate ./env

# Install core dependencies
pip install loguru click pandas numpy requests tqdm fastapi uvicorn aiohttp

# Install MCP framework
pip install mcp fastmcp --ignore-installed
```

---

## Local Usage (Scripts)

You can use the scripts directly without MCP for local processing.

### Available Scripts

| Script | Description | Runtime | Example |
|--------|-------------|---------|---------|
| `scripts/gene_expression_analysis.py` | Query gene expression data across tissues | ~3s | See below |
| `scripts/tissue_specific_genes.py` | Discover tissue-specific genes with specificity scores | ~4s | See below |
| `scripts/eqtl_analysis.py` | Analyze eQTL associations for genes or regions | ~4s | See below |

### Script Examples

#### Gene Expression Analysis

```bash
# Activate environment
mamba activate ./env

# Run gene expression analysis
python scripts/gene_expression_analysis.py \
  --genes BRCA1,TP53 \
  --tissues Brain_Cortex,Heart_Left_Ventricle \
  --output results/expression.json
```

**Parameters:**
- `--genes, -g`: Comma-separated gene IDs or symbols (required)
- `--tissues, -t`: Comma-separated tissue IDs (optional)
- `--dataset, -d`: GTEx dataset ID (default: gtex_v8)
- `--output, -o`: Output JSON file path (optional)
- `--input, -i`: Input file with gene list (alternative to --genes)
- `--config, -c`: Configuration file path (optional)

#### Tissue-Specific Gene Discovery

```bash
python scripts/tissue_specific_genes.py \
  --tissue Brain_Cortex \
  --limit 20 \
  --output brain_markers.json
```

**Parameters:**
- `--tissue, -t`: Target tissue ID (required)
- `--limit, -l`: Maximum number of genes to return (default: 50)
- `--dataset, -d`: GTEx dataset ID (default: gtex_v8)
- `--no-filter-mt`: Don't filter mitochondrial genes
- `--no-specificity`: Skip tissue specificity calculation
- `--output, -o`: Output JSON file path (optional)

#### eQTL Analysis

```bash
# Gene-based eQTL analysis
python scripts/eqtl_analysis.py \
  --gene ENSG00000012048.20 \
  --tissues Liver,Brain_Cortex \
  --output eqtl_results.json

# Region-based eQTL analysis
python scripts/eqtl_analysis.py \
  --region chr17:43000000-43200000 \
  --tissues Liver \
  --output region_eqtls.json
```

**Parameters:**
- `--gene, -g`: Gene ID for gene-based analysis (optional)
- `--region, -r`: Genomic region (chr:start-end) for regional analysis (optional)
- `--tissues, -t`: Comma-separated tissue IDs (optional)
- `--dataset, -d`: GTEx dataset ID (default: gtex_v8)
- `--output, -o`: Output JSON file path (optional)

---

## MCP Server Installation

### Option 1: Using fastmcp (Recommended)

```bash
# Install MCP server for Claude Code
# --with pulls the server's runtime deps into the isolated uv environment;
# without them the generated `uv run --with fastmcp ...` command cannot import
# loguru/requests/pandas and the server exits (CONNECTION_CLOSED).
fastmcp install claude-code src/server.py --name GTEx-MCP-Server \
  --with loguru --with click --with pandas --with numpy --with requests \
  --with tqdm --with fastapi --with uvicorn --with aiohttp
```

### Option 2: Manual Installation for Claude Code

```bash
# Add MCP server to Claude Code
claude mcp add GTEx-MCP-Server -- $(pwd)/env/bin/python $(pwd)/src/server.py

# Verify installation
claude mcp list
```

### Option 3: Configure in settings.json

Add to `~/.claude/settings.json` (replace `/absolute/path/to/gtex_mcp`
with the absolute path of this checkout, i.e. the output of `pwd`):

```json
{
  "mcpServers": {
    "GTEx-MCP-Server": {
      "command": "/absolute/path/to/gtex_mcp/env/bin/python",
      "args": ["/absolute/path/to/gtex_mcp/src/server.py"]
    }
  }
}
```

---

## Using with Claude Code

After installing the MCP server, you can use it directly in Claude Code.

### Quick Start

```bash
# Start Claude Code
claude
```

### Example Prompts

#### Tool Discovery
```
What tools are available from GTEx-MCP-Server?
```

#### Basic Usage
```
Use analyze_gene_expression with genes BRCA1,TP53 and tissues Brain_Cortex,Heart_Left_Ventricle
```

#### With File References
```
Analyze genes from @examples/data/sample_genes.txt across @examples/data/sample_tissues.txt
```

#### Configuration Usage
```
Run tissue-specific analysis for Brain_Cortex using config @configs/tissue_specific_config.json
```

#### Long-Running Tasks (Submit API)
```
Submit gene expression analysis for genes from @examples/data/sample_genes.txt for batch processing
Then check the job status
```

#### Batch Processing
```
Process these files in batch:
- @examples/data/sample_genes.txt for gene expression
- @examples/data/sample_regions.txt for eQTL analysis
```

### Using @ References

In Claude Code, use `@` to reference files and directories:

| Reference | Description |
|-----------|-------------|
| `@examples/data/sample_genes.txt` | Reference a specific gene list file |
| `@configs/gene_expression_config.json` | Reference a config file |
| `@results/` | Reference output directory |

---

## Using with Gemini CLI

### Configuration

Add to `~/.gemini/settings.json`:

```json
{
  "mcpServers": {
    "GTEx-MCP-Server": {
      "command": "/absolute/path/to/gtex_mcp/env/bin/python",
      "args": ["/absolute/path/to/gtex_mcp/src/server.py"]
    }
  }
}
```

### Example Prompts

```bash
# Start Gemini CLI
gemini

# Example prompts (same as Claude Code)
> What tools are available?
> Use analyze_gene_expression with genes BRCA1,TP53
```

---

## Available Tools

### Quick Operations (Sync API)

These tools return results immediately (< 10 minutes):

| Tool | Description | Parameters |
|------|-------------|------------|
| `analyze_gene_expression` | Query gene expression across tissues | `gene_ids`, `input_file`, `tissue_ids`, `dataset`, `config_file`, `output_file` |
| `find_tissue_specific_genes` | Discover tissue-specific genes | `tissue_id`, `limit`, `filter_mt`, `calculate_specificity`, `dataset`, `config_file`, `output_file` |
| `analyze_eqtls` | Analyze eQTL associations | `gene_id`, `region`, `tissue_ids`, `dataset`, `config_file`, `output_file` |
| `validate_gene_ids` | Validate gene ID format and existence | `gene_ids` |
| `list_available_tissues` | Get available GTEx tissues | None |

### Long-Running Tasks (Submit API)

These tools return a job_id for tracking (> 10 minutes):

| Tool | Description | Parameters |
|------|-------------|------------|
| `submit_gene_expression_analysis` | Batch gene expression analysis | `gene_ids`, `input_file`, `tissue_ids`, `dataset`, `config_file`, `output_dir`, `job_name` |
| `submit_tissue_analysis` | Batch tissue-specific analysis | `tissue_ids`, `limit`, `filter_mt`, `calculate_specificity`, `dataset`, `config_file`, `output_dir`, `job_name` |
| `submit_eqtl_analysis` | Batch eQTL analysis | `gene_ids`, `regions`, `tissue_ids`, `dataset`, `config_file`, `output_dir`, `job_name` |

### Job Management Tools

| Tool | Description |
|------|-------------|
| `get_job_status` | Check job progress and status |
| `get_job_result` | Get results when completed |
| `get_job_log` | View execution logs with tail option |
| `cancel_job` | Cancel running job |
| `list_jobs` | List all jobs with optional status filter |

---

## Examples

### Example 1: Gene Expression Profiling

**Goal:** Analyze expression of cancer genes across brain and heart tissues

**Using Script:**
```bash
python scripts/gene_expression_analysis.py \
  --genes BRCA1,BRCA2,TP53 \
  --tissues Brain_Cortex,Heart_Left_Ventricle \
  --output results/cancer_genes.json
```

**Using MCP (in Claude Code):**
```
Use analyze_gene_expression with gene_ids "BRCA1,BRCA2,TP53" and tissue_ids "Brain_Cortex,Heart_Left_Ventricle" and save to results/cancer_genes.json
```

**Expected Output:**
- Gene expression data with median TPM values per tissue
- Summary statistics including gene/tissue counts
- Metadata about API query and dataset version

### Example 2: Tissue-Specific Biomarker Discovery

**Goal:** Find brain-specific genes for neurological research

**Using Script:**
```bash
python scripts/tissue_specific_genes.py \
  --tissue Brain_Cortex \
  --limit 20 \
  --output brain_markers.json
```

**Using MCP (in Claude Code):**
```
Run find_tissue_specific_genes for tissue_id "Brain_Cortex" with limit 20 and save to brain_markers.json
```

**Expected Output:**
- Top 20 genes with highest expression in brain cortex
- Tissue specificity scores comparing across all tissues
- Gene ranking and expression statistics

### Example 3: eQTL Association Analysis

**Goal:** Find genetic variants affecting BRCA1 expression

**Using Script:**
```bash
python scripts/eqtl_analysis.py \
  --gene ENSG00000012048.20 \
  --tissues Breast_Mammary_Tissue,Ovary \
  --output brca1_eqtls.json
```

**Using MCP (in Claude Code):**
```
Use analyze_eqtls with gene_id "ENSG00000012048.20" and tissue_ids "Breast_Mammary_Tissue,Ovary"
```

**Expected Output:**
- eQTL associations with effect sizes and p-values
- Variant positions and allele information
- Tissue-specific and multi-tissue meta-analysis results

### Example 4: Batch Processing

**Goal:** Process multiple files at once

**Using Script:**
```bash
# Each sample file type maps to a different tool (genes / tissues / regions)
python scripts/gene_expression_analysis.py \
  --input examples/data/sample_genes.txt --output results/batch/genes.json
python scripts/tissue_specific_genes.py \
  --input examples/data/sample_tissues.txt --limit 20 --output results/batch/tissues.json
python scripts/eqtl_analysis.py \
  --input-regions examples/data/sample_regions.txt \
  --tissues Liver --output results/batch/regions.json
```

**Using MCP (in Claude Code):**
```
Submit batch processing:
1. Submit gene expression analysis for genes from @examples/data/sample_genes.txt
2. Submit tissue analysis for tissues from @examples/data/sample_tissues.txt
3. Submit eQTL analysis for regions from @examples/data/sample_regions.txt
```

---

## Demo Data

The `examples/data/` directory contains sample data for testing:

| File | Description | Use With |
|------|-------------|----------|
| `sample_genes.txt` | 23 common genes (cancer, metabolic, neurological) | `analyze_gene_expression`, `analyze_eqtls` |
| `sample_tissues.txt` | 28 GTEx tissue IDs organized by system | `find_tissue_specific_genes` |
| `sample_regions.txt` | 12 disease-associated genomic regions | `analyze_eqtls` with region parameter |

---

## Configuration Files

The `configs/` directory contains configuration templates:

| Config | Description | Key Parameters |
|--------|-------------|----------------|
| `gene_expression_config.json` | Gene expression analysis settings | `timeout=30`, `max_genes=60`, `items_per_page=250` |
| `tissue_specific_config.json` | Tissue-specific gene discovery | `filter_mt_genes=true`, `specificity_threshold=2.0` |
| `eqtl_config.json` | eQTL analysis settings | `significance_threshold=5e-8`, `validate_coordinates=true` |
| `default_config.json` | Common defaults for all scripts | `base_url`, `user_agent`, `default_dataset=gtex_v8` |

### Config Example

```json
{
  "api": {
    "base_url": "https://gtexportal.org/api/v2",
    "timeout": 30,
    "max_retries": 3
  },
  "gtex": {
    "default_dataset": "gtex_v8",
    "max_genes": 60,
    "items_per_page": 250
  },
  "output": {
    "format": "json",
    "include_metadata": true
  }
}
```

---

## Troubleshooting

### Environment Issues

**Problem:** Environment not found
```bash
# Recreate environment
mamba create -p ./env python=3.11 -y
mamba activate ./env
pip install loguru click pandas numpy requests tqdm fastapi uvicorn aiohttp mcp
```

**Problem:** Import errors
```bash
# Verify installation
python -c "from src.server import mcp; print('MCP server loaded successfully')"
```

### MCP Issues

**Problem:** Server not found in Claude Code
```bash
# Check MCP registration
claude mcp list

# Re-add if needed
claude mcp remove GTEx-MCP-Server
claude mcp add GTEx-MCP-Server -- $(pwd)/env/bin/python $(pwd)/src/server.py
```

**Problem:** Tools not working
```bash
# Test server directly
python -c "
import asyncio
from src.server import mcp
print([t.name for t in asyncio.run(mcp.list_tools())])
"
```

### Job Issues

**Problem:** Job stuck in pending
```bash
# Check job directory
ls -la jobs/

# View job log
cat jobs/<job_id>/job.log
```

**Problem:** Job failed
```
Use get_job_log with job_id "<job_id>" and tail 100 to see error details
```

### API Issues

**Problem:** GTEx Portal connection errors
```bash
# Test API connectivity
curl -sS -o /dev/null -w 'HTTP %{http_code}\n' \
  'https://gtexportal.org/api/v2/reference/gene?geneId=BRCA1'
```

**Problem:** Gene/tissue validation errors
```bash
# Validate the complete gene resolution and expression query flow
python -c "
from scripts.gene_expression_analysis import run_gene_expression_analysis
result = run_gene_expression_analysis(
    gene_ids=['BRCA1'],
    tissue_ids=['Brain_Cortex'],
)
print(result['summary'])"
```

---

## Development

### Running Tests

```bash
# Activate environment
mamba activate ./env

# Run integration tests
python tests/run_integration_tests.py
```

### Starting Dev Server

```bash
# Run MCP server in dev mode
fastmcp dev inspector src/server.py
```

### Performance Notes

- Background job processing for long-running/batch analyses (`submit_*` tools + `JobManager`)
- Connection pooling via a shared `requests.Session` per client
- Automatic retries (4x, 0.5s backoff) on transient GTEx failures (429/5xx, SSL EOF, timeouts)
- Response caching and client-side rate limiting are **not** implemented; upstream throttling is handled by retrying 429s and honouring `Retry-After`.

---

## API Reference

### GTEx Portal API Integration

This MCP server interfaces with the GTEx Portal API v2:
- **Base URL**: https://gtexportal.org/api/v2/
- **Authentication**: None required (public API)
- **Rate Limiting**: Not enforced client-side; transient 429/5xx responses are retried
- **Supported Endpoints**: Expression, eQTL, tissue data

### Error Handling

All tools provide consistent error responses (a flat `{status, error}` object;
there is no separate `details` field):
```json
{
  "status": "error",
  "error": "Description of the error"
}
```

### Success Responses

Successful operations return a flat JSON object with `"status": "success"`
plus tool-specific keys. There is **no** shared `metadata` envelope. Examples:

```json
// list_available_tissues
{ "status": "success", "tissues": ["Brain_Cortex", "Liver", "..."], "total": 54 }
```
```json
// find_tissue_specific_genes
{ "status": "success", "data": { "...": "..." }, "summary": { "genes_found": 20 } }
```

---

## License

This project is based on the original GTEx-MCP-Server TypeScript implementation and has been adapted for Python MCP usage. See the original repository for license terms.

## Credits

Based on [GTEx-MCP-Server](https://github.com/bio-mcp/GTEx-MCP-Server) - TypeScript implementation adapted to Python MCP framework.

---

## Scientific Applications

### Gene Expression Analysis
- Disease gene characterization
- Tissue-specific biomarker discovery
- Comparative expression profiling
- Quality control for RNA-seq experiments

### eQTL Discovery
- Genetic association studies
- Regulatory variant identification
- Personalized medicine research
- Population genetics analysis

### Tissue Biology
- Developmental studies
- Disease mechanism research
- Therapeutic target identification
- Cross-species comparative analysis
