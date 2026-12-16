
from database.db import get_all_companies
from research.prioritization import prioritize_research


#companies = get_all_companies()

companies = get_all_companies()

company = next(
    (c for c in companies if c["company_name"] == "Microsoft"),
    None
)

if company is None:
    print("Microsoft not found.")

else:
    result = prioritize_research(company["id"])

    print("\nRESEARCH PRIORITIZATION")
    print("-----------------------")

    print("Company:", company["company_name"])
    print("\nSUMMARY")
    print(result["summary"])

    print("\nFIELD PRIORITIES")

    for item in result["priorities"]:
        print(
            item["field_name"],
            "|",
            item["status"],
            "|",
            item["priority"],
            "|",
            item["explanation"]
        )