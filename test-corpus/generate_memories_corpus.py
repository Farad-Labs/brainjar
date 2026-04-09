#!/usr/bin/env python3
"""
Generate a memories/ test corpus under test-corpus/ with date-rich files
across markdown, docx, pdf, and image formats.

The corpus models a real project's memory system:
  memories/semantic/   - extracted signals from conversations
  memories/episodic/   - daily memory captures
  memories/consolidated/ - deduplicated, refined, sorted

Files are distributed across four date-extraction difficulty tiers:
  Tier 1 (easy,   ~30%) - date in filename AND content/metadata
  Tier 2 (medium, ~40%) - date in content/metadata only, generic filename
  Tier 3 (hard,   ~20%) - date only in image pixels or requires inference
  Tier 4 (none,   ~10%) - no date signal at all (canonical_date: null)
"""

import datetime
import json
import os
import subprocess
from pathlib import Path

from docx import Document
from fpdf import FPDF

BASE = Path(__file__).parent / "memories"

# macOS system font — used by ImageMagick for annotated images
FONT = "/System/Library/Fonts/Supplemental/Courier New Bold.ttf"

# ---------------------------------------------------------------------------
# Date palette — spread across a realistic range
# ---------------------------------------------------------------------------
DATES = [
    datetime.date(2025, 11, 3),
    datetime.date(2025, 11, 18),
    datetime.date(2025, 12, 1),
    datetime.date(2025, 12, 15),
    datetime.date(2025, 12, 22),
    datetime.date(2026, 1, 6),
    datetime.date(2026, 1, 14),
    datetime.date(2026, 1, 28),
    datetime.date(2026, 2, 5),
    datetime.date(2026, 2, 17),
    datetime.date(2026, 3, 1),
    datetime.date(2026, 3, 10),
    datetime.date(2026, 3, 15),
    datetime.date(2026, 3, 22),
    datetime.date(2026, 3, 28),
]

PEOPLE = [
    "Sarah Chen", "Marcus Webb", "Priya Patel", "James Liu",
    "Diana Ross", "Elena Vasquez", "Alex Novak",
]

# Collect entries for canonical_dates.json
ENTRIES = []


def ensure_dirs():
    for sub in ["semantic", "episodic", "consolidated"]:
        (BASE / sub).mkdir(parents=True, exist_ok=True)


def fmt(template: str, date: datetime.date, person: str) -> str:
    prev_date = date - datetime.timedelta(days=7)
    next_date = date + datetime.timedelta(days=7)
    return template.format(
        date=date.strftime("%Y-%m-%d"),
        date_iso=date.isoformat(),
        date_long=date.strftime("%B %d, %Y"),
        prev_date=prev_date.isoformat(),
        next_date=next_date.isoformat(),
        person=person,
    )


# ===================================================================
# TIER 1 — Filename date (easy extraction)
# Files where the date appears in the filename AND in content/metadata
# ===================================================================

def write_tier1_markdown():
    """Tier 1: date-prefixed episodic standup notes."""
    specs = [
        {
            "dates": [DATES[0], DATES[3], DATES[6], DATES[9], DATES[12]],
            "filename_tmpl": "{date}_daily-standup.md",
            "title_tmpl": "Daily Standup -- {date_long}",
            "body_tmpl": (
                "**Date:** {date_iso}\n"
                "**Facilitator:** {person}\n\n"
                "## Summary\n\n"
                "- {person} is working on the NATS migration prototype\n"
                "- Blocked on ClickHouse schema approval (waiting since {prev_date})\n"
                "- PR #847 merged -- Redis OOM fix from the March 10 incident\n\n"
                "## Action Items\n\n"
                "- [ ] {person}: Update ADR-003 by {next_date}\n"
                "- [ ] Review security findings from Alex Novak by end of week\n"
            ),
        },
        {
            "dates": [DATES[1], DATES[4], DATES[7], DATES[10], DATES[13]],
            "filename_tmpl": "{date}_session-log.md",
            "title_tmpl": "Session Log -- {date_long}",
            "body_tmpl": (
                "**Session date:** {date_iso}\n"
                "**Duration:** 45 minutes\n\n"
                "## Topics Discussed\n\n"
                "1. Refactoring the embedding pipeline -- {person} wants to split "
                "the monolithic `process_document()` into smaller stages\n"
                "2. Reviewed test coverage: currently at 72%, target 85%\n"
                "3. Discussed temporal weighting for search results\n\n"
                "## Decisions\n\n"
                "- Use cosine similarity with a time-decay factor "
                "(half-life: 90 days from {date_iso})\n"
                "- Prioritize filename-date extraction in the next sprint\n\n"
                "## Follow-up\n\n"
                "- Schedule deep-dive on scoring algorithm for {next_date}\n"
            ),
        },
    ]

    for spec in specs:
        for i, d in enumerate(spec["dates"]):
            person = PEOPLE[i % len(PEOPLE)]
            fname = fmt(spec["filename_tmpl"], d, person)
            title = fmt(spec["title_tmpl"], d, person)
            body = fmt(spec["body_tmpl"], d, person)
            path = BASE / "episodic" / fname
            path.write_text(f"# {title}\n\n{body}")
            print(f"  [md/t1] {path.relative_to(BASE.parent)}")
            ENTRIES.append({
                "path": f"memories/episodic/{fname}",
                "canonical_date": d.isoformat(),
                "format": "markdown",
                "date_signals": ["filename", "content_header", "content_body"],
                "extraction_difficulty": "easy",
            })


def write_tier1_docx():
    """Tier 1: date-prefixed incident debrief docx files."""
    dates = [DATES[1], DATES[5], DATES[9], DATES[13]]
    for i, d in enumerate(dates):
        person = PEOPLE[(i + 2) % len(PEOPLE)]
        fname = f"{d.isoformat()}_incident-debrief.docx"
        title = f"Incident Debrief -- {d.strftime('%B %d, %Y')}"

        doc = Document()
        doc.core_properties.created = datetime.datetime(d.year, d.month, d.day, 10, 0, 0)
        doc.core_properties.modified = datetime.datetime(d.year, d.month, d.day, 16, 30, 0)
        doc.core_properties.author = person
        doc.core_properties.title = title
        doc.core_properties.subject = f"Memory entry for {d.isoformat()}"

        doc.add_heading(title, level=1)
        prev = (d - datetime.timedelta(days=7)).isoformat()
        nxt = (d + datetime.timedelta(days=7)).isoformat()
        for para in [
            f"Incident Date: {d.isoformat()}",
            f"Severity: P2",
            f"Lead: {person}",
            "",
            f"On {d.strftime('%B %d, %Y')}, we experienced elevated error rates in the "
            "ingestion pipeline. The issue was traced to a misconfigured connection pool "
            "that was set too low for the current throughput (50K events/sec).",
            "",
            "Timeline:",
            f"* {d.isoformat()} 09:15 UTC -- Alerts fired for error rate > 5%",
            f"* {d.isoformat()} 09:22 UTC -- {person} acknowledged and began investigation",
            f"* {d.isoformat()} 09:45 UTC -- Root cause identified: pool_size=10 vs required 50",
            f"* {d.isoformat()} 10:00 UTC -- Fix deployed, error rate normalized",
            "",
            f"Follow-up scheduled for {nxt}.",
        ]:
            doc.add_paragraph(para)

        path = BASE / "episodic" / fname
        doc.save(str(path))
        print(f"  [docx/t1] {path.relative_to(BASE.parent)}")
        ENTRIES.append({
            "path": f"memories/episodic/{fname}",
            "canonical_date": d.isoformat(),
            "format": "docx",
            "date_signals": [
                "filename", "content_header", "content_body",
                "metadata_created", "metadata_modified", "metadata_author", "metadata_subject",
            ],
            "extraction_difficulty": "easy",
        })


