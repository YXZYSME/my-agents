---
name: file-operations
description: File system operations for reading, writing, searching, and managing files
version: 1.0.0
authors:
  - YXZYSME
tags:
  - files
  - filesystem
  - io
triggers:
  - "read file"
  - "write file"
  - "search files"
  - "file operations"
inputs:
  - name: operation
    type: string
    description: Operation to perform (read, write, search, list)
    required: true
  - name: path
    type: string
    description: Target file or directory path
    required: true
outputs:
  - name: result
    type: object
    description: Operation result with content or file listings
---

# File Operations Skill

## Overview

Provides safe file system operations for agents. Includes reading, writing, searching, and listing files with built-in safety checks.

## Instructions

1. Import operations from `scripts/file_ops.py`
2. All write operations validate paths against an allowlist
3. Search supports glob patterns and content matching

## Usage

```python
from skills.file_operations.scripts.file_ops import read_file, write_file, search_files

content = await read_file("agents/researcher/agent.py")
matches = await search_files("agents/", pattern="class.*Agent")
await write_file("output/report.md", report_content)
```
