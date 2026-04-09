# Codebase Preferences -- January 28, 2026

---
date: 2026-01-28
author: Marcus Webb
---

## Extracted Signal

As of **January 28, 2026**, the team strongly prefers:

1. `Result<T, E>` over panics -- zero `unwrap()` in production paths
2. Trait-based abstractions for storage backends
3. Integration tests over unit tests for database layers

Source: conversation with Marcus Webb on 2026-01-28.

## Context

This aligns with the architecture decisions documented in architecture.md and the onboarding guidance.