def write_tier1_pdf():
    """Tier 1: date-prefixed search quality report PDFs."""
    dates = [DATES[2], DATES[5], DATES[8], DATES[11], DATES[14]]
    for i, d in enumerate(dates):
        person = PEOPLE[(i + 1) % len(PEOPLE)]
        fname = f"{d.isoformat()}_search-quality-report.pdf"
        title = f"Search Quality Report -- {d.strftime('%B %d, %Y')}"

        def safe(s):
            return s.replace("\u2014", "--").replace("\u2013", "-").replace("\u2022", "*")

        pdf = FPDF()
        pdf.add_page()
        pdf.set_title(safe(title))
        pdf.set_author(person)
        pdf.set_subject(f"Memory entry for {d.isoformat()}")
        pdf.set_creation_date(datetime.datetime(d.year, d.month, d.day, 12, 0, 0))

        pdf.set_font("Helvetica", "B", 16)
        pdf.cell(0, 12, safe(title), new_x="LMARGIN", new_y="NEXT")
        pdf.ln(4)
        pdf.set_font("Helvetica", "", 11)

        nxt = (d + datetime.timedelta(days=7)).isoformat()
        for line in [
            f"Report Date: {d.isoformat()}",
            f"Generated by: {person}",
            "",
            "Query: 'Redis connection issues'",
            "Expected top result: incident-report.md (2026-03-10)",
            "Actual top result: hidden-connections.md (irrelevant)",
            "",
            "Query: 'deployment checklist'",
            "Expected: onboarding.md",
            "Actual: roadmap.md (partial match only)",
            "",
            "Mean Reciprocal Rank: 0.42",
            "Target MRR: 0.75",
            "",
            "Temporal boost would improve MRR to estimated 0.68",
            "Filename token matching would add further improvement.",
            "",
            f"Next measurement scheduled: {nxt}",
        ]:
            pdf.cell(0, 7, safe(line), new_x="LMARGIN", new_y="NEXT")

        path = BASE / "episodic" / fname
        pdf.output(str(path))
        print(f"  [pdf/t1] {path.relative_to(BASE.parent)}")
        ENTRIES.append({
            "path": f"memories/episodic/{fname}",
            "canonical_date": d.isoformat(),
            "format": "pdf",
            "date_signals": [
                "filename", "content_text",
                "metadata_created", "metadata_author", "metadata_subject",
            ],
            "extraction_difficulty": "easy",
        })


def write_tier1_jpeg(has_exiftool: bool):
    """Tier 1: date-prefixed JPEG images with EXIF and watermark."""
    specs = [
        {
            "dates": [DATES[0], DATES[5], DATES[10]],
            "dir": "episodic",
            "filename_tmpl": "{date}_architecture-diagram.jpg",
            "label_tmpl": "Architecture Diagram\nCaptured {date_long}",
            "bg": "#0a3d62",
            "fg": "#f8c291",
        },
    ]
    for spec in specs:
        for i, d in enumerate(spec["dates"]):
            person = PEOPLE[(i + 3) % len(PEOPLE)]
            fname = fmt(spec["filename_tmpl"], d, person)
            label = fmt(spec["label_tmpl"], d, person)
            path = BASE / spec["dir"] / fname
            exif_date = d.strftime("%Y:%m:%d 12:00:00")

            subprocess.run(
                [
                    "magick",
                    "-size", "800x600",
                    f"xc:{spec['bg']}",
                    "-gravity", "Center",
                    "-fill", spec["fg"],
                    "-font", FONT,
                    "-pointsize", "36",
                    "-annotate", "+0+0", label,
                    "-gravity", "SouthEast",
                    "-pointsize", "14",
                    "-annotate", "+10+10", d.isoformat(),
                    str(path),
                ],
                check=True, capture_output=True,
            )
            if has_exiftool:
                subprocess.run(
                    [
                        "exiftool", "-overwrite_original",
                        f"-DateTimeOriginal={exif_date}",
                        f"-CreateDate={exif_date}",
                        f"-ModifyDate={exif_date}",
                        f"-ImageDescription={label}",
                        f"-Artist={person}",
                        str(path),
                    ],
                    check=True, capture_output=True,
                )
            print(f"  [jpg/t1] {path.relative_to(BASE.parent)}")
            signals = ["filename", "exif_DateTimeOriginal", "exif_CreateDate",
                       "exif_ModifyDate", "exif_Artist", "embedded_text_watermark"]
            if not has_exiftool:
                signals = ["filename", "embedded_text_watermark"]
            ENTRIES.append({
                "path": f"memories/{spec['dir']}/{fname}",
                "canonical_date": d.isoformat(),
                "format": "jpeg",
                "date_signals": signals,
                "extraction_difficulty": "easy",
            })


# ===================================================================
# TIER 2 — Content/metadata date only (medium extraction)
# Generic filenames, date embedded in content or metadata
# ===================================================================

