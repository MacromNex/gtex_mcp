# GTEx MCP

**GTEx Portal gene expression, tissue-specific gene, and eQTL queries via Docker**

An MCP (Model Context Protocol) server that queries the public GTEx Portal API. It covers gene expression across tissues, tissue-specific gene discovery, and expression quantitative trait loci (eQTLs):
- Query expression levels (TPM statistics) of genes across GTEx tissues
- Find the top expressed and tissue-specific genes for a tissue
- Look up eQTL associations for a gene or genomic region
- Validate gene IDs against GTEx
- Submit batch analyses as background jobs

## Quick Start with Docker

### Approach 1: Pull Pre-built Image from GitHub
```bash
docker pull ghcr.io/macromnex/gtex_mcp:latest
claude mcp add gtex -- docker run -i --rm --user `id -u`:`id -g` -v `pwd`:`pwd` ghcr.io/macromnex/gtex_mcp:latest
```

### Approach 2: Build Docker Image Locally
```bash
git clone https://github.com/MacromNex/gtex_mcp.git
cd gtex_mcp
docker build -t gtex_mcp:latest .
claude mcp add gtex -- docker run -i --rm --user `id -u`:`id -g` -v `pwd`:`pwd` gtex_mcp:latest
```

**Note:** Run from your project directory; `` `pwd` `` is mounted so the server can read your inputs and write outputs.
Use absolute paths under that directory for input and output files.
No GPU, model weights or extra mounts are needed; the server calls the public GTEx Portal API (network access required).

**Requirements:**
- Docker
- Network access to the GTEx Portal API
- Claude Code installed
- Git (to clone the repository, Approach 2 only)

**About the Docker Flags:**
- `-i` — Interactive mode for Claude Code
- `--rm` — Automatically remove container after exit
- `` --user `id -u`:`id -g` `` — Runs the container as your current user, so output files are owned by you (not root)
- `-v` — Mounts your project directory so the container can access your data

---

## Verify Installation

After adding the MCP server, you can verify it's working:

```bash
# List registered MCP servers
claude mcp list

# You should see 'gtex' in the output
```

In Claude Code, you can now use all 13 GTEx tools:
- `analyze_gene_expression` — Query and analyze gene expression data from the GTEx Portal API
- `find_tissue_specific_genes` — Discover tissue-specific genes and calculate tissue specificity scores
- `analyze_eqtls` — Analyze eQTL associations for a gene or region
- `submit_gene_expression_analysis` — Submit gene expression analysis for background processing
- `submit_tissue_analysis` — Submit tissue-specific gene analysis for multiple tissues
- `submit_eqtl_analysis` — Submit eQTL analysis for background processing
- `validate_gene_ids` — Validate gene IDs using the GTEx Portal API
- `list_available_tissues` — Get the list of available tissues from GTEx Portal
- `get_job_status` — Get the status of a submitted job
- `get_job_result` — Get the results of a completed job
- `get_job_log` — Get log output from a running or completed job
- `cancel_job` — Cancel a running job
- `list_jobs` — List all submitted jobs

---

## Next Steps

- **Detailed documentation**: See [detail.md](detail.md) for comprehensive guides on:
  - Local conda environment setup (alternative to Docker)
  - Standalone scripts (gene expression, tissue-specific genes, eQTL analysis)
  - Full tool reference (sync, submit, and job management tools)
  - Worked examples, demo data, and configuration files
  - GTEx Portal API integration and response formats
  - Gemini CLI setup and development notes

---

## Usage Examples

Once registered, you can use the GTEx tools directly in Claude Code. Here are some common workflows:

### Example 1: Gene Expression Across Tissues

```
Can you use analyze_gene_expression to get the expression of BRCA1 (ENSG00000012048.20) and TP53 (ENSG00000141510.16) in Whole_Blood, Liver and Breast_Mammary_Tissue, and save the results to /path/to/results/expression.json?
```

### Example 2: Tissue-Specific Gene Discovery

```
Can you use find_tissue_specific_genes to list the top 20 genes for the Liver tissue, excluding mitochondrial genes, and summarize which ones look like liver biomarkers?
```

### Example 3: eQTL Lookup

```
Can you use analyze_eqtls to find single-tissue eQTLs for ENSG00000012048.20 in Whole_Blood and Breast_Mammary_Tissue, and save the results to /path/to/results/eqtls.json?
```

---

## Troubleshooting

**Docker not found?**
```bash
docker --version  # Install Docker if missing
```

**Claude Code not found?**
```bash
# Install Claude Code
npm install -g @anthropic-ai/claude-code
```

**"No expression data found" for a gene?**
- Use versioned GENCODE IDs (e.g. `ENSG00000012048.20`), not gene symbols such as `BRCA1`

**`get_job_result` returns "No results available" for a completed job?**
- Known bug in all `submit_*` tools: the job completes and writes its output to the `output_dir` you gave, but `get_job_result` does not find it. Read the files from `output_dir` directly, or use the sync tools

**`list_available_tissues` returns an error?**
- Known bug in this tool; use the GTEx tissue IDs in `examples/data/sample_tissues.txt` (e.g. `Liver`, `Whole_Blood`) instead

---

## License

Based on [GTEx-MCP-Server](https://github.com/bio-mcp/GTEx-MCP-Server) (Copyright (c) 2025 Augmented Nature). Its license permits personal, non-commercial use only; redistribution, modification, or commercial use requires written permission from the copyright holder. See the upstream repository for the full terms.
