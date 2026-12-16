
from database.db import (
    initialize_database,
    add_company,
    add_source,
    get_company_sources,
    add_extracted_fact,
    get_company_facts,
    add_research_gap,
    get_company_gaps
)


def main():
    initialize_database()

    print("Creating test company...")

    company = add_company(
        company_name="Microsoft",
        website="https://www.microsoft.com",
        domain="microsoft.com",
        industry="Software"
    )

    company_id = company["id"]

    print("Company ID:", company_id)

    # 1. Save a source
    print("\nTesting source storage...")

    source = add_source(
        company_id=company_id,
        url="https://www.microsoft.com/en-us/about",
        title="About Microsoft",
        http_status=200,
        crawl_status="success"
    )

    print("Saved source:", source["title"])

    # Test duplicate URL handling
    duplicate = add_source(
        company_id=company_id,
        url="https://www.microsoft.com/en-us/about",
        title="About Microsoft - Updated",
        http_status=200,
        crawl_status="success"
    )

    assert duplicate["id"] == source["id"]

    print("Source duplicate detection passed!")

    # 2. Save an extracted fact
    print("\nTesting extracted facts...")

    fact = add_extracted_fact(
        company_id=company_id,
        source_id=source["id"],
        field_name="business_description",
        extracted_value="Example test description.",
        extraction_method="manual_test"
    )

    print("Saved fact:", fact["field_name"])

    # 3. Save a research gap
    print("\nTesting research gaps...")

    gap = add_research_gap(
        company_id=company_id,
        field_name="ownership",
        description="Ownership information needs further research."
    )

    print("Saved gap:", gap["field_name"])

    # 4. Retrieve everything
    print("\nRetrieving research records...")

    sources = get_company_sources(company_id)
    facts = get_company_facts(company_id)
    gaps = get_company_gaps(company_id)

    assert len(sources) >= 1
    assert len(facts) >= 1
    assert len(gaps) >= 1

    print("\nSOURCES:")
    for item in sources:
        print(item["title"], item["url"])

    print("\nFACTS:")
    for item in facts:
        print(item["field_name"], item["extracted_value"])
        print("Source:", item["source_url"])

    print("\nRESEARCH GAPS:")
    for item in gaps:
        print(item["field_name"], item["description"])

    print("\nRESEARCH PERSISTENCE TEST PASSED!")


if __name__ == "__main__":
    main()
