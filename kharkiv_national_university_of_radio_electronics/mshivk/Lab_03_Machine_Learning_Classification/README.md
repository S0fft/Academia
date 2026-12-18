# Лабораторна робота №3 – Машинне навчання (класифікація, кейс стаді)

**Дисципліна:** Методи штучного інтелекту в кібербезпеці (ХНУРЕ)

## Використані технології

- Python 3.14.7
- Jupyter Notebook
- Pandas
- NumPy
- Matplotlib
- Seaborn
- Scikit-learn
- NLTK

## Виконані завдання

- Завантаження та аналіз набору даних SMS Spam Collection.
- Попередня обробка тексту, токенізація та стемінг.
- Векторизація текстових повідомлень методом TF-IDF.
- Навчання моделі Multinomial Naive Bayes.
- Побудова матриці помилок та оцінювання якості класифікації.
- Класифікація нових SMS-повідомлень.

## Результати

| Метрика | Значення |
|---|---:|
| Accuracy | 95,95 % |
| Precision (Spam) | 98,72 % |
| Recall (Spam) | 65,81 % |
| F1-Score (Spam) | 78,97 % |

## Джерело даних

[SMS Spam Collection Dataset](https://www.kaggle.com/datasets/uciml/sms-spam-collection-dataset)

## Порядок запуску

1. Завантажити файл spam.csv та розмістити його в каталозі лабораторної роботи.
2. Створити віртуальне середовище Python.
3. Встановити залежності:

```bash
python -m pip install -r requirements.txt
python -m nltk.downloader stopwords
```

4. Відкрити Jupyter Notebook та вибрати відповідне ядро Python.
5. Виконати всі комірки Notebook.

## Структура проєкту

- Lab_03_Machine_Learning_Classification.ipynb — програмна реалізація.
- dataset_analysis.png — аналіз набору даних.
- confusion_matrix.png — матриця помилок.
- requirements.txt — залежності проєкту.
- README.md — документація.