def write_tier2_markdown():
    """Tier 2: generic-named markdown files with date in frontmatter/header."""
    # semantic/ files
    semantic_specs = [
        {
            "filename": "user-intent-patterns.md",
            "dates": [DATES[0], DATES[6], DATES[12]],
            "title_tmpl": "User Intent Patterns -- {date_long}",
            "body_tmpl": (
                "---\ndate: {date_iso}\nauthor: {person}\n---\n\n"
                "## Observed Patterns\n\n"
                "During the session on **{date_long}**, {person} demonstrated a preference for "
                "incremental refactoring over wholesale rewrites. Key signals:\n\n"
                "- Repeatedly asked for *small, testable changes*\n"
                "- Rejected a proposed bulk migration in favor of a phased approach\n"
                "- Referenced the Atlas incident on 2026-03-10 as justification\n\n"
                "## Confidence\n\n"
                "High -- confirmed across 3 separate exchanges in the same session.\n\n"
                "## Related\n\n"
                "- See episodic entry for {date_iso}\n"
                "- Cross-references: incident-report.md, sprint-retro.md\n"
            ),
        },
        {
            "filename": "codebase-preference.md",
            "dates": [DATES[1], DATES[7], DATES[13]],
            "title_tmpl": "Codebase Preferences -- {date_long}",
            "body_tmpl": (
                "---\ndate: {date_iso}\nauthor: {person}\n---\n\n"
                "## Extracted Signal\n\n"
                "As of **{date_long}**, the team strongly prefers:\n\n"
                "1. `Result<T, E>` over panics -- zero `unwrap()` in production paths\n"
                "2. Trait-based abstractions for storage backends\n"
                "3. Integration tests over unit tests for database layers\n\n"
                "Source: conversation with {person} on {date_iso}.\n\n"
                "## Context\n\n"
                "This aligns with the architecture decisions documented in architecture.md "
                "and the onboarding guidance.\n"
            ),
        },
        {
            "filename": "search-relevance-feedback.md",
            "dates": [DATES[2], DATES[8], DATES[14]],
            "title_tmpl": "Search Relevance Feedback -- {date_long}",
            "body_tmpl": (
                "---\ndate: {date_iso}\nauthor: {person}\n---\n\n"
                "## Feedback Captured\n\n"
                "On **{date_long}**, {person} noted that search results for "
                "\"Redis connection pooling\" were returning too many unrelated caching docs.\n\n"
                "### Expected Results\n"
                "- synonym-concepts.md (Redis caching layer)\n"
                "- incident-report.md (Redis OOM event on 2026-03-10)\n\n"
                "### Actual Results\n"
                "- Hidden-connections.md ranked #1 (irrelevant compliance doc)\n"
                "- Correct results ranked #4 and #7\n\n"
                "## Action\n\n"
                "Boost filename token matches. Consider date-decay weighting.\n"
            ),
        },
        {
            "filename": "domain-terminology.md",
            "dates": [DATES[3], DATES[11]],
            "title_tmpl": "Domain Terminology Snapshot -- {date_long}",
            "body_tmpl": (
                "---\ndate: {date_iso}\nauthor: {person}\n---\n\n"
                "## Terms Learned\n\n"
                "Session date: **{date_long}**\n\n"
                "| Term | Meaning | First seen |\n"
                "|------|---------|------------|\n"
                "| AtlasQL | Domain-specific query language for the pipeline | 2025-11-03 |\n"
                "| Helix | Compliance governance framework | 2025-12-18 |\n"
                "| NATS migration | Move from Kafka to NATS for ingestion | 2026-01-14 |\n"
                "| Nyquist validation | Phase verification methodology | {date_iso} |\n\n"
                "Captured by: {person}\n"
            ),
        },
    ]

    for spec in semantic_specs:
        for i, d in enumerate(spec["dates"]):
            person = PEOPLE[i % len(PEOPLE)]
            # Insert date into filename to avoid collision (but not in date format)
            stem = Path(spec["filename"]).stem
            suffix = Path(spec["filename"]).suffix
            # Use an index suffix to differentiate multiple entries of same template
            fname = f"{stem}-{i+1:02d}{suffix}"
            title = fmt(spec["title_tmpl"], d, person)
            body = fmt(spec["body_tmpl"], d, person)
            path = BASE / "semantic" / fname
            path.write_text(f"# {title}\n\n{body}")
            print(f"  [md/t2] {path.relative_to(BASE.parent)}")
            ENTRIES.append({
                "path": f"memories/semantic/{fname}",
                "canonical_date": d.isoformat(),
                "format": "markdown",
                "date_signals": ["content_header", "content_body"],
                "extraction_difficulty": "medium",
            })

    # episodic/ debug-session files with generic names
    debug_dates = [DATES[0], DATES[5], DATES[10]]
    for i, d in enumerate(debug_dates):
        person = PEOPLE[(i + 1) % len(PEOPLE)]
        fname = f"debug-session-{i+1:02d}.md"
        title = fmt("Debug Session Notes -- {date_long}", d, person)
        body = fmt(
            "**Date:** {date_iso}\n"
            "**Participants:** {person}, Sarah Chen\n\n"
            "## Issue\n\n"
            "Search ranking returned stale documents above recent ones. "
            "A query for \"deployment checklist\" on {date_iso} surfaced a doc "
            "from 2025-11-03 over one from {prev_date}.\n\n"
            "## Root Cause\n\n"
            "No temporal signal in the scoring function. Pure cosine similarity "
            "treats all documents equally regardless of age.\n\n"
            "## Proposed Fix\n\n"
            "```\n"
            "score_final = score_semantic * (1.0 + temporal_boost(doc_date, query_date))\n"
            "```\n\n"
            "Target implementation: {next_date}\n",
            d, person,
        )
        path = BASE / "episodic" / fname
        path.write_text(f"# {title}\n\n{body}")
        print(f"  [md/t2] {path.relative_to(BASE.parent)}")
        ENTRIES.append({
            "path": f"memories/episodic/{fname}",
            "canonical_date": d.isoformat(),
            "format": "markdown",
            "date_signals": ["content_header", "content_body"],
            "extraction_difficulty": "medium",
        })

    # consolidated/ generic weekly summaries
    weekly_dates = [DATES[2], DATES[7], DATES[12]]
    for i, d in enumerate(weekly_dates):
        person = PEOPLE[(i + 2) % len(PEOPLE)]
        fname = f"weekly-summary-{i+1:02d}.md"
        title = fmt("Weekly Consolidation -- Week of {date_long}", d, person)
        body = fmt(
            "---\ndate: {date_iso}\nperiod_end: {next_date}\n---\n\n"
            "**Period:** {date_iso} to {next_date}\n"
            "**Source entries:** 7 episodic, 3 semantic\n\n"
            "## Key Insights (Deduplicated)\n\n"
            "1. **Temporal scoring** is the top priority -- mentioned in 4/7 daily entries\n"
            "2. **Redis stability** confirmed after the 2026-03-10 fix (PR #847)\n"
            "3. **ClickHouse schema** still pending approval (blocked since {prev_date})\n\n"
            "## Extracted Preferences\n\n"
            "- {person} prefers incremental changes (confirmed {date_iso})\n"
            "- Team consensus: integration tests > unit tests for DB layers\n\n"
            "## Stale Entries Removed\n\n"
            "- Duplicate standup notes from {prev_date} (identical content)\n"
            "- Superseded terminology entry (AtlasQL definition updated)\n",
            d, person,
        )
        path = BASE / "consolidated" / fname
        path.write_text(f"# {title}\n\n{body}")
        print(f"  [md/t2] {path.relative_to(BASE.parent)}")
        ENTRIES.append({
            "path": f"memories/consolidated/{fname}",
            "canonical_date": d.isoformat(),
            "format": "markdown",
            "date_signals": ["content_header", "content_body"],
            "extraction_difficulty": "medium",
        })


