# Configuration Files

Configuration files for GTEx MCP scripts, externalized for easy customization.

## Configuration Files

| File | Purpose | Script |
|------|---------|--------|
| `default_config.json` | Common defaults for all scripts | All scripts |
| `gene_expression_config.json` | Gene expression analysis settings | `gene_expression_analysis.py` |
| `tissue_specific_config.json` | Tissue-specific gene discovery settings | `tissue_specific_genes.py` |
| `eqtl_config.json` | eQTL analysis settings | `eqtl_analysis.py` |

## Usage

### Command Line
```bash
python scripts/gene_expression_analysis.py --config configs/gene_expression_config.json
python scripts/tissue_specific_genes.py --config configs/tissue_specific_config.json
python scripts/eqtl_analysis.py --config configs/eqtl_config.json
```

### Programmatic
```python
from scripts.gene_expression_analysis import run_gene_expression_analysis
from scripts.lib.io import load_json

config = load_json("configs/gene_expression_config.json")
result = run_gene_expression_analysis(["BRCA1"], config=config)
```

## Configuration Sections

### API Settings (`api`)
- `base_url`: GTEx Portal API base URL
- `user_agent`: User agent string for requests
- `timeout`: Request timeout in seconds
- `retry_attempts`: Number of retry attempts (default_config only)
- `retry_delay`: Delay between retries (default_config only)

### GTEx Settings (`gtex`)
- `default_dataset`: Default GTEx dataset ID (typically "gtex_v8")
- `max_genes`: Maximum number of genes per request
- `items_per_page`: API pagination size
- `filter_mt_genes`: Filter mitochondrial genes (tissue_specific only)
- `sort_by`: Sort order for results (tissue_specific only)

### Analysis Settings (`analysis` / `specificity`)
- `min_expression`: Minimum expression threshold
- `specificity_threshold`: Tissue specificity threshold
- `significance_threshold`: Statistical significance threshold (eqtl only)
- `max_eqtls_display`: Maximum eQTLs to display (eqtl only)

### Output Settings (`output`)
- `format`: Output format ("json")
- `include_metadata`: Include query metadata in results
- `indent`: JSON indentation spaces
- `encoding`: File encoding

### Validation Settings (`validation`)
- `validate_inputs`: Enable input validation
- `require_gencode_ids`: Require GENCODE format gene IDs
- `validate_tissue_ids`: Validate tissue ID formats
- `strict_mode`: Enable strict validation mode

## Customization Examples

### Custom API Timeout
```json
{
  "api": {
    "timeout": 60
  }
}
```

### More Permissive Gene Analysis
```json
{
  "gtex": {
    "max_genes": 100
  },
  "validation": {
    "require_gencode_ids": false
  }
}
```

### High-Sensitivity eQTL Analysis
```json
{
  "analysis": {
    "significance_threshold": 1e-6,
    "max_eqtls_display": 50
  }
}
```

## Configuration Inheritance

1. **Default values**: Built into each script
2. **default_config.json**: Common overrides
3. **Script-specific config**: Script-specific overrides
4. **Command-line config**: User-provided config file
5. **CLI parameters**: Individual parameter overrides

Later configs override earlier ones.