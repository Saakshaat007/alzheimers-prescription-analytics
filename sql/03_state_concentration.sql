-- How concentrated are antibody visits across states?
WITH recent AS (
    SELECT state, antibody_visits, all_visits
    FROM visits_state
    WHERE period = 'Last 12 months' AND antibody_visits > 0
)
SELECT
    state,
    antibody_visits,
    round(100.0 * antibody_visits / all_visits, 1) AS antibody_share_pct,
    rank() OVER (ORDER BY antibody_visits DESC) AS volume_rank,
    round(100.0 * sum(antibody_visits) OVER (ORDER BY antibody_visits DESC)
          / sum(antibody_visits) OVER (), 1) AS cumulative_pct
FROM recent
ORDER BY volume_rank
LIMIT 10;
