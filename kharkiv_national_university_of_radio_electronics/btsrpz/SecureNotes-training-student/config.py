from pathlib import Path

DATABASE_NAME = "secure_notes.sqlite3"


def load_secret_key(instance_path: str) -> str:
    path = Path(instance_path) / "secret.key"

    try:
        key = path.read_text(encoding="ascii").strip()

        if len(key) != 64 or len(bytes.fromhex(key)) != 32:
            raise ValueError

    except (OSError, ValueError):
        raise RuntimeError("Missing or invalid secret key") from None

    return key
