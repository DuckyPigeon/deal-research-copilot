
import re


# --------------------------------
# CLEARLY IRRELEVANT CONTENT
# --------------------------------

EXCLUSION_PATTERNS = [
    # Purchase eligibility and transaction restrictions
    r"\bcustomer is eligible only if\b",
    r"\bexcludes ro(g)? xbox ally\b",
    r"\bnot valid on prior orders\b",
    r"\bwithin \d+ days after\b",
    r"\bper eligible customer purchase\b",
    r"\bprice adjustment must be requested\b",

    # Website navigation and unrelated page content
    r"\bread the full story\b",
    r"\bprevious slide\b",
    r"\bnext slide\b",
    r"\bback to .* stories\b",
    r"\bshop now\b",
    r"\bbook a free shopping appointment\b",
    r"\bproducts microsoft apple google\b",


    r"\bmay not be combined with other offers\b",
    r"\breserves the right to modify or discontinue\b",
    r"\bnot valid on prior orders\b",
    r"\bcannot be transferred\b",
    r"\bredeemed for cash or gift cards\b",
    r"\bsold separately\b",
    r"\bsystem software uses significant storage space\b",
    r"\bavailable storage is subject to change\b",
    r"\btesting conducted by\b",
    r"\bpreproduction software\b",
    r"\ball rights reserved\b",
    r"\bprivacy policy\b",
    r"\bterms of service\b",
    r"\benable javascript\b",
    r"\bproducts that have been personalized or customized\b",
    r"^\s*and services/subscriptions\b",

    # Newsletter and signup forms
    r"\bstay informed about\b",
    r"\bsign me up\b",
    r"\bby clicking sign up\b",
    r"\bi agree that i would like to hear from\b",
    r"\bemail address\s*\(required\)",
    r"\blocation\s*\(required\)",
    r"\bsubscribe to\b",
    r"\bnewsletter\b",

    # Website navigation and form content
    r"\btranslate to english\b",
    r"\bare you looking for\b",
    r"\bgo to\b",
]

# --------------------------------
# LOW-RELEVANCE CONTENT
# --------------------------------

LOW_RELEVANCE_PATTERNS = [
    r"\bsee terms and conditions\b",
    r"\bsubject to availability\b",
    r"\bwhile supplies last\b",
    r"\bprices shown are\b",
    r"\bfor a limited time\b",
    r"\badditional restrictions apply\b",
    r"\bshipping and handling\b",
    r"\bsubscription required\b",
    r"\bfootnote\s*\d*\b",
    
    # Store policies and purchase conditions
    r"\breturn process\b",
    r"\bproduct returns?\b",
    r"\bprice adjustment\b",
    r"\beligible retailer\b",
    r"\bqualifying purchases?\b",
    r"\bterms of sale\b",
    r"\bactual savings\b",
    r"\bdiscounts?\b",
    r"\bsupplies limited\b",
    #r"\bavailability\b",
    r"\bpromotion dates\b",
    r"\bcheck the current offer\b",
    r"^\s*returns?:\s*available with eligible physical products\b",
    r"\blearn about protection plans\b",

    # Product shopping instructions
    r"\breview the product details\b",
    r"\bbefore making a purchase\b",
    r"\bselect a product\b",
]

# --------------------------------
# FIELD-SPECIFIC REQUIREMENTS
# --------------------------------

PRODUCT_KEYWORDS = [
    "product", "platform", "software", "solution",
    "service", "technology", "application",
    "device", "system", "cloud", "hardware",
    "surface", "microsoft 365", "copilot",
    "windows", "azure", "teams",
    "reading progress", "learning tools", "education platform",
]

DESCRIPTION_KEYWORDS = [
    "provides", "offers", "develops",
    "specializes", "delivers", "operates",
    "designs", "manufactures", "sells"
]

PRODUCT_LEVEL_PATTERNS = [
    r"\bsurface pro\b",
    r"\bsurface laptop\b",
    r"\bcopilot\+\s*pc\b",
    r"\bessentials bundle\b",
    r"\b\d{1,2}-inch\b",
    r"\bdevice purchase\b",
]

PURCHASE_POLICY_PATTERNS = [
    r"\breturn process\b",
    r"\bprice adjustment\b",
    r"\bprice protection\b",
    r"\bstudent discount\b",
    r"\beducation discount\b",
    r"\beligible retailer\b",
    r"\bqualifying purchases?\b",
    r"\bterms of sale\b",
    r"\bsubject to .* availability\b",
    r"\bactual savings\b",
    r"\bselect physical products\b",
]


def normalize_candidate(value):
    return re.sub(r"\s+", " ", value or "").strip()


