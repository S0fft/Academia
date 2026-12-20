# Лабораторна робота № 7 — RAG-система для кібербезпеки

Локальна RAG-система на основі дев'яти документів OWASP Cheat Sheet Series.

## Технології

- Python
- Ollama
- Gemma 3 4B
- BGE-M3
- ChromaDB
- Streamlit
- pytest

## Підготовка середовища

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
ollama pull gemma3:4b
ollama pull bge-m3
python check_env.py
```

## Формування бази знань

```powershell
python step2_chunk.py
python step3_index.py --reset
```

## Запуск системи

Консольний інтерфейс:

```powershell
python step6_app.py
```

Вебінтерфейс:

```powershell
python -m streamlit run web_app.py --server.address localhost --server.port 8501
```

## Тестування

```powershell
python -m pytest -v
```

## Результати

- Кількість документів: 9.
- Кількість чанків: 331.
- Розмір чанка: до 1500 символів.
- Перекриття: до 200 символів.
- Розмірність ембедингів: 1024.
- TOP_K: 6.
- Поріг релевантності: 0.5416.
- Модульні тести: 11/11.

Результати експериментів наведено у файлі `results.md`
та каталозі `results/`.

## Джерело даних

OWASP Cheat Sheet Series:
https://cheatsheetseries.owasp.org/

Оригінальні документи збережено в `data/raw/`,
підготовлені документи — у `data/docs/`.

Матеріали OWASP поширюються за ліцензією CC BY-SA 4.0.
Підготовлені документи містять додані метадані
та очищені Markdown-елементи.
