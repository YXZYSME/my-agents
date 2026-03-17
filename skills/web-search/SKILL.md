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

Provides web search capabilities through Tavily or Serper APIs. Use this skill when agents need to retrieve real-time information from the web.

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
