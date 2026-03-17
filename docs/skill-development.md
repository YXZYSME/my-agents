# Skill Development

Skills are self-contained capability modules that agents can discover and use. Each skill bundles implementation code, documentation, and reference material into a standardized directory structure following the SKILL.md format.

This guide covers the SKILL.md standard, directory layout, implementation patterns, and how to scaffold new skills.

## Skills vs. Tools

Before building a skill, understand the distinction:

| Aspect | Tool | Skill |
|---|---|---|
| **Scope** | Single function (e.g., "search the web") | Higher-level capability (e.g., "perform web research with best practices") |
| **Interface** | `BaseTool.execute(**kwargs)` returns `ToolResult` | Scripts + documentation that agents follow |
| **Discovery** | Registered in agent config by name | Discovered via trigger phrases in SKILL.md frontmatter |
| **Content** | Code only | Code + instructions + references |
| **Reuse** | Called programmatically | Loaded by agents when a matching trigger is detected |

Skills are the unit of reusable knowledge in this monorepo. An agent might use the "code-analysis" skill, which internally calls the `code_executor` tool but also includes patterns, templates, and scoring rubrics.

## SKILL.md Format

Every skill must have a `SKILL.md` file at its root. This file uses YAML frontmatter followed by Markdown documentation.

### Frontmatter Schema

```yaml
---
name: skill-name                  # Required. Kebab-case unique identifier.
description: Short description    # Required. One-line summary.
version: 1.0.0                   # Required. Semantic version.
authors:                          # Required. List of author identifiers.
  - author-name
tags:                             # Optional. Categorization tags.
  - tag1
  - tag2
triggers:                         # Required. Phrases that activate this skill.
  - "trigger phrase one"
  - "trigger phrase two"
inputs:                           # Required. Declare expected inputs.
  - name: param_name
    type: string                  # string, integer, float, boolean, array, object
    description: What this parameter is
    required: true
  - name: optional_param
    type: integer
    description: An optional parameter
    required: false
    default: 5
outputs:                          # Required. Declare what the skill produces.
  - name: output_name
    type: object
    description: What the skill returns
---
```

### Markdown Body

After the frontmatter, write comprehensive instructions that an agent can follow:

```markdown
# Skill Name

## Overview
What this skill does and when to use it.

## Instructions
Step-by-step guide for agents to follow.

## Usage
Code examples showing how to invoke the skill.

## Resources
Links to reference materials within the skill directory.
```

### Complete SKILL.md Example

Here is the full `SKILL.md` from the built-in `web-search` skill:

```yaml
---
name: web-search
description: Web search capability using Tavily or Serper APIs for retrieving real-time information
version: 1.0.0
authors:
  - YXZYSME
tags:
  - search
  - web
  - tavily
  - serper
triggers:
  - "search the web"
  - "find information"
  - "look up"
  - "research"
inputs:
  - name: query
    type: string
    description: The search query to execute
    required: true
  - name: max_results
    type: integer
    description: Maximum number of results to return
    required: false
    default: 5
outputs:
  - name: results
    type: array
    description: List of search results with title, url, and snippet
---

# Web Search Skill

## Overview

Provides web search capabilities through Tavily or Serper APIs. Use this
skill when agents need to retrieve real-time information from the web.

## Instructions

1. Configure your API key in `.env` (`TAVILY_API_KEY` or `SERPER_API_KEY`)
2. Import and use the search function from `scripts/search.py`
3. Results are returned as structured objects with title, URL, and content snippet

## Usage

```python
from skills.web_search.scripts.search import web_search

results = await web_search("latest AI agent frameworks 2026", max_results=5)
for result in results:
    print(f"{result.title}: {result.url}")
```

## Resources

- See `references/SEARCH_PATTERNS.md` for common search patterns
- See `scripts/search.py` for the implementation
```

## Skill Directory Structure

Each skill lives in its own subdirectory under `skills/`:

