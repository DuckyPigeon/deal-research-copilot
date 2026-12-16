
from database.db import (
    initialize_database,
    get_all_companies,
    get_company_facts
)

from research.enrichment import extract_company_enrichment

initialize_database()

companies = get_all_companies()

print("\nAVAILABLE COMPANIES")
print("-------------------")

for company in companies:
    print(f"{company['id']} {company['company_name']}")

company_id = int(input("\nEnter company ID: "))

print("\nRUNNING COMPANY ENRICHMENT...")

result = extract_company_enrichment(company_id)

# --------------------------------
# ENRICHMENT SUMMARY
# --------------------------------

print("\nENRICHMENT SUMMARY")
print("-------------------")

print(f"Sources processed: {result['sources_processed']}")
print(f"Total classified: {result['total_classified']}")
print(f"Relevant candidates: {result['relevant_candidates']}")
print(f"Low relevance candidates: {result['low_relevance_candidates']}")
print(f"Excluded candidates: {result['excluded_candidates']}")
print(f"Candidates submitted: {result['candidates_submitted']}")

# --------------------------------
# IDENTIFIED FIELDS
# --------------------------------

print("\nFIELDS IDENTIFIED")
print("-----------------")

for field in result["fields_found"]:
    print(f"- {field}")

# --------------------------------
# FILTERED CANDIDATES
# --------------------------------

print("\nFILTERED CANDIDATES")
print("-------------------")

if result["filtered_candidates"]:

    for candidate in result["filtered_candidates"]:

        print(f"\nField: {candidate['field_name']}")
        print(f"Value: {candidate['value']}")
        print(f"Relevance: {candidate['relevance']}")
        print(f"Reason: {candidate['reason']}")

else:
    print("No candidates were filtered.")

# --------------------------------
# SAVED ENRICHMENT CANDIDATES
# --------------------------------

print("\nSAVED ENRICHMENT CANDIDATES")
print("---------------------------")

facts = get_company_facts(company_id)

saved_count = 0
display_limit = 15
displayed = 0

for fact in facts:

    if fact["extraction_method"] == "enrichment_rule_based":

        saved_count += 1

        if displayed >= display_limit:
            continue

        displayed += 1

        print(f"\nField: {fact['field_name']}")
        print(f"Value: {fact['extracted_value']}")
        print(f"Confidence: {fact['confidence']}")
        print(f"Review: {fact['review_status']}")
        print(f"Source: {fact['source_url']}")

        evidence = fact.get("evidence_snippet") or "Not available"

        if len(evidence) > 180:
            evidence = evidence[:180] + "..."

        print(f"Evidence: {evidence}")

print(f"\nTotal enrichment records in database: {saved_count}")

print(
    f"Duplicates skipped: {result['duplicates_skipped']}"
)

print("\nNEAR-DUPLICATE CANDIDATES")
print("-------------------------")

for item in result["near_duplicate_candidates"]:
    print(f"\nField: {item['field_name']}")
    print(f"Similarity: {item['similarity']}")
    print(f"Candidate: {item['candidate']}")
    print(f"Similar: {item['similar_candidate']}")
    print(
        f"Sources: {item['candidate_source_id']} "
        f"and {item['similar_source_id']}"
    )



print("\nENRICHMENT TEST COMPLETED!")
