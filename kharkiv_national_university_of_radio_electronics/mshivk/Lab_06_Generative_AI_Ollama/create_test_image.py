from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


ASSETS = Path(__file__).resolve().parent / "assets"
ASSETS.mkdir(exist_ok=True)

image = Image.new("RGB", (1000, 520), "#e8edf3")
draw = ImageDraw.Draw(image)

title_font = ImageFont.truetype("arialbd.ttf", 30)
text_font = ImageFont.truetype("arial.ttf", 24)
small_font = ImageFont.truetype("arial.ttf", 19)

draw.rounded_rectangle(
    (30, 30, 970, 490),
    radius=16,
    fill="white",
    outline="#b8c2cc",
    width=2,
)

draw.text(
    (60, 55),
    "Електронне повідомлення",
    font=title_font,
    fill="#172b4d",
)

draw.text(
    (60, 120),
    "Відправник: support@account-check.invalid",
    font=text_font,
    fill="black",
)

draw.text(
    (60, 165),
    "Тема: Термінова перевірка облікового запису",
    font=text_font,
    fill="black",
)

draw.line((60, 215, 940, 215), fill="#b8c2cc", width=2)

lines = [
    "Запит: надіслати пароль облікового запису.",
    "Зазначений термін: 15 хвилин.",
    "Заявлений наслідок: блокування облікового запису.",
]

for i, line in enumerate(lines):
    draw.text(
        (60, 250 + i * 48),
        line,
        font=text_font,
        fill="#222222",
    )

draw.text(
    (60, 440),
    "Навчальний приклад. Усі дані вигадані.",
    font=small_font,
    fill="#64748b",
)

path = ASSETS / "phishing_example.png"
image.save(path)

print(f"Зображення збережено: {path}")
print(f"Розмір зображення: {image.size}")
