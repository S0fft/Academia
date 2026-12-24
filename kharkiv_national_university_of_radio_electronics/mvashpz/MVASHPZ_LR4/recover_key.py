from pathlib import Path
import json

original = Path("data/1111.jpg").read_bytes()
encrypted = Path("data/1111.jpg.crypted").read_bytes()

analysis = json.loads(
    Path("results/encryption_analysis.json").read_text(encoding="utf-8")
)

size = analysis["modified_region_size"]

keystream = bytes(a ^ b for a, b in zip(original[:size], encrypted[:size]))

key_length = next(
    n for n in range(1, len(keystream) + 1) if keystream[n:] == keystream[:-n]
)

key = keystream[:key_length]

Path("results/keystream.bin").write_bytes(keystream)
Path("results/key.bin").write_bytes(key)
Path("results/key.hex").write_text(key.hex(), encoding="utf-8")

print("=== XOR KEY RECOVERY ===")
print("Keystream length:", len(keystream), "bytes")
print("Key length:", len(key), "bytes")
print("Key length:", len(key) * 8, "bits")

print("\nRecovered key (HEX):")

for i in range(0, len(key), 16):
    print(key[i : i + 16].hex(" "))

print("\nSaved: results/keystream.bin")
print("Saved: results/key.bin")
print("Saved: results/key.hex")
