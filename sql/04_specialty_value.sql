-- Which specialties bring in more dollars than their prescription volume suggests?
WITH volume AS (
    SELECT specialty, sum(trx) AS trx, sum(trx) FILTER (WHERE channel = 'Retail') AS retail_trx
    FROM specialty_trx GROUP BY specialty
),
spend AS (
    SELECT specialty, sum(pharmacy_dollars) AS dollars FROM specialty_spend GROUP BY specialty
)
SELECT
    specialty,
    rank() OVER (ORDER BY trx DESC) AS volume_rank,
    rank() OVER (ORDER BY dollars DESC) AS dollar_rank,
    round(100.0 * retail_trx / trx, 0) AS retail_pct,
    round(dollars / trx, 0) AS dollars_per_rx
FROM volume JOIN spend USING (specialty)
ORDER BY dollar_rank;
