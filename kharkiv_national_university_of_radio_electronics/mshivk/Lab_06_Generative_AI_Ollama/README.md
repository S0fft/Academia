# Лабораторна робота №6 – Generative AI (Ollama)

**Дисципліна:** Методи штучного інтелекту в кібербезпеці (ХНУРЕ)

## Мета роботи

Дослідження локальних мультимодальних мовних моделей
з використанням Ollama та Python API.

## Використані технології

- Python 3.14.7
- Ollama 0.40.25
- Ollama Python 0.6.5
- Pillow 13.0.0
- Visual Studio Code

## Мовні моделі

- Qwen3-VL 4B Instruct (`qwen3-vl:4b-instruct`)
- Gemma 3 4B (`gemma3:4b`)

## Реалізовані режими

- Chat — діалог із підтримкою контексту.
- Generate — генерація рекомендацій із кібербезпеки.
- Vision — мультимодальний аналіз зображення.

## Структура проєкту

| Файл або каталог | Призначення |
|---|---|
| `main.py` | Чат-бот та спільні функції |
| `generate.py` | Генерація тексту |
| `vision.py` | Аналіз зображення |
| `create_test_image.py` | Створення тестового зображення |
| `assets/` | Тестове зображення |
| `results/` | Результати роботи моделей |
| `results/preliminary/` | Результати попереднього експерименту |
| `results/comparison.md` | Порівняльний аналіз |
| `requirements.txt` | Залежності проєкту |

## Встановлення та запуск

Встановити Ollama: https://ollama.com/download

Підготувати віртуальне середовище:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Завантажити моделі:

```powershell
ollama pull qwen3-vl:4b-instruct
ollama pull gemma3:4b
```

Запустити програми за умови роботи локального сервісу Ollama:

```powershell
python main.py
python generate.py
python create_test_image.py
python vision.py
```

## Результати експерименту

| Показник | Qwen3-VL | Gemma 3 |
|---|---:|---:|
| Загальний час, с | 59,32 | 55,43 |
| Згенеровані токени | 548 | 640 |
| Середня швидкість, токенів/с | 19,66 | 18,73 |
| Завершені відповіді | 4/4 | 4/4 |
| Правильно визначені реквізити зображення | 4/4 | 3/4 |

Gemma 3 продемонструвала кращу структурованість текстових
відповідей, а Qwen3-VL Instruct — точніше розпізнавання
вмісту тестового зображення.

Детальні результати збережено в каталозі `results/`.

[Порівняльний аналіз моделей](results/comparison.md)

## Використані джерела

- https://ollama.com/
- https://github.com/ollama/ollama-python
- https://ollama.com/library/qwen3-vl
- https://ollama.com/library/gemma3
