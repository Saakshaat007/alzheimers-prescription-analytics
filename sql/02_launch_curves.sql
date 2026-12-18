-- Line up each antibody at its first recorded visit and compare the ramps.
WITH ranked AS (
    SELECT
        drug_group,
        visits,
        row_number() OVER (PARTITION BY drug_group ORDER BY month) AS launch_month,
        sum(visits) OVER (PARTITION BY drug_group ORDER BY month) AS cumulative_visits
    FROM visits_monthly
    WHERE drug_group IN ('Leqembi', 'Kisunla', 'Aduhelm')
)
PIVOT (SELECT drug_group, launch_month, cumulative_visits FROM ranked WHERE launch_month <= 14)
ON drug_group USING first(cumulative_visits)
ORDER BY launch_month;
