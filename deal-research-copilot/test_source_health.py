
from research.source_health import assess_source_health

test_cases = [
    {
        "name": "Successful crawl with content",
        "source": {
            "crawl_status": "success",
            "page_text": "Microsoft Surface devices and services."
        },
        "expected": "usable"
    },
    {
        "name": "Successful crawl without content",
        "source": {
            "crawl_status": "success",
            "page_text": None
        },
        "expected": "empty_content"
    },
    {
        "name": "Failed crawl",
        "source": {
            "crawl_status": "failed",
            "page_text": None
        },
        "expected": "crawl_failed"
    },
    {
        "name": "Skipped crawl",
        "source": {
            "crawl_status": "skipped",
            "page_text": None
        },
        "expected": "skipped"
    }
]

for case in test_cases:
    result = assess_source_health(case["source"])

    passed = result["health_status"] == case["expected"]

    print(
        f"{'PASS' if passed else 'FAIL'} | "
        f"{case['name']} | "
        f"{result['health_status']}"
    )
