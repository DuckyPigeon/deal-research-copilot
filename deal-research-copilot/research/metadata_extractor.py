
import json
import re
from bs4 import BeautifulSoup

from database.db import get_company_sources, add_extracted_fact


def get_meta_content(soup, attribute, key):
    tag = soup.find("meta", attrs={attribute: key})

    if tag:
        return tag.get("content", "").strip()

    return None


def extract_json_ld(soup):
    records = []

    for script in soup.find_all(
        "script",
        attrs={"type": "application/ld+json"}
    ):
        raw_data = script.string or script.get_text()

        if not raw_data:
            continue

        try:
            data = json.loads(raw_data)

            if isinstance(data, list):
                records.extend(data)

            elif isinstance(data, dict):
                records.append(data)

        except json.JSONDecodeError:
            continue

    return records


def flatten_json_ld(records):
    flattened = []

    for record in records:
        if not isinstance(record, dict):
            continue

        flattened.append(record)

        graph = record.get("@graph", [])

        if isinstance(graph, list):
            flattened.extend(
                item for item in graph
                if isinstance(item, dict)
            )

    return flattened


def identify_metadata_candidates(html):
    soup = BeautifulSoup(html, "html.parser")

    candidates = []

    metadata_fields = {
        "page_title": soup.title.get_text(strip=True)
        if soup.title else None,

        "meta_description_candidate": get_meta_content(
            soup, "name", "description"
        ),

        "og_title_candidate": get_meta_content(
            soup, "property", "og:title"
        ),

        "og_description_candidate": get_meta_content(
            soup, "property", "og:description"
        ),

        "canonical_url_candidate": (
            soup.find("link", rel="canonical").get("href")
            if soup.find("link", rel="canonical")
            else None
        ),
    }

    for field_name, value in metadata_fields.items():
        if value:
            candidates.append({
                "field_name": field_name,
                "value": value,
                "confidence": "medium",
                "extraction_method": "html_metadata"
            })

    records = flatten_json_ld(extract_json_ld(soup))

    for record in records:

        record_type = record.get("@type", "")

        if isinstance(record_type, list):
            record_type = " ".join(record_type)

        if "Organization" not in record_type and "Corporation" not in record_type:
            continue

        structured_fields = {
            "organization_name_candidate": record.get("name"),
            "founding_date_candidate": record.get("foundingDate"),
        }

        address = record.get("address")

        if isinstance(address, dict):
            address_parts = [
                address.get("streetAddress"),
                address.get("addressLocality"),
                address.get("addressRegion"),
                address.get("postalCode"),
                address.get("addressCountry"),
            ]

            structured_fields["headquarters_address_candidate"] = ", ".join(
                str(part) for part in address_parts if part
            )

        for field_name, value in structured_fields.items():
            if value:
                candidates.append({
                    "field_name": field_name,
                    "value": str(value),
                    "confidence": "medium",
                    "extraction_method": "json_ld"
                })

    return candidates


def extract_company_metadata(company_id):
    sources = get_company_sources(company_id)

    sources_processed = 0
    candidates_submitted = 0
    fields_found = set()

    for source in sources:

        if source["crawl_status"] != "success":
            continue

        html = source.get("page_html")

        if not html:
            continue

        sources_processed += 1

        candidates = identify_metadata_candidates(html)

        for candidate in candidates:

            add_extracted_fact(
                company_id=company_id,
                source_id=source["id"],
                field_name=candidate["field_name"],
                extracted_value=candidate["value"],
                extraction_method=candidate["extraction_method"],
                confidence=candidate["confidence"],
                review_status="pending", 
                evidence_snippet=candidate["value"]
            )

            candidates_submitted += 1
            fields_found.add(candidate["field_name"])

    return {
        "sources_processed": sources_processed,
        "candidates_submitted": candidates_submitted,
        "fields_found": sorted(fields_found)
    }

