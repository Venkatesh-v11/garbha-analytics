import pandas as pd
import pytest
from openpyxl import load_workbook
from garbha import db, etl, features, model, report
from garbha.synthetic import generate


def raw_frame(rows):
    return pd.DataFrame(rows, columns=["age", "amh", "embryos_transferred",
                                       "embryo_grade", "endometrium_mm", "successful"]).astype(str)


def test_parse_outcome_variants():
    assert etl.parse_outcome("Yes") == 1
    assert etl.parse_outcome("no") == 0
    assert etl.parse_outcome("maybe") is None


def test_transform_rejects_bad_rows_with_reasons():
    raw = raw_frame([
        ["30", "2.5", "1", "3", "9.0", "1"],   # valid
        ["99", "2.5", "1", "3", "9.0", "1"],   # age out of range
        ["30", "", "1", "3", "9.0", "0"],      # amh missing
        ["30", "2.5", "1", "3", "9.0", "maybe"],  # bad outcome
    ])
    clean, rejected, quality = etl.transform(raw)
    assert len(clean) == 1
    assert quality["rows_rejected"] == 3
    assert "age outside" in rejected.loc[0, "reason"]
    assert "amh missing" in rejected.loc[1, "reason"]
    assert "unrecognized outcome" in rejected.loc[2, "reason"]


def test_transform_removes_duplicates():
    raw = raw_frame([["30", "2.5", "1", "3", "9.0", "1"]] * 2)
    clean, _, quality = etl.transform(raw)
    assert len(clean) == 1
    assert quality["duplicates_removed"] == 1


def test_transform_requires_columns():
    with pytest.raises(ValueError):
        etl.transform(pd.DataFrame({"age": ["30"]}))


@pytest.fixture(scope="module")
def pipeline():
    raw = generate(1500, seed=3).astype(str)
    clean, rejected, quality = etl.transform(raw)
    clean = features.add_features(clean)
    _, metrics, coef, test_df = model.train_and_evaluate(clean)
    return clean, rejected, quality, metrics, coef, test_df


def test_model_beats_chance(pipeline):
    _, metrics, _, _ = pipeline[0], pipeline[3], pipeline[4], pipeline[5]
    assert metrics["roc_auc"] > 0.6
    assert metrics["cv_auc_mean"] > 0.6


def test_grade_has_positive_weight(pipeline):
    coef = pipeline[4]
    assert coef["embryo_grade"] > 0


def test_sql_views_match_clean_rows(pipeline, tmp_path):
    clean, rejected, _, _, _, test_df = pipeline
    path = db.load_warehouse({"cycles_clean": clean, "model_predictions": test_df,
                              "rejected_rows": rejected}, db_path=tmp_path / "t.db")
    total = db.query("SELECT SUM(cycles) AS n FROM v_success_by_grade", db_path=path)
    assert int(total["n"][0]) == len(clean)


def test_excel_has_expected_sheets(pipeline, tmp_path):
    clean, _, quality, metrics, coef, test_df = pipeline
    out = report.write_excel(tmp_path / "r.xlsx", quality, metrics, coef, clean, test_df)
    assert load_workbook(out).sheetnames == [
        "Data_Quality", "Model_Metrics", "Feature_Influence", "Grade_Analysis", "Test_Predictions"]