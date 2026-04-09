# Standup Notes

A running log of standup meeting notes. The date of each entry is in the section header.

---

## February 17, 2026 -- Standup

**Facilitator:** James Liu

- NATS migration: 95% complete, final cutover scheduled for 2026-03-01
- Redis stable since the 2026-03-10 hotfix (PR #847)
- ClickHouse schema approved on 2026-02-05; indexing in progress
- Test coverage: 78% (target 85% by end of Q1)

Blocked: none

---

## February 10, 2026 -- Standup

**Facilitator:** Sarah Chen

- ClickHouse schema review extended again (originally due 2026-01-06)
- NATS load test passed at 45K events/sec (short of 50K target)
- Temporal scoring prototype merged into main

---

## February 03, 2026 -- Standup

**Facilitator:** Marcus Webb

- Security audit remediation: 6/10 items complete
- ADR-005 (temporal scoring) signed off
- Redis pool_size fix confirmed stable (no OOM events since 2026-01-06)
