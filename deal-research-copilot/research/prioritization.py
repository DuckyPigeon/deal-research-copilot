
from database.db import (
    get_company_facts,
    get_company_gaps
)



FIELD_PRIORITY = {
    "business_description": "high",
    "industry": "high",
    "headquarters": "high",
    "ownership": "high",
    "product_service_candidate": "high",
    #"products_services": "high",
    "revenue": "high",
    "employee_count": "medium",
    "founded_year": "medium",
    "key_customers": "medium",
    "competitors": "medium",
    "acquisition_history": "medium"
}



def prioritize_research(company_id):
    """
    Rank research needs using deterministic rules.

    This prioritizes research completeness, not
    company quality or investment attractiveness.
    """

    facts = get_company_facts(company_id)
    gaps = get_company_gaps(company_id)

    field_results = {}

    # Group candidates by field
    for fact in facts:

        field_name = fact["field_name"]

        if field_name not in field_results:
            field_results[field_name] = {
                "verified": [],
                "pending": [],
                "rejected": []
            }

        status = (
            fact.get("review_status") or "pending"
        ).lower()

        if status in field_results[field_name]:
            field_results[field_name][status].append(fact)

    priorities = []

    # Assess required fields
    for field_name, base_priority in FIELD_PRIORITY.items():

        candidates = field_results.get(
            field_name,
            {
                "verified": [],
                "pending": [],
                "rejected": []
            }
        )

        if candidates["verified"]:

            status = "complete"
            priority = "complete"
            explanation = "At least one candidate has been verified."

        elif candidates["pending"]:

            status = "pending"
            priority = "medium"
            explanation = "Candidate exists but requires analyst review."

        elif candidates["rejected"]:

            status = "rejected"
            priority = "high"
            explanation = "All available candidates were rejected."

        else:

            status = "missing"
            priority = base_priority
            explanation = "No research candidate has been identified."

        priorities.append({
            "field_name": field_name,
            "status": status,
            "priority": priority,
            "explanation": explanation,
            "verified_count": len(candidates["verified"]),
            "pending_count": len(candidates["pending"]),
            "rejected_count": len(candidates["rejected"])
        })

    # Add existing open research gaps
    open_gaps = [
        gap for gap in gaps
        if gap.get("status") == "open"
    ]

    summary = {
        "high": sum(
            item["priority"] == "high"
            for item in priorities
        ),
        "medium": sum(
            item["priority"] == "medium"
            for item in priorities
        ),
        "complete": sum(
            item["priority"] == "complete"
            for item in priorities
        ),
        "open_gaps": len(open_gaps)
    }

    return {
        "summary": summary,
        "priorities": priorities,
        "open_gaps": open_gaps
    }
