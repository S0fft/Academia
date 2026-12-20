"""Оцінювання семантичного пошуку."""

import csv
from pathlib import Path

import config
from step4_retrieve import Retriever, best_similarity

QUESTIONS = [
    (
        "relevant",
        "password-storage",
        "Який алгоритм рекомендується для хешування паролів?",
    ),
    (
        "relevant",
        "session-management",
        "Які атрибути cookie захищають ідентифікатор сесії?",
    ),
    (
        "relevant",
        "sql-injection",
        "Як параметризовані запити запобігають SQL-ін'єкціям?",
    ),
    ("relevant", "xss-prevention", "Як контекстне кодування виводу запобігає XSS?"),
    (
        "relevant",
        "authorization",
        "Чому необхідно перевіряти права доступу на кожен запит?",
    ),
    ("irrelevant", "", "Як зварити борщ?"),
    ("irrelevant", "", "Яка відстань від Землі до Місяця?"),
    ("irrelevant", "", "Хто написав роман Тигролови?"),
]


def main():
    retriever = Retriever()
    rows = []

    for group, expected, question in QUESTIONS:
        hits = retriever.search(question)
        score = best_similarity(hits)

        top_doc = hits[0]["metadata"]["doc"] if hits else ""

        hit_k = any(h["metadata"]["doc"] == expected for h in hits) if expected else ""

        rows.append(
            {
                "group": group,
                "question": question,
                "expected_doc": expected,
                "top_doc": top_doc,
                "similarity": round(score, 6),
                "hit_at_k": hit_k,
            }
        )

        print(f"{group:<12} {score:.4f} | {question}")
        print(f"             TOP-1: {top_doc}")

    relevant = [r["similarity"] for r in rows if r["group"] == "relevant"]

    irrelevant = [r["similarity"] for r in rows if r["group"] == "irrelevant"]

    print(f"\nMIN relevant: {min(relevant):.4f}")
    print(f"MAX irrelevant: {max(irrelevant):.4f}")

    if min(relevant) > max(irrelevant):
        threshold = (min(relevant) + max(irrelevant)) / 2
        print(f"Recommended threshold: {threshold:.4f}")
    else:
        print("Groups overlap: manual calibration required")

    folder = Path(__file__).resolve().parent / "results"
    folder.mkdir(exist_ok=True)

    path = folder / f"retrieval_{config.CHUNK_SIZE}.csv"

    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    print(f"\nРезультати збережено: {path.name}")


if __name__ == "__main__":
    main()