def write_tier2_docx():
    """Tier 2: generic-named docx files with date in content and metadata."""
    specs = [
        {
            "dir": "semantic",
            "filenames": ["architecture-preferences.docx", "architecture-preferences-b.docx"],
            "dates": [DATES[2], DATES[9]],
            "title_tmpl": "Architecture Preferences -- {date_long}",
            "paragraphs_tmpl": [
                "Document Date: {date_iso}",
                "Author: {person}",
                "",
                "The team has converged on a layered architecture with clear boundaries "
                "between ingestion, transformation, and storage. As discussed on {date_long}, "
                "the preference is for trait-based abstractions over concrete implementations.",
                "",
                "Key decisions recorded on {date_iso}:",
                "* Storage backend must implement the StorageProvider trait",
                "* All queries go through AtlasQL -- no raw SQL in application code",
                "* Monitoring via OpenTelemetry (decided {prev_date})",
            ],
        },
        {
            "dir": "episodic",
            "filenames": ["incident-debrief.docx", "incident-debrief-b.docx"],
            "dates": [DATES[4], DATES[11]],
            "title_tmpl": "Incident Debrief -- {date_long}",
            "paragraphs_tmpl": [
                "Incident Date: {date_iso}",
                "Severity: P2",
                "Lead: {person}",
                "",
                "On {date_long}, we experienced elevated error rates in the ingestion pipeline. "
                "The issue was traced to a misconfigured connection pool.",
                "",
                "Timeline:",
                "* {date_iso} 09:15 UTC -- Alerts fired for error rate > 5%",
                "* {date_iso} 09:45 UTC -- Root cause identified",
                "* {date_iso} 10:00 UTC -- Fix deployed, error rate normalized",
                "",
                "Follow-up scheduled for {next_date}.",
            ],
        },
        {
            "dir": "consolidated",
            "filenames": ["project-health.docx", "project-health-b.docx"],
            "dates": [DATES[1], DATES[8]],
            "title_tmpl": "Project Health Summary -- {date_long}",
            "paragraphs_tmpl": [
                "Reporting Period: {prev_date} to {date_iso}",
                "Prepared by: {person}",
                "",
                "Overall Status: GREEN",
                "",
                "Test coverage improved from 72% to 76% since {prev_date}. "
                "The NATS migration prototype was delivered on schedule. "
                "ClickHouse schema review is still pending (originally due {prev_date}).",
                "",
                "Risks:",
                "* Schema approval delay may impact Q2 2026 timeline",
                "* Security remediation from March 20 audit has 2 items remaining",
                "",
                "Next review: {next_date}",
            ],
        },
    ]

    for spec in specs:
        for j, (fname, d) in enumerate(zip(spec["filenames"], spec["dates"])):
            person = PEOPLE[(j + 3) % len(PEOPLE)]
            title = fmt(spec["title_tmpl"], d, person)

            doc = Document()
            doc.core_properties.created = datetime.datetime(d.year, d.month, d.day, 10, 0, 0)
            doc.core_properties.modified = datetime.datetime(d.year, d.month, d.day, 16, 30, 0)
            doc.core_properties.author = person
            doc.core_properties.title = title
            doc.core_properties.subject = f"Memory entry for {d.isoformat()}"

            doc.add_heading(title, level=1)
            for para in spec["paragraphs_tmpl"]:
                doc.add_paragraph(fmt(para, d, person))

            path = BASE / spec["dir"] / fname
            doc.save(str(path))
            print(f"  [docx/t2] {path.relative_to(BASE.parent)}")
            ENTRIES.append({
                "path": f"memories/{spec['dir']}/{fname}",
                "canonical_date": d.isoformat(),
                "format": "docx",
                "date_signals": [
                    "content_header", "content_body",
                    "metadata_created", "metadata_modified",
                    "metadata_author", "metadata_subject",
                ],
                "extraction_difficulty": "medium",
            })


def write_tier2_pdf():
    """Tier 2: generic-named PDFs with date in content and metadata."""
    specs = [
        {
            "dir": "semantic",
            "filenames": ["scoring-analysis.pdf", "scoring-analysis-b.pdf"],
            "dates": [DATES[3], DATES[10]],
            "title_tmpl": "Scoring Algorithm Analysis -- {date_long}",
            "lines_tmpl": [
                "Analysis Date: {date_iso}",
                "Analyst: {person}",
                "",
                "The current scoring function uses pure cosine similarity",
                "with no temporal component. Documents from {prev_date} and",
                "2025-11-03 receive identical ranking weight despite the",
                "90-day age difference.",
                "",
                "Proposed weighted score formula:",
                "  score = semantic_score * (1 + temporal_boost)",
                "  temporal_boost = exp(-age_days / half_life)",
                "",
                "With half_life=90 days from {date_iso}:",
                "  - 7-day-old doc: boost = 0.925",
                "  - 90-day-old doc: boost = 0.500",
                "",
                "Recommendation: implement before {next_date}.",
            ],
        },
        {
            "dir": "consolidated",
            "filenames": ["consolidated-metrics.pdf", "consolidated-metrics-b.pdf"],
            "dates": [DATES[5], DATES[12]],
            "title_tmpl": "Consolidated Metrics -- {date_long}",
            "lines_tmpl": [
                "Period: {prev_date} to {date_iso}",
                "Compiled by: {person}",
                "",
                "Search Quality Metrics:",
                "  MRR: 0.42 -> 0.58 (improving)",
                "  P@5: 0.60 -> 0.72",
                "  Temporal relevance score: 0.35 (target: 0.70)",
                "",
                "Memory System Metrics:",
                "  Semantic entries: 16",
                "  Episodic entries: 15",
                "  Consolidated entries: 6",
                "  Dedup ratio: 23% (7 duplicates removed)",
                "",
                "Infrastructure:",
                "  Last full reindex: {prev_date}",
            ],
        },
        {
            "dir": "semantic",
            "filenames": ["search-quality-report.pdf"],
            "dates": [DATES[7]],
            "title_tmpl": "Search Quality Report -- {date_long}",
            "lines_tmpl": [
                "Report Date: {date_iso}",
                "Generated by: {person}",
                "",
                "Query: 'Redis connection issues'",
                "Expected top result: incident-report.md (2026-03-10)",
                "Actual top result: hidden-connections.md (irrelevant)",
                "",
                "Mean Reciprocal Rank: 0.42",
                "Target MRR: 0.75",
                "",
                "Temporal boost would improve MRR to estimated 0.68",
                "",
                "Next measurement scheduled: {next_date}",
            ],
        },
    ]

    def safe(s):
        return s.replace("\u2014", "--").replace("\u2013", "-").replace("\u2022", "*")

    for spec in specs:
        for j, (fname, d) in enumerate(zip(spec["filenames"], spec["dates"])):
            person = PEOPLE[(j + 4) % len(PEOPLE)]
            title = fmt(spec["title_tmpl"], d, person)

            pdf = FPDF()
            pdf.add_page()
            pdf.set_title(safe(title))
            pdf.set_author(person)
            pdf.set_subject(f"Memory entry for {d.isoformat()}")
            pdf.set_creation_date(datetime.datetime(d.year, d.month, d.day, 12, 0, 0))

            pdf.set_font("Helvetica", "B", 16)
            pdf.cell(0, 12, safe(title), new_x="LMARGIN", new_y="NEXT")
            pdf.ln(4)
            pdf.set_font("Helvetica", "", 11)
            for line in spec["lines_tmpl"]:
                pdf.cell(0, 7, safe(fmt(line, d, person)), new_x="LMARGIN", new_y="NEXT")

            path = BASE / spec["dir"] / fname
            pdf.output(str(path))
            print(f"  [pdf/t2] {path.relative_to(BASE.parent)}")
            ENTRIES.append({
                "path": f"memories/{spec['dir']}/{fname}",
                "canonical_date": d.isoformat(),
                "format": "pdf",
                "date_signals": [
                    "content_text",
                    "metadata_created", "metadata_author", "metadata_subject",
                ],
                "extraction_difficulty": "medium",
            })


