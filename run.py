"""Run the whole project: SQL reports, features, models, charts.

Usage:  python run.py
"""
import pandas as pd
from sklearn.inspection import permutation_importance

from src import charts, database, model

FIGURES = database.ROOT / "reports" / "figures"


def main():
    database.TABLES.mkdir(parents=True, exist_ok=True)
    FIGURES.mkdir(parents=True, exist_ok=True)

    con = database.load()
    tables = {}
    for name in database.REPORTS:
        tables[name] = database.run(con, name)
        tables[name].to_csv(database.TABLES / f"{name}.csv", index=False)
    print(tables["02_kpi_summary"].T.to_string(header=False), "\n")

    df = database.features(con)
    results, scores, boosting, thresholds = model.compare(df)
    results["threshold"] = pd.Series(thresholds)
    results.round(4).to_csv(database.TABLES / "09_model_results.csv")
    print(results.round(3).T.to_string(), "\n")

    # All test frauds plus a sample of genuine rows would distort precision, so use a plain sample.
    test = model.split(df)[2].sample(100_000, random_state=42)
    imp = permutation_importance(boosting, model.prepare(test), test.is_fraud, n_repeats=3,
                                 scoring="average_precision", random_state=42)
    importance = (pd.DataFrame({"feature": model.FEATURES, "importance": imp.importances_mean})
                  .sort_values("importance", ascending=False))
    importance.round(4).to_csv(database.TABLES / "10_feature_importance.csv", index=False)
    print(importance.round(4).to_string(index=False))

    charts.loss_by_category(tables["03_fraud_by_category"], FIGURES / "loss_by_category.png")
    charts.rate_by_hour(tables["04_fraud_by_hour"], FIGURES / "rate_by_hour.png")
    charts.precision_recall(model.split(df)[2].is_fraud, scores, results,
                            FIGURES / "precision_recall.png")
    charts.feature_importance(importance, FIGURES / "feature_importance.png")


if __name__ == "__main__":
    main()
