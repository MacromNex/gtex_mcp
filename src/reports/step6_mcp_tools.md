# Step 6: MCP Tools Documentation

## Server Information
- **Server Name**: GTEx-MCP-Server
- **Version**: 1.0.0
- **Created Date**: 2025-12-24
- **Server Path**: `src/server.py`

## Job Management Tools

| Tool | Description |
|------|-------------|
| `get_job_status` | Check job progress |
| `get_job_result` | Get completed job results |
| `get_job_log` | View job execution logs |
| `cancel_job` | Cancel running job |
| `list_jobs` | List all jobs |

## Sync Tools (Fast Operations < 10 min)

| Tool | Description | Source Script | Est. Runtime |
|------|-------------|---------------|--------------|
| `analyze_gene_expression` | Query gene expression data from GTEx | `scripts/gene_expression_analysis.py` | ~2-5 sec |
| `find_tissue_specific_genes` | Discover tissue-specific genes | `scripts/tissue_specific_genes.py` | ~4-8 sec |
| `analyze_eqtls` | Analyze eQTL associations | `scripts/eqtl_analysis.py` | ~3-6 sec |
| `validate_gene_ids` | Validate gene IDs via GTEx API | Built-in utility | ~1-3 sec |
| `list_available_tissues` | Get available GTEx tissues | Built-in utility | ~1-2 sec |

### Tool Details

#### analyze_gene_expression
- **Description**: Query and analyze gene expression data from GTEx Portal API
- **Source Script**: `scripts/gene_expression_analysis.py`
- **Estimated Runtime**: ~2-5 seconds

**Parameters:**
| Name | Type | Required | Default | Description |
|------|------|----------|---------|-------------|
| gene_ids | str | No* | None | Comma-separated gene IDs/symbols |
| input_file | str | No* | None | Path to file with gene list |
| tissue_ids | str | No | None | Comma-separated tissue IDs |
| dataset | str | No | gtex_v8 | GTEx dataset ID |
| config_file | str | No | None | Config file path |
| output_file | str | No | None | Output file path |

*Either gene_ids or input_file must be provided

**Example:**
```
Use analyze_gene_expression with gene_ids "BRCA1,TP53" and tissue_ids "Brain_Cortex,Heart_Left_Ventricle"
```

---

#### find_tissue_specific_genes
- **Description**: Discover tissue-specific genes and calculate tissue specificity scores
- **Source Script**: `scripts/tissue_specific_genes.py`
- **Estimated Runtime**: ~4-8 seconds

**Parameters:**
| Name | Type | Required | Default | Description |
|------|------|----------|---------|-------------|
| tissue_id | str | Yes | - | GTEx tissue ID |
| limit | int | No | 50 | Max genes to return |
| filter_mt | bool | No | True | Filter mitochondrial genes |
| calculate_specificity | bool | No | True | Calculate specificity scores |
| dataset | str | No | gtex_v8 | GTEx dataset ID |
| config_file | str | No | None | Config file path |
| output_file | str | No | None | Output file path |

**Example:**
```
Use find_tissue_specific_genes with tissue_id "Brain_Cortex" and limit 20
```

---

#### analyze_eqtls
- **Description**: Analyze eQTL (expression Quantitative Trait Loci) associations
- **Source Script**: `scripts/eqtl_analysis.py`
- **Estimated Runtime**: ~3-6 seconds

**Parameters:**
| Name | Type | Required | Default | Description |
|------|------|----------|---------|-------------|
| gene_id | str | No* | None | Gene ID (e.g., ENSG00000012048.20) |
| region | str | No* | None | Genomic region (chr:start-end) |
| tissue_ids | str | No | None | Comma-separated tissue IDs |
| dataset | str | No | gtex_v8 | GTEx dataset ID |
| config_file | str | No | None | Config file path |
| output_file | str | No | None | Output file path |

*Either gene_id or region must be provided

**Example:**
```
Use analyze_eqtls with gene_id "ENSG00000012048.20" and tissue_ids "Liver,Brain_Cortex"
Use analyze_eqtls with region "chr17:43000000-43200000" and tissue_ids "Liver"
```

---

## Submit Tools (Long Operations or Batch Processing)

| Tool | Description | Source Script | Est. Runtime | Batch Support |
|------|-------------|---------------|--------------|---------------|
| `submit_gene_expression_analysis` | Submit gene expression analysis | `scripts/gene_expression_analysis.py` | >5 min | ✅ Yes |
| `submit_tissue_analysis` | Submit tissue-specific analysis | `scripts/tissue_specific_genes.py` | >10 min | ✅ Yes |
| `submit_eqtl_analysis` | Submit eQTL analysis | `scripts/eqtl_analysis.py` | >5 min | ✅ Yes |

### Tool Details

#### submit_gene_expression_analysis
- **Description**: Submit gene expression analysis for background processing
- **Source Script**: `scripts/gene_expression_analysis.py`
- **Estimated Runtime**: >5 minutes for large gene lists
- **Supports Batch**: ✅ Yes

**Parameters:**
| Name | Type | Required | Default | Description |
|------|------|----------|---------|-------------|
| gene_ids | str | No* | None | Comma-separated gene IDs |
| input_file | str | No* | None | Path to gene list file |
| tissue_ids | str | No | None | Comma-separated tissue IDs |
| dataset | str | No | gtex_v8 | GTEx dataset ID |
| config_file | str | No | None | Config file path |
| output_dir | str | No | None | Output directory |
| job_name | str | No | auto | Custom job name |

