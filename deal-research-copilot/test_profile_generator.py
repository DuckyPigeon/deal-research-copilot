
from database.db import (
    initialize_database,
    get_all_companies
)

from research.profile_generator import export_company_profile


def main():

    initialize_database()

    companies = get_all_companies()

    print("AVAILABLE COMPANIES")

    for company in companies:
        print(
            company["id"],
            company["company_name"]
        )

    company_id = input("\nEnter company ID: ")

    if not company_id.isdigit():
        print("Invalid company ID.")
        return

    company_id = int(company_id)

    if not any(
        item["id"] == company_id
        for item in companies
    ):
        print("Company not found.")
        return

    print("\nGenerating company profile...")

    output_path, profile = export_company_profile(company_id)

    print("\nCOMPANY PROFILE SUMMARY")
    print("------------------------")

    print(
        "Company:",
        profile["company_overview"]["company_name"]
    )

    print(
        "Sources:",
        profile["summary"]["total_sources"]
    )

    print(
        "Verified facts:",
        profile["summary"]["verified_facts"]
    )

    print(
        "Unverified candidates:",
        profile["summary"]["unverified_candidates"]
    )

    print(
        "Open research gaps:",
        profile["summary"]["open_research_gaps"]
    )

    print("\nPROFILE SECTIONS")

    for section in profile:
        print("-", section)

    print("\nPROFILE EXPORTED TO:")
    print(output_path)

    print("\nPROFILE GENERATION COMPLETED!")


if __name__ == "__main__":
    main()

