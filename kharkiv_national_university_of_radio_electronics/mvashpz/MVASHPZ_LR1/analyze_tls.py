import json
import ssl
import socket
import ipaddress
import certifi

from pathlib import Path
from urllib.parse import urlsplit
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

records = json.loads(
    Path("data/geoip_results_verified.json").read_text(encoding="utf-8")
)

context = ssl.create_default_context(cafile=certifi.where())


def check_tls(row):
    parsed = urlsplit(row["url"])
    hostname = row["hostname"]
    ip = row["ip_address"]

    row.update(
        {
            "protocol": parsed.scheme.upper(),
            "tls_status": "Unverified",
            "tls_issuer": None,
            "tls_not_before": None,
            "tls_not_after": None,
            "tls_error": None,
            "tls_checked_at": datetime.now(timezone.utc).isoformat(),
        }
    )

    try:
        port = (parsed.port or 443) if parsed.scheme == "https" else 443
        row["tls_port"] = port

        if (
            not ip
            or not ipaddress.ip_address(ip).is_global
            or row["ip_source"] != "DNS"
        ):
            row["tls_error"] = "No confirmed public DNS address"
            return row

        with socket.create_connection((ip, port), timeout=7) as sock:
            with context.wrap_socket(sock, server_hostname=hostname) as tls:
                cert = tls.getpeercert()

                issuer = {
                    key: value
                    for group in cert.get("issuer", [])
                    for key, value in group
                }

                row.update(
                    {
                        "tls_status": "Valid",
                        "tls_issuer": issuer.get("commonName"),
                        "tls_not_before": cert.get("notBefore"),
                        "tls_not_after": cert.get("notAfter"),
                    }
                )

    except ssl.SSLCertVerificationError as error:
        row["tls_status"] = "Invalid"
        row["tls_error"] = error.verify_message

    except (OSError, ValueError) as error:
        row["tls_error"] = str(error)

    return row


with ThreadPoolExecutor(max_workers=6) as pool:
    records = list(pool.map(check_tls, records))

for index, row in enumerate(records, 1):
    host = row["hostname"].replace(".", "[.]")

    print(
        f"{index:02}/60 | {row['category']:10} | "
        f"{row['protocol']:5} | {row['tls_status']:10} | {host}"
    )

Path("data/tls_results.json").write_text(
    json.dumps(records, ensure_ascii=False, indent=4), encoding="utf-8"
)

print("\n=== TLS SUMMARY ===")
print(f"Total URLs: {len(records)}")

for category in ("phishing", "legitimate"):
    group = [r for r in records if r["category"] == category]

    protocols = Counter(r["protocol"] for r in group)
    certificates = Counter(r["tls_status"] for r in group)

    print(f"\n{category.upper()}")
    print(f"HTTP: {protocols['HTTP']}")
    print(f"HTTPS: {protocols['HTTPS']}")
    print(f"Valid TLS: {certificates['Valid']}")
    print(f"Invalid TLS: {certificates['Invalid']}")
    print(f"Unverified TLS: {certificates['Unverified']}")

print("\nSaved: data/tls_results.json")
