"""Code analysis implementation for Python projects."""

from __future__ import annotations

import ast
import math
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Issue:
    """A single code analysis finding."""

    severity: str  # "info", "warning", "error"
    category: str  # "complexity", "types", "style", "security"
    message: str
    file: str
    line: int


@dataclass
class AnalysisReport:
    """Code analysis report."""

    files_analyzed: int = 0
    complexity_score: float = 0.0
    type_coverage: float = 0.0
    issues: list[Issue] = field(default_factory=list)

    @property
    def summary(self) -> str:
        """Generate a human-readable summary."""
        error_count = sum(1 for i in self.issues if i.severity == "error")
        warning_count = sum(1 for i in self.issues if i.severity == "warning")
        return (
            f"Analyzed {self.files_analyzed} files | "
            f"Complexity: {self.complexity_score:.1f} | "
            f"Type coverage: {self.type_coverage:.0%} | "
            f"Errors: {error_count}, Warnings: {warning_count}"
        )


async def analyze_code(
    path: str | Path,
    *,
    checks: list[str] | None = None,
) -> AnalysisReport:
    """Analyze Python code at the given path.

    Args:
        path: File or directory path to analyze.
        checks: List of checks to run. Defaults to all checks.

    Returns:
        AnalysisReport with findings and metrics.
    """
    if checks is None:
        checks = ["complexity", "types", "style"]

    path = Path(path)
    report = AnalysisReport()

    if path.is_file():
        files = [path]
    elif path.is_dir():
        files = list(path.rglob("*.py"))
    else:
        msg = f"Path does not exist: {path}"
        raise FileNotFoundError(msg)

    for file in files:
        _analyze_file(file, checks, report)

    report.files_analyzed = len(files)
    return report


def _analyze_file(file: Path, checks: list[str], report: AnalysisReport) -> None:
    """Analyze a single Python file."""
    try:
        source = file.read_text()
        tree = ast.parse(source, filename=str(file))
    except SyntaxError as e:
        report.issues.append(
            Issue("error", "style", f"Syntax error: {e}", str(file), e.lineno or 0)
        )
        return

    if "complexity" in checks:
        _check_complexity(tree, str(file), report)
    if "types" in checks:
        _check_type_hints(tree, str(file), report)
    if "style" in checks:
        _check_style(source, str(file), report)


def _check_complexity(tree: ast.AST, filename: str, report: AnalysisReport) -> None:
    """Check cyclomatic complexity of functions."""
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            complexity = _cyclomatic_complexity(node)
            if complexity > 10:
                report.issues.append(
                    Issue(
                        "warning",
                        "complexity",
                        f"Function '{node.name}' has high complexity ({complexity})",
                        filename,
                        node.lineno,
                    )
                )
            # Accumulate average complexity
            report.complexity_score = max(report.complexity_score, complexity)


def _cyclomatic_complexity(node: ast.AST) -> int:
    """Calculate cyclomatic complexity for a function node."""
    complexity = 1
    branch_types = (ast.If, ast.For, ast.While, ast.ExceptHandler, ast.With)
    for child in ast.walk(node):
        if isinstance(child, branch_types):
            complexity += 1
        elif isinstance(child, ast.BoolOp):
            complexity += len(child.values) - 1
    return complexity


def _check_type_hints(tree: ast.AST, filename: str, report: AnalysisReport) -> None:
    """Check type hint coverage on function signatures."""
    total_args = 0
    typed_args = 0

    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for arg in node.args.args:
                if arg.arg == "self":
                    continue
                total_args += 1
                if arg.annotation is not None:
                    typed_args += 1

            if node.returns is None and node.name != "__init__":
                report.issues.append(
                    Issue(
                        "info",
                        "types",
                        f"Function '{node.name}' missing return type annotation",
                        filename,
                        node.lineno,
                    )
                )

    if total_args > 0:
        coverage = typed_args / total_args
        report.type_coverage = max(report.type_coverage, coverage)


def _check_style(source: str, filename: str, report: AnalysisReport) -> None:
    """Check basic style conventions."""
    lines = source.split("\n")

    # Check for future annotations import
    has_future = any("from __future__ import annotations" in line for line in lines)
    if not has_future and lines:
        report.issues.append(
            Issue("warning", "style", "Missing 'from __future__ import annotations'", filename, 1)
        )

    # Check line length
    for i, line in enumerate(lines, 1):
        if len(line) > 99:
            report.issues.append(
                Issue("info", "style", f"Line exceeds 99 characters ({len(line)})", filename, i)
            )
