
import re


NAVIGATION_PATTERNS = [
    r"\bback to carousel\b",
    r"\bcarousel navigation controls\b",
    r"\bprevious slide\b",
    r"\bnext slide\b",
    r"\bprevious\b",
    r"\bnext\b",
    r"\btalk with an expert\b",
    r"\bcontact a sales partner\b",
    r"\bview all\b",
    r"\bexplore .* stories\b",
    r"\bshop now\b",
    r"\blearn more\b",
]

BOILERPLATE_PATTERNS = [
    r"\bprivacy policy\b",
    r"\bterms of service\b",
    r"\ball rights reserved\b",
    r"\bcookie settings\b",
    r"\bsubscribe to our newsletter\b",
    r"\bsign me up\b",
]

PROMOTIONAL_PATTERNS = [
    r"\blimited time offer\b",
    r"\bwhile supplies last\b",
    r"\bsubject to availability\b",
    r"\bsee terms and conditions\b",
    r"\badditional restrictions apply\b",
]

SUBSTANTIVE_PATTERNS = [
    r"\bprovides\b",
    r"\boffers\b",
    r"\bdevelops\b",
    r"\bmanufactures\b",
    r"\bdesigns\b",
    r"\boperates\b",
    r"\bspecializes in\b",
    r"\bheadquartered in\b",
    r"\bfounded in\b",
    r"\bacquired\b",
    r"\bsubsidiary\b",
    r"\bproducts?\b",
    r"\bservices?\b",
    r"\bsoftware\b",
    r"\bplatform\b",
]


def matches_any(patterns, text):
    return any(
        re.search(pattern, text, re.IGNORECASE)
        for pattern in patterns
    )


def classify_claim_quality(field_name, value):
    """
    Classify claim readability without modifying or deleting
    the original claim or its supporting evidence.
    """

    text = re.sub(r"\s+", " ", value or "").strip()
    normalized = text.casefold()

    reasons = []

    if not text:
        return {
            "quality_status": "needs_review",
            "quality_reasons": ["Claim is empty."],
        }

    has_navigation = matches_any(NAVIGATION_PATTERNS, normalized)
    has_boilerplate = matches_any(BOILERPLATE_PATTERNS, normalized)
    has_promotion = matches_any(PROMOTIONAL_PATTERNS, normalized)
    has_substance = matches_any(SUBSTANTIVE_PATTERNS, normalized)

    if len(text) > 500:
        reasons.append("Claim is unusually long.")

    if has_navigation:
        reasons.append("Navigation or webpage interface text detected.")

    if has_boilerplate:
        reasons.append("Website boilerplate detected.")

    if has_promotion:
        reasons.append("Promotional or purchasing language detected.")

    if has_navigation or has_boilerplate:
        if has_substance:
            status = "mixed_content"
        else:
            status = "likely_noise"

    elif has_promotion:
        status = "needs_review"

    elif len(text) > 500:
        status = "needs_review"

    else:
        status = "clean"

    if not reasons:
        reasons.append("No obvious readability issues detected.")

    return {
        "quality_status": status,
        "quality_reasons": reasons,
    }


if __name__ == "__main__":

    examples = [
        (
            "business_description_candidate",
            "Microsoft develops software and cloud computing solutions."
        ),
        (
            "business_description_candidate",
            "Back to carousel navigation controls Pricing options "
            "Talk with an expert. Microsoft 365 Education offers "
            "flexible plans for schools."
        ),
        (
            "business_description_candidate",
            "Privacy Policy. Cookie Settings. All rights reserved."
        ),
        (
            "product_service_candidate_enriched",
            "Microsoft offers Microsoft 365 and Azure cloud services."
        ),
        (
            "business_description_candidate",
            "Products available for a limited time offer."
        ),
    ]

    for field_name, value in examples:
        result = classify_claim_quality(field_name, value)

        print("\nCLAIM:", value)
        print("STATUS:", result["quality_status"])
        print("REASONS:", result["quality_reasons"])
