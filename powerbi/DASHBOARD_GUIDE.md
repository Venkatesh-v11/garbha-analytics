# Power BI dashboard guide

Run the pipeline first so outputs\powerbi\*.csv exists.

## Load the data
1. Open Power BI Desktop, then Get data, then Text/CSV.
2. Load these files from outputs\powerbi:
   - cycles_clean.csv (main table)
   - model_predictions.csv (test-set predictions)
   - model_metrics.csv (model KPIs)
   - data_quality.csv (ETL summary)
3. The tables are independent. No relationships are needed.

## Measures (DAX)
Cycles = COUNTROWS(cycles_clean)
Success Rate % = DIVIDE(SUM(cycles_clean[successful]), COUNTROWS(cycles_clean)) * 100
Avg Predicted % = AVERAGE(model_predictions[predicted_probability]) * 100
Test AUC = MAXX(FILTER(model_metrics, model_metrics[metric] = "roc_auc"), model_metrics[value])
Rows Rejected = MAXX(FILTER(data_quality, data_quality[item] = "rows_rejected"), data_quality[value])

## Suggested pages
1. Overview: cards for Cycles, Success Rate %, Test AUC, Rows Rejected.
2. Success drivers: bar chart of Success Rate % by embryo_grade and by age_band.
3. Model trust: table of actual success rate by predicted_probability range, and a card for CV AUC.
4. Data quality: table from data_quality.csv.

Add a text box on every page: "Synthetic demo data. Not clinical evidence."