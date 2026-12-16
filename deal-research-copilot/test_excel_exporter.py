
from database.db import initialize_database, get_all_companies
from research.excel_exporter import export_company_excel

initialize_database()

companies = get_all_companies()

print("\nAVAILABLE COMPANIES")
print("-------------------")

for company in companies:
    print(
        f'{company["id"]} {company["company_name"]}'
    )

company_id = int(input("\nEnter company ID: "))

print("\nGenerating Excel research workbook...")

output_path = export_company_excel(company_id)

print("\nEXCEL EXPORT SUMMARY")
print("-------------------")
print(f"Company ID: {company_id}")
print(f"Output file: {output_path}")

print("\nWORKBOOK TABS")
print("-------------")
print("- Company Overview")
print("- Verified Facts")
print("- Research Candidates")
print("- Sources")
print("- Research Gaps")

print("\nEXCEL EXPORT COMPLETED!")
