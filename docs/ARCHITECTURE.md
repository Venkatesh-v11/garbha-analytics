# Architecture

```mermaid
flowchart LR
    A[Source CSV<br/>synthetic or licensed] --> B[ETL: extract]
    B --> C[ETL: validate and clean]
    C -->|valid rows| D[(SQLite warehouse<br/>cycles_clean)]
    C -->|rejected rows with reason| E[(rejected_rows)]
    D --> F[Features<br/>age band, AMH band]
    F --> G[Logistic regression<br/>scaler + model]
    G --> H[Held-out test + 5-fold CV]
    H --> I[(model_predictions)]
    D --> J[SQL views]
    I --> J
    J --> K[Excel report]
    J --> L[Power BI CSVs]
    H --> K
    H --> L
```

## Layers
| Layer | Module | Responsibility |
|---|---|---|
| Config | `garbha/config.py` | Paths, feature list, valid ranges, random seed |
| Extract | `garbha/etl.py` | Read CSV, normalize headers |
| Transform | `garbha/etl.py` | Validate each field, keep rejection reasons, remove duplicates |
| Features | `garbha/features.py` | Age and AMH bands for reporting |
| Model | `garbha/model.py` | Pipeline, metrics, cross-validation, coefficients |
| Warehouse | `garbha/db.py`, `sql/views.sql` | Tables and analyst views |
| Reporting | `garbha/report.py` | Excel workbook, Power BI CSVs, JSON summary |
| Orchestration | `run_pipeline.py` | Runs every step in order |

## Data decisions
- Invalid rows are kept in `rejected_rows` with a reason, so data problems are visible.
- Scaling is fitted inside the pipeline, so cross-validation does not leak test information.
- The model uses only the five clinical features; bands are for reporting.