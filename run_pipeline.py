"""End-to-end run: extract, validate, load to SQLite, train, evaluate, and publish outputs."""
import argparse
from pathlib import Path
from garbha import db, etl, features, model, report
from garbha.config import DB_PATH, DEFAULT_INPUT, OUTPUTS


def main():
    parser = argparse.ArgumentParser(description="Garbha Analytics pipeline")
    parser.add_argument("input", nargs="?", default=str(DEFAULT_INPUT),
                        help="CSV with columns: age, amh, embryos_transferred, embryo_grade, endometrium_mm, successful")
    args = parser.parse_args()
    source = Path(args.input)
    label = "SYNTHETIC demo data, not clinical" if "synthetic" in source.name.lower() else "user-provided data"

    print("Garbha Analytics: IVF Outcome Prediction")
    print(f"Source: {source.name} [{label}]\n")

    raw = etl.extract(source)
    clean, rejected, quality = etl.transform(raw)
    print(f"[ETL] {quality['rows_in']} rows in | {quality['rows_valid']} valid | "
          f"{quality['rows_rejected']} rejected | {quality['duplicates_removed']} duplicates removed")
    if quality["rows_valid"] < 100:
        raise SystemExit("Too few valid rows to train (need at least 100).")

    clean = features.add_features(clean)
    _, metrics, coef, test_df = model.train_and_evaluate(clean)
    print(f"[MODEL] Test ROC AUC {metrics['roc_auc']:.3f} | accuracy {metrics['accuracy']:.3f} | "
          f"5-fold CV AUC {metrics['cv_auc_mean']:.3f} +/- {metrics['cv_auc_std']:.3f}")
    print("Feature influence (standardized coefficients):")
    for name, w in coef.items():
        print(f"  {name:<22} {w:+.3f}")

    db.load_warehouse({
        "cycles_clean": clean,
        "model_predictions": test_df,
        "rejected_rows": rejected,
    })
    print("\nSuccess rate by embryo grade (from SQL view v_success_by_grade):")
    print(db.query("SELECT * FROM v_success_by_grade").to_string(index=False))

    excel_path = report.write_excel(OUTPUTS / "Garbha_Analytics_Report.xlsx",
                                    quality, metrics, coef, clean, test_df)
    report.write_powerbi(clean, test_df, quality, metrics)
    report.write_json(metrics, quality)

    print(f"\n[OK] Database:   {DB_PATH}")
    print(f"[OK] Excel:      {excel_path}")
    print(f"[OK] Power BI:   {OUTPUTS / 'powerbi'}")
    print("\nPredictions estimate likelihood from past patterns. They do not replace clinical judgment.")


if __name__ == "__main__":
    main()