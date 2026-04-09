# Search Relevance Feedback -- December 01, 2025

---
date: 2025-12-01
author: Sarah Chen
---

## Feedback Captured

On **December 01, 2025**, Sarah Chen noted that search results for "Redis connection pooling" were returning too many unrelated caching docs.

### Expected Results
- synonym-concepts.md (Redis caching layer)
- incident-report.md (Redis OOM event on 2026-03-10)

### Actual Results
- Hidden-connections.md ranked #1 (irrelevant compliance doc)
- Correct results ranked #4 and #7

## Action

Boost filename token matches. Consider date-decay weighting.
