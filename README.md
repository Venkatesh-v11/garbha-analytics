# Garbha Analytics: IVF Outcome Prediction

An end-to-end analytics pipeline that estimates the likelihood of a successful IVF outcome from clinical features. It covers ETL with data-quality rejection, SQLite with SQL views, a scikit-learn model with cross-validation, an Excel report, and Power BI exports.

Data notice: the default dataset is synthetic, generated for demonstration. Results describe how the pipeline behaves and are not clinical evidence. Do not use this model for medical decisions.

## Stack
Python (pandas, NumPy, scikit-learn, openpyxl), SQLite with SQL views, Excel, Power BI, pytest.

## Quick start (Windows PowerShell)
    cd C:\Garbha_Analytics
    py -3.12 -m venv .venv
    .\.venv\Scripts\Activate.ps1
    pip install -r requirements.txt
    python -m garbha.synthetic
    pytest -q
    python run_pipeline.py

If activation is blocked, run Set-ExecutionPolicy -Scope CurrentUser RemoteSigned once.

## Outputs
- data/processed/garbha.db: SQLite warehouse with tables and views
- outputs/Garbha_Analytics_Report.xlsx: quality, metrics, influence, grades, predictions
- outputs/powerbi/*.csv: Power BI sources (see powerbi/DASHBOARD_GUIDE.md)
- outputs/run_summary.json: machine-readable run summary

## Using real data
Use only data you are legally allowed to use.
1. Get the data with written permission or a formal data-sharing agreement. Patient data also needs ethics approval and de-identification. Do not scrape hospital websites or collect patient records yourself.
2. For public datasets, download them yourself, check the license, and cite the source here.
3. Save the file under data/raw/ with these columns: age, amh, embryos_transferred, embryo_grade, endometrium_mm, successful.
4. Run: python run_pipeline.py data\raw\your_file.csv

Rows that fail validation appear in the rejected_rows table with a reason.

## Project layout
- garbha/: package (config, etl, features, model, db, report, synthetic)
- sql/views.sql: analyst views
- tests/: pytest suite
- powerbi/: dashboard guide
- docs/: architecture notes
- run_pipeline.py: end-to-end runner

## Limitations
- The model is logistic regression on five features. It is a baseline, not a clinical tool.
- Results on synthetic data show the pipeline works. They say nothing about real outcomes.
## Dashboard preview
![Garbha Analytics dashboard](docs/garbha-dashboard.png)

Synthetic demo data. Not clinical evidence.