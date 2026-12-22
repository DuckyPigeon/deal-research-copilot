# Architecture

All paths are relative to the inner `deal-research-copilot/` folder.

## Data flow

```mermaid
flowchart LR
  A[Company website] --> B[Crawler] --> C[Sources]
  C --> D[Extraction and enrichment] --> E[Extracted facts]
  E --> F[Consolidated claims] --> G[Analyst review]
  G --> H[JSON and Excel export]
```

`app.py` is the Streamlit interface that drives each step. `database/db.py` handles reads and writes to SQLite.

## Modules (`research/`)

| Module | Role |
|---|---|
| `crawler.py` | Same-domain crawl with a page limit, delay and `robots.txt` check |
| `extractor.py`, `metadata_extractor.py`, `enrichment.py` | Pull candidate facts from page text and page metadata |
| `relevance_filter.py`, `quality_control.py`, `claim_quality.py` | Screen and rate candidates |
| `claim_consolidation.py` | Merge duplicate facts into claims with linked evidence |
| `source_health.py`, `source_quality.py` | Classify sources |
| `review.py` | Update the review status of facts and gaps |
| `prioritization.py`, `action_queue.py` | Rank missing items and track follow-up actions |
| `profile_generator.py`, `excel_exporter.py` | Build the JSON profile and Excel workbook |

## Database tables

| Table | Holds |
|---|---|
| `companies` | Research targets |
| `sources` | Collected pages, crawl status and quality label |
| `extracted_facts` | Candidates with review status (pending, verified, rejected) |
| `research_claims` | Consolidated claims |
| `claim_evidence` | Links between claims and facts |
| `research_gaps` | Missing information |
| `research_actions` | Follow-up tasks with priority and status |

The base schema is in `database/schema.sql`; `initialize_database()` also applies migrations for later columns.
