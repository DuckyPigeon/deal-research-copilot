
from database.db import (
    initialize_database,
    add_company,
    get_company_sources
)

from research.crawler import collect_company_website


def main():

    initialize_database()

    company = add_company(
        company_name="Example Domain",
        website="https://example.com",
        domain="example.com",
        industry="Test"
    )

    print("\nStarting website crawler...\n")

    results = collect_company_website(
        company_id=company["id"],
        website=company["website"],
        max_pages=5,
        delay_seconds=1.0
    )

    print("\nCRAWL SUMMARY")
    print("------------------------")
    print("Attempted:", results["pages_attempted"])
    print("Saved:", results["pages_saved"])
    print("Failed:", results["pages_failed"])
    print("Skipped:", results["pages_skipped"])

    print("\nSAVED SOURCES")

    sources = get_company_sources(company["id"])

    for source in sources:
        print("\nTitle:", source["title"])
        print("URL:", source["url"])
        print("Status:", source["crawl_status"])

        if source["page_text"]:
            print("Text preview:", source["page_text"][:200])

    print("\nCRAWLER TEST COMPLETED!")


if __name__ == "__main__":
    main()
