
import re

from attrs import field

from database.db import (
    get_company_sources,
    get_company_facts,
    add_research_gap
)


IRRELEVANT_PHRASES = [
    "this is not a service",
    "avoid relying on it for testing",
    "example domain",
    "javascript is required",
    "enable cookies"
]

REQUIRED_FIELDS = [
    "business_description",
    "industry",
    "headquarters",
    "ownership"
]


def assess_candidate(fact):
    """
    Assign an extraction-quality classification.
    This does not verify factual truth.
    """
    field = fact["field_name"]
    value = fact["extracted_value"].strip()
    normalized = value.lower()

    if not value:
        return "low", "Empty candidate."

    if field == "page_title":
        return "high", "Extracted directly from page metadata."

    if any(
        phrase in normalized
        for phrase in IRRELEVANT_PHRASES
    ):
        return "low", "Likely irrelevant or boilerplate text."

    if field == "email_candidate":
        if re.fullmatch(
            r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
            value
        ):
            return "high", "Matches email format."
        return "low", "Invalid email format."

    if field == "product_service_candidate":
        return "medium", "Keyword-based product/service match."

    if field == "description_candidate":
        return "medium", "Keyword-based description match."

    return "low", "No specific validation rule."


def run_quality_control(company_id):
    """
    Review collected sources and research candidates.
    """
    sources = get_company_sources(company_id)
    facts = get_company_facts(company_id)

    issues = []
    candidate_results = []

    source_ids = {
        source["id"]
        for source in sources
        if source["crawl_status"] == "success"
    }

    for fact in facts:

        confidence, explanation = assess_candidate(fact)

        candidate_results.append({
            "fact_id": fact["id"],
            "field_name": fact["field_name"],
            "confidence": confidence,
            "explanation": explanation
        })

        if fact["source_id"] not in source_ids:
            issues.append(
                f"Fact {fact['id']} has no successful source."
            )

        if confidence == "low":
            issues.append(
                f"Low-quality candidate: {fact['field_name']}"
            )

    existing_fields = {
        fact["field_name"]
        for fact in facts
    }

    for field in REQUIRED_FIELDS:

        if field not in existing_fields:
            add_research_gap(
                company_id,
                field,
                "Required research field has not been identified."
            )

            issues.append(
                f"Missing research field: {field}"
            )

    return {
        "sources_checked": len(sources),
        "candidates_checked": len(facts),
        "issues": issues,
        "candidate_results": candidate_results
    }
