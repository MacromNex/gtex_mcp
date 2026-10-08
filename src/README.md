# GTEx-MCP-Server

MCP server providing tools for accessing and analyzing GTEx Portal data including gene expression, tissue-specific genes, and eQTL associations.

## Installation

```bash
# Activate environment (prefer mamba over conda)
mamba activate ./env  # or: conda activate ./env

# Install dependencies (full set used by the server + scripts)
pip install fastmcp loguru requests pandas numpy click tqdm fastapi uvicorn aiohttp
```

## Usage

### With Claude Desktop
Add to Claude config:
```json
{
  "mcpServers": {
    "GTEx-MCP-Server": {
      "command": "mamba",
      "args": ["run", "-p", "./env", "python", "src/server.py"]
    }
  }
}
```

### With fastmcp CLI
```bash
fastmcp install claude-code src/server.py --name GTEx-MCP-Server \
  --with loguru --with requests --with pandas --with numpy
```

### Development Mode
```bash
# Start server in dev mode
fastmcp dev inspector src/server.py
```

## Available Tools

### Quick Operations (Sync API)
These tools return results immediately:

| Tool | Description | Runtime |
|------|-------------|---------|
| `analyze_gene_expression` | Query gene expression data from GTEx | ~2-5 sec |
| `find_tissue_specific_genes` | Discover tissue-specific genes | ~4-8 sec |
| `analyze_eqtls` | Analyze eQTL associations | ~3-6 sec |
| `validate_gene_ids` | Validate gene IDs via GTEx API | ~1-3 sec |
| `list_available_tissues` | Get available GTEx tissues | ~1-2 sec |

### Long-Running Tasks (Submit API)
These tools return a job_id for tracking:

| Tool | Description | Runtime |
|------|-------------|---------|
| `submit_gene_expression_analysis` | Submit gene expression analysis | >5 min |
| `submit_tissue_analysis` | Submit tissue-specific analysis | >10 min |
| `submit_eqtl_analysis` | Submit eQTL analysis | >5 min |

### Job Management
| Tool | Description |
|------|-------------|
| `get_job_status` | Check job progress |
| `get_job_result` | Get results when completed |
| `get_job_log` | View execution logs |
| `cancel_job` | Cancel running job |
| `list_jobs` | List all jobs |

## Workflow Examples

### Quick Analysis (Sync)
```
Use analyze_gene_expression with gene_ids "BRCA1,TP53" and tissue_ids "Brain_Cortex,Heart_Left_Ventricle"
→ Returns results immediately in ~3 seconds
```

### Long-Running Prediction (Async)
```
1. Submit: Use submit_gene_expression_analysis with gene_ids "BRCA1,TP53,EGFR,MYC" and output_dir "results/"
   → Returns: {"job_id": "abc123", "status": "submitted"}

2. Check: Use get_job_status with job_id "abc123"
   → Returns: {"status": "running", ...}

3. Get result: Use get_job_result with job_id "abc123"
   → Returns: {"status": "success", "result": {...}}
```

### Batch Processing
```
Use submit_tissue_analysis with tissue_ids "Brain_Cortex,Heart_Left_Ventricle,Liver" and limit 100
→ Processes all tissues in a single job
```

### Utility Operations
```
# Validate gene symbols/IDs
Use validate_gene_ids with gene_ids "BRCA1,INVALID_GENE,TP53"

# Get available tissues
Use list_available_tissues
```

## Example Use Cases

### 1. Gene Expression Analysis
```
# Single gene across tissues
Use analyze_gene_expression with gene_ids "BRCA1" and tissue_ids "Brain_Cortex,Heart_Left_Ventricle,Liver"

# Multiple genes in specific tissue
Use analyze_gene_expression with gene_ids "BRCA1,TP53,EGFR" and tissue_ids "Brain_Cortex"

# From file input
Use analyze_gene_expression with input_file "examples/data/sample_genes.txt"
```