**Example:**
```
Submit gene expression analysis for gene_ids "BRCA1,TP53,EGFR,MYC" with output_dir "results/"
```

---

#### submit_tissue_analysis
- **Description**: Submit tissue-specific gene analysis for multiple tissues
- **Source Script**: `scripts/tissue_specific_genes.py`
- **Estimated Runtime**: >10 minutes for multiple tissues
- **Supports Batch**: ✅ Yes

**Parameters:**
| Name | Type | Required | Default | Description |
|------|------|----------|---------|-------------|
| tissue_ids | str | Yes | - | Comma-separated tissue IDs |
| limit | int | No | 50 | Max genes per tissue |
| filter_mt | bool | No | True | Filter mitochondrial genes |
| calculate_specificity | bool | No | True | Calculate specificity scores |
| dataset | str | No | gtex_v8 | GTEx dataset ID |
| config_file | str | No | None | Config file path |
| output_dir | str | No | None | Output directory |
| job_name | str | No | auto | Custom job name |

**Example:**
```
Submit tissue analysis for tissue_ids "Brain_Cortex,Heart_Left_Ventricle,Liver" with limit 100
```

---

#### submit_eqtl_analysis
- **Description**: Submit eQTL analysis for background processing
- **Source Script**: `scripts/eqtl_analysis.py`
- **Estimated Runtime**: >5 minutes for large datasets
- **Supports Batch**: ✅ Yes

**Parameters:**
| Name | Type | Required | Default | Description |
|------|------|----------|---------|-------------|
| gene_ids | str | No* | None | Comma-separated gene IDs |
| regions | str | No* | None | Comma-separated regions |
| tissue_ids | str | No | None | Comma-separated tissue IDs |
| dataset | str | No | gtex_v8 | GTEx dataset ID |
| config_file | str | No | None | Config file path |
| output_dir | str | No | None | Output directory |
| job_name | str | No | auto | Custom job name |

**Example:**
```
Submit eQTL analysis for gene_ids "ENSG00000012048.20,ENSG00000141510.16" with tissue_ids "Liver,Brain_Cortex"
```

---

## Utility Tools

| Tool | Description |
|------|-------------|
| `validate_gene_ids` | Validate gene IDs via GTEx API |
| `list_available_tissues` | Get list of available tissues |

### Tool Details

#### validate_gene_ids
- **Description**: Validate gene IDs using GTEx Portal API
- **Parameters**: gene_ids (str, required) - Comma-separated gene IDs/symbols
- **Returns**: Validation results for each gene

#### list_available_tissues
- **Description**: Get list of available tissues from GTEx Portal
- **Parameters**: None
- **Returns**: Available tissue IDs and names

---

## Workflow Examples

### Quick Analysis (Sync)
```
Use analyze_gene_expression with gene_ids "BRCA1,TP53" and tissue_ids "Brain_Cortex,Heart_Left_Ventricle"
→ Returns results immediately in ~3 seconds
```

### Long-Running Task (Submit API)
```
1. Submit: Use submit_gene_expression_analysis with gene_ids "BRCA1,TP53,EGFR,MYC" and output_dir "results/"
   → Returns: {"job_id": "abc123", "status": "submitted"}

2. Check: Use get_job_status with job_id "abc123"
   → Returns: {"status": "running", "job_id": "abc123", ...}

3. Result: Use get_job_result with job_id "abc123"
   → Returns: {"status": "success", "result": {...}}
```

### Batch Processing
```
Use submit_tissue_analysis with tissue_ids "Brain_Cortex,Heart_Left_Ventricle,Liver,Lung,Muscle_Skeletal" and limit 50
→ Processes all tissues in a single job
```

### Utility Operations
```
1. Validate: Use validate_gene_ids with gene_ids "BRCA1,INVALID_GENE,TP53"
   → Returns: validation status for each gene

2. Discover: Use list_available_tissues
   → Returns: complete list of GTEx tissue IDs
```

---

## Error Handling

All tools return structured responses with error information:

```json
{
  "status": "error",
  "error": "Descriptive error message"
}
```

Common error types:
- **FileNotFoundError**: Input file not found
- **ValueError**: Invalid input parameters
- **API errors**: GTEx Portal unavailable or rate limited
- **Network errors**: Connection timeouts

---

## Configuration

Tools can use custom configuration files in JSON format:

```json
{
  "api": {
    "base_url": "https://gtexportal.org/api/v2",
    "timeout": 30
  },
  "gtex": {
    "default_dataset": "gtex_v8"
  }
}
```

Default configuration files are available in the `configs/` directory.

---

## Performance Notes

| Tool | Memory Usage | API Calls | Concurrency |
|------|--------------|-----------|-------------|
| Gene Expression | ~50MB | 1 per query | Single |
| Tissue-Specific | ~100MB | 2 per tissue | Single |
| eQTL Analysis | ~200MB | 1-3 per gene | Single |
| Submit APIs | Variable | Same as sync | Background |

## Installation Requirements

- Python 3.11+
- fastmcp
- loguru
- requests
- Standard library modules (json, argparse, pathlib, etc.)