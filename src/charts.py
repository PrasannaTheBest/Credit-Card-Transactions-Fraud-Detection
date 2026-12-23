"""The four charts used in the README."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.metrics import precision_recall_curve

BLUE, ORANGE, GRAY = "#257de0", "#f47230", "#c2c2c2"
INK, MUTED, GRID = "#191919", "#666666", "#e7e7e7"
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "text.color": INK,
    "axes.edgecolor": GRAY, "axes.labelcolor": MUTED, "xtick.color": MUTED,
    "ytick.color": MUTED, "axes.spines.top": False, "axes.spines.right": False,
    "axes.titlelocation": "left", "axes.titlesize": 13, "axes.titleweight": "bold",
    "axes.titlepad": 14, "axes.axisbelow": True, "figure.dpi": 150})


def _save(fig, path):
    fig.tight_layout()
    fig.savefig(path, facecolor="white")
    plt.close(fig)


def _ranked_bars(labels, values, fmt, title, xlabel, path):
    fig, ax = plt.subplots(figsize=(8, 0.34 * len(labels) + 1.4))
    ax.barh(labels, values, color=BLUE, height=0.65)
    ax.invert_yaxis()
    for i, v in enumerate(values):
        ax.annotate(fmt(v), (max(v, 0), i), xytext=(5, 0), textcoords="offset points",
                    va="center", color=INK, fontsize=9)
    ax.margins(x=0.12)
    ax.set_xticks([])
    ax.spines["bottom"].set_visible(False)
    ax.tick_params(axis="y", length=0)
    ax.set(title=title, xlabel=xlabel)
    _save(fig, path)


def loss_by_category(table, path):
    top = table.pct_of_fraud_loss.head(4).sum()
    _ranked_bars(table.category, table.fraud_loss / 1e3, lambda v: f"${v:,.0f}K",
                 f"Four categories carry {top:.0f}% of fraud losses",
                 "Fraud loss over two years", path)


def rate_by_hour(table, path):
    night = table.hour_of_day.ge(22) | table.hour_of_day.lt(4)
    share = 100 * table.fraud_transactions[night].sum() / table.fraud_transactions.sum()
    fig, ax = plt.subplots(figsize=(8, 3.8))
    ax.bar(table.hour_of_day, table.fraud_rate_pct, width=0.75,
           color=[BLUE if n else GRAY for n in night])
    ax.yaxis.grid(True, color=GRID)
    ax.set_xticks(range(0, 24, 2), [f"{h:02d}:00" for h in range(0, 24, 2)])
    ax.set(title=f"{share:.0f}% of fraud happens between 22:00 and 04:00",
           ylabel="Fraud rate (% of transactions)", xlabel="Hour of day")
    _save(fig, path)


def precision_recall(y, scores, results, path):
    fig, ax = plt.subplots(figsize=(8, 4.8))
    for name, color in (("Gradient boosting", BLUE), ("Logistic regression", ORANGE)):
        precision, recall, _ = precision_recall_curve(y, scores[name])
        ax.plot(recall, precision, color=color, lw=2, label=name)
        ax.plot(results.recall[name], results.precision[name], "o", color=color, ms=8,
                mec="white", mew=1.5)
    rule = results.index[0]
    ax.plot(results.recall[rule], results.precision[rule], "D", color=INK, ms=8, ls="none",
            mec="white", mew=1.5, label="Hand-written rule")
    ax.grid(True, color=GRID)
    ax.set(title="Boosting catches more fraud with fewer false alarms", xlim=(0, 1.01),
           ylim=(0, 1.02), xlabel="Recall (share of frauds caught)",
           ylabel="Precision (share of alerts that are fraud)")
    ax.legend(frameon=False, loc="lower left")
    fig.text(0.99, 0.01, "Dots mark the chosen alert thresholds", ha="right", fontsize=8,
             color=MUTED)
    _save(fig, path)


def feature_importance(table, path):
    _ranked_bars(table.feature, table.importance, lambda v: f"{max(v, 0):.3f}",
                 "What the model relies on",
                 "Drop in average precision when the feature is shuffled", path)
