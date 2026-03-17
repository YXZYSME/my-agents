"""Scaffold a new skill directory with boilerplate files.

Usage:
    python scripts/new_skill.py <skill_name>
    make new-skill NAME=<skill_name>
"""

from __future__ import annotations

import sys
from pathlib import Path

SKILL_MD_TEMPLATE = """---
name: {name}
description: {description}
version: 1.0.0
authors:
  - Your Name
tags:
  - {tag}
triggers:
  - "trigger phrase 1"
  - "trigger phrase 2"
inputs:
  - name: input_data
    type: string
    description: Primary input for the skill
    required: true
outputs:
  - name: result
    type: object
    description: Skill execution result
---

# {title} Skill

## Overview

Describe what this skill does and when agents should use it.

## Instructions

1. Import the skill from `scripts/{module_name}.py`
2. Provide the required input
3. Process the output

## Usage

```python
from skills.{import_path}.scripts.{module_name} import run_{module_name}

result = await run_{module_name}(input_data)
```

## Resources

See `references/` for additional documentation.
"""

SCRIPT_TEMPLATE = '''"""{title} skill implementation."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

logger = logging.getLogger(__name__)


@dataclass
class {class_name}Result:
    """Result from the {title} skill."""

    success: bool
    data: Any = None
    error: str | None = None


async def run_{module_name}(input_data: str, **kwargs: Any) -> {class_name}Result:
    """Execute the {title} skill.

    Args:
        input_data: Primary input for the skill.
        **kwargs: Additional parameters.

    Returns:
        {class_name}Result with the output.
    """
    logger.info("Running {title} skill with input: %s", input_data[:100])

    try:
        # Implement your skill logic here
        result = {class_name}Result(
            success=True,
            data=f"Processed: {{input_data}}",
        )
        return result
    except Exception as e:
        logger.error("{title} skill failed: %s", e)
        return {class_name}Result(success=False, error=str(e))
'''

REFERENCE_TEMPLATE = """# {title} Reference

## Overview

Reference documentation for the {title} skill.

## API

### `run_{module_name}(input_data, **kwargs)`

Execute the skill with the given input.

**Parameters:**
- `input_data` (str): Primary input
- `**kwargs`: Additional options

**Returns:** `{class_name}Result`

## Examples

```python
result = await run_{module_name}("example input")
assert result.success
print(result.data)
```
"""


def scaffold_skill(name: str) -> None:
    """Create a new skill directory with boilerplate files.

    Args:
        name: Skill name (kebab-case).
    """
    skill_dir = Path("skills") / name
    if skill_dir.exists():
        print(f"Error: Skill directory already exists: {skill_dir}")
        sys.exit(1)

    module_name = name.replace("-", "_")
    class_name = name.replace("-", " ").title().replace(" ", "")
    title = name.replace("-", " ").title()
    tag = name.split("-")[0]
    import_path = name.replace("-", "_")

    # Create directories
    (skill_dir / "scripts").mkdir(parents=True)
    (skill_dir / "references").mkdir(parents=True)

    # Create files
    (skill_dir / "SKILL.md").write_text(
        SKILL_MD_TEMPLATE.format(
            name=name,
            description=f"{title} skill",
            tag=tag,
            title=title,
            module_name=module_name,
            import_path=import_path,
        )
    )
    (skill_dir / "scripts" / f"{module_name}.py").write_text(
        SCRIPT_TEMPLATE.format(
            title=title,
            class_name=class_name,
            module_name=module_name,
        )
    )
    (skill_dir / "references" / f"{name.upper()}_REFERENCE.md").write_text(
        REFERENCE_TEMPLATE.format(
            title=title,
            module_name=module_name,
            class_name=class_name,
        )
    )

    print(f"Created skill: {skill_dir}/")
    print(f"  SKILL.md                       — Skill definition with YAML frontmatter")
    print(f"  scripts/{module_name}.py        — Implementation")
    print(f"  references/{name.upper()}_REFERENCE.md — Reference docs")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python scripts/new_skill.py <skill_name>")
        print("Example: python scripts/new_skill.py data-analysis")
        sys.exit(1)

    scaffold_skill(sys.argv[1])
