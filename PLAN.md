# Plan

## Who uses it at the company
A product manager on the India consumer digital and servicing team, together with the payments team that owns
bill-pay completion. They need to decide whether to replace the web redirect on the app's Pay screen with an
in-app pay flow, and how to test it.

## The one question
How many cardmembers who tap Pay in the app fail to finish paying because of the web redirect, the second
login and the card number re-entry, and how much would completion rise if those steps were removed?

## Data model (synthetic, fixed seed, shaped to RESEARCH.md)
- `cardmembers`: cardmember_id, card_product, city, device, tenure_months
- `statements`: statement_id, cardmember_id, cycle_month (Sep, Oct, Nov 2026), statement_date, due_date,
  amount_due, min_due, paid_date, paid_channel (app, other, unpaid), paid_late
- `pay_attempts`: attempt_id, statement_id, cardmember_id, device, started_at, last_step (1-7), outcome
  (paid, abandoned, failed), posting_hours, is_duplicate, support_contact
- `flow_steps`: step_no, step_name, kept_in_new_flow

Today's redirect flow has 7 steps: tap Pay, web page loads, log in again, enter card number, enter amount,
submit, payment confirmed. The in-app flow keeps 3 of them (tap Pay, submit, confirmed) and pre-fills the
amount and card. Shaped facts: bill pay is the top review complaint (about 6 of ~12 sampled reviews), login
failures rose after the 15 Nov 2026 relaunch (app partly offline 11-18 Nov), and payments not reflecting
after the migration.

## Analysis
- SQL (Neon): step funnel with LAG for step-to-step conversion, drop-off by step and device, the migration
  week vs other weeks, first-attempt cohort outcome (paid on time, late), retries per statement with
  ROW_NUMBER, posting delay and duplicates by week, support contacts per 1,000 payers, running total of
  late payments by day.
- Python (`analysis.py`): funnel from the attempts, lift estimate = completion if the removed steps lose
  nothing, discounted by a "residual loss" share (default 25%) because the in-app flow still needs a
  session; rupee impact per 1,000 payers using two stated assumptions (late fee, cost of a support contact);
  A/B sample size for a 50/50 test (two-proportion, alpha 0.05, power 0.8).
- No ML: the question is a funnel sizing, a model would not answer it better.

## Prototype screen
One screen: a phone mock of the Pay journey with a toggle between today's redirect flow and the proposed
in-app flow (click through each step), next to a sizing panel: out of 1,000 cardmembers who tap Pay, how many
finish in each flow, for a chosen segment (all, Android, iOS, migration week), with inputs for residual loss,
late fee and support-contact cost that recompute the lift and rupees.

## Three test scenarios that differ from the main data
1. Hand-built funnel of 100 attempts with known drops: lift math checked against a hand calculation.
2. No loss at the removed steps: estimated lift must be 0.
3. Migration week only (12-18 Nov): completion is lower and posting delays and duplicates higher than in
   other weeks, so the lift there is larger.

## Headline number
Estimated bill-pay completion lift, in percentage points, from removing the redirect, re-login and card
re-entry (filled from `analysis.py`).
