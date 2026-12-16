
-- =====================================================
-- FURNISHKA - CRM LIFECYCLE ETL
-- Part C: Business Analytics
-- Reference Date: 2026-11-16
-- Database: SQLite
-- =====================================================


-- QUESTION 1:
-- How many leads sit in each lifecycle stage?

SELECT
    lifecycle_stage,
    COUNT(*) AS lead_count,
    ROUND(
        100.0 * COUNT(*) /
        (SELECT COUNT(*) FROM routed_leads),
        2
    ) AS percentage
FROM routed_leads
GROUP BY lifecycle_stage
ORDER BY lead_count DESC;


-- QUESTION 2:
-- What is the workload per team and priority?

SELECT
    assigned_team,
    SUM(CASE WHEN priority = 'P1'
        THEN 1 ELSE 0 END) AS high_priority,
    SUM(CASE WHEN priority = 'P2'
        THEN 1 ELSE 0 END) AS medium_priority,
    SUM(CASE WHEN priority = 'P3'
        THEN 1 ELSE 0 END) AS low_priority,
    COUNT(*) AS total_workload
FROM routed_leads
GROUP BY assigned_team
ORDER BY total_workload DESC;


-- QUESTION 3:
-- How much customer lifetime value is
-- in the renewal window?
-- Include customers with competing support priorities.

SELECT
    COUNT(*) AS customers_due_for_renewal,
    COALESCE(
        ROUND(SUM(lifetime_value), 2),
        0
    ) AS total_lifetime_value,
    COALESCE(
        ROUND(AVG(lifetime_value), 2),
        0
    ) AS average_lifetime_value
FROM routed_leads
WHERE days_to_renewal BETWEEN 0 AND 30;


-- QUESTION 4:
-- Which lead source produces the best
-- share of SQL-or-better leads?

SELECT
    COALESCE(
        NULLIF(TRIM(source), ''),
        'Unknown'
    ) AS lead_source,
    COUNT(*) AS total_leads,
    SUM(
        CASE
            WHEN lifecycle_stage IN (
                'SQL', 'Opportunity'
            )
            OR lifecycle_stage LIKE 'Customer - %'
            THEN 1
            ELSE 0
        END
    ) AS sql_or_better,
    ROUND(
        100.0 * SUM(
            CASE
                WHEN lifecycle_stage IN (
                    'SQL', 'Opportunity'
                )
                OR lifecycle_stage LIKE 'Customer - %'
                THEN 1
                ELSE 0
            END
        ) / COUNT(*),
        2
    ) AS qualification_rate_pct
FROM routed_leads
GROUP BY lead_source
ORDER BY qualification_rate_pct DESC,
         total_leads DESC,
         lead_source;


-- QUESTION 5:
-- Which customers have a high-severity
-- open ticket, ranked by value?

SELECT
    r.lead_id,
    r.first_name || ' ' ||
        r.last_name AS customer_name,
    r.company,
    r.lifetime_value,
    r.high_ticket_count,
    r.assigned_team,
    r.priority,
    DENSE_RANK() OVER (
        ORDER BY r.lifetime_value DESC
    ) AS value_rank
FROM routed_leads r
WHERE r.high_ticket_count > 0
    AND r.lifecycle_stage LIKE 'Customer - %'
ORDER BY value_rank, r.lead_id;
