
import re

from database.db import (
    get_company_sources,
    add_extracted_fact,
    add_research_gap
)


def get_evidence_snippet(page_text, candidate_value, context_chars=250):
    """
    Find a candidate in webpage text and return
    a short surrounding evidence excerpt.
    """

    if not page_text or not candidate_value:
        return None

    text = " ".join(page_text.split())
    normalized_text = text.casefold()
    normalized_value = " ".join(candidate_value.split()).casefold()

    position = normalized_text.find(normalized_value)

    if position == -1:
        return None

    start = max(0, position - context_chars)
    end = min(
        len(text),
        position + len(normalized_value) + context_chars
    )

    snippet = text[start:end].strip()

    if start > 0:
        snippet = "..." + snippet

    if end < len(text):
        snippet += "..."

    return snippet



# Basic extraction patterns
EMAIL_PATTERN = re.compile(
    r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"
)

PHONE_PATTERN = re.compile(
    r"(?<!\w)(?:\+?1[\s.-]?)?"
    r"(?:\(?\d{3}\)?[\s.-]?)"
    r"\d{3}[\s.-]?\d{4}(?!\w)"
)

URL_PATTERN = re.compile(
    r"https?://[^\s<>\"']+",
    re.IGNORECASE
)

PRODUCT_KEYWORDS = [
    "product",
    "platform",
    "software",
    "solution",
    "service",
    "technology",
    "application"
]

DESCRIPTION_KEYWORDS = [
    "provides",
    "offers",
    "develops",
    "specializes",
    "delivers",
    "operates"
]


def extract_unique(pattern, text):
    """
    Return unique regex matches.
    """
    return list(dict.fromkeys(pattern.findall(text)))


def extract_relevant_sentences(text, keywords):
    """
    Find sentences containing relevant keywords.
    """
    sentences = re.split(r"(?<=[.!?])\s+", text)

    matches = []

    for sentence in sentences:
        normalized = sentence.strip()

        if len(normalized) < 30:
            continue

        if any(
            keyword in normalized.lower()
            for keyword in keywords
        ):
            matches.append(normalized)

    return list(dict.fromkeys(matches))[:10]


def extract_source_facts(source):
    """
    Extract candidate facts from one saved webpage.
    """
    facts = []

    text = source.get("page_text") or ""

    if not text.strip():
        return facts

    source_id = source["id"]

    # Page title
    if source.get("title"):
        facts.append({
            "source_id": source_id,
            "field_name": "page_title",
            "value": source["title"]
        })

    # Email addresses
    for email in extract_unique(EMAIL_PATTERN, text):
        facts.append({
            "source_id": source_id,
            "field_name": "email_candidate",
            "value": email
        })

    # Phone numbers
    for phone in extract_unique(PHONE_PATTERN, text):
        facts.append({
            "source_id": source_id,
            "field_name": "phone_candidate",
            "value": phone
        })

    # Product and service passages
    for sentence in extract_relevant_sentences(
        text,
        PRODUCT_KEYWORDS
    ):
        facts.append({
            "source_id": source_id,
            "field_name": "product_service_candidate",
            "value": sentence
        })

    # Business description passages
    for sentence in extract_relevant_sentences(
        text,
        DESCRIPTION_KEYWORDS
    ):
        facts.append({
            "source_id": source_id,
            "field_name": "description_candidate",
            "value": sentence
        })

    # External URL references
    for url in extract_unique(URL_PATTERN, text):
        facts.append({
            "source_id": source_id,
            "field_name": "url_reference",
            "value": url.rstrip(".,);]")
        })

    return facts


def extract_company_facts(company_id):
    """
    Extract candidate facts from every saved successful source.
    """
    sources = get_company_sources(company_id)

    all_facts = []
    source_count = 0

    for source in sources:

        if source["crawl_status"] != "success":
            continue

        extracted = extract_source_facts(source)

        for fact in extracted:
            saved_fact = add_extracted_fact(
                company_id=company_id,
                source_id=fact["source_id"],
                field_name=fact["field_name"],
                extracted_value=fact["value"],
                extraction_method="python_rule_based",
                review_status="pending",
                evidence_snippet=get_evidence_snippet(
                    source.get("page_text"),
                    fact["value"]
                )
            )

            all_facts.append(saved_fact)

        source_count += 1

    # Identify basic research gaps.
    if not all_facts:
        add_research_gap(
            company_id,
            "company_information",
            "No extractable facts found in collected sources."
        )

    return {
        "sources_processed": source_count,
        "facts_extracted": len(all_facts),
        "facts": all_facts
    }
