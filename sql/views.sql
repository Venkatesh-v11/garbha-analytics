-- Portable analyst views. They run on SQLite as written and need only small changes for MySQL.
DROP VIEW IF EXISTS v_success_by_grade;
CREATE VIEW v_success_by_grade AS
SELECT embryo_grade,
       COUNT(*) AS cycles,
       ROUND(100.0 * AVG(successful), 1) AS success_rate_pct
FROM cycles_clean
GROUP BY embryo_grade;

DROP VIEW IF EXISTS v_success_by_age_band;
CREATE VIEW v_success_by_age_band AS
SELECT age_band,
       COUNT(*) AS cycles,
       ROUND(100.0 * AVG(successful), 1) AS success_rate_pct
FROM cycles_clean
GROUP BY age_band;

DROP VIEW IF EXISTS v_model_calibration;
CREATE VIEW v_model_calibration AS
SELECT CASE WHEN predicted_probability < 0.2 THEN '0.0-0.2'
            WHEN predicted_probability < 0.4 THEN '0.2-0.4'
            WHEN predicted_probability < 0.6 THEN '0.4-0.6'
            WHEN predicted_probability < 0.8 THEN '0.6-0.8'
            ELSE '0.8-1.0' END AS probability_bucket,
       COUNT(*) AS cases,
       ROUND(100.0 * AVG(actual_success), 1) AS actual_success_pct
FROM model_predictions
GROUP BY probability_bucket;