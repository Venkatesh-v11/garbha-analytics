"""Excel workbook and Power BI CSV exports."""
import json
import pandas as pd
from openpyxl.utils import get_column_letter
from garbha.config import OUTPUTS, POWERBI_DIR, TARGET


def _autosize(ws):
    for col in ws.columns:
        width = max(len(str(c.value)) if c.value is not None else 0 for c in col)
        ws.column_dimensions[get_column_letter(col[0].column)].width = min(max(10, width + 2), 45)


def write_excel(path, quality, metrics, coef, clean, test_df):
    path.parent.mkdir(parents=True, exist_ok=True)
    quality_df = pd.DataFrame(list(quality.items()), columns=["item", "value"])
    metrics_df = pd.DataFrame(list(metrics.items()), columns=["metric", "value"])
    metrics_df["value"] = metrics_df["value"].round(4)
    coef_df = coef.round(4).reset_index().rename(columns={"index": "feature"})
    grade_df = (clean.groupby("embryo_grade")[TARGET]
                .agg(cycles="size", success_rate="mean").reset_index())
    grade_df["success_rate"] = grade_df["success_rate"].round(3)

    with pd.ExcelWriter(path, engine="openpyxl") as xw:
        quality_df.to_excel(xw, sheet_name="Data_Quality", index=False)
        metrics_df.to_excel(xw, sheet_name="Model_Metrics", index=False)
        coef_df.to_excel(xw, sheet_name="Feature_Influence", index=False)
        grade_df.to_excel(xw, sheet_name="Grade_Analysis", index=False)
        test_df.to_excel(xw, sheet_name="Test_Predictions", index=False)
        for ws in xw.book.worksheets:
            _autosize(ws)
    return path


def write_powerbi(clean, test_df, quality, metrics):
    POWERBI_DIR.mkdir(parents=True, exist_ok=True)
    clean.to_csv(POWERBI_DIR / "cycles_clean.csv", index=False)
    test_df.to_csv(POWERBI_DIR / "model_predictions.csv", index=False)
    pd.DataFrame(list(metrics.items()), columns=["metric", "value"]).to_csv(
        POWERBI_DIR / "model_metrics.csv", index=False)
    pd.DataFrame(list(quality.items()), columns=["item", "value"]).to_csv(
        POWERBI_DIR / "data_quality.csv", index=False)


def write_json(metrics, quality, path=OUTPUTS / "run_summary.json"):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"data_quality": quality, "metrics": metrics},
                               indent=2, default=float), encoding="utf-8")
    return path