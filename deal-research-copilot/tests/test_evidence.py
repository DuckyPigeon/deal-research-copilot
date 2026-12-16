
from database.db import get_company_facts

COMPANY_ID = 1

facts = get_company_facts(COMPANY_ID)

print("\nEVIDENCE TEST SUMMARY")
print("--------------------")

print("Total facts:", len(facts))

with_evidence = [
    fact for fact in facts
    if fact.get("evidence_snippet")
]

without_evidence = [
    fact for fact in facts
    if not fact.get("evidence_snippet")
]

print("Facts with evidence:", len(with_evidence))
print("Facts without evidence:", len(without_evidence))

print("\nSAMPLE EVIDENCE RECORDS")
print("----------------------")

for fact in with_evidence[:5]:
    print("\nField:", fact["field_name"])
    print("Value:", fact["extracted_value"])
    print("Evidence:", fact["evidence_snippet"][:250])
    print("Review:", fact["review_status"])

print("\nEVIDENCE TEST COMPLETED!")
