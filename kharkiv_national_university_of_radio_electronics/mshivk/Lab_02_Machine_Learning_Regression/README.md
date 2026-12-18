# Лабораторна робота №2 – Машинне навчання (регресія)

**Дисципліна:** Методи штучного інтелекту в кібербезпеці (ХНУРЕ)

## Використані технології

- Python
- Jupyter Notebook
- Pandas
- NumPy
- Matplotlib
- Seaborn
- Scikit-learn

## Виконані завдання

- Завантаження, дослідження та очищення даних.
- Побудова регресійної моделі Decision Tree.
- Валідація та оцінювання якості моделі.
- Дослідження недонавчання та перенавчання.
- Побудова моделі Random Forest.
- Порівняння регресійних моделей.
- Прогнозування вартості нерухомості.
- Формування конкурсного файлу submission.csv для Kaggle.

## Результати

| Модель | MAE (AUD) | RMSE (AUD) | R² |
|---|---:|---:|---:|
| Decision Tree | 273518.02 | 518329.23 | 0.5065 |
| Optimized Decision Tree | 260235.05 | 508756.62 | 0.5246 |
| Random Forest | 207190.69 | 401648.20 | 0.7037 |

- Найкраща модель: Random Forest.
- Зменшення MAE: 24,25 %.
- Прогнозована вартість умовного об'єкта: 1 814 330 AUD.
- Кількість конкурсних прогнозів: 1459.
- Конкурсні результати збережено локально без подання на Kaggle.

## Джерела даних

- [Melbourne Housing Snapshot](https://www.kaggle.com/datasets/dansbecker/melbourne-housing-snapshot)
- [Housing Prices Competition for Kaggle Learn Users](https://www.kaggle.com/competitions/home-data-for-ml-course/data)
- [Kaggle – Intro to Machine Learning](https://www.kaggle.com/learn/intro-to-machine-learning)

## Запуск

1. Завантажити melb_data.csv до кореневої папки лабораторної роботи.
2. Завантажити train.csv, test.csv та sample_submission.csv до папки competition.
3. Встановити залежності:

```bash
python -m pip install -r requirements.txt
```

4. Відкрити Lab_02_Machine_Learning_Regression.ipynb у VS Code.
5. Вибрати відповідне ядро Python та виконати всі комірки.
