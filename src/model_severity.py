"""Crash severity model: given a truck-involved crash on I-45, how likely is it to be serious or fatal?

    python3 src/model_severity.py

Two models, same features, honest time split (train 2016-2022, test 2023-2025):
  - logistic regression (baseline, readable odds ratios)
  - gradient boosting (HistGradientBoostingClassifier; can pick up interactions like night x rural)

Checked on: ROC AUC, average precision (serious/fatal is ~4% of crashes, so this matters more than
accuracy), Brier score, and calibration (does a predicted 10% really happen 10% of the time?).

Outputs
  outputs/severity_metrics.csv
  outputs/severity_calibration.csv
  outputs/severity_importance.csv     permutation importance (drop in AUC when a feature is shuffled)
  outputs/severity_odds_ratios.csv    logistic regression odds ratios
"""

import os

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, OrdinalEncoder, StandardScaler

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLEAN, OUT = os.path.join(ROOT, "data", "clean"), os.path.join(ROOT, "outputs")
CAT = ["light", "weather", "surface", "collision", "area", "time_of_day", "weekend", "work_zone"]
NUM = ["speed_limit", "lanes"]
TRAIN_END = 2022


def features(c):
    c = c[c["kabco"] != "U"].copy()
    c["area"] = np.where(c["rural"], "rural", "urban")
    h = c["hour"].fillna(-1)
    c["time_of_day"] = pd.cut(h, [-2, -0.5, 5.5, 9.5, 15.5, 19.5, 23.5],
                              labels=["unknown", "night 0-5", "morning 6-9", "midday 10-15",
                                      "evening 16-19", "late 20-23"]).astype(str)
    c["weekend"] = c["day_of_week"].isin(["SATURDAY", "SUNDAY"]).map({True: "weekend", False: "weekday"})
    c["work_zone"] = c["work_zone"].map({True: "work zone", False: "no work zone"})
    for n in NUM:
        c[n] = c[n].fillna(c[n].median())
    c["y"] = c["serious_or_fatal"].astype(int)
    return c


def calibration(y, p, name, bins=8):
    q = pd.qcut(p, bins, duplicates="drop")
    g = pd.DataFrame({"y": y, "p": p, "bin": q}).groupby("bin", observed=True)
    return pd.DataFrame({"model": name, "mean_predicted": g["p"].mean().values,
                         "observed_rate": g["y"].mean().values, "crashes": g.size().values})


def main():
    c = features(pd.read_csv(os.path.join(CLEAN, "crashes_clean.csv")))
    tr, te = c[c["year"] <= TRAIN_END], c[c["year"] > TRAIN_END]
    Xtr, Xte, ytr, yte = tr[CAT + NUM], te[CAT + NUM], tr["y"], te["y"]

    logit = Pipeline([
        ("prep", ColumnTransformer([("cat", OneHotEncoder(handle_unknown="ignore", drop="first"), CAT),
                                    ("num", StandardScaler(), NUM)])),
        ("clf", LogisticRegression(max_iter=2000, C=1.0)),
    ])
    gbm = Pipeline([
        ("prep", ColumnTransformer([("cat", OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1), CAT),
                                    ("num", "passthrough", NUM)])),
        ("clf", HistGradientBoostingClassifier(
            categorical_features=list(range(len(CAT))), max_depth=3, learning_rate=0.05, max_iter=300,
            min_samples_leaf=40, l2_regularization=1.0, early_stopping=True, validation_fraction=0.2,
            random_state=45)),
    ])

    rows, cal = [], []
    prevalence = yte.mean()
    rows.append({"model": "base rate only", "roc_auc": 0.5, "average_precision": prevalence,
                 "brier": brier_score_loss(yte, np.full(len(yte), ytr.mean())),
                 "test_serious_share": prevalence, "train_crashes": len(tr), "test_crashes": len(te)})
    models = {"logistic regression": logit, "gradient boosting": gbm}
    for name, m in models.items():
        m.fit(Xtr, ytr)
        p = m.predict_proba(Xte)[:, 1]
        rows.append({"model": name, "roc_auc": roc_auc_score(yte, p), "average_precision": average_precision_score(yte, p),
                     "brier": brier_score_loss(yte, p), "test_serious_share": prevalence,
                     "train_crashes": len(tr), "test_crashes": len(te)})
        cal.append(calibration(yte.to_numpy(), p, name))
    metrics = pd.DataFrame(rows)
    metrics.to_csv(os.path.join(OUT, "severity_metrics.csv"), index=False)
    pd.concat(cal).to_csv(os.path.join(OUT, "severity_calibration.csv"), index=False)

    imp = []
    for name, m in models.items():
        r = permutation_importance(m, Xte, yte, scoring="roc_auc", n_repeats=20, random_state=45)
        for f, mu, sd in zip(CAT + NUM, r.importances_mean, r.importances_std):
            imp.append({"model": name, "feature": f, "auc_drop": mu, "auc_drop_sd": sd})
    imp = pd.DataFrame(imp).sort_values(["model", "auc_drop"], ascending=[True, False])
    imp.to_csv(os.path.join(OUT, "severity_importance.csv"), index=False)

    names = logit.named_steps["prep"].get_feature_names_out()
    coefs = logit.named_steps["clf"].coef_[0]
    orr = pd.DataFrame({"feature": names, "odds_ratio": np.exp(coefs)})
    orr["feature"] = orr["feature"].str.replace("cat__", "").str.replace("num__", "per 1 SD of ")
    orr = orr.sort_values("odds_ratio", ascending=False)
    orr.to_csv(os.path.join(OUT, "severity_odds_ratios.csv"), index=False)

    pd.set_option("display.width", 160)
    pd.set_option("display.float_format", lambda x: f"{x:,.3f}")
    print("METRICS (test 2023-2025)\n", metrics.to_string(index=False))
    print("\nCALIBRATION\n", pd.concat(cal).to_string(index=False))
    print("\nPERMUTATION IMPORTANCE\n", imp.to_string(index=False))
    print("\nODDS RATIOS (logistic)\n", orr.to_string(index=False))


if __name__ == "__main__":
    main()
