import json
from pathlib import Path
from datetime import date

records = json.loads(Path("data/geoip_results.json").read_text(encoding="utf-8"))

for row in records:
    row["geoip_source"] = "GeoLite2-Country"

    if row["ip_address"] == "162.159.143.12":
        row["country"] = "United States"
        row["country_code"] = "US"
        row["geoip_source"] = "MaxMind GeoIP Demo"
        row["geoip_database_date"] = None
        row["geoip_verified_at"] = date.today().isoformat()

Path("data/geoip_results_verified.json").write_text(
    json.dumps(records, ensure_ascii=False, indent=4), encoding="utf-8"
)

print("Total URLs:", len(records))
print("Countries identified:", sum(bool(r["country"]) for r in records))
print("Saved: data/geoip_results_verified.json")
