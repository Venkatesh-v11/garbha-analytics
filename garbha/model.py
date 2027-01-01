"""Logistic regression pipeline, held-out evaluation, and stratified cross-validation."""
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, confusion_matrix, precision_score,
                             recall_score, roc_auc_score)
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from garbha.config import CV_FOLDS, FEATURES, RANDOM_STATE, TARGET, TEST_SIZE


def build_model():
    return Pipeline([("scale", StandardScaler()),
                     ("clf", LogisticRegression(max_iter=1000))])


def train_and_evaluate(df, threshold=0.5):
    if df[TARGET].nunique() < 2:
        raise ValueError("Need both success and failure cases to train")

    X, y = df[FEATURES], df[TARGET]
    X_tr, X_te, y_tr, y_te = train_test_split(
        X, y, test_size=TEST_SIZE, stratify=y, random_state=RANDOM_STATE)

    model = build_model().fit(X_tr, y_tr)
    proba = model.predict_proba(X_te)[:, 1]
    pred = (proba >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_te, pred, labels=[0, 1]).ravel()

    cv = StratifiedKFold(n_splits=CV_FOLDS, shuffle=True, random_state=RANDOM_STATE)
    cv_auc = cross_val_score(build_model(), X, y, cv=cv, scoring="roc_auc")

    metrics = {
        "test_cases": int(len(y_te)),
        "accuracy": float(accuracy_score(y_te, pred)),
        "precision": float(precision_score(y_te, pred, zero_division=0)),
        "recall": float(recall_score(y_te, pred, zero_division=0)),
        "roc_auc": float(roc_auc_score(y_te, proba)),
        "true_positive": int(tp), "true_negative": int(tn),
        "false_positive": int(fp), "false_negative": int(fn),
        "cv_auc_mean": float(cv_auc.mean()),
        "cv_auc_std": float(cv_auc.std()),
    }
    coef = pd.Series(model.named_steps["clf"].coef_[0], index=FEATURES,
                     name="standardized_coefficient")
    test_df = df.loc[X_te.index].assign(
        actual_success=y_te.values,
        predicted_probability=proba.round(4),
        predicted_success=pred)
    return model, metrics, coef, test_df