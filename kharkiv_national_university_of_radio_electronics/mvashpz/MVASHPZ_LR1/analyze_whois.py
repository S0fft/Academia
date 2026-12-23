import json
import time
from pathlib import Path
from datetime import datetime
from urllib.parse import urlsplit
from collections import Counter

import requests
import whois
import tldextract

extract = tldextract.TLDExtract(suffix_list_urls=())

bootstrap = requests.get("https://data.iana.org/rdap/dns.json", timeout=20)
bootstrap.raise_for_status()

servers = {
    suffix: urls[0]
    for suffixes, urls in bootstrap.json()["services"]
    for suffix in suffixes
}


def normalize_date(value):
    values = value if isinstance(value, list) else [value]
    dates = set()

    for item in values:
        if item:
            try:
                dates.add(datetime.fromisoformat(str(item)).date().isoformat())
            except ValueError:
                pass

    return next(iter(dates)) if len(dates) == 1 else None


def analyze_domain(domain):
    result = {
        "registrar": None,
        "creation_date": None,
        "expiration_date": None,
        "registration_days": None,
        "sources": {},
    }

    def save(key, value, source):
        if value and not result[key]:
            result[key] = value
            result["sources"][key] = source

    # RDAP
    try:
        suffix = domain.rsplit(".", 1)[-1]
        endpoint = servers[suffix].rstrip("/") + "/domain/" + domain

        response = requests.get(
            endpoint, headers={"Accept": "application/rdap+json"}, timeout=15
        )
        response.raise_for_status()
        data = response.json()

        for entity in data.get("entities", []):
            if "registrar" in entity.get("roles", []):
                for field in entity.get("vcardArray", [None, []])[1]:
                    if field[0] == "fn":
                        save("registrar", field[3], "RDAP")

        for action, key in [
            ("registration", "creation_date"),
            ("expiration", "expiration_date"),
        ]:
            dates = [
                event["eventDate"]
                for event in data.get("events", [])
                if event.get("eventAction") == action and event.get("eventDate")
            ]
            save(key, normalize_date(dates), "RDAP")

    except Exception:
        pass

    # WHOIS fallback
    if not all(
        result[key] for key in ["registrar", "creation_date", "expiration_date"]
    ):
        try:
            data = whois.whois(domain, timeout=8)
            registrar = data.registrar

            if isinstance(registrar, list):
                registrar = " / ".join(dict.fromkeys(map(str, registrar)))

            save("registrar", registrar, "WHOIS")
            save("creation_date", normalize_date(data.creation_date), "WHOIS")
            save("expiration_date", normalize_date(data.expiration_date), "WHOIS")
        except Exception:
            pass

    if result["creation_date"] and result["expiration_date"]:
        created = datetime.fromisoformat(result["creation_date"])
        expires = datetime.fromisoformat(result["expiration_date"])
        days = (expires - created).days

        if days >= 0:
            result["registration_days"] = days

    return result


records = []
cache = {}

for category, filename in [
    ("phishing", "data/phishing_30.json"),
    ("legitimate", "data/legitimate_30.json"),
]:
    dataset = json.loads(Path(filename).read_text(encoding="utf-8"))

    for item in dataset:
        url = item["url"]
        hostname = urlsplit(url).hostname
        domain = extract(hostname).top_domain_under_public_suffix

        if domain not in cache:
            cache[domain] = analyze_domain(domain)
            time.sleep(0.5)

        row = {
            "category": category,
            "url": url,
            "hostname": hostname,
            "registered_domain": domain,
            **cache[domain],
        }
        records.append(row)

        safe_domain = domain.replace(".", "[.]")
        registrar = row["registrar"] or "N/A"
        days = row["registration_days"]

        print(
            f"{len(records):02}/60 | {category:10} | "
            f"{safe_domain:30} | {registrar} | Days: {days}",
            flush=True,
        )

Path("data/whois_results.json").write_text(
    json.dumps(records, ensure_ascii=False, indent=4), encoding="utf-8"
)

print("\n=== WHOIS / RDAP SUMMARY ===")
print(f"Total URLs: {len(records)}")

for category in ("phishing", "legitimate"):
    group = [r for r in records if r["category"] == category]

    print(f"\n{category.upper()}")
    print("Registrar:", sum(bool(r["registrar"]) for r in group), "/", len(group))
    print(
        "Registration period:",
        sum(r["registration_days"] is not None for r in group),
        "/",
        len(group),
    )

print("\nSaved: data/whois_results.json")
