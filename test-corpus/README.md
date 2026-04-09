# Test Corpus

Golden corpus for testing brainjar's search, indexing, and scoring algorithms.

## Structure

```
test-corpus/
├── *.md, *.toml              # Original golden corpus (project docs, semantic traps, etc.)
├── memories/                  # Date-rich multi-format corpus for temporal scoring
│   ├── semantic/              # Extracted signals from conversations
│   ├── episodic/              # Daily memory captures (standups, sessions, debug notes)
│   ├── consolidated/          # Deduplicated, sorted, refined entries from episodic
│   └── canonical_dates.json   # Ground-truth dates for grading date extraction
├── generate_memories_corpus.py  # Script to regenerate the memories/ directory
└── README.md
```

## Original Golden Corpus

15 markdown files simulating a software team's knowledge base (Nexus Labs / Atlas project). Covers architecture docs, meeting notes, incident reports, client notes, onboarding guides, and specialized test cases for fuzzy matching, semantic traps, and synonym resolution.

Date range: Nov 2025 -- Mar 2026.

## Memories Corpus

~69 files across 4 formats designed to test temporal signal extraction and weighted scoring. Files are distributed across four extraction difficulty tiers.

### Date Extraction Difficulty Tiers

| Tier | Difficulty | Target % | Description |
|------|-----------|---------|-------------|
| 1 | `easy` | ~30% | Date in filename AND content/metadata |
| 2 | `medium` | ~40% | Generic filename; date in content, frontmatter, or file metadata only |
| 3 | `hard` | ~20% | Date only in image pixels (watermark), rasterized scan (OCR), multi-date inference, or metadata/content mismatch |
| 4 | `none` | ~10% | No date signal at all; canonical_date is null |

#### Tier 1 -- Easy (filename date)

Files where the ISO date appears in the filename AND is reinforced by content/metadata.

Examples:
- `2025-11-03_daily-standup.md` -- date in filename + content header
- `2026-01-06_incident-debrief.docx` -- date in filename + metadata + body
- `2025-12-01_search-quality-report.pdf` -- date in filename + PDF metadata + text
- `2025-11-03_architecture-diagram.jpg` -- date in filename + EXIF + watermark

#### Tier 2 -- Medium (content/metadata date only)

Generic filenames with no date embedded. Date must be extracted from inside the file.

- **Markdown**: frontmatter `date:` field and/or heading (e.g. `user-intent-patterns-01.md`, `debug-session-01.md`)
- **DOCX**: `core_properties.created` and `core_properties.modified` metadata, plus content body (e.g. `incident-debrief.docx`, `project-health.docx`)
- **PDF**: `CreationDate` metadata and text content (e.g. `scoring-analysis.pdf`, `consolidated-metrics.pdf`)
- **JPEG**: EXIF `DateTimeOriginal`/`CreateDate` only, no date in filename, no pixel watermark (e.g. `whiteboard-capture.jpg`, `team-meeting-photo.jpg`)

#### Tier 3 -- Hard (requires inference or special extraction)

- **Watermark-only JPEG**: Date rendered as text in image pixels; EXIF stripped. No filename date. Requires OCR or vision. (e.g. `whiteboard-session-capture.jpg`)
- **Scanned PDF**: Image-only rasterization, no text layer. Date in visible text requires OCR. (e.g. `scanned-meeting-notes.pdf`)
- **Multi-date documents**: Many dates mentioned; canonical date must be inferred from context (e.g. `atlas-changelog.md` -- latest entry date, `standup-notes.md`, `quarterly-review.pdf`)
- **Metadata/content mismatch**: File metadata says one (wrong) date; content body says another. Content wins. (e.g. `sprint-retrospective.docx`, `adr-review-notes.pdf`)

#### Tier 4 -- None (no date signal)

Timeless reference documents and assets. `canonical_date` is null in the JSON. Falls back to filesystem date or sync time.

- `semantic/README.md` -- reference guide
- `semantic/glossary.md` -- terminology reference
- `semantic/logo.png` -- brand asset, no EXIF
- `consolidated/onboarding-checklist.md` -- process checklist
- `episodic/team-avatar.png` -- profile image, no EXIF

### Format Summary

| Format | Count | Date Signals |
|--------|-------|-------------|
| Markdown (.md) | ~29 | filename (t1), frontmatter date, content header, body text |
| Word (.docx) | ~10 | filename (t1), content, metadata (created/modified/author/subject) |
| PDF (.pdf) | ~13 | filename (t1), content text, metadata (created/author/subject) |
| Scanned PDF | 1 | rasterized image text only (no text layer, requires OCR) |
| JPEG (.jpg) | ~12 | filename (t1), EXIF (DateTimeOriginal/CreateDate/ModifyDate), pixel watermark |
| PNG (.png) | 2 | none (tier 4 assets) |

Date range: 2025-11-03 to 2026-03-28 (15 distinct dates).

### Memory Directories

- **semantic/** -- Extracted preferences, terminology snapshots, relevance feedback, codebase conventions. These represent high-confidence signals distilled from conversations.

- **episodic/** -- Daily standups, session logs, debug sessions, incident debriefs, search quality reports. Raw daily captures before deduplication.

- **consolidated/** -- Weekly summaries, confidence-scored insight tables, project health reports, aggregated metrics. Deduplicated and refined from episodic entries.

### canonical_dates.json

`canonical_dates.json` contains the ground-truth date for every file, plus:
- `canonical_date`: ISO date string, or `null` for tier-4 files
- `format`: file format
- `date_signals`: which signals carry the date (never includes `"filename"` for tier 2-4)
- `extraction_difficulty`: `"easy"`, `"medium"`, `"hard"`, or `"none"`

Use it to measure date extraction accuracy:

```rust
// Example: load and compare
let truth: HashMap<String, String> = canonical_dates.entries
    .iter()
    .filter_map(|e| e.canonical_date.as_ref().map(|d| (e.path.clone(), d.clone())))
    .collect();

let extracted = extract_date(&file_path);
assert_eq!(extracted, truth[&relative_path]);
```

### Regenerating

```bash
cd test-corpus
python3 generate_memories_corpus.py
```

Requirements: `python-docx`, `fpdf2`, `Pillow`, ImageMagick (`magick`), `exiftool`.

```bash
pip3 install python-docx fpdf2 Pillow
brew install imagemagick exiftool
```

## Content Coherence

Both corpora share the same fictional universe:
- Team members: Sarah Chen, Marcus Webb, Priya Patel, James Liu, Diana Ross, Elena Vasquez, Alex Novak
- Project: Atlas data pipeline (Rust, ClickHouse, Redis, Kafka/NATS)
- Key events: Redis OOM incident (2026-03-10), NATS migration, ClickHouse schema review, security audit
- Cross-references between memories/ and top-level docs (incident-report.md, architecture.md, sprint-retro.md, etc.)
