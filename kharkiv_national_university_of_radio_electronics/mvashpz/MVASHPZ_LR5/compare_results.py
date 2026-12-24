from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt

results = Path("results")
data = Path("data/processed")

test = pd.read_csv(data / "test.csv")
ml = pd.read_csv(results / "ml_predictions.csv")
llm = pd.read_csv(results / "llm_predictions.csv")

models = [
    "KNN",
    "Decision Tree",
    "Random Forest",
    "SVC",
    "XGBoost",
    "Gaussian NB",
    "ChatGPT",
]

assert test["ID"].is_unique
assert ml["ID"].is_unique
assert llm["ID"].is_unique
assert len(test) == len(ml) == len(llm) == 126

assert set(test["ID"]) == set(ml["ID"])
assert set(test["ID"]) == set(llm["ID"])

actors = set(pd.read_csv(data / "train.csv")["Actor"])
assert set(llm["Predicted Actor"]).issubset(actors)

combined = test[["ID", "Year of attack", "IoC Class", "IoC Type", "Actor"]].merge(
    ml[["ID"] + models[:-1]],
    on="ID",
    validate="one_to_one",
)

combined = combined.merge(
    llm.rename(columns={"Predicted Actor": "ChatGPT"}),
    on="ID",
    validate="one_to_one",
)

summary = []

for model in models:
    total = len(combined)
    correct = int((combined[model] == combined["Actor"]).sum())
    incorrect = total - correct

    summary.append(
        {
            "Model": model,
            "Total": total,
            "Correct": correct,
            "Incorrect": incorrect,
            "Accuracy (%)": round(correct / total * 100, 2),
        }
    )

comparison = pd.DataFrame(summary)

comparison.to_csv(results / "comparison.csv", index=False)

combined.to_csv(results / "prediction_details.csv", index=False)

distribution = (
    pd.DataFrame({model: combined[model].value_counts() for model in models})
    .reindex(sorted(actors))
    .fillna(0)
    .astype(int)
)

distribution.to_csv(results / "prediction_distribution.csv", index_label="Actor")

print("=== ML AND CHATGPT COMPARISON ===")
print(comparison.to_string(index=False))

print("\n=== CHATGPT PREDICTION DISTRIBUTION ===")
print(distribution["ChatGPT"].to_string())

print("\nID validation: PASSED")
print("Total models: 7")
print("Comparison: PASSED")

colors = ["steelblue"] * 6 + ["seagreen"]

fig, ax = plt.subplots(figsize=(11, 6))

bars = ax.bar(
    comparison["Model"],
    comparison["Accuracy (%)"],
    color=colors,
)

ax.bar_label(bars, fmt="%.2f%%", padding=4)
ax.set_ylim(0, 100)
ax.set_ylabel("Accuracy, %")
ax.set_xlabel("Classification method")
ax.set_title("ML and ChatGPT Attribution Accuracy")
ax.tick_params(axis="x", rotation=20)
ax.grid(axis="y", alpha=0.25)

plt.tight_layout()

plt.savefig(results / "comparison.png", dpi=200, bbox_inches="tight")

plt.close()
