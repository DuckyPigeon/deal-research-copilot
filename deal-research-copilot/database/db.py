import sqlite3
from pathlib import Path
import re

# Project root directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Database file
DB_PATH = BASE_DIR / "data" / "research.db"

# SQL schema
SCHEMA_PATH = BASE_DIR / "database" / "schema.sql"


def get_connection():
    """
    Create a connection to the SQLite database.
    """
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row

    # Enable foreign key enforcement
    connection.execute("PRAGMA foreign_keys = ON")

    return connection


def normalize_company_name(company_name: str) -> str:
    """
    Normalize company names for duplicate detection.
    """
    normalized = company_name.strip().lower()
    normalized = re.sub(r"\s+", " ", normalized)

    return normalized


def add_company(
    company_name: str,
    website: str = None,
    domain: str = None,
    industry: str = None
):
    """
    Insert a new company or return its existing record.
    """
    if not company_name or not company_name.strip():
        raise ValueError("Company name cannot be empty.")

    normalized_name = normalize_company_name(company_name)

    with get_connection() as connection:

        connection.execute(
            """
            INSERT INTO companies (
                company_name,
                normalized_name,
                website,
                domain,
                industry
            )
            VALUES (?, ?, ?, ?, ?)

            ON CONFLICT(normalized_name)
            DO NOTHING
            """,
            (
                company_name.strip(),
                normalized_name,
                website,
                domain,
                industry
            )
        )

        row = connection.execute(
            """
            SELECT *
            FROM companies
            WHERE normalized_name = ?
            """,
            (normalized_name,)
        ).fetchone()

        return dict(row)


def get_all_companies():
    """
    Retrieve all saved companies.
    """
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT *
            FROM companies
            ORDER BY company_name COLLATE NOCASE
            """
        ).fetchall()

        return [dict(row) for row in rows]


def get_company(company_id: int):
    """
    Retrieve one company by its database ID.
    """
    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT *
            FROM companies
            WHERE id = ?
            """,
            (company_id,)
        ).fetchone()

        return dict(row) if row else None


def add_source(
    company_id: int,
    url: str,
    title: str = None,
    http_status: int = None,
    crawl_status: str = "pending",
    error_message: str = None,

    page_text: str = None,
    content_hash : str = None, 
    page_html: str = None
):
    """
    Save a collected source.
    Update its existing record if the URL is already registered
    for this company.
    """
    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO sources (
                company_id,
                url,
                title,
                http_status,
                crawl_status,
                error_message,
                page_text,
                content_hash,
                page_html
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)

            ON CONFLICT(company_id, url)
            DO UPDATE SET
                title = excluded.title,
                retrieved_at = CURRENT_TIMESTAMP,
                http_status = excluded.http_status,
                crawl_status = excluded.crawl_status,
                error_message = excluded.error_message,
                page_text = COALESCE(excluded.page_text, sources.page_text),
                content_hash = COALESCE(excluded.content_hash, sources.content_hash),
                page_html = COALESCE(excluded.page_html, sources.page_html)
                
            """,
            (
                company_id,
                url,
                title,
                http_status,
                crawl_status,
                error_message, 
                page_text,
                content_hash,
                page_html
            )
        )

        row = connection.execute(
            """
            SELECT *
            FROM sources
            WHERE company_id = ? AND url = ?
            """,
            (company_id, url)
        ).fetchone()

        return dict(row)


def get_company_sources(company_id: int):
    """
    Retrieve all sources belonging to a company.
    """
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT *
            FROM sources
            WHERE company_id = ?
            ORDER BY retrieved_at DESC
            """,
            (company_id,)
        ).fetchall()

        return [dict(row) for row in rows]



