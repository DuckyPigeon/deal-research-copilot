# Deal Research Copilot

A local-first, human-in-the-loop pipeline for M&A and market diligence, built with Python, SQLite and Streamlit.

It automates target company profiling and reduces the risk of LLM hallucinations through source-health scoring, claim deduplication and analyst verification, then exports the results to Excel.

## Key Capabilities

- **Bounded web collection:** Respects `robots.txt` and rate limits, and logs source URL, HTTP status, retrieval timestamp and SHA-256 content hash for data lineage.
- **Claim extraction and consolidation:** Extracts business description, products and services, industry, headquarters, ownership, key customers and competitors, then merges duplicate statements.
- **Human-in-the-loop review:** A Streamlit dashboard keeps unverified candidates separate from verified facts until an analyst reviews them.
- **Coverage and gap tracking:** Calculates field completion by section and prioritizes missing diligence items.
- **Excel export:** Generates a formatted six-tab workbook with auto-filters and inline evidence snippets:
  - Company Overview
  - Verified Facts
  - Research Coverage
  - Research Candidates
  - Sources
  - Research Gaps

## Screenshots

### Excel Workbook
<!-- ![Excel workbook](docs/excel-export.png) -->
<img width="928" height="701" alt="image" src="https://github.com/user-attachments/assets/aa6204a0-413b-4018-9db2-45f783d5001e" />
[Microsoft_research (1).xlsx](https://github.com/user-attachments/files/36430484/Microsoft_research.1.xlsx)



### Company Overview and Coverage Tracking
<!-- ![Company overview](docs/overview.png) -->
<img width="1788" height="910" alt="image" src="https://github.com/user-attachments/assets/ff81d98d-b1ee-48c7-b783-458826406aa1" />
<img width="1837" height="761" alt="image" src="https://github.com/user-attachments/assets/1c1eb919-d5f7-4d8a-bbb6-643137e20be7" />
<img width="1495" height="602" alt="image" src="https://github.com/user-attachments/assets/1e537f4e-4774-4e2a-a04c-eb79b8df07bd" />




### Claims Review
<!-- ![Claims review](docs/claims-review.png) -->
<img width="1810" height="929" alt="image" src="https://github.com/user-attachments/assets/9b17a75f-bb6b-4b15-bbfe-6e0027044f30" />
<img width="1816" height="888" alt="image" src="https://github.com/user-attachments/assets/3910644b-fc7d-4341-b32d-4656915dac35" />


## Quickstart

```bash
# Clone the repository
git clone https://github.com/<your-username>/deal-research-copilot.git
cd deal-research-copilot

# Install dependencies
pip install -r requirements.txt

# Launch the app
streamlit run app.py

# Run the tests (in a separate terminal)
pytest
```

## Project Structure

```text
deal-research-copilot/
├── app.py                      # Streamlit analyst workstation
├── database/
│   ├── schema.sql              # SQLite schema (sources, facts, claims, gaps)
│   └── db.py                   # Database connection and query helpers
├── models/
│   └── company.py              # Core data models
├── research/                   # Extraction, validation and export pipeline
│   ├── crawler.py              # Bounded web collection
│   ├── source_health.py        # Source origin and usability classification
│   ├── extractor.py            # Field and metadata extraction
│   ├── enrichment.py           # Rule-based and LLM-assisted enrichment
│   ├── claim_consolidation.py  # Exact-match claim deduplication
│   ├── claim_quality.py        # Confidence and evidence scoring
│   ├── validator.py            # Verification state and gap resolution
│   └── excel_exporter.py       # Excel workbook generator (openpyxl)
├── tests/                      # Unit and integration tests
└── outputs/                    # JSON profiles and Excel workbooks
```

## Roadmap

- [x] **v1.0 Core pipeline:** SQLite persistence, web crawler, claim consolidation, verification UI and Excel export
- [ ] **v1.1 Enrichment:** Multi-source financial metric extraction, soft-block (HTTP 200) page filtering and batch company processing
- [ ] **v1.2 CRM and memo exports:** Markdown/PowerPoint one-pagers and CRM sync
