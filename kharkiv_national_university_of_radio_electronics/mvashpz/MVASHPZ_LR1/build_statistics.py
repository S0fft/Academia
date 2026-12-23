import csv
import json
import textwrap
from pathlib import Path
from collections import Counter

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator

records = json.loads(Path("data/tls_results.json").read_text(encoding="utf-8"))

output = Path("results/statistics")
output.mkdir(parents=True, exist_ok=True)

countries = {
    "US": "США",
    "GB": "Велика Британія",
    "DE": "Німеччина",
    "AE": "ОАЕ",
    "SG": "Сінгапур",
    "AU": "Австралія",
    "CO": "Колумбія",
    "BE": "Бельгія",
    "MD": "Молдова",
    "AT": "Австрія",
    "CZ": "Чехія",
    "ES": "Іспанія",
    "SE": "Швеція",
}

tls_labels = {
    "Valid": "Валідний",
    "Invalid": "Невалідний",
    "Unverified": "Не перевірено",
}

period_labels = ["0–366", "367–1826", "1827–3653", "Понад 3653", "Немає даних"]


def registration_period(days):
    if days is None:
        return period_labels[4]
    if days <= 366:
        return period_labels[0]
    if days <= 1826:
        return period_labels[1]
    if days <= 3653:
        return period_labels[2]
    return period_labels[3]


# Normalize differences in registrar spelling
registrar_names = {}

for row in records:
    name = row["registrar"] or "Немає даних"
    key = "".join(c for c in name.casefold() if c.isalnum())

    registrar_names.setdefault(key, name)

    row["registrar_normalized"] = registrar_names[key]
    row["period_group"] = registration_period(row["registration_days"])
    row["country_ua"] = countries.get(
        row["country_code"], row["country"] or "Немає даних"
    )
    row["tls_ua"] = tls_labels[row["tls_status"]]

parameters = [
    ("01_registrar", "Розподіл URL за реєстраторами", "registrar_normalized", None),
    (
        "02_period",
        "Розподіл URL за терміном реєстрації домену (дні)",
        "period_group",
        period_labels,
    ),
    (
        "03_country",
        "Розподіл URL за країнами розміщення вебсерверів",
        "country_ua",
        None,
    ),
    ("04_protocol", "Розподіл URL за типом протоколу", "protocol", ["HTTP", "HTTPS"]),
    (
        "05_tls",
        "Розподіл URL за валідністю TLS-сертифікатів",
        "tls_ua",
        list(tls_labels.values()),
    ),
]

all_rows = []

for filename, title, field, order in parameters:
    phishing = Counter(r[field] for r in records if r["category"] == "phishing")

    legitimate = Counter(r[field] for r in records if r["category"] == "legitimate")

    labels = order or sorted(
        set(phishing) | set(legitimate),
        key=lambda label: (-(phishing[label] + legitimate[label]), label),
    )

    p = [phishing[label] for label in labels]
    l = [legitimate[label] for label in labels]

    assert sum(p) == 30
    assert sum(l) == 30

    header = [
        "Показник",
        "Фішингові URL (кількість)",
        "Фішингові URL (%)",
        "Легітимні URL (кількість)",
        "Легітимні URL (%)",
    ]

    table_rows = [
        [label, pc, round(pc / 30 * 100, 2), lc, round(lc / 30 * 100, 2)]
        for label, pc, lc in zip(labels, p, l)
    ]

    with (output / f"{filename}.csv").open(
        "w", encoding="utf-8-sig", newline=""
    ) as file:
        writer = csv.writer(file)
        writer.writerow(header)
        writer.writerows(table_rows)

    all_rows.extend([title, *row] for row in table_rows)

    # Comparative chart
    y = list(range(len(labels)))

    fig, ax = plt.subplots(figsize=(8.5, max(4.2, len(labels) * 0.48 + 1.8)))

    first = ax.barh(
        [i - 0.19 for i in y], p, height=0.36, color="#C64D4D", label="Фішингові URL"
    )

    second = ax.barh(
        [i + 0.19 for i in y], l, height=0.36, color="#3979B9", label="Легітимні URL"
    )

    ax.bar_label(first, labels=[str(v) if v else "" for v in p], padding=3, fontsize=9)

    ax.bar_label(second, labels=[str(v) if v else "" for v in l], padding=3, fontsize=9)

    ax.set_yticks(y)
    ax.set_yticklabels([textwrap.fill(label, 30) for label in labels], fontsize=10)

    ax.invert_yaxis()
    ax.set_xlabel("Кількість URL-адрес")
    ax.set_title(textwrap.fill(title, 55), fontsize=13)
    ax.set_xlim(0, max(p + l) + 4)
    ax.xaxis.set_major_locator(MaxNLocator(integer=True))
    ax.grid(axis="x", alpha=0.2)
    ax.set_axisbelow(True)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.13), ncol=2, frameon=False)

    fig.tight_layout()
    fig.savefig(output / f"{filename}.png", dpi=300, bbox_inches="tight")
    plt.close(fig)

    print(f"OK: {filename}.csv + {filename}.png")

with (output / "frequency_all.csv").open("w", encoding="utf-8-sig", newline="") as file:
    writer = csv.writer(file)
    writer.writerow(["Параметр", *header])
    writer.writerows(all_rows)

print("\n=== STATISTICAL ANALYSIS COMPLETED ===")
print("Frequency tables: 5")
print("Charts: 5")
print("Total URLs: 60")
print("Saved to: results/statistics/")