def add_extracted_fact(
    company_id: int,
    field_name: str,
    extracted_value: str,
    source_id: int = None,
    extraction_method: str = "automatic",
    review_status: str = "pending",
    confidence: str = "low",
    evidence_snippet=None
):
    """
    Save a research fact without duplicating identical
    facts from the same source.
    """
    if not extracted_value or not extracted_value.strip():
        raise ValueError("Extracted value cannot be empty.")

    if confidence not in ("high", "medium", "low"):
        raise ValueError("Invalid confidence classification.")

    normalized_value = " ".join(
        extracted_value.split()
    ).casefold()

    with get_connection() as connection:

        existing = connection.execute(
            """
            SELECT *
            FROM extracted_facts
            WHERE company_id = ?
              AND source_id IS ?
              AND field_name = ?
              AND lower(trim(extracted_value)) = ?
            """,
            (
                company_id,
                source_id,
                field_name,
                normalized_value
            )
        ).fetchone()

        if existing:
            existing_dict = dict(existing)

            if evidence_snippet and not existing_dict.get("evidence_snippet"):
                connection.execute(
                    """
                    UPDATE extracted_facts
                    SET evidence_snippet = ?
                    WHERE id = ?
                    """,
                    (evidence_snippet, existing_dict["id"])
                )

                existing_dict["evidence_snippet"] = evidence_snippet

            return existing_dict

        cursor = connection.execute(
            """
            INSERT INTO extracted_facts (
                company_id,
                source_id,
                field_name,
                extracted_value,
                extraction_method,
                review_status,
                confidence,
                evidence_snippet
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                company_id,
                source_id,
                field_name,
                extracted_value.strip(),
                extraction_method,
                review_status,
                confidence,
                evidence_snippet
            )
        )

        row = connection.execute(
            """
            SELECT *
            FROM extracted_facts
            WHERE id = ?
            """,
            (cursor.lastrowid,)
        ).fetchone()

        return dict(row)


def get_company_facts(company_id: int):
    """
    Retrieve extracted facts and their source URLs.
    """
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT
                f.*,
                s.url AS source_url
            FROM extracted_facts f
            LEFT JOIN sources s
                ON f.source_id = s.id
            WHERE f.company_id = ?
            ORDER BY f.created_at DESC
            """,
            (company_id,)
        ).fetchall()

        return [dict(row) for row in rows]



def normalize_claim(value: str) -> str:
    """
    Normalize claim text for exact-match consolidation.

    Preserves punctuation and wording while normalizing
    whitespace and capitalization.
    """
    if not value or not value.strip():
        raise ValueError("Claim value cannot be empty.")

    return re.sub(r"\s+", " ", value).strip().casefold()


def add_research_claim(
    company_id: int,
    field_name: str,
    display_value: str,
    consolidation_method: str = "exact"
):
    """
    Create or retrieve a consolidated research claim.

    Exact duplicates for the same company and field
    resolve to the same claim.
    """
    if not field_name or not field_name.strip():
        raise ValueError("Field name cannot be empty.")

    if consolidation_method not in ("exact", "analyst"):
        raise ValueError("Invalid consolidation method.")

    if not display_value or not display_value.strip():
        raise ValueError("Claim value cannot be empty.")

    display_value = re.sub(r"\s+", " ", display_value).strip()
    normalized_value = normalize_claim(display_value)

    with get_connection() as connection:

        company = connection.execute(
            "SELECT id FROM companies WHERE id = ?",
            (company_id,)
        ).fetchone()

        if not company:
            raise ValueError("Company does not exist.")

        connection.execute(
            """
            INSERT INTO research_claims (
                company_id,
                field_name,
                normalized_value,
                display_value,
                consolidation_method
            )
            VALUES (?, ?, ?, ?, ?)

            ON CONFLICT(company_id, field_name, normalized_value)
            DO NOTHING
            """,
            (
                company_id,
                field_name.strip(),
                normalized_value,
                display_value,
                consolidation_method
            )
        )

        row = connection.execute(
            """
            SELECT *
            FROM research_claims
            WHERE company_id = ?
              AND field_name = ?
              AND normalized_value = ?
            """,
            (company_id, field_name.strip(), normalized_value)
        ).fetchone()

        return dict(row)


def link_claim_evidence(claim_id: int, fact_id: int):
    """
    Link an original extracted fact to a consolidated claim.

    Prevents linking facts across companies or fields.
    Existing links are returned without creating duplicates.
    """
    with get_connection() as connection:

        row = connection.execute(
            """
            SELECT
                c.id AS claim_id,
                c.company_id AS claim_company_id,
                c.field_name AS claim_field_name,
                f.id AS fact_id,
                f.company_id AS fact_company_id,
                f.field_name AS fact_field_name
            FROM research_claims c
            JOIN extracted_facts f
                ON f.id = ?
            WHERE c.id = ?
            """,
            (fact_id, claim_id)
        ).fetchone()

        if not row:
            raise ValueError("Claim or extracted fact does not exist.")

        if row["claim_company_id"] != row["fact_company_id"]:
            raise ValueError(
                "Claim and fact must belong to the same company."
            )

        if row["claim_field_name"] != row["fact_field_name"]:
            raise ValueError(
                "Claim and fact must have the same field name."
            )

        connection.execute(
            """
            INSERT INTO claim_evidence (claim_id, fact_id)
            VALUES (?, ?)
            ON CONFLICT(claim_id, fact_id) DO NOTHING
            """,
            (claim_id, fact_id)
        )

        evidence = connection.execute(
            """
            SELECT *
            FROM claim_evidence
            WHERE claim_id = ? AND fact_id = ?
            """,
            (claim_id, fact_id)
        ).fetchone()

        return dict(evidence)



