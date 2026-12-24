from pathlib import Path
from textwrap import dedent
import nbformat as nbf

source = Path("notebooks/threat_actors_classification.ipynb")
target = Path("notebooks/threat_actors_classification_lr5.ipynb")

notebook = nbf.read(source, as_version=4)

code = nbf.v4.new_code_cell
markdown = nbf.v4.new_markdown_cell

notebook.cells = [
    markdown("# Threat Actor Attribution — Laboratory Work 5"),
    code(
        dedent("""
        from pathlib import Path
        import pandas as pd
        import matplotlib.pyplot as plt

        from sklearn.compose import ColumnTransformer
        from sklearn.preprocessing import OneHotEncoder, StandardScaler, LabelEncoder
        from sklearn.pipeline import Pipeline
        from sklearn.model_selection import train_test_split
        from sklearn.metrics import accuracy_score
        from sklearn.base import clone

        from sklearn.neighbors import KNeighborsClassifier
        from sklearn.tree import DecisionTreeClassifier
        from sklearn.ensemble import RandomForestClassifier
        from sklearn.svm import SVC
        from sklearn.naive_bayes import GaussianNB
        from xgboost import XGBClassifier

        ROOT = Path.cwd()

        if ROOT.name == "notebooks":
            ROOT = ROOT.parent

        DATA = ROOT / "data" / "processed"
        RESULTS = ROOT / "results"
        RESULTS.mkdir(exist_ok=True)

        train = pd.read_csv(DATA / "train.csv", keep_default_na=False)
        test = pd.read_csv(DATA / "test.csv", keep_default_na=False)

        print("Training records:", len(train))
        print("Test records:", len(test))
        print("Classes:", sorted(train["Actor"].unique()))
    """).strip()
    ),
    code(
        dedent("""
        def extract_features(frame):
            features = frame[
                ["IoC Class", "IoC Type", "IoC Subtype"]
            ].copy()

            features["Domain suffix"] = ""
            features["IP prefix"] = ""
            features["Domain length"] = 0
            features["Domain labels"] = 0
            features["Digit ratio"] = 0.0

            for i, row in frame.iterrows():
                value = row["Indicator"].replace("[.]", ".")

                if row["IoC Type"] == "Domain":
                    features.at[i, "Domain suffix"] = value.split(".")[-1]
                    features.at[i, "Domain length"] = len(value)
                    features.at[i, "Domain labels"] = len(value.split("."))
                    features.at[i, "Digit ratio"] = (
                        sum(c.isdigit() for c in value) / max(len(value), 1)
                    )

                elif row["IoC Type"] == "IP address":
                    features.at[i, "IP prefix"] = value.split(".")[0]

            return features

        categorical = [
            "IoC Class",
            "IoC Type",
            "IoC Subtype",
            "Domain suffix",
            "IP prefix",
        ]

        numerical = [
            "Domain length",
            "Domain labels",
            "Digit ratio",
        ]

        preprocessing = ColumnTransformer([
            ("categorical", OneHotEncoder(
                handle_unknown="ignore",
                sparse_output=False
            ), categorical),
            ("numerical", StandardScaler(), numerical),
        ])

        X_train = extract_features(train)
        X_test = extract_features(test)

        encoder = LabelEncoder()
        y_train = encoder.fit_transform(train["Actor"])
        y_test = encoder.transform(test["Actor"])

        X_fit, X_val, y_fit, y_val = train_test_split(
            X_train,
            y_train,
            test_size=0.2,
            stratify=y_train,
            random_state=15,
        )

        summary = []

        predictions = test[
            ["ID", "Year of attack", "Actor"]
        ].copy()

        print("Internal training:", len(X_fit))
        print("Internal validation:", len(X_val))
        print("External test:", len(X_test))
    """).strip()
    ),
    code(
        dedent("""
        def evaluate(name, estimator):
            pipeline = Pipeline([
                ("preprocessing", clone(preprocessing)),
                ("classifier", estimator),
            ])

            pipeline.fit(X_fit, y_fit)
            validation_accuracy = accuracy_score(
                y_val, pipeline.predict(X_val)
            )

            pipeline.fit(X_train, y_train)
            predicted = pipeline.predict(X_test)

            correct = int((predicted == y_test).sum())
            incorrect = len(y_test) - correct
            accuracy = accuracy_score(y_test, predicted)

            predictions[name] = encoder.inverse_transform(predicted)

            summary.append({
                "Model": name,
                "Total": len(y_test),
                "Correct": correct,
                "Incorrect": incorrect,
                "Validation Accuracy": validation_accuracy,
                "Test Accuracy": accuracy,
            })

            print("===", name, "===")
            print("Total predictions:", len(y_test))
            print("Correct predictions:", correct)
            print("Incorrect predictions:", incorrect)
            print(f"Validation Accuracy: {validation_accuracy:.2%}")
            print(f"Test Accuracy: {accuracy:.2%}")

            print("\\nPredicted actors:")
            print(predictions[name].value_counts().to_string())
    """).strip()
    ),
    code('evaluate("KNN", KNeighborsClassifier(n_neighbors=3))'),
    code('evaluate("Decision Tree", DecisionTreeClassifier(random_state=15))'),
    code(
        dedent("""
        evaluate(
            "Random Forest",
            RandomForestClassifier(
                n_estimators=100,
                random_state=15
            )
        )
    """).strip()
    ),
    code('evaluate("SVC", SVC(kernel="rbf"))'),
    code(
        dedent("""
        evaluate(
            "XGBoost",
            XGBClassifier(
                n_estimators=100,
                max_depth=4,
                learning_rate=0.1,
                random_state=15,
                eval_metric="mlogloss",
                n_jobs=2
            )
        )
    """).strip()
    ),
    code('evaluate("Gaussian NB", GaussianNB())'),
    code(
        dedent("""
        results = pd.DataFrame(summary)

        results.to_csv(
            RESULTS / "ml_accuracy.csv",
            index=False
        )

        predictions.to_csv(
            RESULTS / "ml_predictions.csv",
            index=False
        )

        print("=== ML CLASSIFICATION RESULTS ===")

        display(
            results.style.format({
                "Validation Accuracy": "{:.2%}",
                "Test Accuracy": "{:.2%}",
            })
        )

        chart = results.set_index("Model")[
            ["Validation Accuracy", "Test Accuracy"]
        ] * 100

        ax = chart.plot(
            kind="bar",
            figsize=(10, 5),
            color=["steelblue", "seagreen"],
            rot=20
        )

        ax.set_ylabel("Accuracy, %")
        ax.set_ylim(0, 100)
        ax.set_title("Threat Actor Classification")

        plt.tight_layout()
        plt.savefig(
            RESULTS / "ml_accuracy.png",
            dpi=200,
            bbox_inches="tight"
        )
        plt.show()

        print("Results saved successfully.")
    """).strip()
    ),
]

notebook.metadata["kernelspec"] = {
    "display_name": "Python 3",
    "language": "python",
    "name": "python3",
}

nbf.validate(notebook)

for i, cell in enumerate(notebook.cells):
    if cell.cell_type == "code":
        compile(cell.source, f"cell_{i}", "exec")

nbf.write(notebook, target)

print("=== NOTEBOOK ADAPTATION ===")
print("Original notebook preserved:", source.exists())
print("Adapted notebook:", target)
print("Cells:", len(notebook.cells))
print("Classifiers: 6")
print("Syntax validation: PASSED")
