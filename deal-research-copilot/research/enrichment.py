import re
from research.extractor import get_evidence_snippet
from research.relevance_filter import classify_candidate
from difflib import SequenceMatcher

from database.db import (
    get_company_sources,
    add_extracted_fact
)


# --------------------------------
# EXTRACTION RULES
# --------------------------------

RULES = {
    "business_description_candidate": {
        "patterns": [
            r"\bprovides\b",
            r"\boffers\b",
            r"\bdevelops\b",
            r"\bspecializes in\b",
            r"\bdelivers\b",
            r"\boperates\b"
        ],
        "confidence": "medium"
    },

    "product_service_candidate_enriched": {
        "patterns": [
            r"\bproducts?\b",
            r"\bservices?\b",
            r"\bplatforms?\b",
            r"\bsoftware\b",
            r"\bsolutions?\b",
            r"\bapplications?\b",
            r"\btechnologies\b"
        ],
        "confidence": "medium"
    },

    "headquarters_candidate": {
        "patterns": [
            r"\bheadquartered in\b",
            r"\bheadquarters in\b",
            r"\bbased in\b"
        ],
        "confidence": "medium"
    },

    "founded_year_candidate": {
        "patterns": [
            r"\bfounded in (?:19|20)\d{2}\b",
            r"\bestablished in (?:19|20)\d{2}\b"
        ],
        "confidence": "medium"
    }
}


IRRELEVANT_PHRASES = [
    "example domain",
    "this is not a service",
    "avoid relying on it for testing",
    "all rights reserved",
    "privacy policy",
    "terms of service",
    "enable javascript"
]

SIMILARITY_THRESHOLD = 0.88


# --------------------------------
# TEXT PROCESSING
# --------------------------------

def clean_sentence(sentence):
    """Normalize whitespace without changing the original wording."""

    return re.sub(r"\s+", " ", sentence).strip()


def normalize_candidate(field_name, value):
    """
    Create a comparison key for duplicate detection.

    Preserves the original candidate text for database storage.
    """

    normalized = clean_sentence(value).casefold()

    # Normalize punctuation and repeated whitespace.
    normalized = re.sub(r"[^\w\s]", "", normalized)
    normalized = re.sub(r"\s+", " ", normalized).strip()

    return field_name, normalized

def compare_candidates(field_name, value_a, value_b):
    """
    Compare two candidates from the same research field.
    Returns a similarity score between 0 and 1.
    """

    normalized_a = normalize_candidate(
        field_name, value_a
    )[1]

    normalized_b = normalize_candidate(
        field_name, value_b
    )[1]

    return SequenceMatcher(
        None,
        normalized_a,
        normalized_b
    ).ratio()




def split_into_sentences(text):
    """Split webpage text into cleaner, manageable research candidates."""

    if not text:
        return []

    # Normalize common webpage artifacts.
    text = text.replace("\xa0", " ")
    text = re.sub(r"[\u200b-\u200f\ufeff]", "", text)
    text = re.sub(r"\s+", " ", text)

    # Split on sentence punctuation and common webpage separators.
    sentences = re.split(
        r"(?<=[.!?])\s+|(?<=\|)\s+|(?<=;)\s+",
        text
    )

    cleaned = []

    NAVIGATION_PHRASES = [
        "previous slide",
        "next slide",
        "read the full story",
        "back to",
        "shop now",
        "sign up",
        "learn more",
        "go to",
        "translate to english",
        "learn about protection plans",
    ]

    for sentence in sentences:
        sentence = clean_sentence(sentence)

        if len(sentence) < 35:
            continue

        if len(sentence) > 500:
            continue

        normalized = sentence.casefold()

        # Reject obvious navigation fragments.
        if any(
            phrase in normalized
            for phrase in NAVIGATION_PHRASES
        ):
            continue

        # Preserve the existing irrelevant-content checks.
        if any(
            phrase in normalized
            for phrase in IRRELEVANT_PHRASES
        ):
            continue

        cleaned.append(sentence)

    return cleaned



