# Credit Card Fraud Detection: study guide

For revising the project before an interview. A [PDF version](GUIDE.pdf) is next to this file.

## In one minute

Banks have to stop fraud without burying analysts in false alarms. This project measures that trade-off in money, not only in accuracy.

**Built with:** Python, SQL (DuckDB), scikit-learn, pandas, Matplotlib, Jupyter, pytest

## How it flows

```mermaid
flowchart LR
    N0["<b>generate_data.py</b><br/>1.7M simulated transactions"]
    N1["<b>DuckDB</b><br/>sql/01 to 08: business questions"]
    N2["<b>sql/09 features</b><br/>only facts known before the payment"]
    N3["<b>model.py</b><br/>split by time, train, choose threshold"]
    N4["<b>Reports</b><br/>tables, charts, alert results"]
    N0 --> N1 --> N2 --> N3 --> N4
```

## The parts and how they connect

| Part | What it is |
|---|---|
| Frontend | None. The outputs are charts, tables and a notebook. |
| Backend | A Python batch job started with run.py. |
| Data | CSV files loaded into DuckDB, which can query millions of rows on a laptop. |
| Connection | SQL builds the features and Python reads them straight into scikit-learn. |

## Read the code in this order

1. `sql/09_features.sql`: window functions that never look into the future
2. `src/model.py`: time split and threshold choice
3. `sql/07_first_fraud_response.sql`: the strongest business finding
4. `tests/test_project.py`: the test for data leakage

## Basics to know

| Term | Meaning |
|---|---|
| **Precision** | Of all alerts, how many were really fraud (88%). |
| **Recall** | Of all fraud, how much was caught (91%). |
| **Class imbalance** | Only 0.56% of payments are fraud, so 'always say genuine' scores 99.4% accuracy and is useless. |
| **Data leakage** | Using information at training time that would not exist at prediction time. |
| **Gradient boosting** | Many small decision trees, each correcting the previous ones. |
| **Threshold** | The score above which an alert is raised. It is a business choice. |

## Interview questions

**Why not split randomly?**

A random split lets the model learn from the future. I trained on earlier months and tested on the last six.

**Why does the simple rule matter?**

It is the baseline. It already catches 85% of the money, but four out of five alerts are wrong. The model has to beat that to be worth running.

**Would this work in a real bank?**

Not as it stands. The data is simulated and more regular than real fraud, so real scores would be lower and the model would need retraining as fraudsters adapt.

## Where this is used

Card issuers, UPI apps and online shops all run this kind of scoring on payments.

## What to improve next

- **Live scoring:** Wrap the model in FastAPI and score one transaction per request.
- **Explain each alert:** Add SHAP values so an analyst sees why a payment was flagged.
- **Watch for drift:** Compare feature distributions month by month.

## What to learn

- [ ] Window functions
- [ ] Precision and recall
- [ ] Time-based validation
- [ ] Feature engineering
- [ ] Threshold tuning
