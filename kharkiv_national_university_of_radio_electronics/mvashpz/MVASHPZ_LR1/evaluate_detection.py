import json
from pathlib import Path
from collections import Counter

records = json.loads(Path("data/tls_results.json").read_text(encoding="utf-8"))


def assess(row):
    days = row["registration_days"]
    protocol = row["protocol"]
    tls = row["tls_status"]

    if days is not None and days <= 3653:
        return "High risk"

    if protocol == "HTTP" or tls != "Valid" or days is None:
        return "Additional review"

    return "Insufficient risk indicators"


print("=== PHISHING DETECTION METHOD ===")

for category in ("phishing", "legitimate"):
    group = [r for r in records if r["category"] == category]
    counts = Counter(assess(r) for r in group)

    print(f"\n{category.upper()}")

    for label in ("High risk", "Additional review", "Insufficient risk indicators"):
        count = counts[label]
        print(f"{label}: {count}/30 ({count / 30 * 100:.2f}%)")

print("\nEvaluation on the research dataset completed.")
