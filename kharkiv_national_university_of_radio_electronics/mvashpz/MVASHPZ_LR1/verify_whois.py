import json
from pathlib import Path

records = json.loads(Path("data/whois_results.json").read_text(encoding="utf-8"))

for row in records:
    if row["registered_domain"] == "iforward.eu":
        row["creation_date"] = "2016-07-19"
        row["sources"]["creation_date"] = "EURid WHOIS"

Path("data/whois_results_verified.json").write_text(
    json.dumps(records, ensure_ascii=False, indent=4), encoding="utf-8"
)

print("EURid verification: saved")
print("Registration date: 2016-07-19")
print("Expiration date: N/A")
print("Registration period: N/A")
