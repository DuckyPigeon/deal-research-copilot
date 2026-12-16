
from database.db import (
    initialize_database,
    get_company_sources
)

from research.source_quality import (
    classify_company_sources
)

COMPANY_ID = 1
COMPANY_DOMAIN = "microsoft.com"

initialize_database()

result = classify_company_sources(
    COMPANY_ID,
    COMPANY_DOMAIN
)

print("\nCOMPANY SOURCE CLASSIFICATION")
print("-----------------------------")

for key, value in result["summary"].items():
    print(f"{key}: {value}")

print("\nCLASSIFIED SOURCES")
print("------------------")

for source in result["results"]:
    print("\nURL:", source["url"])
    print("Type:", source["source_type"])
    print("Quality:", source["quality_label"])
    print("Explanation:", source["explanation"])

print("\nDATABASE VERIFICATION")
print("---------------------")

sources = get_company_sources(COMPANY_ID)

for source in sources:
    print(
        source["url"],
        "|",
        source["source_type"],
        "|",
        source["quality_label"]
    )

print("\nCLASSIFICATION TEST COMPLETED!")
