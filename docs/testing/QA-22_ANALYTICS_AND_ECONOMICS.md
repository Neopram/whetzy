# QA-22 — Analytics, privacy boundaries and unit economics

**Cut:** 2026-12-12  
**Repository/branch:** \`Neopram/whetzy\` / \`integration/whetzy-unified-2026-12-06\`  
**Execution mode:** \`DEFERRED_UNTIL_FINAL_ACCEPTANCE\`  
**Status:** user-level metric exclusions authored; synthetic regressions authored; provider-ledger reconciliation incomplete; privacy suppression requires Owner decision.

## 1. User eligibility for business-facing analytics

The User model describes \`is_internal\` as an Owner-managed flag for staff/test accounts excluded from business metrics and states that the Owner is always excluded by role. User-level dashboard queries now apply the shared rule:

\`\`\`text
eligible_business_user := is_internal == false AND role != "owner"
\`\`\`

This applies to registration counts, first-quiz event counts, D1/D7/D30 cohorts, CURR, D35 conversion, DAU/engagement, current-payer activity, BKT skill mastery and H4 unseen-first-attempt evaluation. User-linked events are joined to their current user row before counting, so an account marked internal later is excluded from subsequent aggregates as well.

The rule intentionally does not rewrite or delete historical user events. It changes which accounts contribute to business-facing analytics at query time. This is a current-state classification, not an immutable event-time snapshot: toggling `is_internal` later can retroactively change historical aggregate results. No effective-dated internal-account eligibility history currently exists.

Anonymous browser events remain anonymous under ADR-68. The authenticated client-event ingestion endpoint now discards new batches submitted by internal accounts and the Owner before writing rows; the persisted event still has \`user_id = NULL\` and no IP. Previously stored anonymous events cannot be attributed retroactively and cannot be reliably removed by account identity. Consequently, anonymous checkout/survey/feedback visit totals for periods before this ingestion guard may include internal or Owner activity; those historic rows cannot be separated from external traffic with the current schema.

## 2. Metric dictionary and contracts

All windows are evaluated at request time against committed database rows. Timestamps are expected to be UTC. No asynchronous warehouse, delayed ETL watermark or guaranteed freshness SLA is currently provided by these endpoints.

| Metric | Source and numerator | Denominator / window | Exclusions / limitations |
|---|---|---|---|
| Registrations | \`users.created_at\` | Eligible users created in the trailing \`period_days\` | Excludes \`is_internal=true\` and role \`owner\`; request-time query |
| First quiz | \`analytics_events\` event \`first_quiz_answer\` joined to User | Event count in the same trailing window; first-quiz rate divides by eligible registrations | Historical event must have a user id; only eligible users count |
| D1 retention | Eligible cohort returns in a \`StudySession\` | Signup cohort whose D1 window has fully closed | Per-cohort denominator; UTC-relative window \`[signup + 12h, signup + 48h)\` |
| D7 retention | Eligible cohort returns in a \`StudySession\` | Signup cohort whose D7 window has fully closed | UTC-relative window \`[signup + 6.5d, signup + 8d)\` |
| D30 retention | Eligible cohort returns in a \`StudySession\` | Signup cohort whose D30 window has fully closed | UTC-relative window \`[signup + 29.5d, signup + 31d)\` |
| Activated retention | Same D1/D7/D30 return numerator, restricted to users with at least one joined Response | Activated members of the same eligible cohort | Activation means at least one response, including placement; not a learning-outcome claim |
| CURR | Eligible users active on D and on another distinct day in the preceding seven days; count those also active on D+1 | Current-user DAU cohort on D | D = day before yesterday; D+1 = yesterday; complete UTC days only |
| D35 paid conversion | \`subscription_started\` event within 35 days of signup | Eligible users registered at least 35 days ago within the requested observation period | Not inferred from current premium state; instrumentation is only complete for users registered after that event was introduced; \`sample_too_small\` when eligible N<50 |
| Engagement / DAU | \`StudySession.started_at\`, session counts, distinct eligible users and duration of ended sessions | Trailing \`period_days\` | Average duration uses ended sessions only; activity is not a revenue or learning-efficacy measure |
| Weekly 30-minute rate among payers | Sum of ended \`StudySession\` duration per eligible current payer over seven days; numerator reaches 1,800 seconds | Current eligible \`User.is_premium=true\` snapshot | Current payer snapshot, not historical payer cohort; churned users leave the denominator |
| Skill mastery | Average \`UserSkillState.p_known\` by skill | Eligible user-skill state rows | Model estimate, not independently measured mastery; internal and Owner rows excluded |
| H4 unseen first-attempt accuracy | First response per user/question for practice-pool questions; compare early and late windows | Users with at least \`2 × window\` eligible first attempts | Excludes placement sessions and declared-unknown answers; difficulty rises after correct answers, so the measure understates rather than proves causal learning gain |
| Checkout viewed/opened | Anonymous \`checkout_viewed\` / \`checkout_opened\` events | Event visits by plan, not distinct people | No user id by ADR-68; cannot form a person-level conversion denominator |
| First-session survey | Anonymous fixed-choice \`first_session_survey\` values | Total submitted answers and answer counts | No text free-form and no user id; raw counts are still returned below N=30 with \`sample_too_small=true\` |
| Feedback-effect skip rate | Anonymous \`fx_emitted\` / \`fx_skipped\` counts by tier | Emissions in trailing \`days\` | No user id; minimum emitted N=30 only gates automatic downgrade logic, it is not a privacy suppression policy |

\`PRODUCT_METRIC_TARGETS\` contains target/hypothesis labels, including an explicit hypothesis for the weekly 30-minute payer rate. Those constants are targets or hypotheses, not observed performance and not evidence that the metric is currently achieved.

## 3. Privacy and small-cohort decision gate

Existing code uses \`SURVEY_MIN_N = 30\` and marks survey samples below that size as \`sample_too_small\`. D35 conversion marks samples below 50. Neither flag currently suppresses the underlying exact count fields. \`fx_skip_rates\` uses a minimum emitted count of 30 for a behavior-change rule, not privacy suppression.

QA-22-003 therefore remains \`OWNER_DECISION_REQUIRED\`. Before implementing suppression, the Owner/privacy reviewer must decide:
- minimum cell size and whether complementary suppression is required;
- whether counts, rates, denominators, date ranges or exportable breakdowns are suppressed;
- policy for repeated queries that could reveal a rare cohort by differencing;
- suppression behavior for anonymous plan, survey and feedback-tier breakdowns;
- retention, deletion and access-control rules for raw analytics events;
- who can access aggregates and whether exports are allowed.

Until that decision exists, do not invent a threshold, expose a new drill-down, or represent \`sample_too_small\` as a privacy control. Existing endpoint payloads may continue to contain exact counts and must be treated as restricted admin analytics.

## 4. Revenue and unit-economics reconciliation — current source gap

The current payment/event model is not a revenue ledger:

- \`PaddleEvent\` stores event ID, event type, entity ID, occurrence time and processed time for webhook deduplication and ordering. It does not store transaction amounts, tax, fees, refunds or settlement totals.
- \`BillingProviderEvent\` stores provider/event identity, event type, Whetzy user, entity ID, occurrence time and review status. It explicitly does not retain raw provider payloads or monetary values.
- The Paddle \`transaction.completed\` handler only applies the certification-purchase entitlement path when \`certification_purchase(data)\` resolves a user, track and transaction ID. It does not persist the provider's gross/tax/fee/net transaction amounts.
- The Paddle \`adjustment\` refund handler revokes certification or a full-refunded subscription entitlement. It does not write the actual refund amount/currency to a durable accounting ledger.
- \`subscription_started\` marks an entitlement transition. It does not prove a settled charge, invoice amount or net cash receipt.
- \`User.is_premium\`, subscription tier/status, configured price IDs and legacy payment-rail percentage defaults are not an authoritative revenue source.

Consequently, do not compute MRR, gross bookings, taxes, fee expense, refunds, net receipts, ARPU, LTV, CAC, instructor margin or unit economics from the current entitlement tables or percentage defaults. No verified provider fee schedule, marketing-spend source, FX conversion policy or accounting recognition rule is established by this code snapshot.

### Required future ledger contract

Before QA-22-002 can be authored against production code, a provider-owned transaction ledger or verified statement import must establish, at minimum:

| Field | Contract |
|---|---|
| Provider and provider transaction ID | Immutable identity; unique within provider |
| Source webhook/event ID | Idempotent linkage to the authenticated source event |
| Currency | ISO 4217 per transaction; never aggregate mixed currencies without a dated FX source |
| Gross amount and tax amount | Integer minor units as reported by provider, not floating-point estimates |
| Provider fee | Actual fee from provider settlement evidence, not a configured percentage |
| Refund / credit / chargeback amount | Separate immutable adjustment rows linked to the original transaction |
| Net receipt / settlement amount | Provider-reported settlement value, not a value inferred from guessed fee or tax rules |
| Occurred, settled and imported timestamps | Preserve event time and settlement time separately |
| Statement / balance reference | Reconciliation link to provider financial reports |
| Status and correction linkage | Pending, completed, reversed, partially refunded, fully refunded, dispute, correction |

The ledger should be append-only for financial events; corrections and refunds should be new linked records, not overwrites. Each provider adapter needs independent synthetic fixtures for duplicate, reordered, partial refund, full refund, dispute/chargeback, tax, fee and multi-currency cases. Reconciliation must balance per provider, currency and settlement period before any combined total is reported.

The arithmetic oracle itself must be approved by Finance/Owner after the provider's field semantics are verified. This document deliberately does not define whether gross means pre-tax or tax-inclusive, whether a provider fee includes tax/FX, or how a refund changes recognized revenue.

## 5. Synthetic fixtures and authored regressions

- \`tests/fixtures/analytics/business_kpi_exclusions.json\` defines synthetic external/internal/Owner accounts, cohort dates, event windows, anonymous events, and expected exclusion totals. It contains no real identities or amounts.
- \`backend/tests/integration/test_analytics_business_exclusions.py\` covers user-scoped metrics (registrations, first-quiz, retention, D35 conversion, engagement, CURR, payer activity and skill mastery) and proves anonymous client events submitted by internal/Owner accounts are discarded without adding a user ID to the remaining stored event.
- Both tests are authored and remain \`NOT_RUN\`. They do not prove a provider revenue reconciliation, privacy suppression policy, warehouse freshness SLA or actual business performance.
- QA-22-002 remains \`TO_AUTHOR\` until the durable provider ledger and verified settlement data exist. QA-22-003 remains \`OWNER_DECISION_REQUIRED\`.

## 6. Final acceptance evidence

QA-22 is acceptable only when:
1. the user eligibility rule and UTC window semantics are tested on the exact final SHA;
2. anonymous client-event handling remains user-ID/IP free and internal/Owner events are excluded at ingestion;
3. privacy suppression and retention policy is explicitly approved and implemented;
4. every financial amount reconciles to provider transaction/adjustment/settlement evidence by currency and settlement period;
5. gross, tax, fees, refunds/chargebacks and net receipts balance without double counting;
6. an independent reviewer and the Owner approve metric definitions and evidence.

All authored tests remain \`NOT_RUN\`. No provider API, live billing, financial statement, SQL, benchmark, install, test, build or workflow was executed while preparing this document.
