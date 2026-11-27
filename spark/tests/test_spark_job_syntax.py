"""Syntax and AST validation for the Phase 8 PySpark KPI job."""

import ast
from pathlib import Path

from src.common.config import PROJECT_ROOT


def test_pyspark_job_compiles_cleanly() -> None:
    job_path: Path = PROJECT_ROOT / "spark" / "jobs" / "aggregate_network_kpis.py"
    source = job_path.read_text(encoding="utf-8")
    tree = ast.parse(source, filename=str(job_path))
    fn_names = {node.name for node in tree.body if isinstance(node, ast.FunctionDef)}
    assert "run_spark_kpi_job" in fn_names
