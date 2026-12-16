# CRM Lifecycle Analytics Results

Reference date: 2026-11-16

## Question 1: Lifecycle Distribution

```text
       lifecycle_stage  lead_count  percentage
            Subscriber          70       29.17
                   MQL          31       12.92
                   SQL          26       10.83
           Opportunity          23        9.58
                  Lost          18        7.50
    Customer - Support          17        7.08
 Customer - Onboarding          14        5.83
     Customer - Active          14        5.83
    Customer - Expired          13        5.42
               Dormant          10        4.17
Customer - Renewal Due           4        1.67
```

## Question 2: Team Workload

```text
                assigned_team  high_priority  medium_priority  low_priority  total_workload
            Marketing Nurture              0               31            70             101
                 Inside Sales             38                0             0              38
                     Win-back              0               13            18              31
                      Service              7               10             0              17
           Account Management              0                0            14              14
Customer Success (Onboarding)              0               14             0              14
             Enterprise Sales             11                0             0              11
                 Reactivation              0                0            10              10
                     Renewals              4                0             0               4
```

## Question 3: Renewal Lifetime Value

```text
 customers_due_for_renewal  total_lifetime_value  average_lifetime_value
                         7              166000.0                23714.29
```

## Question 4: Source Qualification Rate

```text
lead_source  total_leads  sql_or_better  qualification_rate_pct
Paid Search           34             19                   55.88
 Trade Show           30             16                   53.33
   Referral           34             17                   50.00
    Website           40             19                   47.50
    Webinar           34             15                   44.12
   Outbound           32             12                   37.50
    Partner           36             13                   36.11
```

## Question 5: High Severity Customers

```text
lead_id customer_name              company  lifetime_value  high_ticket_count assigned_team priority  value_rank
  L0118   Isha Kapoor   Pioneer Finance 91        120000.0                  1       Service       P1           1
  L0139    Emma Singh        Apex Foods 36         60000.0                  1       Service       P1           2
  L0175    Nina Mehta       Summit Labs 79         60000.0                  1       Service       P1           2
  L0228     Hana Khan       Apex Health 48         24000.0                  1       Service       P1           3
  L0133   Rohan Brown      Cedar Studio 72         12000.0                  1       Service       P1           4
  L0037     Kabir Roy Pioneer Logistics 58          5000.0                  1       Service       P1           5
  L0123     Dev Patel     North Finance 65          5000.0                  1       Service       P1           5
```
