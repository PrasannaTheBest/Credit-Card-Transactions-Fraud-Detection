"""Generate two years of simulated card transactions with Sparkov.

Sparkov (https://github.com/namebrandon/Sparkov_Data_Generation, MIT) is the open-source
simulator behind the Kaggle dataset kartik2112/fraud-detection. This script runs it with
fixed seeds and writes data/fraudTrain.csv and data/fraudTest.csv using the Kaggle column
names, so either source works with the rest of the project.

Usage:  python scripts/generate_data.py [--customers 1000] [--seed 42]
"""
import argparse
import json
import os
import random
import subprocess
import sys
import tempfile
import time
from datetime import datetime
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SPARKOV = ROOT / "vendor" / "sparkov"
SPARKOV_URL = "https://github.com/namebrandon/Sparkov_Data_Generation"
# Release v0.5. Do not move to v1.0: its sample_from() re-sorts rows before assigning amounts,
# so amounts stop matching their category (a trip and a pet toy both average the same).
SPARKOV_COMMIT = "10b6b3324fd95bbe55c011b565c19925d22af5a6"
START, END = datetime(2019, 1, 1), datetime(2020, 12, 31)
SPLIT = "2020-06-21"  # first day of the test file
COLUMNS = [
    "trans_date_trans_time", "cc_num", "merchant", "category", "amt", "first", "last",
    "gender", "street", "city", "state", "zip", "lat", "long", "city_pop", "job", "dob",
    "trans_num", "unix_time", "merch_lat", "merch_long", "is_fraud",
]


def fetch_sparkov():
    if not (SPARKOV / "datagen.py").exists():
        subprocess.run(["git", "clone", "-q", SPARKOV_URL, str(SPARKOV)], check=True)
    subprocess.run(["git", "-C", str(SPARKOV), "checkout", "-q", SPARKOV_COMMIT], check=True)


def enter_sparkov():
    """Sparkov reads its config through relative paths and imports."""
    os.environ["TZ"] = "UTC"
    time.tzset()
    os.chdir(SPARKOV)
    if str(SPARKOV) not in sys.path:
        sys.path.insert(0, str(SPARKOV))


def seed_everything(seed):
    from faker import Faker
    random.seed(seed)
    np.random.seed(seed)
    Faker.seed(seed)


def run_profile(job):
    customers, profile, out, seed = job
    enter_sparkov()
    from datagen_transaction import main as simulate
    seed_everything(seed)
    simulate(customers, Path("profiles") / profile, START, END, out)
    sys.stdout.flush()
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--customers", type=int, default=1000)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    fetch_sparkov()
    enter_sparkov()
    from datagen_customer import main as simulate_customers

    config = Path("profiles/main_config.json")
    with tempfile.TemporaryDirectory() as tmp:
        customers = f"{tmp}/customers.csv"
        seed_everything(args.seed)
        simulate_customers(args.customers, args.seed, config, customers)
        jobs = [(customers, p, f"{tmp}/{i}.csv", args.seed + i + 1)
                for i, p in enumerate(json.loads(config.read_text()))]
        # One process per profile so each output file is flushed and closed on exit.
        with Pool(maxtasksperchild=1) as pool:
            files = pool.map(run_profile, jobs, chunksize=1)
        df = pd.concat([pd.read_csv(f, sep="|", dtype={"cc_num": str, "zip": str})
                        for f in files], ignore_index=True)

    df["trans_date_trans_time"] = df["trans_date"] + " " + df["trans_time"]
    df = df.sort_values(["trans_date_trans_time", "trans_num"])[COLUMNS]
    (ROOT / "data").mkdir(exist_ok=True)
    is_test = df["trans_date_trans_time"] >= SPLIT
    df[~is_test].to_csv(ROOT / "data" / "fraudTrain.csv")
    df[is_test].to_csv(ROOT / "data" / "fraudTest.csv")
    print(f"{len(df):,} transactions, {df.cc_num.nunique():,} cards, "
          f"{df.merchant.nunique():,} merchants, fraud rate {df.is_fraud.mean():.3%}")


if __name__ == "__main__":
    main()