### 2. Tissue-Specific Gene Discovery
```
# Find brain-specific genes
Use find_tissue_specific_genes with tissue_id "Brain_Cortex" and limit 20

# Include mitochondrial genes
Use find_tissue_specific_genes with tissue_id "Heart_Left_Ventricle" and filter_mt false
```

### 3. eQTL Analysis
```
# Single gene eQTL analysis
Use analyze_eqtls with gene_id "ENSG00000012048.20" and tissue_ids "Liver"

# Regional eQTL analysis
Use analyze_eqtls with region "chr17:43000000-43200000" and tissue_ids "Liver,Brain_Cortex"
```

### 4. Batch Processing
```
# Large gene expression analysis
Use submit_gene_expression_analysis with gene_ids "BRCA1,TP53,EGFR,MYC,ATM,CHEK2" and output_dir "results/batch/"

# Multi-tissue comparison
Use submit_tissue_analysis with tissue_ids "Brain_Cortex,Heart_Left_Ventricle,Liver,Lung,Muscle_Skeletal" and limit 50
```

## Configuration

Tools can use custom configuration files:

```json
{
  "api": {
    "base_url": "https://gtexportal.org/api/v2",
    "timeout": 30,
    "retry_attempts": 3
  },
  "gtex": {
    "default_dataset": "gtex_v8"
  },
  "output": {
    "format": "json",
    "include_metadata": true
  }
}
```

Default configurations are in the `configs/` directory.

## Data Sources

- **GTEx Portal v8**: https://gtexportal.org/api/v2
- **Gene Expression**: TPM values across tissues
- **Tissue Specificity**: Calculated from expression data
- **eQTL Data**: Single-tissue and multi-tissue meta-analysis

## Error Handling

All tools return structured responses:

```json
{
  "status": "success|error",
  "data": { /* results */ },
  "error": "Error message if status=error"
}
```

Common errors:
- **Invalid gene IDs**: Use `validate_gene_ids` to check
- **Unknown tissue IDs**: Use `list_available_tissues` to see options
- **API timeouts**: Retry or use submit APIs for large requests
- **File not found**: Check input file paths

## Development

### Project Structure
```
├── src/
│   ├── server.py           # Main MCP server
│   ├── jobs/
│   │   ├── manager.py      # Job queue management
│   │   └── __init__.py
│   └── tools/
│       └── __init__.py
├── scripts/                # Clean analysis scripts
│   ├── gene_expression_analysis.py
│   ├── tissue_specific_genes.py
│   ├── eqtl_analysis.py
│   └── lib/                # Shared utilities
├── configs/                # Configuration files
├── examples/               # Example data
└── reports/                # Documentation
```

### Testing
```bash
# Smoke tests (plain scripts, no pytest required)
./env/bin/python tests/test_mcp_tools.py

# Full integration suite (real GTEx API)
./env/bin/python tests/run_integration_tests.py

# CLI exit-code contracts (offline, no network)
./env/bin/python tests/test_cli_contracts.py

# MCP stdio handshake -- fails loudly; prefer this over `claude mcp list`
./env/bin/python tests/mcp_handshake_check.py

# Interactive dev server
fastmcp dev inspector src/server.py
```

### Adding New Tools

1. Create script in `scripts/` directory
2. Add function signature with proper return format
3. Add sync tool to `src/server.py`
4. Add submit tool if needed for batch processing
5. Update documentation in `src/reports/step6_mcp_tools.md`

## Contributing

1. Follow existing code patterns
2. Add comprehensive error handling
3. Document all parameters and return values
4. Test with example data
5. Update documentation

## License

This project provides tools for accessing public GTEx Portal data. Please cite GTEx when using this data in publications.

## Support

- Check `src/reports/step6_mcp_tools.md` for detailed tool documentation
- Use `get_job_log` to debug failed submit jobs
- Validate inputs with utility tools before analysis