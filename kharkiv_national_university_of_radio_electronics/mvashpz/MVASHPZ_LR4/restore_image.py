from pathlib import Path

encrypted = Path("data/2222.jpg.crypted").read_bytes()
header = Path("results/header_decrypted.bin").read_bytes()
key = Path("results/key.bin").read_bytes()

if len(header) != 1024:
    raise ValueError("Invalid header size")

expected = bytes(value ^ key[i % len(key)] for i, value in enumerate(encrypted[:1024]))

if header != expected:
    raise ValueError("CyberChef output does not match")

restored = header + encrypted[1024:]

Path("results/2222.jpg").write_bytes(restored)

print("=== FILE RECOVERY ===")
print("CyberChef output verified:", header == expected)
print("Encrypted size:", len(encrypted), "bytes")
print("Restored size:", len(restored), "bytes")
print("JPEG signature:", restored[:4].hex(" ").upper())
print("Saved: results/2222.jpg")
print("Recovery: PASSED")
