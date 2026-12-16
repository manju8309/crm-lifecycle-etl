
# CRM Lifecycle Design

## 1. Objective

Transform raw CRM records into actionable business
queues by identifying each lead's lifecycle stage,
responsible team, priority and routing reason.

The pipeline uses 2026-11-16 as the fixed reference
date to ensure reproducible results.

## 2. Lifecycle Entry Conditions

Rules are evaluated in the following order.
The first matching rule determines the final
lifecycle stage.

| Order | Lifecycle Stage | Entry Condition | Assigned Team | Priority |
|---|---|---|---|---|
| 1 | Customer - Support | Customer with Open, Pending or Escalated tickets | Service | P1 if High severity or Escalated; otherwise P2 |
| 2 | Customer - Expired | Customer contract expired before reference date | Win-back | P2 |
| 3 | Customer - Renewal Due | Contract expires within 0 to 30 days | Renewals | P1 |
| 4 | Customer - Onboarding | Selected order placed within 30 days | Customer Success (Onboarding) | P2 |
| 5 | Customer - Active | Existing customer without higher-priority conditions | Account Management | P3 |
| 6 | Opportunity | Qualification, Proposal or Negotiation opportunity | Inside Sales or Enterprise Sales | P1 |
| 7 | Lost | Lost or Disqualified lead, or Closed Lost opportunity | Win-back | P3 |
| 8 | Dormant | No activity for at least 90 days | Reactivation | P3 |
| 9 | SQL | Lead score greater than or equal to 60 | Inside Sales or Enterprise Sales | P1 |
| 10 | MQL | Lead score greater than or equal to 30 | Marketing Nurture | P2 |
| 11 | Subscriber | No preceding rule matches and score below 30 | Marketing Nurture | P3 |

A lead is considered a customer when at least one
valid order or Closed Won opportunity exists.

For customers with multiple orders, the contract
with the latest contract end date is selected.
Order date is used as the secondary sorting field.

## 3. Lead Scoring

Lead score is calculated by summing the configured
weights of all valid activities.

Unknown activity types contribute zero points.

The score represents accumulated engagement and
buying intent.

Higher-intent activities such as demo requests
receive greater weight than passive interactions.

Qualification thresholds:

- Below 30: Subscriber candidate.
- 30 to 59: MQL candidate.
- 60 or above: SQL candidate.

These score-based classifications apply only when
no higher-precedence lifecycle rule matches.

## 4. Business Team Assignment

| Team | Business Justification |
|---|---|
| Inside Sales | Handle qualified prospects and standard sales opportunities |
| Enterprise Sales | Handle larger companies requiring complex sales engagement |
| Customer Success (Onboarding) | Support recently acquired customers |
| Service | Resolve outstanding customer support issues |
| Renewals | Prevent upcoming contract expiration |
| Win-back | Recover expired customers and lost prospects |
| Account Management | Maintain existing customer relationships |
| Marketing Nurture | Develop early-stage and marketing-qualified prospects |
| Reactivation | Re-engage inactive prospects |

Companies with at least 500 employees are assigned
to Enterprise Sales when classified as SQL or
Opportunity.

Smaller companies and companies with missing size
information are assigned to Inside Sales.

## 5. Conflict Resolution

The pipeline uses first-match rule precedence.

Customer conditions take precedence over prospect
qualification conditions.

Within customer classification, the order is:

Support > Expired > Renewal Due > Onboarding > Active

Within prospect classification, the order is:

Opportunity > Lost > Dormant > SQL > MQL > Subscriber

Example 1:

A customer has a high-severity open ticket and a
contract expiring in 10 days.

Final assignment:
Customer - Support, Service, P1.

Support takes precedence over renewal.

Example 2:

A prospect has a lead score of 80 and an active
sales opportunity.

Final assignment:
Opportunity, appropriate sales team, P1.

The active opportunity takes precedence over
score-based qualification.

Closed support tickets do not trigger support
routing.

## 6. Priority Definitions

- P1: Urgent or high-value business action.
- P2: Important operational or engagement action.
- P3: Routine relationship management or nurturing.

Priority is assigned through the matched lifecycle
rule rather than lead score alone.

## 7. Business Assumptions and Questions

| Assumption | Question for Business |
|---|---|
| MQL threshold is 30 and SQL threshold is 60 | What engagement score indicates sales readiness? |
| Enterprise company size is at least 500 employees | Should enterprise classification depend on employee count, revenue or deal value? |
| Renewal window is 30 days | Should renewal engagement begin 30, 60 or 90 days before expiration? |
| All unresolved customer tickets override renewal | Should only high-severity tickets override renewal? |
| Dormancy begins after 90 days of inactivity | What inactivity period should trigger reactivation? |
| Onboarding window is 30 days | Should onboarding depend on elapsed time or customer activation? |
| Latest contract end date determines contract status | How should customers with multiple active contracts be handled? |
| Closed Won opportunities indicate customer status | Should customer status require a confirmed order? |
| Missing company size defaults to Inside Sales | Should incomplete company records enter a separate review queue? |
| Historical activities contribute to lead score | Should older activities lose scoring weight over time? |

## 8. Routing Validation

Every canonical lead must have:

- Exactly one lifecycle stage.
- Exactly one assigned business team.
- A valid priority.
- A human-readable routing reason.
- A unique lead identifier.

The pipeline validates one-to-one routing and
reconciles team queue totals with canonical leads.

## 9. Observed Results

- Canonical leads: 240
- Lifecycle stages: 11
- Business teams: 9
- P1 leads: 60
- P2 leads: 68
- P3 leads: 112

All 240 canonical leads received a routing assignment.

## 10. Limitations

The current scoring model does not apply activity
recency decay.

Multiple contracts are represented using the
contract with the latest expiration date.

Closed Won opportunities without orders are
considered customers but have no order-based
renewal information.

These assumptions should be validated with
business stakeholders before production deployment.
