import csv
import json
from pathlib import Path
from collections import Counter
from urllib.parse import urlsplit, urlunsplit

records = json.loads(Path("data/tls_results.json").read_text(encoding="utf-8"))

phish_ids = {
    item["url"]: item["phish_id"]
    for item in json.loads(Path("data/phishing_30.json").read_text(encoding="utf-8"))
}

categories = {"phishing": "Фішинговий", "legitimate": "Легітимний"}

tls_statuses = {
    "Valid": "Валідний",
    "Invalid": "Невалідний",
    "Unverified": "Не перевірено",
}


def defang(url):
    parsed = urlsplit(url)
    return urlunsplit(
        (
            parsed.scheme.replace("http", "hxxp"),
            parsed.netloc.replace(".", "[.]"),
            parsed.path,
            parsed.query,
            parsed.fragment,
        )
    )


def value(item):
    return item if item is not None else "N/A"


assert len(records) == 60
assert Counter(r["category"] for r in records) == {"phishing": 30, "legitimate": 30}

with open("results/final_results.csv", "w", encoding="utf-8-sig", newline="") as file:
    writer = csv.writer(file)

    writer.writerow(
        [
            "№",
            "Категорія",
            "URL-адреса",
            "Домен",
            "Реєстратор",
            "Дата реєстрації",
            "Дата закінчення реєстрації",
            "Термін реєстрації (дні)",
            "IP-адреса",
            "Країна",
            "Протокол",
            "Валідність TLS",
            "Джерело IP",
            "Джерело GeoIP",
            "PhishTank ID",
        ]
    )

    for index, row in enumerate(records, 1):
        is_phishing = row["category"] == "phishing"

        writer.writerow(
            [
                index,
                categories[row["category"]],
                defang(row["url"]) if is_phishing else row["url"],
                row["registered_domain"].replace(".", "[.]")
                if is_phishing
                else row["registered_domain"],
                value(row["registrar"]),
                value(row["creation_date"]),
                value(row["expiration_date"]),
                value(row["registration_days"]),
                value(row["ip_address"]),
                value(row["country"]),
                row["protocol"],
                tls_statuses[row["tls_status"]],
                value(row["ip_source"]),
                value(row["geoip_source"]),
                phish_ids.get(row["url"], "N/A"),
            ]
        )

print("=== FINAL DATASET ===")
print(f"Total URLs: {len(records)}")
print("Phishing URLs: 30")
print("Legitimate URLs: 30")
print("Required research parameters: 5")
print("Saved: results/final_results.csv")
