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

> **Which keys actually take effect:** the scripts consume only a subset of the
> keys below. Honored today: `api.base_url`, `api.user_agent`, `api.timeout`;
> `gtex.default_dataset`, `gtex.max_genes`, `gtex.items_per_page`, `gtex.page`,
> `gtex.default_limit`, `gtex.filter_mt_genes`, `gtex.sort_by`,
> `gtex.sort_direction`; `analysis.min_expression`,
> `analysis.significance_threshold`, `analysis.max_eqtls_display`,
> `analysis.min_pvalue`; `specificity.min_expression`,
> `specificity.specificity_threshold`. Keys in `output`, `logging`,
> `performance`, `validation` and `api.retry_*` are **not** read by the code
> yet (accepted but ignored).

### API Settings (`api`)
- `base_url`: GTEx Portal API base URL
- `user_agent`: User agent string for requests
- `timeout`: Request timeout in seconds
- `retry_attempts` / `retry_delay`: accepted for documentation only; retry
  behaviour is currently hard-coded (4 attempts, 0.5s backoff)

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

## Configuration Resolution

Config files use the nested layout shown above (e.g. `api.base_url`,
`gtex.max_genes`); the scripts flatten those sections into their internal keys
(`api_base_url`, `max_genes`, ...), so both nested and already-flat keys work.

Effective precedence (later entries win):

1. **Built-in defaults** — the hard-coded `DEFAULT_CONFIG` in each script
2. **`--config FILE`** — the single file passed on the command line
3. **CLI parameters** — individual flags such as `--dataset` or `--limit`

Note: the scripts do **not** auto-load `default_config.json` or a
script-specific config. `default_config.json` documents the common keys but must
be passed explicitly (e.g. `--config configs/default_config.json`).