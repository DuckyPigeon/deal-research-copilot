from urllib.parse import urlparse

from database.db import (
    get_company_sources,
    update_source_quality
)

# Known domains are deliberately explicit.
# Expand these lists as the project grows.

NEWS_DOMAINS = {
    "reuters.com",
    "apnews.com",
    "bloomberg.com",
    "cnbc.com",
    "ft.com",
    "wsj.com",
    "nytimes.com",
}

DIRECTORY_DOMAINS = {
    "crunchbase.com",
    "pitchbook.com",
    "zoominfo.com",
    "dnb.com",
}


def normalize_domain(url):
    """Extract a normalized hostname from a URL."""

    if not url:
        return None

    parsed = urlparse(
        url if "://" in url else f"https://{url}"
    )

    domain = (parsed.hostname or "").lower()

    if domain.startswith("www."):
        domain = domain[4:]

    return domain or None


def domain_matches(domain, known_domain):
    """Match a domain or one of its subdomains."""

    return (
        domain == known_domain
        or domain.endswith("." + known_domain)
    )


def classify_source(url, company_domain=None):
    """
    Classify a source using its domain.

    This evaluates source origin, not factual accuracy.
    """

    domain = normalize_domain(url)

    if not domain:
        return {
            "source_type": "unknown",
            "quality_label": "unknown",
            "explanation": "Could not identify the source domain."
        }

    # Official company website
    official_domain = normalize_domain(company_domain)

    if official_domain and domain_matches(
        domain,
        official_domain
    ):
        return {
            "source_type": "official_company",
            "quality_label": "high",
            "explanation": (
                "Source belongs to the company's official domain."
            )
        }

    # Government and regulatory sources
    if domain.endswith(".gov"):
        if domain == "sec.gov" or domain.endswith(".sec.gov"):
            return {
                "source_type": "regulatory_filing",
                "quality_label": "high",
                "explanation": (
                    "Source is hosted by the SEC, "
                    "a primary regulatory source."
                )
            }

        return {
            "source_type": "government_regulatory",
            "quality_label": "high",
            "explanation": (
                "Source belongs to a government domain."
            )
        }

    # Established news publications
    for known_domain in NEWS_DOMAINS:
        if domain_matches(domain, known_domain):
            return {
                "source_type": "established_news",
                "quality_label": "medium",
                "explanation": (
                    "Source matches a recognized news publisher."
                )
            }

    # Business directories and databases
    for known_domain in DIRECTORY_DOMAINS:
        if domain_matches(domain, known_domain):
            return {
                "source_type": "business_directory",
                "quality_label": "low",
                "explanation": (
                    "Source matches a business directory or database. "
                    "Verify important claims independently."
                )
            }

    # Unrecognized source
    return {
        "source_type": "unknown",
        "quality_label": "unknown",
        "explanation": (
            "Domain is not included in the current classification rules."
        )
    }


def classify_company_sources(company_id, company_domain):
    """
    Classify all sources belonging to a company
    and persist their classifications in SQLite.
    """

    sources = get_company_sources(company_id)

    results = []

    for source in sources:

        classification = classify_source(
            source["url"],
            company_domain
        )

        update_source_quality(
            source_id=source["id"],
            source_type=classification["source_type"],
            quality_label=classification["quality_label"],
            quality_explanation=classification["explanation"]
        )

        results.append({
            "source_id": source["id"],
            "url": source["url"],
            **classification
        })

    summary = {
        "sources_classified": len(results),
        "high": sum(
            result["quality_label"] == "high"
            for result in results
        ),
        "medium": sum(
            result["quality_label"] == "medium"
            for result in results
        ),
        "low": sum(
            result["quality_label"] == "low"
            for result in results
        ),
        "unknown": sum(
            result["quality_label"] == "unknown"
            for result in results
        )
    }

    return {
        "summary": summary,
        "results": results
    }
