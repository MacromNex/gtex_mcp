#!/usr/bin/env python3
"""CLI exit-code contract tests (offline, no network).

Every command-line entry point must exit non-zero on bad input or an
unreachable upstream. Uses 127.0.0.1:9 (discard) as a stub base_url so the
checks never touch the real GTEx API.
"""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PY_BIN = ROOT / "env" / "bin" / "python"
UNREACHABLE = "http://127.0.0.1:9/nope"


def _write_config(tmp: Path, name: str, extra: dict | None = None) -> Path:
    cfg = {"api": {"base_url": UNREACHABLE, "timeout": 2}, "gtex": {"default_dataset": "gtex_v8"}}
    if extra:
        cfg.update(extra)
    path = tmp / name
    path.write_text(json.dumps(cfg))
    return path


def _run(args: list[str], cwd: Path) -> int:
    proc = subprocess.run(
        [str(PY_BIN), *args],
        cwd=str(cwd),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        timeout=120,
    )
    return proc.returncode


def main() -> int:
    failures = []
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        ge = _write_config(tmp, "ge.json")
        ti = _write_config(tmp, "ti.json")
        eq = _write_config(tmp, "eq.json")

        cases = [
            ("gene_expression unreachable upstream",
             ["scripts/gene_expression_analysis.py", "--genes", "BRCA1", "--config", str(ge)]),
            ("gene_expression missing input",
             ["scripts/gene_expression_analysis.py"]),
            ("tissue_specific unreachable upstream",
             ["scripts/tissue_specific_genes.py", "--tissue", "Brain_Cortex", "--limit", "3", "--config", str(ti)]),
            ("eqtl unreachable upstream",
             ["scripts/eqtl_analysis.py", "--gene", "ENSG00000012048.20", "--tissues", "Liver", "--config", str(eq)]),
            ("eqtl missing selector",
             ["scripts/eqtl_analysis.py", "--tissues", "Liver"]),
            ("use_case_3 region without tissues",
             ["examples/use_case_3_eqtl_analysis.py", "--region", "chr17:43000000-43200000"]),
            ("use_case_1 missing required --genes",
             ["examples/use_case_1_gene_expression.py"]),
        ]

        for name, args in cases:
            rc = _run(args, ROOT)
            status = "OK" if rc != 0 else "FAIL(exit 0)"
            if rc == 0:
                failures.append(name)
            print(f"[{status}] {name} -> exit {rc}")

    if failures:
        print(f"CLI CONTRACT FAILURES: {failures}")
        return 1
    print("CLI CONTRACT TESTS PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
