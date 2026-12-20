"""Етап 3. Ембединги через Ollama та наповнення ChromaDB."""

import argparse
from time import perf_counter

import config
from step2_chunk import load_jsonl


def embed(texts: list[str]) -> list[list[float]]:
    import ollama

    client = ollama.Client(host=config.OLLAMA_HOST)

    return list(client.embed(model=config.EMBED_MODEL, input=texts)["embeddings"])


def get_collection(reset: bool = False):
    import chromadb

    client = chromadb.PersistentClient(path=config.CHROMA_DIR)

    if reset and config.COLLECTION in [
        getattr(c, "name", c) for c in client.list_collections()
    ]:
        client.delete_collection(config.COLLECTION)

    collection = client.get_or_create_collection(
        name=config.COLLECTION,
        embedding_function=None,
        configuration={"hnsw": {"space": "cosine"}},
        metadata={"embed_model": config.EMBED_MODEL},
    )

    stored = (collection.metadata or {}).get("embed_model")

    if stored and stored != config.EMBED_MODEL:
        raise RuntimeError(
            f"База створена моделлю {stored}. Запустіть step3_index.py --reset"
        )

    return collection


def build_index(chunks: list[dict], reset: bool = False, batch: int = 32) -> int:

    collection = get_collection(reset)

    for start in range(0, len(chunks), batch):
        part = chunks[start : start + batch]
        texts = [c["text"] for c in part]

        collection.upsert(
            ids=[c["id"] for c in part],
            documents=texts,
            embeddings=embed(texts),
            metadatas=[c["metadata"] for c in part],
        )

        print(f"Проіндексовано {start + len(part)}/{len(chunks)}", flush=True)

    stale = set(collection.get(include=[])["ids"]) - {c["id"] for c in chunks}

    if stale:
        collection.delete(ids=sorted(stale))

    return collection.count()


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument("--reset", action="store_true", help="Створити колекцію заново")

    args = parser.parse_args()
    chunks = load_jsonl(config.CHUNKS_PATH)

    start = perf_counter()
    total = build_index(chunks, args.reset)
    elapsed = perf_counter() - start

    print(f"У колекції '{config.COLLECTION}' записів: {total}")
    print(f"Час індексації: {elapsed:.2f} с")

    assert total == len(chunks)
    print("[OK] Кількість записів відповідає кількості чанків")


if __name__ == "__main__":
    main()