def write_tier2_jpeg(has_exiftool: bool):
    """Tier 2: generic-named JPEGs with date in EXIF only (no filename date, no watermark text)."""
    specs = [
        {
            "dir": "semantic",
            "filenames": ["whiteboard-capture.jpg", "whiteboard-capture-b.jpg"],
            "dates": [DATES[2], DATES[8]],
            "label_tmpl": "Whiteboard: Scoring Algorithm",
            "bg": "#2d3436",
            "fg": "#dfe6e9",
        },
        {
            "dir": "episodic",
            "filenames": ["team-meeting-photo.jpg", "team-meeting-photo-b.jpg"],
            "dates": [DATES[4], DATES[11]],
            "label_tmpl": "Team Meeting -- Atlas Project",
            "bg": "#6a0572",
            "fg": "#f0e5cf",
        },
        {
            "dir": "consolidated",
            "filenames": ["metrics-dashboard.jpg", "metrics-dashboard-b.jpg"],
            "dates": [DATES[6], DATES[13]],
            "label_tmpl": "Metrics Dashboard -- Weekly View",
            "bg": "#1e3799",
            "fg": "#f5f6fa",
        },
    ]

    for spec in specs:
        for j, (fname, d) in enumerate(zip(spec["filenames"], spec["dates"])):
            person = PEOPLE[(j + 5) % len(PEOPLE)]
            label = spec["label_tmpl"]
            path = BASE / spec["dir"] / fname
            exif_date = d.strftime("%Y:%m:%d 12:00:00")

            # Create image WITHOUT date watermark text in pixels
            subprocess.run(
                [
                    "magick",
                    "-size", "800x600",
                    f"xc:{spec['bg']}",
                    "-gravity", "Center",
                    "-fill", spec["fg"],
                    "-font", FONT,
                    "-pointsize", "36",
                    "-annotate", "+0+0", label,
                    str(path),
                ],
                check=True, capture_output=True,
            )

            signals = []
            if has_exiftool:
                subprocess.run(
                    [
                        "exiftool", "-overwrite_original",
                        f"-DateTimeOriginal={exif_date}",
                        f"-CreateDate={exif_date}",
                        f"-ModifyDate={exif_date}",
                        f"-ImageDescription={label}",
                        f"-Artist={person}",
                        str(path),
                    ],
                    check=True, capture_output=True,
                )
                signals = ["exif_DateTimeOriginal", "exif_CreateDate",
                           "exif_ModifyDate", "exif_Artist"]
            else:
                print(f"    (no exiftool -- EXIF dates not set for {fname})")

            print(f"  [jpg/t2] {path.relative_to(BASE.parent)}")
            ENTRIES.append({
                "path": f"memories/{spec['dir']}/{fname}",
                "canonical_date": d.isoformat(),
                "format": "jpeg",
                "date_signals": signals if signals else ["exif_DateTimeOriginal", "exif_CreateDate"],
                "extraction_difficulty": "medium",
            })


# ===================================================================
# TIER 3 — Hard extraction
# Date only in image pixels, OCR-required scanned PDF, ambiguous multi-date,
# or metadata/content date mismatch
# ===================================================================

def write_tier3_watermark_jpeg(has_exiftool: bool):
    """
    Tier 3: JPEG with date ONLY visible as rendered text in image pixels.
    No EXIF date, no filename date.
    """
    specs = [
        {
            "dir": "episodic",
            "filename": "whiteboard-session-capture.jpg",
            "date": DATES[7],   # 2026-01-28
            "label": "Whiteboard Session\nAtlas Pipeline Review",
            "watermark": "2026-01-28",
            "bg": "#1a1a2e",
            "fg": "#e0e0e0",
        },
        {
            "dir": "consolidated",
            "filename": "sprint-board-photo.jpg",
            "date": DATES[11],  # 2026-03-10
            "label": "Sprint Board\nAtlas Q1 Review",
            "watermark": "2026-03-10",
            "bg": "#16213e",
            "fg": "#e0e0e0",
        },
    ]

    for spec in specs:
        d = spec["date"]
        path = BASE / spec["dir"] / spec["filename"]

        # Render date as visible text watermark in image pixels ONLY
        # No EXIF tags set
        subprocess.run(
            [
                "magick",
                "-size", "800x600",
                f"xc:{spec['bg']}",
                "-gravity", "Center",
                "-fill", spec["fg"],
                "-font", FONT,
                "-pointsize", "36",
                "-annotate", "+0-60", spec["label"],
                # Date rendered as small watermark text at bottom-left
                "-gravity", "SouthWest",
                "-pointsize", "18",
                "-fill", "#888888",
                "-annotate", "+20+20", spec["watermark"],
                str(path),
            ],
            check=True, capture_output=True,
        )

        # Explicitly strip any EXIF that might have been auto-added
        if has_exiftool:
            subprocess.run(
                [
                    "exiftool", "-overwrite_original",
                    "-all=",   # strip all metadata
                    str(path),
                ],
                check=True, capture_output=True,
            )

        print(f"  [jpg/t3-watermark] {path.relative_to(BASE.parent)}")
        ENTRIES.append({
            "path": f"memories/{spec['dir']}/{spec['filename']}",
            "canonical_date": d.isoformat(),
            "format": "jpeg",
            "date_signals": ["embedded_text_watermark"],
            "extraction_difficulty": "hard",
        })


