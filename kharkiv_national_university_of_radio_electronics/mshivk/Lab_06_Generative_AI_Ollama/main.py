from pathlib import Path
from time import perf_counter

import ollama


MODELS = ["qwen3-vl:4b-instruct", "gemma3:4b"]

CLIENT = ollama.Client(host="http://localhost:11434")

OPTIONS = {
    "temperature": 0,
    "num_ctx": 4096,
    "num_predict": 2048,
    "seed": 42,
}

RESULTS = Path(__file__).resolve().parent / "results"
RESULTS.mkdir(exist_ok=True)


def format_result(prompt, answer, response, elapsed):
    tokens = response.eval_count or 0
    duration = (response.eval_duration or 0) / 1e9
    speed = tokens / duration if duration > 0 else 0

    return (
        f"Запит: {prompt}\n\n"
        f"Відповідь:\n{answer}\n\n"
        f"Час виконання: {elapsed:.2f} с\n"
        f"Кількість згенерованих токенів: {tokens}\n"
        f"Швидкість генерації: {speed:.2f} токенів/с\n"
        f"Причина завершення: {response.done_reason}\n"
        f"{'-' * 60}\n"
    )


def save_result(model, mode, text):
    filename = f"{model.replace(':', '_')}_{mode}.txt"
    path = RESULTS / filename

    path.write_text(text, encoding="utf-8")

    print(text)
    print(f"Результат збережено: {path.name}\n")


def run_chat():
    prompts = [
        "Поясни, що таке фішинг, та назви три його "
        "основні ознаки. Відповідай українською, до 80 слів.",
        "Назви три дії після отримання фішингового "
        "повідомлення. Відповідай українською, до 60 слів.",
    ]

    for model in MODELS:
        print(f"\nМодель: {model}\n", flush=True)

        messages = []
        results = [f"Модель: {model}\nРежим: Chat\n\n"]

        for i, prompt in enumerate(prompts):
            print(
                f"Обробка запиту {i + 1}/{len(prompts)}...",
                flush=True,
            )

            messages.append(
                {
                    "role": "user",
                    "content": prompt,
                }
            )

            start = perf_counter()

            response = CLIENT.chat(
                model=model,
                messages=messages,
                options=OPTIONS,
                keep_alive=0 if i == len(prompts) - 1 else "5m",
            )

            elapsed = perf_counter() - start
            answer = (response.message.content or "").strip()

            if not answer:
                results.append(
                    format_result(
                        prompt,
                        "Модель не повернула текст відповіді.",
                        response,
                        elapsed,
                    )
                )
                break

            messages.append(
                {
                    "role": "assistant",
                    "content": answer,
                }
            )

            results.append(format_result(prompt, answer, response, elapsed))

        save_result(model, "chat", "".join(results))


if __name__ == "__main__":
    run_chat()
