
from database.db import get_connection

from database.db import get_connection, initialize_database

initialize_database()

with get_connection() as connection:
    print("DATABASE LOCATION:")
    print(connection.execute("PRAGMA database_list").fetchall()[0]["file"])

with get_connection() as connection:

    columns = connection.execute(
        "PRAGMA table_info(extracted_facts)"
    ).fetchall()

    print("\nEXTRACTED FACTS DATABASE COLUMNS")
    print("--------------------------------")

    for column in columns:
        print(column["name"])

    row = connection.execute(
        "SELECT * FROM extracted_facts LIMIT 1"
    ).fetchone()

    print("\nEXISTING RECORD KEYS")
    print("--------------------")

    if row:
        print(list(row.keys()))

    print("\nSCHEMA TEST COMPLETED!")




#temp
from database.db import (
    get_all_companies,
    get_company_facts,
    add_research_claim,
    link_claim_evidence,
    get_company_claims
)

companies = get_all_companies()

if not companies:
    raise RuntimeError("No companies available for testing.")

company = companies[0]
company_id = company["id"]

facts = get_company_facts(company_id)

if not facts:
    raise RuntimeError("No extracted facts available for testing.")

fact = facts[0]

claim = add_research_claim(
    company_id=company_id,
    field_name=fact["field_name"],
    display_value=fact["extracted_value"]
)

link = link_claim_evidence(
    claim_id=claim["id"],
    fact_id=fact["id"]
)

claims = get_company_claims(company_id)

print("\nCLAIM TEST")
print("----------")
print("Company:", company["company_name"])
print("Claim ID:", claim["id"])
print("Claim:", claim["display_value"])
print("Evidence link:", link["id"])

for item in claims:
    if item["id"] == claim["id"]:
        print("Supporting facts:", item["supporting_fact_count"])
        print("Supporting sources:", item["supporting_source_count"])
        print("Evidence records:", len(item["evidence"]))

