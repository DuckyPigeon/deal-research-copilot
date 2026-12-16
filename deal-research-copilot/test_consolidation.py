
from database.db import get_all_companies
from research.claim_consolidation import consolidate_company_claims

companies = get_all_companies()

microsoft = next(
    (
        company for company in companies
        if company["company_name"].strip().casefold() == "microsoft"
    ),
    None
)

if not microsoft:
    raise RuntimeError("Microsoft was not found in the database.")

company_id = microsoft["id"]

print("\nMICROSOFT CLAIM CONSOLIDATION")
print("-----------------------------")
print("Company ID:", company_id)

# First run
first = consolidate_company_claims(company_id)

print("\nFIRST RUN")
print("---------")
print("Facts found:", first["total_facts_found"])
print("Rejected skipped:", first["rejected_facts_skipped"])
print("Eligible facts:", first["eligible_facts"])
print("Exact-match groups:", first["exact_match_groups_processed"])
print("Evidence links processed:", first["evidence_links_processed"])
print("Total claims:", first["total_consolidated_claims"])

print("\nSAMPLE CLAIMS")
print("-------------")

for claim in first["claims"][:10]:
    print("\nClaim:", claim["display_value"][:180])
    print("Field:", claim["field_name"])
    print("Supporting facts:", claim["supporting_fact_count"])
    print("Supporting sources:", claim["supporting_source_count"])

# Second run
second = consolidate_company_claims(company_id)

print("\nREPEAT-RUN TEST")
print("---------------")
print("First run claims:", first["total_consolidated_claims"])
print("Second run claims:", second["total_consolidated_claims"])

assert (
    first["total_consolidated_claims"]
    == second["total_consolidated_claims"]
)

# Verify evidence counts remain stable.
first_evidence_count = sum(
    claim["supporting_fact_count"]
    for claim in first["claims"]
)

second_evidence_count = sum(
    claim["supporting_fact_count"]
    for claim in second["claims"]
)

print("First evidence count:", first_evidence_count)
print("Second evidence count:", second_evidence_count)

assert first_evidence_count == second_evidence_count

print("\nMICROSOFT CONSOLIDATION TEST PASSED!")
