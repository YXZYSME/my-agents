---
name: code-analysis
description: Static code analysis and quality assessment for Python projects
version: 1.0.0
authors:
  - YXZYSME
tags:
  - analysis
  - code-quality
  - python
triggers:
  - "analyze code"
  - "code review"
  - "code quality"
inputs:
  - name: path
    type: string
    description: File or directory path to analyze
    required: true
  - name: checks
    type: array
    description: List of checks to run (complexity, types, style, security)
    required: false
    default: ["complexity", "types", "style"]
outputs:
  - name: report
    type: object
    description: Analysis report with findings and recommendations
---

# Code Analysis Skill

## Overview

Provides static code analysis capabilities for Python projects. Checks code complexity, type coverage, style compliance, and common security issues.

## Instructions

1. Import the analyzer from `scripts/analyze.py`
2. Point it at a file or directory
3. Review the structured report output

## Usage

```python
from skills.code_analysis.scripts.analyze import analyze_code

report = await analyze_code("agents/researcher/agent.py")
print(f"Complexity score: {report.complexity_score}")
print(f"Issues found: {len(report.issues)}")
```
