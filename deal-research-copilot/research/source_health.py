
def assess_source_health(source):
    """
    Assess collection status and content availability
    independently from source quality.
    """

    crawl_status = (source.get("crawl_status") or "pending").lower()
    page_text = source.get("page_text")

    has_content = bool(
        isinstance(page_text, str) and page_text.strip()
    )

    if has_content:
        content_status = "available"
        content_explanation = (
            "Page text was successfully captured and is available for research."
        )
    else:
        content_status = "unavailable"
        content_explanation = (
            "No usable page text is currently stored for this source."
        )

    if crawl_status == "success" and has_content:
        health_status = "usable"
        health_explanation = (
            "Crawl succeeded and page text is available."
        )

    elif crawl_status == "success" and not has_content:
        health_status = "empty_content"
        health_explanation = (
            "Crawl succeeded, but no usable page text was captured."
        )

    elif crawl_status == "failed":
        health_status = "crawl_failed"
        health_explanation = (
            "The crawler could not successfully retrieve this source."
        )

    elif crawl_status == "skipped":
        health_status = "skipped"
        health_explanation = (
            "This source was skipped during collection."
        )

    else:
        health_status = "pending"
        health_explanation = (
            "This source has not completed collection."
        )

    return {
        "content_status": content_status,
        "content_explanation": content_explanation,
        "health_status": health_status,
        "health_explanation": health_explanation
    }