def write_tier3_scanned_pdf():
    """
    Tier 3: Scanned PDF (image-only, no text layer) -- requires OCR.
    Generic filename, no date in filename.
    """
    d = DATES[6]  # 2026-01-14
    person = "Priya Patel"
    fname = "scanned-meeting-notes.pdf"
    title = f"Scanned Meeting Notes -- {d.strftime('%B %d, %Y')}"

    lines = [
        title,
        "",
        f"Date: {d.isoformat()}",
        f"Scanned by: {person}",
        "",
        "Attendees: Sarah Chen, Marcus Webb, Priya Patel, James Liu",
        "",
        "Agenda:",
        "1. Review NATS migration timeline (target: May 2026)",
        "2. ClickHouse schema approval -- blocked since 2026-01-06",
        "3. Search ranking improvements -- temporal weighting proposal",
        "",
        "Decisions:",
        "- Approved temporal decay with 90-day half-life",
        "- NATS prototype deadline extended to 2026-02-05",
        f"- Next review scheduled for {(d + datetime.timedelta(days=14)).isoformat()}",
        "",
        "Action items:",
        "- Marcus: draft ADR for scoring algorithm by 2026-01-21",
        "- Priya: benchmark embedding latency on new hardware",
        "- James: update client-notes.md with Meridian Q1 status",
    ]

    text_block = "\n".join(lines)
    img_path = str(BASE / "episodic" / "scanned_tmp.png")
    subprocess.run(
        [
            "magick",
            "-size", "800x1000",
            "xc:white",
            "-gravity", "NorthWest",
            "-fill", "black",
            "-font", FONT,
            "-pointsize", "18",
            "-annotate", "+40+40", text_block,
            "-attenuate", "0.15",
            "+noise", "Gaussian",
            "-quality", "85",
            img_path,
        ],
        check=True, capture_output=True,
    )

    pdf_path = BASE / "episodic" / fname
    subprocess.run(
        ["magick", img_path, "-density", "150", str(pdf_path)],
        check=True, capture_output=True,
    )
    os.remove(img_path)
    print(f"  [pdf/t3-scan] {pdf_path.relative_to(BASE.parent)}")
    ENTRIES.append({
        "path": f"memories/episodic/{fname}",
        "canonical_date": d.isoformat(),
        "format": "pdf_scanned",
        "date_signals": ["embedded_image_text"],
        "extraction_difficulty": "hard",
    })


def write_tier3_changelog_md():
    """
    Tier 3: Markdown with multiple dates -- content date must be inferred from context.
    The file is a changelog; the canonical date is the most recent entry date.
    """
    d = DATES[12]   # 2026-03-15 -- most recent entry, the canonical date
    fname = "atlas-changelog.md"

    content = f"""# Atlas Pipeline Changelog

This document tracks all significant changes to the Atlas data pipeline.

## [v2.3.1] - {d.isoformat()}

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
"""
    path = BASE / "semantic" / fname
    path.write_text(content)
    print(f"  [md/t3-changelog] {path.relative_to(BASE.parent)}")
    ENTRIES.append({
        "path": f"memories/semantic/{fname}",
        "canonical_date": d.isoformat(),
        "format": "markdown",
        "date_signals": ["content_body"],
        "extraction_difficulty": "hard",
    })


def write_tier3_metadata_mismatch_docx():
    """
    Tier 3: DOCX where metadata date is wrong -- content date should win.
    Metadata says 2025-11-03, but the document body clearly states 2026-02-17.
    """
    d_content = DATES[9]    # 2026-02-17 -- the TRUE date (in content)
    d_metadata = DATES[0]   # 2025-11-03 -- WRONG metadata date
    person = "Diana Ross"
    fname = "sprint-retrospective.docx"
    title = f"Sprint Retrospective -- {d_content.strftime('%B %d, %Y')}"

    doc = Document()
    # Deliberately set WRONG metadata date
    doc.core_properties.created = datetime.datetime(
        d_metadata.year, d_metadata.month, d_metadata.day, 10, 0, 0
    )
    doc.core_properties.modified = datetime.datetime(
        d_metadata.year, d_metadata.month, d_metadata.day, 16, 30, 0
    )
    doc.core_properties.author = person
    doc.core_properties.title = title
    doc.core_properties.subject = "Sprint retrospective notes"

    doc.add_heading(title, level=1)
    for para in [
        f"Sprint End Date: {d_content.isoformat()}",
        f"Facilitator: {person}",
        "",
        f"This retrospective covers the sprint ending {d_content.strftime('%B %d, %Y')}. "
        "Note: document metadata may reflect an earlier template creation date.",
        "",
        "What went well:",
        f"* NATS migration milestone hit on {d_content.isoformat()}",
        "* Redis stability maintained since March 10 incident fix",
        "* Test coverage improved to 78%",
        "",
        "What needs improvement:",
        "* ClickHouse schema still pending (blocked since 2026-01-06)",
        "* Onboarding docs not updated after NATS migration",
        "",
        f"Action items due by {(d_content + datetime.timedelta(days=14)).isoformat()}:",
        "* Update ADR-003 with final NATS decision",
        "* Complete security audit remediation",
    ]:
        doc.add_paragraph(para)

    path = BASE / "consolidated" / fname
    doc.save(str(path))
    print(f"  [docx/t3-mismatch] {path.relative_to(BASE.parent)}")
    ENTRIES.append({
        "path": f"memories/consolidated/{fname}",
        "canonical_date": d_content.isoformat(),
        "format": "docx",
        "date_signals": ["content_header", "content_body"],
        "extraction_difficulty": "hard",
    })


def write_tier3_metadata_mismatch_pdf():
    """
    Tier 3: PDF where creation metadata date is wrong -- content date should win.
    Metadata CreationDate says 2025-11-18, but the document body says 2026-03-22.
    """
    d_content = DATES[13]   # 2026-03-22 -- the TRUE date (in content)
    d_metadata = DATES[1]   # 2025-11-18 -- WRONG metadata date
    person = "Marcus Webb"
    fname = "adr-review-notes.pdf"
    title = f"ADR Review Notes -- {d_content.strftime('%B %d, %Y')}"

    def safe(s):
        return s.replace("\u2014", "--").replace("\u2013", "-").replace("\u2022", "*")

    pdf = FPDF()
    pdf.add_page()
    pdf.set_title(safe(title))
    pdf.set_author(person)
    pdf.set_subject("ADR review session notes")
    # Deliberately wrong metadata date
    pdf.set_creation_date(datetime.datetime(d_metadata.year, d_metadata.month, d_metadata.day, 10, 0, 0))

    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 12, safe(title), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)
    pdf.set_font("Helvetica", "", 11)
    nxt = (d_content + datetime.timedelta(days=7)).isoformat()
    for line in [
        f"Review Date: {d_content.isoformat()}",
        f"Facilitator: {person}",
        "Note: this document was created from a template; ignore the metadata creation date.",
        "",
        f"ADRs reviewed on {d_content.strftime('%B %d, %Y')}:",
        "  ADR-001: Storage backend trait (ACCEPTED)",
        "  ADR-003: NATS migration (ACCEPTED, implemented 2026-03-01)",
        "  ADR-005: Temporal scoring half-life (ACCEPTED)",
        "",
        "Next review cycle:",
        f"  Scheduled for {nxt}",
        "  Focus: ClickHouse schema ADR-006 (pending)",
    ]:
        pdf.cell(0, 7, safe(line), new_x="LMARGIN", new_y="NEXT")

    path = BASE / "consolidated" / fname
    pdf.output(str(path))
    print(f"  [pdf/t3-mismatch] {path.relative_to(BASE.parent)}")
    ENTRIES.append({
        "path": f"memories/consolidated/{fname}",
        "canonical_date": d_content.isoformat(),
        "format": "pdf",
        "date_signals": ["content_text"],
        "extraction_difficulty": "hard",
    })


