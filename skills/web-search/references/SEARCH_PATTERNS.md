# Search Patterns Reference

## Common Query Patterns

### Factual Lookup
Use direct, specific queries for factual information:
```
"Python 3.12 release date"
"LangGraph latest version"
```

### Comparative Research
Frame queries to get comparison results:
```
"LangGraph vs AutoGen vs CrewAI comparison 2026"
"best AI agent frameworks for production"
```

### Documentation Search
Target official docs with site-specific hints:
```
"LangGraph StateGraph documentation"
"AutoGen AG2 migration guide"
```

### Error Resolution
Include error messages and context:
```
"LangGraph 'NodeNotFound' error StateGraph"
"AutoGen GroupChat termination condition"
```

## Result Processing

1. **Deduplication**: Remove results with identical URLs
2. **Relevance Scoring**: Filter results below a score threshold (0.5 for Tavily)
3. **Content Extraction**: Use snippet for quick answers, fetch full page for deep research
4. **Source Attribution**: Always track and cite source URLs
