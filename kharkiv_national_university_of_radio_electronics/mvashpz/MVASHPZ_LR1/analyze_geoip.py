import json
import socket
import ipaddress
from pathlib import Path
from datetime import datetime, timezone

import geoip2.database

records = json.loads(
    Path("data/whois_results_verified.json").read_text(encoding="utf-8")
)

phishing = {
    item["url"]: item
    for item in json.loads(Path("data/phishing_30.json").read_text(encoding="utf-8"))
}


def public_ips(addresses):
    result = set()

    for address in addresses:
        try:
            ip = ipaddress.ip_address(address)
            if ip.is_global:
                result.add(ip)
        except (ValueError, TypeError):
            continue

    return [str(ip) for ip in sorted(result, key=lambda x: (x.version, int(x)))]


with geoip2.database.Reader("get_country_by_IP/GeoLite2-Country.mmdb") as reader:
    database_date = (
        datetime.fromtimestamp(reader.metadata().build_epoch, timezone.utc)
        .date()
        .isoformat()
    )

    for index, row in enumerate(records, 1):
        hostname = row["hostname"]
        addresses = []
        source = None
        country = None
        country_code = None

        # DNS lookup
        try:
            addresses = public_ips(
                item[4][0] for item in socket.getaddrinfo(hostname, None)
            )
            if addresses:
                source = "DNS"
        except OSError:
            pass

        # PhishTank fallback
        if not addresses and row["category"] == "phishing":
            details = phishing.get(row["url"], {}).get("details", [])

            addresses = public_ips(item.get("ip_address") for item in details)

            if addresses:
                source = "PhishTank (reported IP)"

        ip = addresses[0] if addresses else None

        if ip:
            try:
                response = reader.country(ip)
                country = response.country.name
                country_code = response.country.iso_code
            except geoip2.errors.AddressNotFoundError:
                pass

        row.update(
            {
                "ip_address": ip,
                "ip_candidates": addresses,
                "ip_source": source,
                "country": country,
                "country_code": country_code,
                "geoip_database_date": database_date,
            }
        )

        print(
            f"{index:02}/60 | {row['category']:10} | "
            f"{ip or 'N/A':39} | {country or 'N/A'}",
            flush=True,
        )

Path("data/geoip_results.json").write_text(
    json.dumps(records, ensure_ascii=False, indent=4), encoding="utf-8"
)

print("\n=== GEOIP SUMMARY ===")
print(f"Database date: {database_date}")
print(f"Total URLs: {len(records)}")

for category in ("phishing", "legitimate"):
    group = [r for r in records if r["category"] == category]

    print(f"\n{category.upper()}")
    print("IP identified:", sum(bool(r["ip_address"]) for r in group), "/", len(group))
    print(
        "Country identified:", sum(bool(r["country"]) for r in group), "/", len(group)
    )

print("\nSaved: data/geoip_results.json")