def get_company_claims(company_id: int):
    """
    Retrieve lightweight consolidated claim summaries.

    Evidence is retrieved separately, only when requested.
    """
    with get_connection() as connection:

        claims = connection.execute(
            """
            SELECT
                c.*,
                COUNT(DISTINCT ce.fact_id) AS supporting_fact_count,
                COUNT(DISTINCT f.source_id) AS supporting_source_count
            FROM research_claims c
            LEFT JOIN claim_evidence ce
                ON ce.claim_id = c.id
            LEFT JOIN extracted_facts f
                ON f.id = ce.fact_id
            WHERE c.company_id = ?
            GROUP BY c.id
            ORDER BY c.field_name, c.display_value COLLATE NOCASE
            """,
            (company_id,)
        ).fetchall()

        return [dict(row) for row in claims]


def get_claim_evidence(claim_id: int, company_id: int):
    """
    Retrieve original evidence for one claim only.
    Confirms that the claim belongs to the requested company.
    """
    with get_connection() as connection:

        evidence_rows = connection.execute(
            """
            SELECT
                f.id AS fact_id,
                f.extracted_value,
                f.extraction_method,
                f.review_status,
                f.confidence,
                f.evidence_snippet,
                f.source_id,
                s.url AS source_url,
                ce.created_at AS linked_at
            FROM claim_evidence ce
            JOIN research_claims c
                ON c.id = ce.claim_id
            JOIN extracted_facts f
                ON f.id = ce.fact_id
            LEFT JOIN sources s
                ON s.id = f.source_id
            WHERE ce.claim_id = ?
              AND c.company_id = ?
            ORDER BY ce.created_at, f.id
            """,
            (claim_id, company_id)
        ).fetchall()

        return [dict(row) for row in evidence_rows]




def add_research_gap(company_id: int, field_name: str, description: str):
    """Add a research gap only if an equivalent open gap doesn't exist."""

    with get_connection() as connection:

        existing = connection.execute(
            """
            SELECT *
            FROM research_gaps
            WHERE company_id = ?
              AND field_name = ?
              AND status = 'open'
            ORDER BY id DESC
            LIMIT 1
            """,
            (company_id, field_name)
        ).fetchone()

        if existing:
            return dict(existing)

        cursor = connection.execute(
            """
            INSERT INTO research_gaps (
                company_id,
                field_name,
                description,
                status
            )
            VALUES (?, ?, ?, 'open')
            """,
            (company_id, field_name, description)
        )

        new_gap = connection.execute(
            """
            SELECT *
            FROM research_gaps
            WHERE id = ?
            """,
            (cursor.lastrowid,)
        ).fetchone()

        return dict(new_gap)



