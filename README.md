
# CRM Lifecycle ETL Pipeline

## Project Overview

An automated CRM Lifecycle ETL pipeline developed
for the Furnishka technical assessment.

The solution extracts, cleans, validates and integrates
CRM datasets, calculates lead scores, classifies leads
into lifecycle stages and routes them to appropriate
business teams.

The pipeline generates a SQLite warehouse, actionable
team queues, analytical reports and data quality logs.

## Technology Stack

- Python
- Pandas
- SQLite
- SQL
- Pytest
- Git and GitHub

## Project Architecture

Raw CSV Data
    |
    v
Data Extraction
    |
    v
Data Cleaning and Validation
    |
    v
Deduplication and Lead Mapping
    |
    v
Lead Scoring and Lifecycle Classification
    |
    v
Business Team Routing
    |
    v
SQLite Warehouse and CSV Exports
    |
    v
SQL Analytics and Reporting

## Project Structure

    crm_lifecycle_etl/
    |
    |-- src/
    |   |-- __init__.py
    |   |-- config.py
    |   |-- extract.py
    |   |-- profile_data.py
    |   |-- transform.py
    |   |-- routing.py
    |   |-- load.py
    |
    |-- tests/
    |   |-- test_cleaning.py
    |   |-- test_routing.py
    |   |-- test_pipeline.py
    |
    |-- sql/
    |   |-- analytics.sql
    |   |-- analytics_results.md
    |
    |-- docs/
    |   |-- lifecycle_design.md
    |   |-- decisions.md
    |
    |-- outputs/
    |   |-- crm_warehouse.db
    |   |-- routed_leads.csv
    |   |-- rejects.csv
    |   |-- lead_mapping.csv
    |   |-- run_summary.json
    |   |-- team_queues/
    |   |-- analytics/
    |
    |-- logs/
    |-- pipeline.py
    |-- run_analytics.py
    |-- requirements.txt
    |-- ASSIGNMENT.md
    |-- README.md

## Installation

Create a virtual environment:

    python -m venv .venv

Activate the environment on Windows:

    .venv\Scripts\Activate.ps1

Install dependencies:

    python -m pip install -r requirements.txt

## Execution

Run the complete ETL pipeline:

    python pipeline.py

Execute SQL analytics:

    python run_analytics.py

Run automated tests:

    python -m pytest tests -v

Generate a data profiling report:

    python -m src.profile_data

## Data Processing Results

| Dataset | Raw | Clean | Excluded |
|---------|----:|------:|---------:|
| Leads | 259 | 240 | 19 |
| Activities | 963 | 942 | 21 |
| Opportunities | 99 | 99 | 0 |
| Orders | 68 | 66 | 2 |
| Tickets | 82 | 81 | 1 |
| Total | 1471 | 1428 | 43 |

Data retention rate: 97.08%

## Data Quality Management

The pipeline handles:

- Invalid and missing email addresses
- Duplicate email addresses
- Duplicate record identifiers
- Inconsistent phone formats
- Inconsistent date formats
- Invalid monetary values
- Country name standardization
- Future-dated activities
- Missing or rejected parent leads
- Referential integrity validation

Rejected and merged records are recorded in rejects.csv.
Canonical lead relationships are maintained in
lead_mapping.csv.

## Lifecycle Classification

| Lifecycle Stage | Leads |
|-----------------|------:|
| Subscriber | 70 |
| MQL | 31 |
| SQL | 26 |
| Opportunity | 23 |
| Lost | 18 |
| Customer - Support | 17 |
| Customer - Active | 14 |
| Customer - Onboarding | 14 |
| Customer - Expired | 13 |
| Dormant | 10 |
| Customer - Renewal Due | 4 |
| Total | 240 |

## Team Workload

| Assigned Team | Leads |
|---------------|------:|
| Marketing Nurture | 101 |
| Inside Sales | 38 |
| Win-back | 31 |
| Service | 17 |
| Account Management | 14 |
| Customer Success (Onboarding) | 14 |
| Enterprise Sales | 11 |
| Reactivation | 10 |
| Renewals | 4 |
| Total | 240 |

Each team receives a separate CSV work queue sorted
by priority, lead score and lead identifier.

## Priority Distribution

| Priority | Leads |
|----------|------:|
| P1 - High | 60 |
| P2 - Medium | 68 |
| P3 - Low | 112 |

## SQL Analytics

Five business analytics queries are implemented:

1. Lifecycle stage distribution.
2. Team workload by priority.
3. Customer lifetime value in the renewal window.
4. Lead source qualification performance.
5. High-severity customers ranked by lifetime value.

### Key Business Findings

- Paid Search recorded the highest observed
  qualification rate at 55.88%.
- Seven customers fall within the renewal window.
- Total lifetime value of renewal-window customers
  is 166,000.
- Seven customers have high-severity unresolved
  support tickets under the implemented rules.
- Marketing Nurture has the largest workload
  with 101 leads.

## Database Design

The SQLite warehouse contains eight tables:

- leads
- activities
- opportunities
- orders
- tickets
- routed_leads
- rejects
- lead_mapping

Unique indexes prevent duplicate identifiers.
Additional indexes support lead relationships
and team-based queries.

## Idempotency

The pipeline uses a full-refresh loading strategy.

A temporary SQLite database is created and validated
before replacing the existing warehouse.

Repeated executions do not append duplicate records.
The SQLite connection is explicitly closed before
database replacement for Windows compatibility.

## Logging and Error Handling

The pipeline provides:

- Timestamped execution logs
- Dataset-level record counts
- Data quality rejection reasons
- Database integrity checks
- Routing validation
- Execution duration
- JSON execution summary

## Automated Testing

| Test Category | Passed |
|---------------|-------:|
| Data Cleaning | 34 |
| Lifecycle and Routing | 18 |
| Pipeline Integration | 5 |
| Total | 57 |

Observed test result:

    57 passed in 12.14 seconds

The tests cover data cleaning, duplicate handling,
referential integrity, lifecycle classification,
routing precedence, database integrity, team queue
reconciliation and repeatable warehouse loading.

## Limitations

- The pipeline uses batch processing rather than
  real-time streaming.
- SQLite is suitable for the assessment dataset
  but may require replacement at larger scale.
- Lifecycle and scoring rules are configuration-based.
- Database replacement and CSV exports are not
  performed as one atomic transaction.

## Future Enhancements

- Incremental ETL processing
- PostgreSQL warehouse integration
- Automated scheduling
- Data quality monitoring dashboards
- Real-time CRM integration
- CI/CD automated testing

## Conclusion

The solution demonstrates an automated CRM data
processing workflow that converts raw CRM records
into validated, classified and actionable business
information.
