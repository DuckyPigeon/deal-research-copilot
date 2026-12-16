
import hashlib
import ipaddress
import time
from collections import deque
from urllib.parse import urljoin, urlparse, urldefrag
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup

from database.db import add_source


USER_AGENT = "DealResearchCopilot/0.1"

# Paths likely to contain useful company information
PRIORITY_KEYWORDS = [
    "about",
    "company",
    "product",
    "service",
    "solution",
    "leadership",
    "management",
    "team",
    "news",
    "press",
    "acquisition"
]

# Avoid downloading non-webpage resources
IGNORED_EXTENSIONS = (
    ".pdf", ".jpg", ".jpeg", ".png", ".gif",
    ".svg", ".zip", ".doc", ".docx", ".xls",
    ".xlsx", ".mp4", ".mp3", ".css", ".js"
)


def normalize_url(url: str) -> str:
    """
    Remove fragments and trailing slashes for URL comparison.
    """
    url, _ = urldefrag(url)
    parsed = urlparse(url)

    path = parsed.path.rstrip("/") or "/"

    return parsed._replace(
        path=path,
        fragment=""
    ).geturl()


def is_public_web_url(url: str) -> bool:
    """
    Basic protection against crawling local/private IP addresses.
    """
    parsed = urlparse(url)

    if parsed.scheme not in ("http", "https"):
        return False

    if not parsed.hostname or parsed.username or parsed.password:
        return False

    hostname = parsed.hostname.lower()

    if hostname == "localhost" or hostname.endswith(".localhost"):
        return False

    try:
        address = ipaddress.ip_address(hostname)

        if not address.is_global:
            return False

    except ValueError:
        pass

    return True


def get_robots_parser(base_url: str, session: requests.Session):
    """
    Retrieve and parse robots.txt.
    Fail closed when access cannot be determined.
    """
    parsed = urlparse(base_url)

    robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"

    parser = RobotFileParser()
    parser.set_url(robots_url)

    try:
        response = session.get(robots_url, timeout=10)

        if response.status_code == 404:
            parser.parse([])
            return parser

        if response.status_code != 200:
            return None

        parser.parse(response.text.splitlines())
        return parser

    except requests.RequestException:
        return None


def page_priority(url: str) -> int:
    """
    Lower scores mean higher priority.
    """
    path = urlparse(url).path.lower()

    for index, keyword in enumerate(PRIORITY_KEYWORDS):
        if keyword in path:
            return index

    return len(PRIORITY_KEYWORDS)


def collect_company_website(
    company_id: int,
    website: str,
    max_pages: int = 10,
    delay_seconds: float = 1.0
):
    """
    Crawl a limited number of same-domain public webpages
    and save their contents in SQLite.
    """
    website = website.strip()

    if not website.startswith(("http://", "https://")):
        website = "https://" + website

    if not is_public_web_url(website):
        raise ValueError("Please provide a valid public website URL.")

    website = normalize_url(website)

    base_host = urlparse(website).hostname.lower()

    session = requests.Session()
    session.headers.update({
        "User-Agent": USER_AGENT
    })

    robots = get_robots_parser(website, session)

    if robots is None:
        raise RuntimeError(
            "Could not safely determine robots.txt permissions. "
            "Crawling stopped."
        )

    queue = deque([website])
    visited = set()

    results = {
        "pages_attempted": 0,
        "pages_saved": 0,
        "pages_failed": 0,
        "pages_skipped": 0,
        "sources": []
    }

    while queue and results["pages_attempted"] < max_pages:

        url = queue.popleft()
        url = normalize_url(url)

        if url in visited:
            continue

        visited.add(url)

        if not is_public_web_url(url):
            continue

        if urlparse(url).hostname.lower() != base_host:
            continue

        if urlparse(url).path.lower().endswith(IGNORED_EXTENSIONS):
            continue

        if not robots.can_fetch(USER_AGENT, url):
            add_source(
                company_id=company_id,
                url=url,
                crawl_status="skipped",
                error_message="Disallowed by robots.txt",
                page_html=response.text
            )

            results["pages_skipped"] += 1
            continue

        results["pages_attempted"] += 1
        visited.add(url)

        try:
            response = session.get(
                url,
                timeout=15,
                allow_redirects=True
            )

            response.raise_for_status()

            final_url = normalize_url(response.url)

            # Do not follow redirects outside the original hostname.
            if urlparse(final_url).hostname.lower() != base_host:
                raise ValueError("Redirected outside the original domain.")

            if "text/html" not in response.headers.get(
                "Content-Type", ""
            ).lower():
                add_source(
                    company_id=company_id,
                    url=url,
                    http_status=response.status_code,
                    crawl_status="skipped",
                    error_message="Response was not HTML."
                )

                results["pages_skipped"] += 1
                continue

            soup = BeautifulSoup(response.text, "html.parser")

            # Discover links before removing page navigation.
            discovered_links = []

            for link in soup.find_all("a", href=True):
                absolute_url = normalize_url(
                    urljoin(final_url, link["href"])
                )

                parsed_link = urlparse(absolute_url)

                if parsed_link.hostname != base_host:
                    continue

                if parsed_link.scheme not in ("http", "https"):
                    continue

                if parsed_link.path.lower().endswith(IGNORED_EXTENSIONS):
                    continue

                discovered_links.append(absolute_url)

            # Remove elements that usually contain boilerplate.
            for element in soup([
                "script",
                "style",
                "nav",
                "footer",
                "header",
                "noscript"
            ]):
                element.decompose()

            title = (
                soup.title.get_text(strip=True)
                if soup.title else None
            )

            page_text = soup.get_text(
                separator=" ",
                strip=True
            )

            # Normalize whitespace.
            page_text = " ".join(page_text.split())

            # Save a bounded amount of text per page.
            page_text = page_text[:50000]

            content_hash = hashlib.sha256(
                page_text.encode("utf-8")
            ).hexdigest()

            source = add_source(
                company_id=company_id,
                url=final_url,
                title=title,
                http_status=response.status_code,
                crawl_status="success",
                page_text=page_text,
                content_hash=content_hash
            )

            results["pages_saved"] += 1
            results["sources"].append(source)

            print("Collected:", final_url)

            # Discover new same-domain pages.
            candidates = sorted(
                set(discovered_links) - visited,
                key=page_priority
            )

            for candidate in candidates:
                if candidate not in queue:
                    queue.append(candidate)

        except (
            requests.RequestException,
            ValueError
        ) as error:

            add_source(
                company_id=company_id,
                url=url,
                crawl_status="failed",
                error_message=str(error)
            )

            results["pages_failed"] += 1

            print("Failed:", url, error)

        time.sleep(delay_seconds)

    session.close()

    return results
