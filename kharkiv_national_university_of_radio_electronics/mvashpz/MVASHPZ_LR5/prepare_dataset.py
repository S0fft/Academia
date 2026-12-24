import csv
import re
import random
import ipaddress
from pathlib import Path
from collections import defaultdict, Counter

raw_dir = Path("data/raw")
processed_dir = Path("data/processed")

actors = [
    "APT28",
    "APT29",
    "Gamaredon",
    "GhostWriter",
    "InvisiMole",
    "Sandworm",
]


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def write_csv(path, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def normalize(row):
    category = row["IoC Class"].strip().lower()
    ioc_type = row["IoC Type"].strip().lower()
    indicator = row["Indicator"].strip().lower().replace("[.]", ".")

    if category == "host" and ioc_type == "file":
        if re.fullmatch(r"[0-9a-f]{32}|[0-9a-f]{40}|[0-9a-f]{64}", indicator):
            subtype = {
                32: "File hash MD5",
                40: "File hash SHA1",
                64: "File hash SHA256",
            }[len(indicator)]

            return "Host", "File", subtype, indicator

    if category == "network" and ioc_type == "ip address":
        try:
            indicator = str(ipaddress.ip_address(indicator))
            return "Network", "IP address", "", indicator
        except ValueError:
            return None

    if category == "network" and ioc_type == "domain":
        indicator = indicator.rstrip(".")

        pattern = (
            r"(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+[a-z0-9](?:[a-z0-9-]*[a-z0-9])?"
        )

        if re.fullmatch(pattern, indicator):
            return "Network", "Domain", "", indicator

    return None


def make_record(normalized, year, actor):
    category, ioc_type, subtype, indicator = normalized

    if category == "Network":
        indicator = indicator.replace(".", "[.]")

    return {
        "Year of attack": year,
        "IoC Class": category,
        "IoC Type": ioc_type,
        "IoC Subtype": subtype,
        "Indicator": indicator,
        "Actor": actor,
    }


test_rows = []
test_keys = set()

for row in read_csv(processed_dir / "gamaredon_iocs.csv"):
    normalized = normalize(row)

    if normalized is None:
        continue

    year = int(row["Year of attack"])
    key = normalized[3]

    if year not in (2023, 2024) or key in test_keys:
        continue

    test_keys.add(key)

    test_rows.append(make_record(normalized, year, row["Actor"]))


candidates = defaultdict(list)

raw_count = 0
historical_count = 0
eligible_count = 0

for actor in actors:
    rows = read_csv(raw_dir / f"{actor}.csv")
    raw_count += len(rows)

    for row in rows:
        year = row["Year of attack"].strip()

        if not year.isdigit() or not 2000 <= int(year) <= 2022:
            continue

        historical_count += 1
        normalized = normalize(row)

        if normalized is None:
            continue

        eligible_count += 1

        candidates[normalized[3]].append(make_record(normalized, int(year), actor))


train_rows = []
overlap_removed = 0
ambiguous_removed = 0

for key, rows in candidates.items():
    if key in test_keys:
        overlap_removed += 1
        continue

    labels = {row["Actor"] for row in rows}

    if len(labels) != 1:
        ambiguous_removed += 1
        continue

    train_rows.append(rows[0])


random.Random(15).shuffle(train_rows)
random.Random(15).shuffle(test_rows)

train_rows = [
    {"ID": f"TRAIN{i:04d}", **row} for i, row in enumerate(train_rows, start=1)
]

test_rows = [{"ID": f"TEST{i:03d}", **row} for i, row in enumerate(test_rows, start=1)]

blind_rows = [
    {key: value for key, value in row.items() if key not in {"Actor", "Year of attack"}}
    for row in test_rows
]

assert len(test_rows) == 126
assert set(row["Actor"] for row in train_rows) == set(actors)

assert not (
    {row["Indicator"] for row in train_rows} & {row["Indicator"] for row in test_rows}
)

write_csv(processed_dir / "train.csv", train_rows)
write_csv(processed_dir / "test.csv", test_rows)
write_csv(processed_dir / "test_blind.csv", blind_rows)

print("=== DATASET PREPARATION ===")
print("Original records:", raw_count)
print("Historical records:", historical_count)
print("Eligible records:", eligible_count)
print("Duplicates removed:", eligible_count - len(candidates))
print("Test overlaps removed:", overlap_removed)
print("Ambiguous indicators removed:", ambiguous_removed)

print("\n=== TRAINING DATASET ===")

for actor, count in sorted(Counter(row["Actor"] for row in train_rows).items()):
    print(f"{actor}: {count}")

print("Total training records:", len(train_rows))

print("\n=== TEST DATASET ===")

for year, count in sorted(Counter(row["Year of attack"] for row in test_rows).items()):
    print(f"{year}: {count}")

print("Total test records:", len(test_rows))
print("Train/test overlap: NONE")
print("Blind test dataset: CREATED")
print("Preparation: PASSED")
