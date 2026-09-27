# Test Prompts for GTEx-MCP-Server

## Tool Discovery Tests

### Prompt 1: List All Tools
"What MCP tools are available from GTEx-MCP-Server? Give me a brief description of each."

### Prompt 2: Tool Details
"Explain how to use the analyze_gene_expression tool, including all parameters."

## Sync Tool Tests

### Prompt 3: Basic Gene Expression Analysis
"Use analyze_gene_expression with gene_ids='BRCA1,TP53'"

### Prompt 4: Gene Expression with Tissue Filter
"Run analyze_gene_expression on gene_ids='BRCA1,TP53' with tissue_ids='Brain_Cortex,Heart_Left_Ventricle'"

### Prompt 5: Gene Expression from File
"Use analyze_gene_expression with input_file='examples/data/sample_genes.txt'"

### Prompt 6: Tissue-Specific Gene Discovery
"Use find_tissue_specific_genes with tissue_id='Brain_Cortex' and limit=20"

### Prompt 7: eQTL Analysis by Gene
"Run analyze_eqtls with gene_id='ENSG00000012048.20' and tissue_ids='Liver,Brain_Cortex'"

### Prompt 8: eQTL Analysis by Region
"Use analyze_eqtls with region='chr17:43000000-43200000' and tissue_ids='Liver'"

### Prompt 9: Gene Validation
"Validate these gene IDs: 'BRCA1,TP53,INVALID_GENE,EGFR' using validate_gene_ids"

### Prompt 10: List Available Tissues
"Show me all available tissues using list_available_tissues"

### Prompt 11: Error Handling - Invalid File
"Try running analyze_gene_expression with input_file='/fake/path.txt'"

### Prompt 12: Error Handling - Invalid Gene
"Use analyze_gene_expression with gene_ids='INVALID_GENE123'"

## Submit API Tests

### Prompt 13: Submit Gene Expression Job
"Submit a gene expression analysis job for gene_ids='BRCA1,BRCA2,TP53,EGFR,MYC' using submit_gene_expression_analysis"

### Prompt 14: Check Job Status
"What's the status of job <job_id>?"

### Prompt 15: Get Job Results
"Show me the results of job <job_id>"

### Prompt 16: View Job Logs
"Show the last 30 lines of logs for job <job_id>"

### Prompt 17: List All Jobs
"List all jobs with list_jobs"

### Prompt 18: List Completed Jobs
"List all jobs with status 'completed'"

### Prompt 19: Submit Tissue Analysis Job
"Submit tissue analysis for tissue_ids='Brain_Cortex,Heart_Left_Ventricle,Liver' using submit_tissue_analysis"

### Prompt 20: Submit eQTL Analysis Job
"Submit eQTL analysis for gene_ids='ENSG00000012048.20,ENSG00000141510.16' with tissue_ids='Liver,Brain_Cortex' using submit_eqtl_analysis"

### Prompt 21: Cancel Job (if needed)
"Cancel the running job <job_id>"

## Batch Processing Tests

### Prompt 22: Batch Gene Analysis
"Process these genes in batch using submit_gene_expression_analysis: BRCA1,BRCA2,TP53,EGFR,MYC,INSR,LDLR,APOE,PPARG"

### Prompt 23: Batch Tissue Analysis
"Process multiple tissues in batch: Brain_Cortex,Heart_Left_Ventricle,Liver,Muscle_Skeletal"

### Prompt 24: Batch Results
"Get all results from batch job <batch_job_id>"

## End-to-End Scenarios

### Prompt 25: Full Gene Analysis Workflow
"I want to analyze the gene BRCA1:
1. First validate the gene ID
2. Get expression data across tissues
3. Find tissues where it's specifically expressed
4. Look for eQTLs in brain tissue
5. Summarize the results"

### Prompt 26: Tissue Comparison Study
"Compare gene expression between Brain_Cortex and Heart_Left_Ventricle:
1. Find tissue-specific genes for each tissue
2. Look for common highly expressed genes
3. Summarize the differences"

### Prompt 27: Cancer Gene Panel Analysis
"Analyze a cancer gene panel (BRCA1,BRCA2,TP53,EGFR,MYC):
1. Validate all gene IDs first
2. Get expression data across all tissues
3. Find which tissues show highest expression
4. Look for eQTLs in relevant tissues"

### Prompt 28: Error Recovery Workflow
"Submit a gene expression analysis job. If it fails, show me the error log and suggest what might be wrong."

### Prompt 29: Conditional Processing
"If the gene BRCA1 is highly expressed in breast tissue, submit an eQTL analysis job for it. Otherwise, just show the expression data."

### Prompt 30: Progress Monitoring
"Submit a large gene expression analysis job and check its progress every 30 seconds until it completes, then show me the final results."

## Performance and Stress Tests

### Prompt 31: Large Gene List
"Analyze expression for all genes in examples/data/sample_genes.txt using submit_gene_expression_analysis"

### Prompt 32: Multiple Simultaneous Jobs
"Submit 3 different jobs simultaneously:
1. Gene expression for BRCA1,TP53
2. Tissue analysis for Brain_Cortex
3. eQTL analysis for EGFR in Liver tissue"

### Prompt 33: Resource Usage Check
"Check the status of all currently running jobs and estimate total resource usage"

## Edge Cases and Error Conditions

### Prompt 34: Empty Gene List
"Try analyze_gene_expression with an empty gene_ids=''"

### Prompt 35: Invalid Tissue ID
"Use find_tissue_specific_genes with tissue_id='INVALID_TISSUE'"

### Prompt 36: Malformed Region
"Run analyze_eqtls with region='invalid_region_format'"

### Prompt 37: Non-existent Job ID
"Check status of job 'nonexistent_job_123'"

### Prompt 38: Mixed Valid/Invalid Genes
"Analyze genes 'BRCA1,INVALID,TP53,FAKE_GENE,EGFR' and see how it handles the invalid ones"

## Integration Tests

### Prompt 39: File Input/Output
"Use analyze_gene_expression with input_file='examples/data/sample_genes.txt' and save output to 'results/test_output.json'"

### Prompt 40: Configuration File Usage
"Run tissue analysis with a custom config file (if supported)"

### Prompt 41: Output Directory Management
"Submit multiple jobs with different output directories and verify they don't interfere"

## Final Validation

### Prompt 42: Tool Comprehensive Test
"Test all 13 tools in sequence with valid parameters and confirm each one works"

### Prompt 43: End-to-End Production Workflow
"Simulate a real research workflow: validate genes → analyze expression → find tissue specificity → look for eQTLs → generate summary report"

---

## Test Results Template

For each prompt, record:

| Prompt # | Status | Response Time | Notes |
|----------|--------|---------------|-------|
| 1        | ✅/❌    | X.Xs          | Any issues |
| 2        | ✅/❌    | X.Xs          | Any issues |
| ...      | ...     | ...           | ...     |

## Success Criteria

- [ ] All tool discovery prompts work (1-2)
- [ ] All sync tool prompts complete < 30s (3-12)
- [ ] All submit API prompts work correctly (13-21)
- [ ] Batch processing handles multiple inputs (22-24)
- [ ] End-to-end scenarios complete successfully (25-30)
- [ ] Error conditions are handled gracefully (31-38)
- [ ] Integration features work as expected (39-41)
- [ ] Final validation passes (42-43)