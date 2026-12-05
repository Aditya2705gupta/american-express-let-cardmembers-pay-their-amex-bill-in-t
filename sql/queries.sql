-- Every query starts with "-- name: <query_name>". helpers.py runs them by name.
-- Postgres (Neon). helpers.py sets the search_path to this project's schema, so use bare table names.
-- Dates load from CSV as text, so they are cast where used. Duplicate payments are left out of funnels.

-- name: step_funnel
-- Purpose: how many pay attempts reach each step of today's redirect flow, and where they are lost.
WITH reached AS (
  SELECT f.step_no, f.step_name, f.kept_in_new_flow, COUNT(a.attempt_id) AS attempts
  FROM flow_steps f
  LEFT JOIN pay_attempts a ON a.last_step >= f.step_no AND a.is_duplicate = 0
  GROUP BY f.step_no, f.step_name, f.kept_in_new_flow
)
SELECT step_no, step_name, kept_in_new_flow, attempts,
       LAG(attempts) OVER (ORDER BY step_no) - attempts AS lost_here,
       ROUND(100.0 * attempts / LAG(attempts) OVER (ORDER BY step_no), 1) AS pct_of_previous,
       ROUND(100.0 * attempts / FIRST_VALUE(attempts) OVER (ORDER BY step_no), 1) AS pct_of_start
FROM reached
ORDER BY step_no;

-- name: drop_off_by_device
-- Purpose: the step where unfinished attempts stop, ranked by size within each device.
WITH lost AS (
  SELECT device, last_step + 1 AS lost_at_step, COUNT(*) AS attempts_lost
  FROM pay_attempts
  WHERE last_step < 7 AND is_duplicate = 0
  GROUP BY device, last_step
), started AS (
  SELECT device, COUNT(*) AS attempts FROM pay_attempts WHERE is_duplicate = 0 GROUP BY device
)
SELECT l.device, f.step_name AS lost_at, f.kept_in_new_flow, l.attempts_lost,
       ROUND(100.0 * l.attempts_lost / s.attempts, 1) AS pct_of_started,
       RANK() OVER (PARTITION BY l.device ORDER BY l.attempts_lost DESC) AS loss_rank
FROM lost l
JOIN flow_steps f ON f.step_no = l.lost_at_step
JOIN started s USING (device)
ORDER BY l.device, loss_rank;

-- name: completion_by_week
-- Purpose: weekly completion and re-login pass rate, to show the 11-18 Nov migration dip.
SELECT date_trunc('week', started_at::timestamp)::date AS week_start,
       COUNT(*) AS attempts,
       ROUND(100.0 * AVG((outcome = 'paid')::int), 1) AS completion_pct,
       -- last_step = the last step completed, so step 3 reached = the second login succeeded
       ROUND(100.0 * AVG((last_step >= 3)::int) FILTER (WHERE last_step >= 2), 1) AS relogin_pass_pct,
       BOOL_OR(started_at::date BETWEEN DATE '2026-11-11' AND DATE '2026-11-18') AS migration_week
FROM pay_attempts
WHERE is_duplicate = 0
GROUP BY 1
ORDER BY 1;

-- name: first_attempt_cohort
-- Purpose: what happens to a bill after the first in-app attempt fails vs succeeds (late, moved off the app).
WITH ranked AS (
  SELECT a.statement_id, a.outcome,
         ROW_NUMBER() OVER (PARTITION BY a.statement_id ORDER BY a.started_at, a.attempt_id) AS attempt_no,
         COUNT(*) OVER (PARTITION BY a.statement_id) AS attempts
  FROM pay_attempts a
  WHERE a.is_duplicate = 0
)
SELECT CASE WHEN r.outcome = 'paid' THEN 'paid' ELSE 'not paid' END AS first_attempt,
       COUNT(*) AS statements,
       ROUND(AVG(r.attempts), 2) AS avg_attempts,
       ROUND(100.0 * AVG(s.paid_late), 1) AS late_pct,
       ROUND(100.0 * AVG((s.paid_channel = 'other')::int), 1) AS paid_outside_app_pct,
       ROUND(100.0 * AVG((s.paid_channel = 'unpaid')::int), 1) AS still_unpaid_pct
FROM ranked r
JOIN statements s USING (statement_id)
WHERE r.attempt_no = 1
GROUP BY 1
ORDER BY 1 DESC;

-- name: attempts_until_paid
-- Purpose: on which try a bill finally got paid in the app (retry burden), with the cumulative share.
WITH ranked AS (
  SELECT statement_id, outcome,
         ROW_NUMBER() OVER (PARTITION BY statement_id ORDER BY started_at, attempt_id) AS attempt_no
  FROM pay_attempts
  WHERE is_duplicate = 0
), paid_on AS (
  SELECT attempt_no, COUNT(*) AS bills FROM ranked WHERE outcome = 'paid' GROUP BY attempt_no
)
SELECT attempt_no, bills,
       ROUND(100.0 * SUM(bills) OVER (ORDER BY attempt_no) / SUM(bills) OVER (), 1) AS cumulative_pct
FROM paid_on
ORDER BY attempt_no;

-- name: posting_delay_by_day
-- Purpose: daily median hours for an in-app payment to reflect, and duplicate payments, in November.
SELECT started_at::date AS pay_day,
       COUNT(*) FILTER (WHERE is_duplicate = 0) AS payments,
       PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY posting_hours) AS median_posting_hours,
       SUM(is_duplicate) AS duplicate_payments
FROM pay_attempts
WHERE outcome = 'paid' AND started_at::date BETWEEN DATE '2026-11-01' AND DATE '2026-11-30'
GROUP BY 1
ORDER BY 1;

-- name: support_contacts_per_1000
-- Purpose: payment-related support contacts per 1,000 bills paid in the app vs not, by what triggered them.
WITH by_bill AS (
  SELECT statement_id,
         BOOL_OR(outcome = 'paid') AS paid_in_app,
         SUM(support_contact) AS contacts,
         SUM(support_contact) FILTER (WHERE is_duplicate = 1) AS duplicate_contacts
  FROM pay_attempts
  GROUP BY statement_id
)
SELECT CASE WHEN paid_in_app THEN 'paid in app' ELSE 'not paid in app' END AS bill_outcome,
       COUNT(*) AS bills,
       SUM(contacts) AS contacts,
       ROUND(1000.0 * SUM(contacts) / COUNT(*), 1) AS contacts_per_1000_bills,
       COALESCE(SUM(duplicate_contacts), 0) AS from_duplicates
FROM by_bill
GROUP BY 1
ORDER BY 1;

-- name: late_bills_running_total
-- Purpose: late bills by due date with a running total per billing cycle.
SELECT cycle_month, due_date::date AS due_date,
       SUM(paid_late) AS late_bills,
       SUM(SUM(paid_late)) OVER (PARTITION BY cycle_month ORDER BY due_date::date) AS running_late_bills
FROM statements
GROUP BY cycle_month, due_date::date
ORDER BY cycle_month, due_date;
