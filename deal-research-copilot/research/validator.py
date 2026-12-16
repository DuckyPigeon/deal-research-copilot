
from models.company import CompanyProfile


def validate_profile(profile: CompanyProfile) -> list[str]:
    """
    Check whether a company research profile
    has complete and traceable information.
    """

    issues = []

    source_urls = {
        source.url for source in profile.sources
    }

    if not profile.company_name:
        issues.append("Missing company name.")

    if not profile.sources:
        issues.append("No research sources provided.")

    if not profile.industry:
        issues.append("Industry classification missing.")

    if not profile.business_model:
        issues.append("Business model missing.")

    for claim in profile.claims:
        if not claim.source_urls:
            issues.append(
                f"Unsupported claim: {claim.claim}"
            )

        for url in claim.source_urls:
            if url not in source_urls:
                issues.append(
                    f"Claim references an unregistered source: {url}"
                )

    return issues
