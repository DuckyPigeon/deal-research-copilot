
from database.db import initialize_database, get_all_companies
from research.review import review_company

initialize_database()

companies = get_all_companies()

print("\nAVAILABLE COMPANIES")
print("-------------------")

for company in companies:
    print(
        f"{company['id']} {company['company_name']}"
    )

company_id = int(input("\nEnter company ID: "))

review_company(company_id)
