"""Етап 2. Поділ Markdown-документів на чанки за заголовками."""

import json
import re
import unicodedata
from collections import Counter

import config

HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$", re.ASCII)
FENCE_RE = re.compile(r"^[ \t]*(`{3,}|~{3,})(.*)$")
SKIP_SECTIONS = {"references", "related articles"}
REQUIRED = ("title", "slug", "url")


def parse_document(text: str) -> tuple[dict, str]:
    text = text.lstrip("\ufeff")
    match = re.match(r"\A---\s*\n(.*?)\n---\s*\n", text, re.DOTALL)

    if not match:
        raise ValueError("Відсутній блок метаданих")

    meta = {}

    for line in match.group(1).splitlines():
        key, sep, value = line.partition(":")
        if sep:
            meta[key.strip()] = value.strip().strip('"')

    missing = [key for key in REQUIRED if not meta.get(key)]

    if missing:
        raise ValueError(f"Відсутні поля: {', '.join(missing)}")

    return meta, text[match.end() :]


def clean_heading(title: str) -> str:
    title = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", title)
    title = re.sub(r"\\(.)", r"\1", title)
    return title.replace("`", "").replace("**", "").strip()


def slugify(title: str) -> str:
    value = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode()

    value = re.sub(r"[^\w\s-]", "", value).strip().lower()
    return re.sub(r"[-\s]+", "-", value)


def opening_marker(line: str):
    marker = FENCE_RE.match(line)

    if marker and marker.group(1)[0] not in marker.group(2):
        return marker.group(1)

    return None


def closes(line: str, fence: str) -> bool:
    line = line.strip()
    return line.startswith(fence) and not line.strip(fence[0])


def split_sections(body: str) -> list[dict]:
    current = {"path": "Overview", "anchor": "", "skip": False, "lines": []}

    sections, stack, seen, fence = [current], [], Counter(), None

    for line in body.splitlines():
        if fence:
            current["lines"].append(line)

            if closes(line, fence):
                fence = None

            continue

        marker = opening_marker(line)

        if marker:
            fence = marker
            current["lines"].append(line)
            continue

        heading = HEADING_RE.match(line)

        if not heading:
            current["lines"].append(line)
            continue

        level = len(heading.group(1))
        name = clean_heading(heading.group(2))

        if level == 1:
            continue

        anchor = slugify(name)
        seen[anchor] += 1

        if seen[anchor] > 1:
            anchor = f"{anchor}_{seen[anchor] - 1}"

        stack = [item for item in stack if item[0] < level] + [(level, name)]

        names = [name for _, name in stack]

        current = {
            "path": " > ".join(names),
            "anchor": anchor,
            "lines": [],
            "skip": any(name.lower() in SKIP_SECTIONS for name in names),
        }

        sections.append(current)

    return sections


def split_blocks(text: str) -> list[str]:
    blocks, current, fence = [], [], None

    def flush():
        if current:
            blocks.append("\n".join(current))
            current.clear()

    for line in text.splitlines():
        if fence:
            current.append(line)

            if closes(line, fence):
                fence = None
                flush()

        elif marker := opening_marker(line):
            flush()
            fence = marker
            current.append(line)

        elif line.strip():
            current.append(line)

        else:
            flush()

    flush()
    return blocks


def pack(units: list[str], max_len: int, overlap: int, sep: str = "\n\n") -> list[str]:

    chunks, current = [], []

    for unit in units:
        if current and len(sep.join(current + [unit])) > max_len:
            chunks.append(sep.join(current))
            tail = []

            for previous in reversed(current):
                if len(sep.join([previous] + tail)) > overlap:
                    break

                tail.insert(0, previous)

            current = tail if len(sep.join(tail + [unit])) <= max_len else []

        current.append(unit)

    if current:
        chunks.append(sep.join(current))

    return chunks


def hard_cut(text: str, max_len: int) -> list[str]:
    pieces = []

    while len(text) > max_len:
        cut = text.rfind(" ", 0, max_len)
        cut = cut if cut > 0 else max_len

        pieces.append(text[:cut])
        text = text[cut:].lstrip()

    return pieces + [text] if text else pieces


def fit(block: str, max_len: int) -> list[str]:
    if max_len <= 0:
        raise ValueError("Недостатній розмір чанка")

    if len(block) <= max_len:
        return [block]

    lines = block.split("\n")
    marker = opening_marker(lines[0])

    if marker:
        opening, closing = lines[0], marker
        room = max_len - len(opening) - len(closing) - 2

        if room <= 0:
            raise ValueError("Недостатній розмір чанка для блоку коду")

        body = lines[1:-1] if closes(lines[-1], closing) else lines[1:]

        units = [
            part
            for line in body
            for part in (
                [line[i : i + room] for i in range(0, len(line), room)] or [""]
            )
        ]

        return [f"{opening}\n{part}\n{closing}" for part in pack(units, room, 0, "\n")]

    if len(lines) > 1:
        return pack([p for line in lines for p in fit(line, max_len)], max_len, 0, "\n")

    sentences = re.split(r"(?<=[.!?])\s+", block)

    return pack(
        [p for sentence in sentences for p in hard_cut(sentence, max_len)],
        max_len,
        0,
        " ",
    )


def chunk_document(text: str) -> list[dict]:
    meta, body = parse_document(text)
    chunks = []

    for section in split_sections(body):
        content = "\n".join(section["lines"]).strip()

        if not content or section["skip"]:
            continue

        header = f"{meta['title']} | Section: {section['path']}\n"
        limit = config.CHUNK_SIZE - len(header)

        units = [
            piece for block in split_blocks(content) for piece in fit(block, limit)
        ]

        anchor = section["anchor"]

        for n, part in enumerate(pack(units, limit, config.CHUNK_OVERLAP)):
            chunks.append(
                {
                    "id": f"{meta['slug']}:{anchor or 'overview'}:{n}",
                    "text": header + part,
                    "metadata": {
                        "doc": meta["slug"],
                        "title": meta["title"],
                        "section": section["path"],
                        "topic": meta.get("topic", ""),
                        "has_code": any(
                            opening_marker(line) for line in part.splitlines()
                        ),
                        "url": meta["url"] + (f"#{anchor}" if anchor else ""),
                    },
                }
            )

    return chunks


def load_documents(folder=config.DOCS_DIR) -> list[dict]:
    chunks, slugs = [], set()

    for path in sorted(folder.glob("*.md")):
        part = chunk_document(path.read_text(encoding="utf-8"))

        if not part:
            raise ValueError(f"{path.name}: документ порожній")

        slug = part[0]["metadata"]["doc"]

        if slug in slugs:
            raise ValueError(f"Повторний slug: {slug}")

        slugs.add(slug)
        chunks.extend(part)

    return chunks


def load_jsonl(path) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def main():
    chunks = load_documents()

    if not chunks:
        raise SystemExit("Документи не знайдено")

    with open(config.CHUNKS_PATH, "w", encoding="utf-8") as f:
        for chunk in chunks:
            f.write(json.dumps(chunk, ensure_ascii=False) + "\n")

    lengths = [len(c["text"]) for c in chunks]

    print(
        f"Чанків: {len(chunks)}; довжина min/avg/max: "
        f"{min(lengths)}/{sum(lengths) // len(lengths)}/{max(lengths)}"
    )

    for doc, count in sorted(Counter(c["metadata"]["doc"] for c in chunks).items()):
        print(f" {doc:<28} {count}")

    print(f"Чанків із кодом: {sum(c['metadata']['has_code'] for c in chunks)}")


if __name__ == "__main__":
    main()
