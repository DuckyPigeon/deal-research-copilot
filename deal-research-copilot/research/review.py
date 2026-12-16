
from database.db import (
    get_connection,
    get_company,
    get_company_sources,
    get_company_facts,
    get_company_gaps
)


def get_source_context(source, candidate_value):
    """Find a useful excerpt from the original webpage."""

    page_text = source.get("page_text") or ""

    if not page_text:
        return "No saved webpage text available."

    value = str(candidate_value).strip()

    if value:
        position = page_text.lower().find(value.lower())

        if position >= 0:
            start = max(0, position - 250)
            end = min(len(page_text), position + len(value) + 350)

            return page_text[start:end]

    return page_text[:700]


def update_fact_status(fact_id, company_id, status):
    """Update an extracted fact's analyst review status."""

    allowed_statuses = {"verified", "rejected", "pending"}

    if status not in allowed_statuses:
        raise ValueError("Invalid fact review status.")

    with get_connection() as connection:
        connection.execute(
            """
            UPDATE extracted_facts
            SET review_status = ?
            WHERE id = ? AND company_id = ?
            """,
            (status, fact_id, company_id)
        )


def update_gap_status(gap_id, company_id, status):
    """Update the status of a research gap."""

    allowed_statuses = {"open", "resolved", "not_applicable"}

    if status not in allowed_statuses:
        raise ValueError("Invalid research gap status.")

    with get_connection() as connection:
        connection.execute(
            """
            UPDATE research_gaps
            SET status = ?
            WHERE id = ? AND company_id = ?
            """,
            (status, gap_id, company_id)
        )


def review_company(company_id):
    """Run an interactive analyst review for one company."""

    company = get_company(company_id)

    if company is None:
        raise ValueError("Company not found.")

    facts = get_company_facts(company_id)
    sources = get_company_sources(company_id)
    gaps = get_company_gaps(company_id)

    source_lookup = {
        source["id"]: source
        for source in sources
    }

    pending_facts = [
        fact for fact in facts
        if fact["review_status"] == "pending"
    ]

    open_gaps = [
        gap for gap in gaps
        if gap["status"] == "open"
    ]

    verified_count = 0
    rejected_count = 0
    resolved_gaps = 0
    not_applicable_gaps = 0

    print("\nANALYST REVIEW")
    print("------------------------")
    print(f"Company: {company['company_name']}")
    print(f"Pending candidates: {len(pending_facts)}")
    print(f"Open research gaps: {len(open_gaps)}")

    # --------------------------------
    # REVIEW CANDIDATE FACTS
    # --------------------------------

    for fact in pending_facts:

        source = source_lookup.get(fact["source_id"])

        print("\n" + "=" * 55)
        print("RESEARCH CANDIDATE")
        print("=" * 55)

        print(f"Fact ID: {fact['id']}")
        print(f"Field: {fact['field_name']}")
        print(f"Candidate: {fact['extracted_value']}")
        print(f"Confidence: {fact['confidence']}")
        print(f"Extraction method: {fact['extraction_method']}")

        if source:
            print(f"Source title: {source['title']}")
            print(f"Source URL: {source['url']}")

            print("\nSOURCE CONTEXT")
            print("------------------------")
            print(
                get_source_context(
                    source,
                    fact["extracted_value"]
                )
            )
        else:
            print("\nSource record unavailable.")

        print("\nREVIEW OPTIONS")
        print("[V] Verify candidate")
        print("[R] Reject candidate")
        print("[S] Skip candidate")
        print("[Q] Stop reviewing")

        choice = input("\nYour decision: ").strip().lower()

        if choice == "v":
            update_fact_status(
                fact["id"],
                company_id,
                "verified"
            )
            verified_count += 1
            print("Candidate marked as VERIFIED.")

        elif choice == "r":
            update_fact_status(
                fact["id"],
                company_id,
                "rejected"
            )
            rejected_count += 1
            print("Candidate marked as REJECTED.")

        elif choice == "q":
            print("Stopping candidate review.")
            break

        else:
            print("Candidate left unchanged.")

    # --------------------------------
    # REVIEW RESEARCH GAPS
    # --------------------------------

    print("\n" + "=" * 55)
    print("RESEARCH GAP REVIEW")
    print("=" * 55)

    for gap in open_gaps:

        print(f"\nGap ID: {gap['id']}")
        print(f"Field: {gap['field_name']}")
        print(f"Description: {gap['description']}")

        print("\n[G] Mark as resolved")
        print("[N] Mark as not applicable")
        print("[S] Skip")
        print("[Q] Stop reviewing")

        choice = input("\nYour decision: ").strip().lower()

        if choice == "g":
            update_gap_status(
                gap["id"],
                company_id,
                "resolved"
            )
            resolved_gaps += 1
            print("Research gap marked as RESOLVED.")

        elif choice == "n":
            update_gap_status(
                gap["id"],
                company_id,
                "not_applicable"
            )
            not_applicable_gaps += 1
            print("Research gap marked as NOT APPLICABLE.")

        elif choice == "q":
            print("Stopping research gap review.")
            break

        else:
            print("Research gap left unchanged.")

    # --------------------------------
    # REVIEW SUMMARY
    # --------------------------------

    print("\n" + "=" * 55)
    print("ANALYST REVIEW SUMMARY")
    print("=" * 55)

    print(f"Candidates verified: {verified_count}")
    print(f"Candidates rejected: {rejected_count}")
    print(f"Gaps resolved: {resolved_gaps}")
    print(f"Gaps not applicable: {not_applicable_gaps}")

    print("\nANALYST REVIEW COMPLETED!")
