from time import perf_counter

from main import CLIENT, MODELS, OPTIONS, format_result, save_result


def run_generate():
    prompt = (
        "Сформуй рівно п'ять коротких рекомендацій "
        "щодо захисту облікового запису від несанкціонованого доступу. "
        "Врахуй унікальні паролі, багатофакторну автентифікацію, "
        "менеджери паролів, підозрілі посилання та оновлення "
        "програмного забезпечення. "
        "Відповідай українською, до 80 слів."
    )

    for model in MODELS:
        print(f"\nМодель: {model}", flush=True)
        print("Генерація тексту...", flush=True)

        start = perf_counter()

        response = CLIENT.generate(
            model=model,
            prompt=prompt,
            options=OPTIONS,
            keep_alive=0,
        )

        elapsed = perf_counter() - start
        answer = (response.response or "").strip()

        if not answer:
            answer = "Модель не повернула текст відповіді."

        result = f"Модель: {model}\nРежим: Generate\n\n" + format_result(
            prompt, answer, response, elapsed
        )

        save_result(model, "generate", result)


if __name__ == "__main__":
    run_generate()
