![Credit Card Fraud Detection: Catching 91% of fraud at 88% precision, tested on later data](docs/banner.svg)

[Study guide](docs/GUIDE.md) · [Study guide as PDF](docs/GUIDE.pdf)

<!-- end header -->

Which card transactions are fraudulent, when and where do they happen, and how many can be caught without burying analysts in false alarms? This project answers that with **SQL** (DuckDB) and **Python** on 1.7 million simulated card transactions.

## Results

| | |
|---|---|
| Transactions | 1,702,238 over two years (2019–2020), 997 cards, 693 merchants |
| Fraud rate | 0.56% of transactions, but 4.2% of money spent |
| Fraud loss | $5.12M, averaging $541 per fraud against $69 for a genuine purchase |
| Best model | Catches **91% of frauds** and **94% of fraud losses** at **88% precision** |

The model results come from the last six months of data, which were not used for training or for choosing the alert threshold.

### 1. Fraud losses sit in four categories
Online shopping alone is 44% of losses.

![Fraud loss by category](reports/figures/loss_by_category.png)

### 2. Fraud happens at night
![Fraud rate by hour](reports/figures/rate_by_hour.png)

### 3. Speed matters after the first fraud
A targeted card sees about 10 frauds. **93% of losses come after the first one**, and 42% come more than 24 hours after it. That is the most that fast blocking could save, since it assumes the first fraud is confirmed at once. ([query](sql/07_first_fraud_response.sql))

### 4. A model beats a hand-written rule
| Test period | Precision | Recall | Fraud loss caught | Alerts per day | False alarms |
|---|---|---|---|---|---|
| Rule: $200+ between 22:00 and 04:00 | 20% | 66% | 85% | 43 | 6,677 |
| Logistic regression | 52% | 55% | 76% | 14 | 1,321 |
| **Gradient boosting** | **88%** | **91%** | **94%** | **14** | **322** |

The simple rule already catches 85% of the money, but four out of five of its alerts are wrong. Boosting catches more with a third of the alerts.

![Precision-recall curve](reports/figures/precision_recall.png)

The model relies mainly on the amount, the category and the card's spending in the past 24 hours. Distance from home to merchant adds nothing in this data.

![Feature importance](reports/figures/feature_importance.png)

## How it works

```
data/*.csv ──> DuckDB ──> sql/01–08 reports ──> reports/tables, reports/figures
                  └─────> sql/09 features ────> src/model.py ──> alerts and results
```

- **[sql/](sql)**: one business question per file, using window functions, CTEs, `LAG`, `RANK` and `QUALIFY`
- **[src/model.py](src/model.py)**: features, time-based split, models, evaluation
- **[notebooks/fraud_analysis.ipynb](notebooks/fraud_analysis.ipynb)**: the analysis step by step
- **[tests/](tests)**: 15 tests, including one that checks features never use future data

### Decisions worth knowing
- **Split by time, not at random.** Train until 20 Mar 2020, choose the threshold on the next three months, test on 21 Jun – 31 Dec 2020. A random split would let the model learn from the future.
- **Precision and recall, not accuracy.** Marking everything as genuine would be 99.4% accurate and catch nothing.
- **Threshold chosen for the analyst team.** It is the lowest score that reaches 90% precision on the validation period; it gave 88% on the test period. Logistic regression never reaches 90%, so it gets the same number of validation alerts for a fair comparison.
- **No leakage.** Every window in [the feature query](sql/09_features.sql) ends one second before the transaction. Past fraud labels are not used, because real disputes arrive weeks later.
- **Age and gender are left out**, so nobody is flagged for who they are.

## Data

The transactions are **simulated**. They come from [Sparkov](https://github.com/namebrandon/Sparkov_Data_Generation) (MIT licence), the same simulator behind the Kaggle dataset [Credit Card Transactions Fraud Detection](https://www.kaggle.com/datasets/kartik2112/fraud-detection). I generated a fresh set with fixed seeds instead of using the Kaggle files, so the numbers here will not match Kaggle notebooks exactly.

The project uses Sparkov v0.5. In v1.0, amounts no longer match their category because rows are re-sorted before amounts are assigned. That showed up as a model scoring 0.96 on a random split but 0.73 on a time split.

## Run it

```bash
pip install -r requirements.txt
python scripts/generate_data.py    # about 2 minutes, writes data/ (450 MB)
python run.py                      # SQL reports, models, charts
pytest
```

To use the Kaggle data instead, put `fraudTrain.csv` and `fraudTest.csv` in `data/` and skip the second line. The columns are the same.

## Limits
- Simulated fraud is more regular than real fraud, so these scores are optimistic. Real fraudsters adapt to the rules.
- In the simulator almost every card is hit by fraud once. In real life most cards never are.
- "Loss" is the full amount of fraudulent transactions, before chargebacks or recoveries.