```
skills/
├── __init__.py
├── web-search/
│   ├── SKILL.md                    # Skill definition (required)
│   ├── scripts/
│   │   └── search.py               # Implementation code
│   └── references/
│       └── SEARCH_PATTERNS.md      # Reference documentation
├── code-analysis/
│   ├── SKILL.md
│   ├── scripts/
│   │   └── analyze.py
│   └── assets/
│       └── analysis-template.md
└── file-operations/
    ├── SKILL.md
    └── scripts/
        └── file_ops.py
```

### Required Files

- **`SKILL.md`** -- The skill definition with YAML frontmatter and Markdown instructions. This is the only strictly required file.

### Optional Directories

- **`scripts/`** -- Python implementation files. This is where the skill's executable logic lives.
- **`references/`** -- Reference documentation, guides, and patterns that provide context for agents using the skill.
- **`assets/`** -- Templates, configuration files, or other supporting materials.

## Writing Skill Scripts

Scripts in the `scripts/` directory implement the skill's logic. Follow these conventions:

### Async Functions

All skill functions should be async to integrate cleanly with the async agent runtime:

```python
# skills/data-analysis/scripts/analyze_data.py
"""Data analysis skill implementation."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

logger = logging.getLogger(__name__)


@dataclass
class AnalysisResult:
    """Result of a data analysis operation."""

    summary: str
    statistics: dict[str, float]
    recommendations: list[str]
    confidence: float


async def analyze_dataset(
    data: list[dict[str, Any]],
    *,
    analysis_type: str = "descriptive",
    include_recommendations: bool = True,
) -> AnalysisResult:
    """Analyze a dataset and return structured findings.

    Args:
        data: List of data records to analyze.
        analysis_type: Type of analysis ("descriptive", "comparative", "trend").
        include_recommendations: Whether to generate recommendations.

    Returns:
        AnalysisResult with summary, statistics, and recommendations.
    """
    logger.info(
        "Analyzing %d records (type=%s)", len(data), analysis_type
    )

    # Compute basic statistics
    numeric_fields = _extract_numeric_fields(data)
    stats = {}
    for field_name, values in numeric_fields.items():
        stats[f"{field_name}_mean"] = sum(values) / len(values) if values else 0.0
        stats[f"{field_name}_min"] = min(values) if values else 0.0
        stats[f"{field_name}_max"] = max(values) if values else 0.0

    summary = f"Analyzed {len(data)} records across {len(numeric_fields)} numeric fields."
    recommendations = []

    if include_recommendations:
        recommendations = _generate_recommendations(stats)

    return AnalysisResult(
        summary=summary,
        statistics=stats,
        recommendations=recommendations,
        confidence=0.85,
    )


def _extract_numeric_fields(data: list[dict[str, Any]]) -> dict[str, list[float]]:
    """Extract numeric fields from data records."""
    fields: dict[str, list[float]] = {}
    for record in data:
        for key, value in record.items():
            if isinstance(value, (int, float)):
                fields.setdefault(key, []).append(float(value))
    return fields


def _generate_recommendations(stats: dict[str, float]) -> list[str]:
    """Generate recommendations based on statistics."""
    recommendations = []
    for key, value in stats.items():
        if key.endswith("_mean") and value == 0.0:
            field = key.removesuffix("_mean")
            recommendations.append(f"Field '{field}' has all zero values -- verify data quality.")
    return recommendations
```

### Input Validation

Validate inputs against the schema declared in SKILL.md:

```python
async def analyze_dataset(
    data: list[dict[str, Any]],
    *,
    analysis_type: str = "descriptive",
) -> AnalysisResult:
    # Validate inputs match SKILL.md declarations
    if not data:
        raise ValueError("Data list cannot be empty")

    valid_types = {"descriptive", "comparative", "trend"}
    if analysis_type not in valid_types:
        raise ValueError(
            f"Invalid analysis_type '{analysis_type}'. Must be one of: {valid_types}"
        )

    # ... implementation
```

## Adding References