def get_company_gaps(company_id: int):
    """
    Retrieve research gaps for a company.
    """
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT *
            FROM research_gaps
            WHERE company_id = ?
            ORDER BY created_at DESC
            """,
            (company_id,)
        ).fetchall()

        return [dict(row) for row in rows]


def migrate_database():
    """
    Add new source-storage columns to existing databases.
    Safe to run repeatedly.
    """
    with get_connection() as connection:
        columns = {
            row["name"]
            for row in connection.execute(
                "PRAGMA table_info(sources)"
            ).fetchall()
        }

        if "page_text" not in columns:
            connection.execute(
                "ALTER TABLE sources ADD COLUMN page_text TEXT"
            )

        if "content_hash" not in columns:
            connection.execute(
                "ALTER TABLE sources ADD COLUMN content_hash TEXT"
            )

        if "page_html" not in columns:
            connection.execute(
        "ALTER TABLE sources ADD COLUMN page_html TEXT"
    )



def migrate_facts_table():
    with get_connection() as connection:

        columns = {
            row["name"]
            for row in connection.execute(
                "PRAGMA table_info(extracted_facts)"
            ).fetchall()
        }

        # Add confidence column if missing
        if "confidence" not in columns:
            connection.execute(
                """
                ALTER TABLE extracted_facts
                ADD COLUMN confidence TEXT NOT NULL DEFAULT 'low'
                CHECK(confidence IN ('high', 'medium', 'low'))
                """
            )

        # Refresh column list after migration
        columns = {
            row["name"]
            for row in connection.execute(
                "PRAGMA table_info(extracted_facts)"
            ).fetchall()
        }

        # Add evidence column if missing
        if "evidence_snippet" not in columns:
            connection.execute(
                """
                ALTER TABLE extracted_facts
                ADD COLUMN evidence_snippet TEXT
                """
            )


def migrate_sources_table():
    print("RUNNING SOURCE TABLE MIGRATION!")
    with get_connection() as connection:

        columns = {
            row["name"]
            for row in connection.execute(
                "PRAGMA table_info(sources)"
            ).fetchall()
        }

        if "source_type" not in columns:
            connection.execute(
                """
                ALTER TABLE sources
                ADD COLUMN source_type TEXT NOT NULL DEFAULT 'unknown'
                """
            )

        # Refresh column list
        columns = {
            row["name"]
            for row in connection.execute(
                "PRAGMA table_info(sources)"
            ).fetchall()
        }

        if "quality_label" not in columns:
            connection.execute(
                """
                ALTER TABLE sources
                ADD COLUMN quality_label TEXT NOT NULL DEFAULT 'unknown'
                """
            )

        # Refresh column list
        columns = {
            row["name"]
            for row in connection.execute(
                "PRAGMA table_info(sources)"
            ).fetchall()
        }

        if "quality_explanation" not in columns:
            connection.execute(
                """
                ALTER TABLE sources
                ADD COLUMN quality_explanation TEXT
                """
            )


def update_source_quality(
    source_id,
    source_type,
    quality_label,
    quality_explanation
):
    with get_connection() as connection:

        connection.execute(
            """
            UPDATE sources
            SET
                source_type = ?,
                quality_label = ?,
                quality_explanation = ?
            WHERE id = ?
            """,
            (
                source_type,
                quality_label,
                quality_explanation,
                source_id
            )
        )


def get_research_actions(company_id: int):
    """
    Retrieve research actions for a company.
    """
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT *
            FROM research_actions
            WHERE company_id = ?
            ORDER BY
                CASE priority
                    WHEN 'high' THEN 1
                    WHEN 'medium' THEN 2
                    WHEN 'low' THEN 3
                    ELSE 4
                END,
                CASE status
                    WHEN 'recommended' THEN 1
                    WHEN 'in_progress' THEN 2
                    WHEN 'deferred' THEN 3
                    WHEN 'completed' THEN 4
                    ELSE 5
                END,
                created_at
            """,
            (company_id,)
        ).fetchall()

        return [dict(row) for row in rows]


def update_research_action_status(
    action_id: int,
    company_id: int,
    status: str
):
    """
    Update an action's status without changing research evidence.
    """
    allowed_statuses = {
        "recommended",
        "in_progress",
        "completed",
        "deferred"
    }

    if status not in allowed_statuses:
        raise ValueError("Invalid research action status.")

    with get_connection() as connection:
        cursor = connection.execute(
            """
            UPDATE research_actions
            SET
                status = ?,
                updated_at = CURRENT_TIMESTAMP,
                completed_at = CASE
                    WHEN ? = 'completed'
                        THEN CURRENT_TIMESTAMP
                    ELSE NULL
                END
            WHERE id = ?
              AND company_id = ?
            """,
            (status, status, action_id, company_id)
        )

        return cursor.rowcount > 0


def get_research_action_summary(company_id: int):
    """
    Return action counts grouped by status and priority.
    """
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT
                priority,
                status,
                COUNT(*) AS action_count
            FROM research_actions
            WHERE company_id = ?
            GROUP BY priority, status
            """,
            (company_id,)
        ).fetchall()

        return [dict(row) for row in rows]


def initialize_database():
    schema = SCHEMA_PATH.read_text(encoding="utf-8")

    with get_connection() as connection:
        connection.executescript(schema)

    migrate_database()
    migrate_facts_table()
    migrate_sources_table()