def write_tier3_multi_date_pdf():
    """
    Tier 3: PDF with multiple date references -- canonical date inferred as the
    explicit 'Report Date' line, despite many other dates in the body.
    """
    d = DATES[10]   # 2026-03-01 -- the canonical date
    person = "Elena Vasquez"
    fname = "quarterly-review.pdf"
    title = f"Atlas Q1 2026 Quarterly Review -- {d.strftime('%B %d, %Y')}"

    def safe(s):
        return s.replace("\u2014", "--").replace("\u2013", "-").replace("\u2022", "*")

    pdf = FPDF()
    pdf.add_page()
    pdf.set_title(safe(title))
    pdf.set_author(person)
    pdf.set_subject("Quarterly review document")
    # No creation date set -- only content date is authoritative
    pdf.set_creation_date(datetime.datetime(d.year, d.month, d.day, 14, 0, 0))

    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 12, safe(title), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)
    pdf.set_font("Helvetica", "", 11)
    for line in [
        f"Report Date: {d.isoformat()}",
        f"Prepared by: {person}",
        "",
        "Timeline of significant events this quarter:",
        "  2025-11-03: Atlas memory subsystem design kickoff",
        "  2025-12-01: v2.0.0 released (cosine similarity search)",
        "  2026-01-06: ClickHouse schema blocked; Redis OOM investigation starts",
        "  2026-01-14: NATS migration prototype delivered",
        "  2026-02-05: ClickHouse schema v3 approved",
        "  2026-02-17: Security audit remediation begins",
        f"  {d.isoformat()}: This review document compiled",
        "",
        "Looking forward:",
        "  2026-04-01: Target date for temporal scoring v1.0",
        "  2026-06-01: NATS full production cutover",
    ]:
        pdf.cell(0, 7, safe(line), new_x="LMARGIN", new_y="NEXT")

    path = BASE / "semantic" / fname
    pdf.output(str(path))
    print(f"  [pdf/t3-multidates] {path.relative_to(BASE.parent)}")
    ENTRIES.append({
        "path": f"memories/semantic/{fname}",
        "canonical_date": d.isoformat(),
        "format": "pdf",
        "date_signals": ["content_text", "metadata_created"],
        "extraction_difficulty": "hard",
    })


def write_tier3_standup_notes_md():
    """
    Tier 3: Standup notes file where multiple dates appear and the canonical
    date must be inferred from the meeting header line, not the filename or frontmatter.
    """
    d = DATES[9]    # 2026-02-17 -- canonical
    fname = "standup-notes.md"
    person = "James Liu"

    content = f"""# Standup Notes

A running log of standup meeting notes. The date of each entry is in the section header.

---

## {d.strftime('%B %d, %Y')} -- Standup

**Facilitator:** {person}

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
"""
    path = BASE / "episodic" / fname
    path.write_text(content)
    print(f"  [md/t3-multidates] {path.relative_to(BASE.parent)}")
    ENTRIES.append({
        "path": f"memories/episodic/{fname}",
        "canonical_date": d.isoformat(),
        "format": "markdown",
        "date_signals": ["content_body"],
        "extraction_difficulty": "hard",
    })


# ===================================================================
# TIER 4 — No date signal (fallback to filesystem/sync time)
# ===================================================================

def write_tier4_files():
    """Tier 4: timeless reference docs and assets with no date signal."""
    # README.md -- timeless reference
    readme_path = BASE / "semantic" / "README.md"
    readme_path.write_text(
        "# Atlas Memory System -- Reference Guide\n\n"
        "This directory contains the semantic memory layer for the Atlas project.\n\n"
        "## File Types\n\n"
        "- **Markdown** (`.md`): Extracted preferences, feedback, terminology\n"
        "- **Word** (`.docx`): Architecture docs, incident debriefs, health reports\n"
        "- **PDF** (`.pdf`): Scoring analyses, quality reports, metrics\n"
        "- **JPEG** (`.jpg`): Whiteboard captures, diagram photos\n\n"
        "## Naming Conventions\n\n"
        "Files may or may not have dates in filenames. Always check content and metadata.\n\n"
        "## Contact\n\n"
        "Atlas team: atlas-dev@nexuslabs.internal\n"
    )
    print(f"  [md/t4] {readme_path.relative_to(BASE.parent)}")
    ENTRIES.append({
        "path": "memories/semantic/README.md",
        "canonical_date": None,
        "format": "markdown",
        "date_signals": [],
        "extraction_difficulty": "none",
    })

    # glossary.md -- reference material, no date
    glossary_path = BASE / "semantic" / "glossary.md"
    glossary_path.write_text(
        "# Atlas Project Glossary\n\n"
        "Reference definitions for all project-specific terminology.\n\n"
        "| Term | Definition |\n"
        "|------|------------|\n"
        "| AtlasQL | Domain-specific query language for the pipeline |\n"
        "| Helix | Compliance governance framework |\n"
        "| NATS | Messaging system replacing Kafka for ingestion |\n"
        "| Nyquist | Phase verification methodology |\n"
        "| StorageProvider | Trait abstraction for all storage backends |\n"
        "| temporal_boost | Time-decay scoring factor (half-life: 90 days) |\n"
        "| ADR | Architecture Decision Record |\n"
        "| OOM | Out of Memory (as in Redis OOM incident) |\n"
        "| MRR | Mean Reciprocal Rank (search quality metric) |\n"
        "| P@5 | Precision at 5 (search quality metric) |\n"
    )
    print(f"  [md/t4] {glossary_path.relative_to(BASE.parent)}")
    ENTRIES.append({
        "path": "memories/semantic/glossary.md",
        "canonical_date": None,
        "format": "markdown",
        "date_signals": [],
        "extraction_difficulty": "none",
    })

    # logo.png -- no EXIF, no date
    logo_path = BASE / "semantic" / "logo.png"
    subprocess.run(
        [
            "magick",
            "-size", "200x200",
            "xc:#1e3799",
            "-gravity", "Center",
            "-fill", "white",
            "-font", FONT,
            "-pointsize", "48",
            "-annotate", "+0+0", "ATLAS",
            str(logo_path),
        ],
        check=True, capture_output=True,
    )
    print(f"  [png/t4] {logo_path.relative_to(BASE.parent)}")
    ENTRIES.append({
        "path": "memories/semantic/logo.png",
        "canonical_date": None,
        "format": "png",
        "date_signals": [],
        "extraction_difficulty": "none",
    })

    # onboarding-checklist.md -- reference doc, no date
    checklist_path = BASE / "consolidated" / "onboarding-checklist.md"
    checklist_path.write_text(
        "# Atlas Onboarding Checklist\n\n"
        "Use this checklist when onboarding new team members to the Atlas project.\n\n"
        "## Day 1\n\n"
        "- [ ] Access to GitHub repo (atlas-pipeline)\n"
        "- [ ] Read architecture.md\n"
        "- [ ] Set up local development environment\n"
        "- [ ] Run test suite (`cargo test`)\n\n"
        "## Week 1\n\n"
        "- [ ] Review all ADRs (ADR-001 through ADR-005)\n"
        "- [ ] Read incident-report.md (Redis OOM event)\n"
        "- [ ] Shadow a daily standup\n"
        "- [ ] Complete Helix compliance training\n\n"
        "## Month 1\n\n"
        "- [ ] Submit first PR\n"
        "- [ ] Complete performance review with team lead\n"
        "- [ ] Update glossary.md with any new terms learned\n"
    )
    print(f"  [md/t4] {checklist_path.relative_to(BASE.parent)}")
    ENTRIES.append({
        "path": "memories/consolidated/onboarding-checklist.md",
        "canonical_date": None,
        "format": "markdown",
        "date_signals": [],
        "extraction_difficulty": "none",
    })

    # team-avatar.png -- no EXIF, no date, used as a profile image
    avatar_path = BASE / "episodic" / "team-avatar.png"
    subprocess.run(
        [
            "magick",
            "-size", "100x100",
            "xc:#6a0572",
            "-gravity", "Center",
            "-fill", "white",
            "-font", FONT,
            "-pointsize", "28",
            "-annotate", "+0+0", "NL",
            str(avatar_path),
        ],
        check=True, capture_output=True,
    )
    print(f"  [png/t4] {avatar_path.relative_to(BASE.parent)}")
    ENTRIES.append({
        "path": "memories/episodic/team-avatar.png",
        "canonical_date": None,
        "format": "png",
        "date_signals": [],
        "extraction_difficulty": "none",
    })


