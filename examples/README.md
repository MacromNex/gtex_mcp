# GTEx MCP Examples

This directory contains Python scripts demonstrating how to access GTEx (Genotype-Tissue Expression) Portal data for genomics analysis.

## Use Case Scripts

### 1. Gene Expression Analysis (`use_case_1_gene_expression.py`)
**Purpose**: Query gene expression levels across tissues
**Complexity**: Simple
**Priority**: High

```bash
# Basic gene expression query
python use_case_1_gene_expression.py --genes BRCA1,TP53

# Tissue-specific expression
python use_case_1_gene_expression.py --genes BRCA1 --tissues Brain_Cortex,Heart_Left_Ventricle

# Using GENCODE IDs
python use_case_1_gene_expression.py --genes ENSG00000012048.20 --output results.json
```

### 2. Tissue-Specific Gene Discovery (`use_case_2_tissue_specific_genes.py`)
**Purpose**: Find genes with high expression in specific tissues
**Complexity**: Medium
**Priority**: High

```bash
# Find tissue-specific genes
python use_case_2_tissue_specific_genes.py --tissue Brain_Cortex --limit 20

# Include mitochondrial genes
python use_case_2_tissue_specific_genes.py --tissue Heart_Left_Ventricle --no-filter-mt

# Skip specificity calculation (faster)
python use_case_2_tissue_specific_genes.py --tissue Liver --no-specificity --output liver_genes.json
```

### 3. eQTL Analysis (`use_case_3_eqtl_analysis.py`)
**Purpose**: Analyze expression quantitative trait loci
**Complexity**: Medium
**Priority**: High

```bash
# Gene-based eQTL analysis
python use_case_3_eqtl_analysis.py --gene BRCA1 --tissues Brain_Cortex,Heart_Left_Ventricle

# Region-based eQTL analysis
python use_case_3_eqtl_analysis.py --region chr17:43000000-43200000 --tissues Liver

# Skip multi-tissue analysis
python use_case_3_eqtl_analysis.py --gene BRCA1 --no-multi-tissue --output eqtl_results.json
```

## Demo Data

### `data/sample_genes.txt`
Common genes for testing, including:
- Cancer genes: BRCA1, BRCA2, TP53
- Metabolic genes: INSR, LDLR, APOE
- Neurological genes: APP, MAPT, SNCA
- Tissue-specific markers: ALB, ACTN2, GFAP

### `data/sample_tissues.txt`
GTEx tissue identifiers organized by system:
- Brain: Brain_Cortex, Brain_Cerebellum
- Cardiovascular: Heart_Left_Ventricle, Artery_Aorta
- Digestive: Liver, Pancreas
- And many more...

### `data/sample_regions.txt`
Genomic regions for eQTL analysis:
- Disease-associated loci
- Gene neighborhoods
- Test regions

## Environment Setup

Make sure you have activated the conda environment:

```bash
# Activate the environment
mamba activate ./env

# Test that dependencies work
python -c "import requests, pandas, numpy; print('All dependencies working!')"
```

## Common Usage Patterns

### 1. Basic Gene Expression Query
```bash
# Simple expression check
python use_case_1_gene_expression.py --genes BRCA1

# Multiple genes, specific tissues
python use_case_1_gene_expression.py --genes BRCA1,BRCA2,TP53 --tissues Brain_Cortex,Liver,Heart_Left_Ventricle
```

### 2. Tissue Profiling
```bash
# Characterize a tissue
python use_case_2_tissue_specific_genes.py --tissue Brain_Cortex --limit 50 --output brain_profile.json

# Compare multiple tissues (run separately)
python use_case_2_tissue_specific_genes.py --tissue Heart_Left_Ventricle --output heart_profile.json
python use_case_2_tissue_specific_genes.py --tissue Liver --output liver_profile.json
```

### 3. Disease Gene Analysis
```bash
# Analyze cancer genes
python use_case_1_gene_expression.py --genes BRCA1,BRCA2,TP53,EGFR --output cancer_genes.json

# Find eQTLs for cancer genes
python use_case_3_eqtl_analysis.py --gene BRCA1 --tissues Brain_Cortex,Liver,Lung --output brca1_eqtls.json
```

### 4. Region-Based Discovery
```bash
# Find all genes with eQTLs in a region
python use_case_3_eqtl_analysis.py --region chr17:43000000-43200000 --tissues Liver --output region_eqtls.json

# Tissue-specific regional analysis
python use_case_3_eqtl_analysis.py --region chr19:44900000-45000000 --tissues Brain_Cortex,Brain_Hippocampus
```

## Output Formats

All scripts support JSON output for programmatic analysis:

```bash
# Save results as JSON
python use_case_1_gene_expression.py --genes BRCA1 --output results.json

# Then analyze in Python
python -c "
import json
with open('results.json') as f:
    data = json.load(f)
print(f'Analyzed {len(data[\"results\"])} genes')
"
```

## Error Handling

The scripts include comprehensive error handling:

- Network timeouts and retries
- Invalid gene/tissue ID validation
- API rate limiting handling
- Malformed input detection

## Performance Notes

- **Gene Expression**: Fast for <60 genes
- **Tissue Analysis**: Medium speed, depends on specificity calculation
- **eQTL Analysis**: Can be slow for large regions
- Use `--no-specificity` or `--no-multi-tissue` flags for faster results

## Data Sources

- **GTEx Portal API v2**: https://gtexportal.org/api/v2/
- **Dataset**: GTEx v8 (default)
- **Genome Build**: GRCh38/hg38
- **Sample Size**: ~1000 individuals, 54 tissue types

## Troubleshooting

### Common Issues

1. **Network Errors**: Check internet connection and GTEx Portal status
2. **Invalid Gene IDs**: Use gene symbols (BRCA1) or GENCODE IDs (ENSG00000012048.20)
3. **Invalid Tissue IDs**: Check `data/sample_tissues.txt` for correct formats
4. **Large Queries**: Reduce gene count or use pagination

### Getting Help

```bash
# Show script help
python use_case_1_gene_expression.py --help
python use_case_2_tissue_specific_genes.py --help
python use_case_3_eqtl_analysis.py --help
```

## Next Steps

These scripts demonstrate basic GTEx API usage. For MCP server implementation:

1. Convert scripts to MCP tool functions
2. Add input validation and error handling
3. Implement caching for better performance
4. Add more sophisticated analysis features