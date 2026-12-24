from pathlib import Path
import json

original = Path("data/1111.jpg").read_bytes()
encrypted = Path("data/1111.jpg.crypted").read_bytes()

if len(original) != len(encrypted):
    raise ValueError("File sizes do not match")

differences = [i for i, (a, b) in enumerate(zip(original, encrypted)) if a != b]

if not differences:
    raise ValueError("No differences found")

first = differences[0]
last = differences[-1]
region_size = last - first + 1

result = {
    "file_size": len(original),
    "different_bytes": len(differences),
    "first_modified_offset": first,
    "last_modified_offset": last,
    "modified_region_size": region_size,
    "unchanged_tail": original[last + 1 :] == encrypted[last + 1 :],
}

print("=== ENCRYPTION REGION ANALYSIS ===")
print("Original size:", len(original), "bytes")
print("Encrypted size:", len(encrypted), "bytes")
print("Different bytes:", len(differences))
print("First modified offset:", first)
print("Last modified offset:", last)
print("Modified region:", region_size, "bytes")
print("Unchanged bytes:", len(original) - len(differences))
print("Unchanged tail:", result["unchanged_tail"])

Path("results/encryption_analysis.json").write_text(
    json.dumps(result, indent=4), encoding="utf-8"
)

print("Saved: results/encryption_analysis.json")
