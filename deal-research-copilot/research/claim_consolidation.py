
from collections import defaultdict

from database.db import (
    get_company,
    get_company_facts,
    add_research_claim,
    link_claim_evidence,
    get_company_claims,
    normalize_claim,
)


def consolidate_company_claims(
    company_id: int,
    include_rejected: bool = False
):
    """
    Consolidate exact-match extracted facts into research claims.

    Original extracted facts remain unchanged.

    By default, rejected facts are excluded.
    Similar but differently worded claims remain separate.
    """

    company = get_company(company_id)

    if not company:
        raise ValueError("Company does not exist.")

    facts = get_company_facts(company_id)

    grouped_facts = defaultdict(list)

    rejected_skipped = 0

    # Group facts by field and normalized value.
    for fact in facts:

        if (
            fact["review_status"] == "rejected"
            and not include_rejected
        ):
            rejected_skipped += 1
            continue

        normalized_value = normalize_claim(
            fact["extracted_value"]
        )

        group_key = (
            fact["field_name"],
            normalized_value
        )

        grouped_facts[group_key].append(fact)

    claims_processed = 0
    evidence_links_processed = 0

    # Create one claim for each exact-match group.
    for (field_name, normalized_value), grouped in grouped_facts.items():

        display_value = grouped[0]["extracted_value"]

        claim = add_research_claim(
            company_id=company_id,
            field_name=field_name,
            display_value=display_value,
            consolidation_method="exact"
        )

        claims_processed += 1

        # Attach every original fact to the claim.
        for fact in grouped:

            link_claim_evidence(
                claim_id=claim["id"],
                fact_id=fact["id"]
            )

            evidence_links_processed += 1

    claims = get_company_claims(company_id)

    return {
        "company_id": company_id,
        "company_name": company["company_name"],
        "total_facts_found": len(facts),
        "rejected_facts_skipped": rejected_skipped,
        "eligible_facts": sum(
            len(group) for group in grouped_facts.values()
        ),
        "exact_match_groups_processed": claims_processed,
        "evidence_links_processed": evidence_links_processed,
        "total_consolidated_claims": len(claims),
        "claims": claims,
    }