def identify_candidates(sentence):
    """Identify candidate research fields using deterministic rules."""

    candidates = []

    normalized = sentence.lower()

    for field_name, rule in RULES.items():

        matches = [
            pattern
            for pattern in rule["patterns"]
            if re.search(pattern, normalized)
        ]

        if matches:
            candidates.append({
                "field_name": field_name,
                "value": sentence,
                "confidence": rule["confidence"],
                "extraction_method": "enrichment_rule_based"
            })

    return candidates


# --------------------------------
# COMPANY ENRICHMENT
# --------------------------------


def extract_company_enrichment(company_id: int):
    """Extract and filter structured research candidates."""
    
    sources = get_company_sources(company_id)

    sources_processed = 0
    candidates_submitted = 0
    relevant_candidates = 0
    low_relevance_candidates = 0
    excluded_candidates = 0

    fields_found = set()
    filtered_candidates = []

    seen_candidates = set()
    duplicates_skipped = 0

    unique_candidates = []
    near_duplicate_candidates = []

    for source in sources:

        if source["crawl_status"] != "success":
            continue

        page_text = source.get("page_text")

        if not page_text:
            continue

        sources_processed += 1

        sentences = split_into_sentences(page_text)

        for sentence in sentences:

            candidates = identify_candidates(sentence)

            for candidate in candidates:

                classification = classify_candidate(
                    candidate["field_name"],
                    candidate["value"]
                )

                relevance = classification["relevance"]

                if relevance == "excluded":
                    excluded_candidates += 1

                    filtered_candidates.append({
                        "field_name": candidate["field_name"],
                        "value": candidate["value"],
                        "relevance": relevance,
                        "reason": classification["reason"]
                    })

                    continue

                if relevance == "low_relevance":
                    low_relevance_candidates += 1

                    filtered_candidates.append({
                        "field_name": candidate["field_name"],
                        "value": candidate["value"],
                        "relevance": relevance,
                        "reason": classification["reason"]
                    })

                    continue

                candidate_key = (
                    source["id"],
                    *normalize_candidate(
                        candidate["field_name"],
                        candidate["value"]
                    )
                )

                if candidate_key in seen_candidates:
                    duplicates_skipped += 1
                    continue

                seen_candidates.add(candidate_key)

                for previous in unique_candidates:

                    if previous["field_name"] != candidate["field_name"]:
                        continue

                    similarity = compare_candidates(
                        candidate["field_name"],
                        candidate["value"],
                        previous["value"]
                    )

                    if similarity >= SIMILARITY_THRESHOLD:
                        near_duplicate_candidates.append({
                            "field_name": candidate["field_name"],
                            "candidate": candidate["value"],
                            "similar_candidate": previous["value"],
                            "candidate_source_id": source["id"],
                            "similar_source_id": previous["source_id"],
                            "similarity": round(similarity, 3)
                        })

                unique_candidates.append({
                    "field_name": candidate["field_name"],
                    "value": candidate["value"],
                    "source_id": source["id"]
                })


                

                add_extracted_fact(
                    company_id=company_id,
                    source_id=source["id"],
                    field_name=candidate["field_name"],
                    extracted_value=candidate["value"],
                    extraction_method=candidate["extraction_method"],
                    confidence=candidate["confidence"],
                    review_status="pending",
                    evidence_snippet=get_evidence_snippet(
                        page_text,
                        candidate["value"]
                    )
                )

                candidates_submitted += 1
                relevant_candidates += 1

                fields_found.add(candidate["field_name"])

    total_classified = (
        relevant_candidates
        + low_relevance_candidates
        + excluded_candidates
    )

    return {
        "sources_processed": sources_processed,
        "candidates_submitted": candidates_submitted,
        "relevant_candidates": relevant_candidates,
        "low_relevance_candidates": low_relevance_candidates,
        "excluded_candidates": excluded_candidates,
        "total_classified": total_classified,
        "fields_found": sorted(fields_found),
        "filtered_candidates": filtered_candidates,
        "duplicates_skipped": duplicates_skipped,
        "near_duplicate_candidates": near_duplicate_candidates,
    }
