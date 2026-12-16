
from research.source_quality import classify_source


TESTS = [
    {
        "url": "https://www.microsoft.com/en-us/",
        "company_domain": "microsoft.com",
        "expected": "official_company",
    },
    {
        "url": "https://www.sec.gov/edgar/search/",
        "company_domain": None,
        "expected": "regulatory_filing",
    },
    {
        "url": "https://www.reuters.com/",
        "company_domain": None,
        "expected": "established_news",
    },
    {
        "url": "https://www.crunchbase.com/",
        "company_domain": None,
        "expected": "business_directory",
    },
    {
        "url": "https://example.com/",
        "company_domain": None,
        "expected": "unknown",
    },
]


print("\nSOURCE QUALITY TESTS")
print("--------------------")

for test in TESTS:
    result = classify_source(
        test["url"],
        test["company_domain"]
    )

    passed = (
        result["source_type"] == test["expected"]
    )

    print(
        f"{'PASS' if passed else 'FAIL'} | "
        f"{test['url']} | "
        f"{result['source_type']} | "
        f"{result['quality_label']}"
    )

    print("Explanation:", result["explanation"])

print("\nTESTS COMPLETED!")
