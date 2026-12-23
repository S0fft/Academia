import bz2
import json
import random
from pathlib import Path
from urllib.parse import urlsplit
from collections import Counter

with bz2.open("data/online-valid.json.bz2", "rt", encoding="utf-8") as file:
    records = json.load(file)

unique = {}

for record in records:
    if record.get("verified") != "yes":
        continue
    if record.get("online") != "yes":
        continue

    try:
        parsed = urlsplit(record["url"])
        host = parsed.hostname

        if parsed.scheme not in ("http", "https") or not host:
            continue

        unique.setdefault(host, record)
    except ValueError:
        continue

sample = random.Random(42).sample(list(unique.values()), 30)

Path("data/phishing_30.json").write_text(
    json.dumps(sample, ensure_ascii=False, indent=4), encoding="utf-8"
)

protocols = Counter(urlsplit(item["url"]).scheme.upper() for item in sample)

print("=== PHISHTANK DATASET ===")
print(f"Total records: {len(records)}")
print(f"Unique verified online hosts: {len(unique)}")
print(f"Selected phishing URLs: {len(sample)}")
print(f"HTTP: {protocols['HTTP']}")
print(f"HTTPS: {protocols['HTTPS']}")
print("\n=== SAMPLE ===")

for index, item in enumerate(sample[:10], 1):
    host = urlsplit(item["url"]).hostname.replace(".", "[.]")
    print(f"{index:02}. ID: {item['phish_id']} | {host}")

print("\nSaved: data/phishing_30.json")
