
# Engineering and Business Decisions

## 1. Python and Pandas

Python and Pandas were selected for data extraction,
transformation, validation and aggregation.

## 2. SQLite Warehouse

SQLite was selected because it is lightweight,
portable and requires no external database server.

## 3. Canonical Lead Mapping

Duplicate leads are consolidated into canonical
lead records.

Related activities, opportunities, orders and tickets
are mapped to the appropriate canonical identifier.

## 4. Invalid Records

Invalid records are excluded from downstream
processing and recorded with rejection reasons.

## 5. Referential Integrity

Child records without a valid parent lead are
excluded to maintain consistent relationships.

## 6. Reference Date

A fixed reference date is used for time-dependent
business rules to support reproducible results.

Reference date: 2026-11-16.

## 7. Lead Scoring

Activity-based scoring is used to measure customer
engagement and support lifecycle classification.

## 8. Routing Precedence

Competing business conditions are resolved through
deterministic routing rules.

Customer support requirements can override renewal
routing when unresolved support issues exist.

## 9. Renewal Analytics

The renewal window includes customers whose contracts
expire within the next 30 days.

Analytics considers customers in this window even
when their assigned team is not Renewals.

## 10. Customer Lifetime Value

Lifetime value is calculated using historical
order amounts.

It represents recorded customer revenue rather
than predicted future customer value.

## 11. Source Qualification

SQL-or-better includes SQL, Opportunity and
Customer lifecycle stages.

Qualification rate is calculated as qualified leads
divided by total leads for each source.

## 12. Full-Refresh Loading

The warehouse is rebuilt during each execution
to prevent duplicate records.

A temporary database is validated before replacing
the existing database.

## 13. Team Queue Ordering

Team queues are sorted by:

1. Priority in ascending order.
2. Lead score in descending order.
3. Lead identifier in ascending order.

## 14. Automated Testing

Pytest is used to validate data quality,
classification, routing and warehouse behavior.

Temporary directories isolate warehouse integration
tests from production assessment outputs.

## 15. Known Limitations

- Full-refresh processing may become expensive
  for significantly larger datasets.
- No real-time CRM integration is implemented.
- SQLite has limited concurrent write capabilities.
- CSV exports and database replacement do not
  share a single atomic transaction.


## 16. Nightly Production Execution

In production, the pipeline would run every night
at 2:00 AM using a scheduler such as Apache Airflow,
cron or Windows Task Scheduler.

The scheduled workflow would:

1. Verify source file availability.
2. Execute the ETL pipeline.
3. Validate record counts and data quality.
4. Generate team queues and analytics.
5. Archive execution logs and daily snapshots.
6. Notify the operations team of the run status.

Concurrent pipeline executions would be prevented
using a run lock.

## 17. Bad Run Detection

A pipeline run would be considered unsuccessful
when any critical validation fails.

Monitoring checks would include:

- Missing or unreadable source files.
- Unexpected source schema changes.
- Duplicate canonical lead identifiers.
- Orphan child records.
- Missing lifecycle or team assignments.
- Invalid priority values.
- Record count reconciliation failures.
- Database integrity failures.
- Team queue reconciliation failures.

Additional warning thresholds:

- Rejection rate greater than 5%.
- Source record count changes greater than 20%
  compared with the previous successful run.
- Unexpectedly long execution duration.

These thresholds are proposed operational defaults
and should be adjusted using historical run metrics.

Critical failures would prevent publication of
new outputs. The previous successful warehouse
and team queues would remain available.

The operations team would receive an alert containing
the run identifier, failed validation and log location.

## 18. Rule Changes and Historical Preservation

Business rules should be versioned and assigned
an effective date.

For example:

| Rule Version | SQL Threshold | Effective Date |
|--------------|--------------:|----------------|
| v1.0 | 60 | 2026-11-16 |
| v2.0 | 70 | 2026-12-01 |

These values are illustrative examples of a
future business rule change.

Each production snapshot should contain:

- Lead identifier
- Snapshot date
- Rule version
- Lead score
- Lifecycle stage
- Assigned team
- Priority
- Routing reason
- Pipeline run identifier

Historical snapshots would be stored separately
from the current operational warehouse.

When a new rule becomes effective, subsequent
runs would use the new rule version without
modifying previously published snapshots.

This allows historical comparisons, auditing
and reproducibility of routing decisions.

## 19. Recovery and Rollback

Production outputs would be generated in a staging
directory and published only after all validations
complete successfully.

If a run fails, the previous successful version
would remain active.

The failed run would be investigated using its
logs and rejection records before retrying.

## 20. Implementation Scope

The current assessment implements batch ETL,
validation, logging, full-refresh warehouse loading
and automated tests.

Nightly orchestration, operational alerting,
versioned historical snapshots and atomic
publication of all outputs are proposed production
enhancements, not currently implemented features.
