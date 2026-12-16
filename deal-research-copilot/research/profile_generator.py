
import json
from pathlib import Path
from datetime import datetime, timezone

from database.db import (
    get_company,
    get_company_sources,
    get_company_facts,
    get_company_gaps
)


BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = BASE_DIR / "outputs"


# Organize research fields into analyst-friendly sections.
SOURCE_METADATA_FIELDS = {"page_title"}

PROFILE_SECTIONS = {
    "Company Overview": [
        "business_description",
        "industry",
        "headquarters",
        "ownership",
    ],
    "Products & Services": [
        "product_service_candidate",
        "products_services",
    ],
    "Company Information": [
        "founded_year",
        "employee_count",
        "revenue",
        "business_model",
    ],
    "Customers & Market": [
        "key_customers",
        "competitors",
    ],
    "Transaction History": [
        "acquisition_history",
    ],
}



def determine_section_status(section_fields):
    """
    Determine section coverage based on individual field statuses.
    """

    status_counts = {
        "verified": 0,
        "pending": 0,
        "rejected": 0,
        "missing": 0,
    }

    for field_data in section_fields.values():
        status = field_data["status"]["status"]

        if status in status_counts:
            status_counts[status] += 1

    total_fields = len(section_fields)

    if total_fields > 0 and status_counts["verified"] == total_fields:
        status = "complete"
        explanation = "All required fields have verified information."

    elif status_counts["verified"] > 0:
        status = "partial"
        explanation = "Some fields are verified, but research remains incomplete."

    elif status_counts["pending"] > 0:
        status = "pending"
        explanation = "Research candidates require analyst review."

    elif status_counts["rejected"] > 0:
        status = "rejected"
        explanation = "Available candidates have been rejected."

    else:
        status = "missing"
        explanation = "No research candidates have been identified."

    return {
        "status": status,
        "verified_count": status_counts["verified"],
        "pending_count": status_counts["pending"],
        "rejected_count": status_counts["rejected"],
        "missing_count": status_counts["missing"],
        "explanation": explanation,
    }


def determine_field_status(verified, pending, rejected):
    """
    Determine research status for an individual field.
    """

    if verified:
        status = "verified"
        explanation = "Verified information is available."

    elif pending:
        status = "pending"
        explanation = "Research candidates require analyst review."

    elif rejected:
        status = "rejected"
        explanation = "Available candidates have been rejected."

    else:
        status = "missing"
        explanation = "No research candidates have been identified."

    return {
        "status": status,
        "explanation": explanation,
    }




def determine_overall_coverage(research_sections):
    """
    Calculate overall company research coverage
    using both section-level and field-level statuses.
    """

    total_sections = len(research_sections)

    section_status_counts = {
        "complete": 0,
        "pending": 0,
        "rejected": 0,
        "missing": 0,
        "partial": 0,
    }

    field_status_counts = {
        "verified": 0,
        "pending": 0,
        "rejected": 0,
        "missing": 0,
        "partial": 0,
    }

    total_fields = 0

    for section in research_sections.values():

        # Section-level coverage
        section_status = section["coverage"]["status"]

        if section_status in section_status_counts:
            section_status_counts[section_status] += 1

        # Field-level coverage
        for field_data in section["fields"].values():

            total_fields += 1

            field_status = field_data["status"]["status"]

            if field_status in field_status_counts:
                field_status_counts[field_status] += 1

    section_coverage_percentage = (
        section_status_counts["complete"] / total_sections * 100
        if total_sections > 0
        else 0
    )

    field_coverage_percentage = (
        field_status_counts["verified"] / total_fields * 100
        if total_fields > 0
        else 0
    )

    return {
        "total_sections": total_sections,
        "complete_sections": section_status_counts["complete"],
        "pending_sections": section_status_counts["pending"],
        "rejected_sections": section_status_counts["rejected"],
        "missing_sections": section_status_counts["missing"],
        "partial_sections": section_status_counts["partial"],
        "coverage_percentage": round(section_coverage_percentage, 2),

        "field_coverage": {
            "total_fields": total_fields,
            "verified_fields": field_status_counts["verified"],
            "pending_fields": field_status_counts["pending"],
            "rejected_fields": field_status_counts["rejected"],
            "missing_fields": field_status_counts["missing"],
            "coverage_percentage": round(
                field_coverage_percentage, 2
            ),
        },
    }



