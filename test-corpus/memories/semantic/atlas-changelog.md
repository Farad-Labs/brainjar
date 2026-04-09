# Atlas Pipeline Changelog

This document tracks all significant changes to the Atlas data pipeline.

## [v2.3.1] - 2026-03-15

**Lead:** Elena Vasquez

- Fixed temporal decay calculation bug (off-by-one in age_days)
- Improved EXIF extraction reliability for JPEG files
- Updated ADR-005 to reflect final NATS migration decision

## [v2.3.0] - 2026-03-01

**Lead:** Marcus Webb

- Introduced temporal boost scoring (half-life: 90 days)
- NATS migration completed for ingestion pipeline
- Redis connection pool increased to 50 (post-incident fix)

## [v2.2.0] - 2026-02-05

**Lead:** Priya Patel

- Added filename-date extraction for episodic memory files
- ClickHouse schema v3 approved and deployed
- Test coverage reached 80%

## [v2.1.0] - 2026-01-14

**Lead:** James Liu

- NATS migration prototype delivered
- Introduced `StorageProvider` trait abstraction
- Security audit remediation: 8/10 items resolved

## [v2.0.0] - 2025-12-01

**Lead:** Sarah Chen

- Initial release of Atlas memory subsystem
- Cosine similarity search (no temporal component yet)
- Supports markdown, docx, pdf formats
