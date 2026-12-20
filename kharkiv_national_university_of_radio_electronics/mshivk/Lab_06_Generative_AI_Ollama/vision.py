from pathlib import Path
from time import perf_counter

from main import MODELS, CLIENT, OPTIONS, format_result, save_result


IMAGE = Path(__file__).resolve().parent / "assets" / "phishing_example.png"


def run_vision():
    if not IMAGE.is_file():
        raise FileNotFoundError(IMAGE)

    prompt = (
        "Проаналізуй електронне повідомлення на зображенні. "
        "Визнач адресу відправника, тему повідомлення, "
        "запитувану дію та зазначений термін. "
        "Назви три ознаки фішингу та запропонуй безпечну "
        "дію для отримувача. "
        "Відповідай українською, до 100 слів."
    )

    for model in MODELS:
        print(f"\nМодель: {model}", flush=True)
        print("Аналіз зображення...", flush=True)

        start = perf_counter()

        response = CLIENT.chat(
            model=model,
            messages=[
                {
                    "role": "user",
                    "content": prompt,
                    "images": [str(IMAGE)],
                }
            ],
            options=OPTIONS,
            keep_alive=0,
        )

        elapsed = perf_counter() - start
        answer = (response.message.content or "").strip()

        if not answer:
            answer = "Модель не повернула текст відповіді."

        result = (
            f"Модель: {model}\n"
            f"Режим: Vision\n"
            f"Зображення: {IMAGE.name}\n\n"
            + format_result(prompt, answer, response, elapsed)
        )

        save_result(model, "vision", result)


if __name__ == "__main__":
    run_vision()
