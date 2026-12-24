import csv
import re
import ipaddress
from pathlib import Path
from collections import Counter

source = Path("data/sources/eset_gamaredon.adoc")
output = Path("data/processed/gamaredon_iocs.csv")
source_url = "https://github.com/eset/malware-ioc/tree/master/gamaredon"

excluded_domains = {
    "telegra[.]ph",
    "filetransfer[.]io",
    "filebin[.]net",
    "codeberg[.]org",
}

records = {}
report_year = None
section = None


def clean(value):
    return value.strip().strip("`+").replace("++[++.++]++", "[.]")


def add_record(
    year,
    category,
    ioc_type,
    subtype,
    indicator,
    first_seen="",
    context="",
    date_basis="",
):
    key = (year, category, ioc_type, indicator.lower())

    records[key] = {
        "Attack / Operation / Campaign": "",
        "Year of attack": year,
        "IoC Class": category,
        "IoC Type": ioc_type,
        "IoC Subtype": subtype,
        "Indicator": indicator.lower(),
        "Source of info": source_url,
        "Added by": "",
        "First seen": first_seen,
        "Context": context,
        "Date basis": date_basis,
        "Actor": "Gamaredon",
    }


for line in source.read_text(encoding="utf-8-sig").splitlines():
    if line.startswith("== "):
        section = None

        if line.startswith("== Gamaredon in 2024:"):
            report_year = 2024
        elif line.startswith("== Cyberespionage the Gamaredon way (2022/2023)"):
            report_year = 2023
        else:
            report_year = None

        continue

    if line.startswith("=== "):
        section = line[4:]
        continue

    if report_year is None or not line.startswith("|`"):
        continue

    fields = [clean(value) for value in line[1:].split("|")]

    if section == "Sample Hashes" and len(fields) == 3:
        sha1, detection, description = fields

        if not re.fullmatch(r"[0-9a-fA-F]{40}", sha1):
            continue

        if report_year == 2023 and "PteroBleed" not in description:
            continue

        add_record(
            report_year,
            "Host",
            "File",
            "File hash SHA1",
            sha1,
            context=detection + " - " + description,
            date_basis="Report period and tool context",
        )

    elif section == "Network IOCs" and len(fields) == 4:
        ip, domain, provider, first_seen = fields

        if not first_seen.startswith(str(report_year) + "-"):
            continue

        if ip != "N/A":
            try:
                ipaddress.ip_address(ip.replace("[.]", "."))
                add_record(
                    report_year,
                    "Network",
                    "IP address",
                    "",
                    ip,
                    first_seen,
                    provider,
                    "First seen",
                )
            except ValueError:
                continue

        if domain != "N/A" and domain.lower() not in excluded_domains:
            add_record(
                report_year,
                "Network",
                "Domain",
                "",
                domain,
                first_seen,
                provider,
                "First seen",
            )

rows = sorted(
    records.values(),
    key=lambda r: (
        r["Year of attack"],
        r["IoC Class"],
        r["IoC Type"],
        r["Indicator"],
    ),
)

output.parent.mkdir(parents=True, exist_ok=True)

with output.open("w", encoding="utf-8-sig", newline="") as file:
    writer = csv.DictWriter(file, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)

print("=== GAMAREDON IOC COLLECTION ===")
print("Source: ESET Research")
print("Period: 2023-2024")
print("Total indicators:", len(rows))

counts = Counter((r["Year of attack"], r["IoC Class"], r["IoC Type"]) for r in rows)

for (year, category, ioc_type), count in sorted(counts.items()):
    print(f"{year} | {category} | {ioc_type}: {count}")

print("Saved:", output)
print("Collection: PASSED")
