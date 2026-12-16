
from database.db import get_company_sources, get_company_facts
from research.extractor import get_evidence_snippet

COMPANY_ID = 1

sources = get_company_sources(COMPANY_ID)
facts = get_company_facts(COMPANY_ID)

print("\nSOURCE DIAGNOSTICS")
print("------------------")
print("Total sources:", len(sources))

sources_with_text = [
    source for source in sources
    if source.get("page_text")
]

print("Sources with page text:", len(sources_with_text))

if sources:
    source = sources[0]
    print("First source:", source.get("url"))
    print("First source text length:", len(source.get("page_text") or ""))

print("\nFACT DIAGNOSTICS")
print("----------------")
print("Total facts:", len(facts))

facts_with_source = [
    fact for fact in facts
    if fact.get("source_id") is not None
]

print("Facts linked to sources:", len(facts_with_source))

print("\nEVIDENCE MATCH TEST")
print("-------------------")

if facts_with_source and sources:
    fact = facts_with_source[0]

    matching_source = next(
        (
            source for source in sources
            if source["id"] == fact["source_id"]
        ),
        None
    )

    if matching_source:
        snippet = get_evidence_snippet(
            matching_source.get("page_text"),
            fact["extracted_value"]
        )

        print("Fact:", fact["field_name"])
        print("Value:", fact["extracted_value"])
        print("Source text available:", bool(matching_source.get("page_text")))
        print("Evidence match:", bool(snippet))
        print("Snippet:", snippet)
    else:
        print("Could not find the fact's source.")

print("\nDIAGNOSTIC COMPLETED!")