def classify_candidate(field_name, value):
    """
    Classify candidate relevance independently
    from analyst verification.
    """

    sentence = normalize_candidate(value)
    normalized = sentence.casefold()

    if not sentence:
        return {
            "relevance": "excluded",
            "reason": "Candidate is empty."
        }

    if len(sentence) < 35:
        return {
            "relevance": "excluded",
            "reason": "Candidate is too short to provide useful context."
        }

    if len(sentence) > 500:
        return {
            "relevance": "low_relevance",
            "reason": "Candidate is unusually long and may contain mixed content."
        }

    for pattern in EXCLUSION_PATTERNS:
        if re.search(pattern, normalized):
            return {
                "relevance": "excluded",
                "reason": "Candidate matches a known legal, promotional, or boilerplate pattern."
            }

    for pattern in LOW_RELEVANCE_PATTERNS:
        if re.search(pattern, normalized):
            return {
                "relevance": "low_relevance",
                "reason": "Candidate contains promotional or supporting webpage language."
            }

    # Product and service candidates should contain
    # an identifiable product or service concept.
    if field_name in {
        "product_service_candidate",
        "product_service_candidate_enriched"
    }:
        if any(
            re.search(pattern, normalized)
            for pattern in PURCHASE_POLICY_PATTERNS
        ):
            return {
                "relevance": "low_relevance",
                "reason": "Candidate describes a purchase policy, discount, or transaction condition rather than a product or service."
            }

        if not any(
            keyword in normalized
            for keyword in PRODUCT_KEYWORDS
        ):
            return {
                "relevance": "low_relevance",
                "reason": "No recognizable product or service terminology found."
            }

        # Business descriptions should communicate
    # actual company-level business activity.
    if field_name in {
        "business_description_candidate",
        "description_candidate"
    }:

        if any(
            re.search(pattern, normalized)
            for pattern in PRODUCT_LEVEL_PATTERNS
        ):
            return {
                "relevance": "low_relevance",
                "reason": "Candidate describes an individual product rather than the company's overall business."
            }

        if not any(
            keyword in normalized
            for keyword in DESCRIPTION_KEYWORDS
        ):
            return {
                "relevance": "low_relevance",
                "reason": "No recognizable business activity found."
            }

    return {
        "relevance": "relevant",
        "reason": "Candidate passed deterministic relevance checks."
    }

if __name__ == "__main__":
    test_candidates = [
        (
            "product_service_candidate_enriched",
            "Microsoft offers Surface devices with powerful Snapdragon processors."
        ),
        (
            "business_description_candidate",
            "Microsoft develops software and cloud computing solutions for businesses."
        ),
        (
            "business_description_candidate",
            "Microsoft reserves the right to modify or discontinue offers at any time."
        ),
        (
            "product_service_candidate_enriched",
            "System software uses significant storage space."
        ),
        (
            "product_service_candidate_enriched",
            "Microsoft Teams provides collaboration tools for businesses and schools."
        ),
        (
            "product_service_candidate_enriched",
            "Accessories, Microsoft 365, and some apps and software sold separately."
        ),
        (
            "business_description_candidate",
            "Testing conducted by Microsoft in August 2026 using preproduction software."
        ),

                (
            "product_service_candidate_enriched",
            "Stay informed about special deals, the latest products, and more from Microsoft Store."
        ),
        (
            "business_description_candidate",
            "Surface Laptop provides a traditional laptop experience with powerful performance and all-day productivity."
        ),
        (
            "product_service_candidate_enriched",
            "Microsoft Teams provides collaboration tools for businesses and schools."
        ),
        (
            "product_service_candidate_enriched",
            "Return process must be started within 60 days after customer receives the product."
        ),
        (
            "business_description_candidate",
            "Microsoft develops software and cloud computing solutions for businesses."
        ),



                (
            "product_service_candidate_enriched",
            "Microsoft Teams Enterprise connects customers through video, chat, and phone for organizations with more than 300 people."
        ),
        (
            "product_service_candidate_enriched",
            "Microsoft Reading Progress helps students improve their English reading fluency through guided practice."
        ),
        (
            "product_service_candidate_enriched",
            "Customer is eligible only if the product is in stock for purchase at Microsoft Store."
        ),
        (
            "product_service_candidate_enriched",
            "Microsoft Store Price Adjustment is valid on qualifying physical consumer products for 60 days."
        ),
        (
            "product_service_candidate_enriched",
            "Microsoft Azure provides cloud computing, storage, and application hosting services."
        ),
        (
            "product_service_candidate_enriched",
            "Microsoft develops enterprise software and cloud platforms used by businesses worldwide."
        ),
    ]

    for field_name, value in test_candidates:
        result = classify_candidate(field_name, value)

        print("\nFIELD:", field_name)
        print("VALUE:", value)
        print("RELEVANCE:", result["relevance"])
        print("REASON:", result["reason"])
