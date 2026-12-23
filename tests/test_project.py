import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src import database, model  # noqa: E402

# time, card, amount, category, is_fraud
ROWS = [
    ("2020-01-01 10:00:00", "A", 100, "home", 0),
    ("2020-01-01 10:30:00", "A", 300, "home", 0),
    ("2020-01-01 10:30:00", "A", 50, "travel", 0),   # same second as the row above
    ("2020-01-02 23:00:00", "A", 900, "travel", 1),
    ("2020-01-01 10:15:00", "B", 20, "home", 0),
]


@pytest.fixture
def con(tmp_path):
    df = pd.DataFrame(ROWS, columns=["trans_date_trans_time", "cc_num", "amt", "category",
                                     "is_fraud"])
    df["trans_num"] = [f"t{i}" for i in range(len(df))]
    df["merchant"] = "fraud_Shop Ltd"
    df = df.assign(state="NY", lat=40.0, long=-74.0, merch_lat=41.0, merch_long=-74.0)
    df.iloc[:3].to_csv(tmp_path / "train.csv")
    df.iloc[3:].to_csv(tmp_path / "test.csv")
    return database.load(tmp_path / "train.csv", tmp_path / "test.csv")


def test_load_combines_files_and_cleans_merchant(con):
    assert con.execute("SELECT COUNT(*) FROM transactions").fetchone()[0] == len(ROWS)
    assert con.execute("SELECT DISTINCT merchant FROM transactions").fetchall() == [("Shop Ltd",)]


@pytest.mark.parametrize("name", database.REPORTS)
def test_every_report_runs(con, name):
    database.run(con, name)


def test_kpis(con):
    kpi = database.run(con, "02_kpi_summary").iloc[0]
    assert (kpi.transactions, kpi.fraud_transactions, kpi.fraud_loss) == (5, 1, 900)
    assert kpi.fraud_rate_pct == 20


def test_features_use_only_the_past(con):
    f = database.features(con).set_index("trans_num")
    # First purchase on a card has no history, and card B is not mixed with card A.
    assert f.txns_past_24h["t0"] == 0 and np.isnan(f.amt_vs_card_avg_30d["t0"])
    assert f.txns_past_24h["t4"] == 0
    # Two purchases in the same second see the first purchase but not each other.
    assert f.txns_past_1h["t1"] == f.txns_past_1h["t2"] == 1
    assert f.amt_vs_card_avg_30d["t1"] == pytest.approx(3.0)
    # 36.5 hours later the 24-hour window is empty but the 30-day average remains (450 / 3).
    assert f.txns_past_24h["t3"] == 0
    assert f.amt_vs_card_avg_30d["t3"] == pytest.approx(900 / 150)
    assert f.amt_vs_card_category_avg_30d["t3"] == pytest.approx(900 / 50)


def test_distance(con):
    # One degree of latitude is about 111 km.
    assert database.features(con).distance_km.iloc[0] == pytest.approx(111.2, abs=0.1)


def test_split_is_ordered_in_time():
    df = pd.DataFrame({"ts": pd.date_range("2020-03-01", "2020-07-31")})
    train, valid, test = model.split(df)
    assert len(train) + len(valid) + len(test) == len(df)
    assert train.ts.max() < valid.ts.min() and valid.ts.max() < test.ts.min()


def test_threshold_reaches_target_precision():
    y = np.array([0, 0, 1, 0, 1, 1])
    score = np.array([.1, .2, .3, .4, .5, .6])
    t = model.choose_threshold(y, score, target=0.9)
    assert t == 0.5 and y[score >= t].mean() == 1


def test_evaluate_counts():
    df = pd.DataFrame({"is_fraud": [1, 1, 0, 0], "amt": [100, 300, 10, 10],
                       "ts": pd.to_datetime(["2020-01-01", "2020-01-02", "2020-01-02",
                                             "2020-01-03"])})
    r = model.evaluate(df, np.array([.2, .9, .8, .1]), 0.5)
    assert (r["precision"], r["recall"], r["fraud_loss_caught_pct"]) == (0.5, 0.5, 75)
    assert (r["false_alarms"], r["missed_frauds"], r["alerts_per_day"]) == (1, 1, 1)
