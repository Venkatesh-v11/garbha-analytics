"""Derived columns for reporting and Power BI. The model uses config.FEATURES only."""
import pandas as pd


def add_features(df):
    out = df.copy()
    out["age_band"] = pd.cut(out["age"], bins=[0, 35, 40, 100], right=False,
                             labels=["under_35", "35_to_39", "40_plus"]).astype(str)
    out["amh_band"] = pd.cut(out["amh"], bins=[0, 1, 3, 100], right=False,
                             labels=["low_under_1", "mid_1_to_3", "high_3_plus"]).astype(str)
    return out