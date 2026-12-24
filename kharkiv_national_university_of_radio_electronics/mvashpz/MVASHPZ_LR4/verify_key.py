from pathlib import Path
import hashlib
import json

original = Path("data/1111.jpg").read_bytes()
encrypted = Path("data/1111.jpg.crypted").read_bytes()
key = Path("results/key.bin").read_bytes()

analysis = json.loads(
    Path("results/encryption_analysis.json").read_text(encoding="utf-8")
)

size = analysis["modified_region_size"]

restored = (
    bytes(value ^ key[i % len(key)] for i, value in enumerate(encrypted[:size]))
    + encrypted[size:]
)

original_hash = hashlib.sha256(original).hexdigest()
restored_hash = hashlib.sha256(restored).hexdigest()

print("=== XOR KEY VERIFICATION ===")
print("Key length:", len(key), "bytes")
print("Decrypted region:", size, "bytes")
print("Original SHA-256:", original_hash)
print("Restored SHA-256:", restored_hash)
print("Byte-for-byte match:", restored == original)
print("SHA-256 match:", original_hash == restored_hash)
print("Verification:", "PASSED" if restored == original else "FAILED")
