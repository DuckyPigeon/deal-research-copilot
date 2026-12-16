from research.metadata_extractor import (
    identify_metadata_candidates
)

sample_html = """
<html>
<head>
    <title>Example Company</title>

    <meta name="description"
          content="A software company providing business solutions.">

    <meta property="og:title"
          content="Example Company">

    <script type="application/ld+json">
    {
        "@context": "https://schema.org",
        "@type": "Organization",
        "name": "Example Company",
        "foundingDate": "2010",
        "address": {
            "@type": "PostalAddress",
            "addressLocality": "Irvine",
            "addressRegion": "California",
            "addressCountry": "US"
        }
    }
    </script>
</head>
<body>
    <h1>Welcome</h1>
</body>
</html>
"""

results = identify_metadata_candidates(sample_html)

for item in results:
    print(item)

print("\nMETADATA TEST COMPLETED!")