"""Train and compare fraud models on a time-based split.

Train on the past, choose the alert threshold on the next period, and report on the final
period, which is used only once. A random split would let the model see the future.
"""
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, precision_recall_curve
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder, StandardScaler

VALIDATION_START = "2020-03-21"
TEST_START = "2020-06-21"
TARGET_PRECISION = 0.90
RULE = "Rule: $200+ between 22:00 and 04:00"
# Money features span several orders of magnitude, so logistic regression sees their log.
MONEY = ["amt", "spend_past_24h", "amt_vs_card_avg_30d", "amt_vs_card_category_avg_30d"]
OTHER = ["hour_of_day", "day_of_week", "distance_km", "txns_past_1h", "txns_past_24h"]
# Left out on purpose: age and gender (it is unfair to flag people for who they are), and city
# population, which nearly identifies single cardholders and invites the model to memorise them.
FEATURES = MONEY + OTHER + ["category"]


def split(df):
    train = df[df.ts < VALIDATION_START]
    valid = df[(df.ts >= VALIDATION_START) & (df.ts < TEST_START)]
    test = df[df.ts >= TEST_START]
    return train, valid, test


def rule_score(df):
    """Baseline an analyst could write by hand: large purchase late at night."""
    night = df.hour_of_day.ge(22) | df.hour_of_day.lt(4)
    return (night & df.amt.ge(200)).astype(float).to_numpy()


def build_models():
    logistic = make_pipeline(
        ColumnTransformer([
            ("money", make_pipeline(SimpleImputer(strategy="median"),
                                    FunctionTransformer(np.log1p), StandardScaler()), MONEY),
            ("other", StandardScaler(), OTHER),
            ("category", OneHotEncoder(handle_unknown="ignore"), ["category", "hour_of_day"])]),
        LogisticRegression(max_iter=1000, class_weight="balanced"))
    boosting = HistGradientBoostingClassifier(
        learning_rate=0.05, max_iter=300, max_leaf_nodes=31, min_samples_leaf=100,
        l2_regularization=1.0, categorical_features="from_dtype", early_stopping=False,
        random_state=42)
    return {"Logistic regression": logistic, "Gradient boosting": boosting}


def prepare(df):
    x = df[FEATURES].copy()
    x["category"] = x["category"].astype("category")
    return x


def choose_threshold(y, score, target=TARGET_PRECISION):
    """Lowest score that still reaches the target precision, which gives the most recall."""
    precision, _, thresholds = precision_recall_curve(y, score)
    ok = np.flatnonzero(precision[:-1] >= target)
    return float(thresholds[ok[0]]) if len(ok) else float(thresholds[-1])


def evaluate(df, score, threshold):
    y = df.is_fraud.to_numpy()
    flagged = score >= threshold
    caught = flagged & (y == 1)
    days = (df.ts.max() - df.ts.min()).total_seconds() / 86400
    return {
        "average_precision": average_precision_score(y, score),
        "precision": caught.sum() / max(flagged.sum(), 1),
        "recall": caught.sum() / y.sum(),
        "fraud_loss_caught_pct": 100 * df.amt[caught].sum() / df.amt[y == 1].sum(),
        "alerts_per_day": flagged.sum() / days,
        "false_alarms": int((flagged & (y == 0)).sum()),
        "missed_frauds": int((~flagged & (y == 1)).sum()),
    }


def compare(df):
    """Return (results table, test scores by model, fitted boosting model, thresholds).

    Boosting alerts at the validation threshold that reaches TARGET_PRECISION. Logistic
    regression never reaches that precision, so it is given the same number of validation
    alerts instead: same analyst workload, fair comparison.
    """
    train, valid, test = split(df)
    models = build_models()
    valid_scores = {}
    for name, model in models.items():
        model.fit(prepare(train), train.is_fraud)
        valid_scores[name] = model.predict_proba(prepare(valid))[:, 1]
    boosting, logistic = "Gradient boosting", "Logistic regression"
    best = choose_threshold(valid.is_fraud, valid_scores[boosting])
    n_alerts = int((valid_scores[boosting] >= best).sum())
    thresholds = {
        RULE: 1.0,
        logistic: float(np.sort(valid_scores[logistic])[-n_alerts]),
        boosting: best,
    }
    scores = {RULE: rule_score(test)}
    for name, model in models.items():
        scores[name] = model.predict_proba(prepare(test))[:, 1]
    rows = {name: evaluate(test, scores[name], thresholds[name]) for name in thresholds}
    return pd.DataFrame(rows).T.rename_axis("model"), scores, models[boosting], thresholds