Reference files in the `references/` directory provide additional context that agents can consult when using the skill. These are typically Markdown files with patterns, examples, or domain knowledge.

Example reference file:

```markdown
<!-- skills/web-search/references/SEARCH_PATTERNS.md -->

# Web Search Patterns

## Effective Query Construction

- **Specific queries** produce better results than vague ones.
  - Bad: "AI frameworks"
  - Good: "comparison of LangGraph vs AutoGen for multi-agent workflows 2026"

- **Use quotes** for exact phrase matching: `"agentic AI" benchmarks`

- **Site-specific search**: `site:github.com langchain agent examples`

## Result Evaluation Checklist

1. Is the source authoritative? (official docs, peer-reviewed, major publications)
2. Is the content recent? (within the last 12 months for fast-moving fields)
3. Does the information align with at least one other source?
4. Are there any obvious biases or conflicts of interest?

## Common Search Workflows

### Fact Verification
1. Search for the specific claim
2. Find at least 2 independent sources
3. Check for contradicting sources
4. Assess overall confidence level

### Technology Comparison
1. Search for "[Tech A] vs [Tech B]"
2. Search for "[Tech A] review 2026"
3. Search for "[Tech B] review 2026"
4. Search for benchmarks or case studies
5. Synthesize findings
```

## Scaffolding a New Skill

Use the `make new-skill` command to generate a skill from a template:

```bash
make new-skill NAME=data-analysis
```

This creates:

```
skills/data-analysis/
├── SKILL.md          # Template SKILL.md with placeholder frontmatter
├── scripts/          # Empty scripts directory
└── references/       # Empty references directory
```

After scaffolding:

1. **Edit `SKILL.md`** -- Fill in the frontmatter fields (description, triggers, inputs, outputs) and write clear instructions.
2. **Add scripts** -- Implement the skill's logic in `scripts/`.
3. **Add references** -- Include any supporting documentation agents should consult.

## How Agents Discover Skills

Agents discover skills by matching user input against the `triggers` list in each skill's SKILL.md frontmatter. The discovery process works as follows:

1. An agent receives input (e.g., "search the web for recent LangGraph benchmarks").
2. The system scans all `skills/*/SKILL.md` files and parses their frontmatter.
3. Trigger phrases are matched against the input using substring matching.
4. Matching skills are loaded and their instructions are made available to the agent.

You can also load skills explicitly in code:

```python
import yaml
from pathlib import Path

def load_skill(skill_name: str) -> dict:
    """Load a skill definition by name.

    Args:
        skill_name: The skill directory name (e.g., 'web-search').

    Returns:
        Parsed SKILL.md frontmatter as a dictionary.
    """
    skill_path = Path("skills") / skill_name / "SKILL.md"
    content = skill_path.read_text()

    # Extract YAML frontmatter between --- markers
    parts = content.split("---", 2)
    if len(parts) >= 3:
        return yaml.safe_load(parts[1])
    return {}
```

## Best Practices

1. **Keep skills focused.** A skill should do one thing well. If your skill does multiple unrelated things, split it into separate skills.

2. **Write clear triggers.** Triggers should be natural phrases that users would actually say. Include variations (e.g., "search the web", "find information", "look up").

3. **Document thoroughly.** The Markdown body of SKILL.md is what agents read to understand how to use the skill. Write it as if explaining to a capable colleague.

4. **Declare all inputs and outputs.** The frontmatter schema serves as a contract. Agents and tooling rely on it for validation and integration.

5. **Include examples in references.** Concrete examples help agents apply the skill correctly. Put worked examples in `references/` files.

6. **Version your skills.** Use semantic versioning in the frontmatter. Bump the version when you change inputs, outputs, or behavior.

## Next Steps

- [Agent Development](agent-development.md) -- Learn how agents consume skills.
- [Workflow Patterns](workflow-patterns.md) -- See how skills integrate into multi-agent workflows.
- [Architecture](architecture.md) -- Understand the skills layer in the broader system.
