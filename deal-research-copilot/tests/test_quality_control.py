
from database.db import (
    initialize_database,
    get_all_companies
)

from research.quality_control import run_quality_control


def main():

    initialize_database()

    companies = get_all_companies()

    print("Available companies:")

    for company in companies:
        print(company["id"], company["company_name"])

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

    print("\nRunning quality control...")

    results = run_quality_control(company_id)

    print("\nQUALITY CONTROL SUMMARY")
    print("------------------------")

    print("Sources checked:", results["sources_checked"])
    print("Candidates checked:", results["candidates_checked"])

    print("\nCANDIDATE ASSESSMENTS")

    for item in results["candidate_results"]:
        print(
            item["field_name"],
            "|",
            item["confidence"],
            "|",
            item["explanation"]
        )

    print("\nRESEARCH ISSUES")

    for issue in results["issues"]:
        print("-", issue)

    print("\nQUALITY CONTROL COMPLETED!")


if __name__ == "__main__":
    main()