def build_company_profile(company_id: int):
    """
    Assemble a structured company research profile.

    Verified, pending, and rejected facts remain separate.
    Every research record retains its evidence and source.
    """

    company = get_company(company_id)

    if company is None:
        raise ValueError("Company not found.")

    sources = get_company_sources(company_id)
    facts = get_company_facts(company_id)
    gaps = get_company_gaps(company_id)

    # Allow research records to reference source titles.
    source_lookup = {
        source["id"]: source
        for source in sources
    }

    verified_facts = []
    research_candidates = []
    rejected_facts = []
    source_metadata = []

    for fact in facts:

        source = source_lookup.get(fact["source_id"], {})

        record = {
            "fact_id": fact["id"],
            "field_name": fact["field_name"],
            "value": fact["extracted_value"],
            "source_id": fact["source_id"],
            "source_title": source.get("title"),
            "source_url": fact["source_url"],
            "evidence_snippet": fact.get("evidence_snippet"),
            "review_status": fact.get("review_status") or "pending",
            "confidence": fact.get("confidence", "low"),
            "extraction_method": fact["extraction_method"],
        }

        status = record["review_status"].lower()

        # Page titles describe the source, not the company.
        if record["field_name"] in SOURCE_METADATA_FIELDS:
            source_metadata.append(record)

        elif status == "verified":
            verified_facts.append(record)

        elif status == "rejected":
            rejected_facts.append(record)

        else:
            research_candidates.append(record)

    # Organize all facts by research section and field.
    research_sections = {}

    for section_name, field_names in PROFILE_SECTIONS.items():

        section_fields = {}

        for field_name in field_names:

            matching_facts = [
                fact for fact in facts
                if fact["field_name"] == field_name
            ]

            verified = [
            fact for fact in verified_facts
            if fact["field_name"] == field_name
            ]

            pending = [
                fact for fact in research_candidates
                if fact["field_name"] == field_name
            ]

            rejected = [
                fact for fact in rejected_facts
                if fact["field_name"] == field_name
            ]

            field_status = determine_field_status(
                verified,
                pending,
                rejected
            )

            section_fields[field_name] = {
                "status": field_status,

                "verified": verified,
                "pending": pending,
                "rejected": rejected,

                "total_candidates": len(matching_facts),
            }

        section_coverage = determine_section_status(section_fields)

        research_sections[section_name] = {
            "coverage": section_coverage,
            "fields": section_fields,
        }

    overall_coverage = determine_overall_coverage(
        research_sections
    )

    # Preserve source provenance.
    source_records = []

    for source in sources:
        source_records.append({
            "source_id": source["id"],
            "title": source["title"],
            "url": source["url"],
            "crawl_status": source["crawl_status"],
            "retrieved_at": source["retrieved_at"],
            "http_status": source["http_status"],
            "content_hash": source.get("content_hash"),
            "source_type": source.get("source_type"),
            "quality_label": source.get("quality_label"),
        })

    # Preserve research gaps.
    research_gaps = []

    for gap in gaps:
        research_gaps.append({
            "field_name": gap["field_name"],
            "description": gap["description"],
            "status": gap["status"],
        })

    profile = {
        "generated_at": datetime.now(
            timezone.utc
        ).isoformat(),

        "profile_status": company["research_status"],

        "company_overview": {
            "company_name": company["company_name"],
            "website": company["website"],
            "domain": company["domain"],
            "industry": company["industry"],
            "headquarters": company["headquarters"],
            "business_model": company["business_model"],
            "description": company["description"],
        },

        "research_sections": research_sections,

        "overall_research_coverage": overall_coverage,

        "verified_information": verified_facts,

        "unverified_research_candidates": research_candidates,

        "rejected_candidates": rejected_facts,

        "source_metadata": source_metadata,

        "sources": source_records,

        "research_gaps": research_gaps,

        "summary": {
            "total_sources": len(source_records),

            "successful_sources": sum(
                1 for source in source_records
                if source["crawl_status"] == "success"
            ),

            "source_metadata_records": len(source_metadata),

            "verified_facts": len(verified_facts),

            "unverified_candidates": len(research_candidates),

            "rejected_candidates": len(rejected_facts),

            "open_research_gaps": sum(
                1 for gap in research_gaps
                if gap["status"] == "open"
            ),
        },
    }

    return profile


def export_company_profile(company_id: int):
    """
    Generate a JSON research profile and save it locally.
    """

    profile = build_company_profile(company_id)
    print("\nSECTION STRUCTURE DIAGNOSTIC")
    print("----------------------------")
    print("\nOVERALL COVERAGE DIAGNOSTIC")
    print(profile.get("overall_research_coverage"))

    for section_name, section_data in profile["research_sections"].items():
        print(section_name)
        print("Keys:", list(section_data.keys()))
        print("Coverage:", section_data["coverage"]["status"])

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    company_name = profile["company_overview"]["company_name"]

    safe_name = "".join(
        character if character.isalnum() else "_"
        for character in company_name
    ).strip("_")

    output_path = OUTPUT_DIR / f"{safe_name}_profile.json"

    with output_path.open("w", encoding="utf-8") as file:
        json.dump(
            profile,
            file,
            indent=4,
            ensure_ascii=False
        )

    return output_path, profile
