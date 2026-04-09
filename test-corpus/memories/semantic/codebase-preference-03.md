# Codebase Preferences -- March 22, 2026

---
date: 2026-03-22
author: Priya Patel
---

## Extracted Signal

As of **March 22, 2026**, the team strongly prefers:

1. `Result<T, E>` over panics -- zero `unwrap()` in production paths
2. Trait-based abstractions for storage backends
3. Integration tests over unit tests for database layers

Source: conversation with Priya Patel on 2026-03-22.

## Context

This aligns with the architecture decisions documented in architecture.md and the onboarding guidance.
