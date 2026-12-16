
from database.db import (
    initialize_database,
    get_all_companies,
    get_company_sources,
    get_company_facts
)

from research.extractor import extract_company_facts


def main():

    initialize_database()

    companies = get_all_companies()

    if not companies:
        print("No companies found. Run the crawler first.")
        return

    print("Available companies:")

    for company in companies:
        print(company["id"], company["company_name"])

    company_id = int(input("\nEnter company ID: "))

    company = next(
        (item for item in companies if item["id"] == company_id),
        None
    )

    if company is None:
        print("Company not found.")
        return

    sources = get_company_sources(company_id)

    successful_sources = [
        source for source in sources
        if source["crawl_status"] == "success"
    ]

    if not successful_sources:
        print("No successfully collected sources found.")
        return

    print("\nExtracting research candidates...\n")

    result = extract_company_facts(company_id)
    print("Sources processed:", result["sources_processed"])
    print("Candidates saved:", result["facts_extracted"])

    print("\nSAVED RESEARCH CANDIDATES")
    print("------------------------")

    facts = get_company_facts(company_id)

    for fact in facts:

        print("\nField:", fact["field_name"])
        print("Value:", fact["extracted_value"])
        print("Method:", fact["extraction_method"])
        print("Review:", fact["review_status"])
        print("Source:", fact["source_url"])

    print("\nEXTRACTION TEST COMPLETED!")


if __name__ == "__main__":
    main()
