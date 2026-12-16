
import requests
from bs4 import BeautifulSoup
from datetime import datetime, timezone


def collect_website(url: str) -> dict:
    """
    Retrieve and extract text from one public webpage.
    """

    headers = {
        "User-Agent": "DealResearchCopilot/0.1 (research prototype)"
    }

    try:
        response = requests.get(
            url,
            headers=headers,
            timeout=15
        )

        response.raise_for_status()

        content_type = response.headers.get(
            "Content-Type", ""
        )

        if "text/html" not in content_type.lower():
            raise ValueError("URL did not return an HTML page.")

        soup = BeautifulSoup(response.text, "html.parser")

        # Remove irrelevant page elements
        for element in soup([
            "script",
            "style",
            "nav",
            "footer",
            "header"
        ]):
            element.decompose()

        title = (
            soup.title.get_text(strip=True)
            if soup.title else "Untitled page"
        )

        text = soup.get_text(
            separator=" ",
            strip=True
        )

        return {
            "url": url,
            "title": title,
            "content": text[:15000],
            "retrieved_at": datetime.now(
                timezone.utc
            ).isoformat(),
            "status": "success"
        }

    except (requests.RequestException, ValueError) as error:

        return {
            "url": url,
            "title": None,
            "content": None,
            "retrieved_at": datetime.now(
                timezone.utc
            ).isoformat(),
            "status": "error",
            "error": str(error)
        }