# ===================================================================
# CANONICAL DATES JSON
# ===================================================================

def write_canonical_dates():
    # Sort entries by path
    sorted_entries = sorted(ENTRIES, key=lambda e: e["path"])

    # Compute stats
    by_difficulty = {}
    by_format = {}
    for e in sorted_entries:
        diff = e["extraction_difficulty"]
        by_difficulty[diff] = by_difficulty.get(diff, 0) + 1
        fmt_key = e["format"]
        by_format[fmt_key] = by_format.get(fmt_key, 0) + 1

    all_dates = [e["canonical_date"] for e in sorted_entries if e["canonical_date"]]

    output = {
        "description": (
            "Canonical dates for the memories test corpus. Each entry specifies the "
            "ground-truth date and where date signals are embedded. Files span four "
            "extraction difficulty tiers: easy (filename date), medium (content/metadata only), "
            "hard (requires OCR or inference), none (no date signal)."
        ),
        "generated": datetime.date.today().isoformat(),
        "total_files": len(sorted_entries),
        "date_range": {
            "earliest": min(all_dates) if all_dates else None,
            "latest": max(all_dates) if all_dates else None,
        },
        "difficulty_counts": by_difficulty,
        "format_counts": by_format,
        "date_signal_legend": {
            "filename": "ISO date embedded in the filename (e.g. 2025-11-03_daily-standup.md)",
            "content_header": "Date appears in a text header or front-matter field inside the document",
            "content_body": "Date(s) referenced in the body text",
            "content_text": "Date in the rendered PDF text content",
            "metadata_created": "Document creation date set in file metadata (docx core_properties.created, PDF CreationDate)",
            "metadata_modified": "Document modification date set in file metadata",
            "metadata_author": "Author name set in file metadata",
            "metadata_subject": "Subject field containing the date in file metadata",
            "exif_DateTimeOriginal": "EXIF DateTimeOriginal tag (JPEG)",
            "exif_CreateDate": "EXIF CreateDate tag (JPEG)",
            "exif_ModifyDate": "EXIF ModifyDate tag (JPEG)",
            "exif_Artist": "EXIF Artist tag (JPEG)",
            "embedded_text_watermark": "Date rendered as visible text in the image pixels (no EXIF)",
            "embedded_image_text": "All content is rasterized text (scanned PDF, no text layer)",
        },
        "tier_descriptions": {
            "easy": "Tier 1: date appears in filename AND content/metadata (~30% of files)",
            "medium": "Tier 2: generic filename, date in content headers, body, or file metadata (~40% of files)",
            "hard": "Tier 3: date requires OCR, pixel reading, or contextual inference (~20% of files)",
            "none": "Tier 4: no date signal at all; falls back to filesystem date or sync time (~10% of files)",
        },
        "entries": sorted_entries,
    }

    out_path = BASE / "canonical_dates.json"
    out_path.write_text(json.dumps(output, indent=2))
    print(f"\n  [json] {out_path.relative_to(BASE.parent)}")

    # Print tier summary
    total = len(sorted_entries)
    print(f"\n  Difficulty distribution ({total} total files):")
    for tier in ["easy", "medium", "hard", "none"]:
        count = by_difficulty.get(tier, 0)
        pct = 100 * count / total if total else 0
        print(f"    {tier:8s}: {count:3d} ({pct:.0f}%)")


# ===================================================================
# MAIN
# ===================================================================

def main():
    print("Creating memories/ corpus...\n")
    ensure_dirs()

    # Check tool availability
    has_exiftool = subprocess.run(
        ["which", "exiftool"], capture_output=True
    ).returncode == 0
    if not has_exiftool:
        print("  (warning: exiftool not found -- EXIF tags will not be set)")

    print("--- Tier 1: filename date (easy) ---")
    write_tier1_markdown()
    write_tier1_docx()
    write_tier1_pdf()
    write_tier1_jpeg(has_exiftool)

    print("\n--- Tier 2: content/metadata date only (medium) ---")
    write_tier2_markdown()
    write_tier2_docx()
    write_tier2_pdf()
    write_tier2_jpeg(has_exiftool)

    print("\n--- Tier 3: hard extraction ---")
    write_tier3_watermark_jpeg(has_exiftool)
    write_tier3_scanned_pdf()
    write_tier3_changelog_md()
    write_tier3_metadata_mismatch_docx()
    write_tier3_metadata_mismatch_pdf()
    write_tier3_multi_date_pdf()
    write_tier3_standup_notes_md()

    print("\n--- Tier 4: no date signal ---")
    write_tier4_files()

    print("\n--- canonical_dates.json ---")
    write_canonical_dates()

    # File count summary
    total = 0
    for sub in ["semantic", "episodic", "consolidated"]:
        files = list((BASE / sub).iterdir())
        count = len(files)
        total += count
        print(f"\n  {sub}/: {count} files")
    print(f"\n  Total: {total} files")
    print("\nDone!")


if __name__ == "__main__":
    main()
