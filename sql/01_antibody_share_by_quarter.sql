-- How fast did antibody visits grow, and did symptomatic visits fall to make room?
WITH quarterly AS (
    SELECT
        date_trunc('quarter', strptime(month, '%Y-%m')) AS quarter,
        sum(visits) FILTER (WHERE drug_group IN ('Leqembi', 'Kisunla', 'Aduhelm')) AS antibody,
        sum(visits) FILTER (WHERE drug_group = 'Symptomatic') AS symptomatic,
        sum(visits) AS total,
        count(DISTINCT month) AS months
    FROM visits_monthly
    GROUP BY quarter
)
SELECT
    strftime(quarter, '%Y-Q') || quarter(quarter) AS quarter,
    coalesce(antibody, 0) AS antibody_visits,
    symptomatic AS symptomatic_visits,
    round(100.0 * coalesce(antibody, 0) / total, 1) AS antibody_share_pct,
    antibody - lag(antibody) OVER (ORDER BY quarter) AS change_in_antibody_visits
FROM quarterly
WHERE months = 3
ORDER BY quarter;
