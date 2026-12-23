"""Load the CSV files into DuckDB and run the numbered queries in sql/."""
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
SQL = ROOT / "sql"
DATA = ROOT / "data"
TABLES = ROOT / "reports" / "tables"
REPORTS = ["01_data_quality", "02_kpi_summary", "03_fraud_by_category", "04_fraud_by_hour",
           "05_fraud_by_amount", "06_monthly_trend", "07_first_fraud_response",
           "08_merchant_risk"]


def load(train=DATA / "fraudTrain.csv", test=DATA / "fraudTest.csv", database=":memory:"):
    """Return a connection holding the `transactions` table."""
    for path in (train, test):
        if not Path(path).exists():
            raise FileNotFoundError(
                f"{path} is missing. Run `python scripts/generate_data.py`, or download the "
                "Kaggle dataset kartik2112/fraud-detection into data/.")
    con = duckdb.connect(database)
    query = (SQL / "00_load.sql").read_text()
    con.execute(query.replace("{train}", str(train)).replace("{test}", str(test)))
    return con


def run(con, name):
    """Run sql/<name>.sql and return a DataFrame."""
    return con.execute((SQL / f"{name}.sql").read_text()).df()


def features(con):
    con.execute((SQL / "09_features.sql").read_text())
    return con.execute("SELECT * FROM features ORDER BY ts, trans_num").df()
