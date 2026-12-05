# Tableau dashboard spec: bill-pay funnel

Aditya publishes this on Tableau Public. Data is synthetic. Extracts are written by `python analysis.py`.

- **Data sources:**
  - `tableau/funnel_by_segment.csv` (segment, step_no, step_name, attempts, removed_in_new_flow)
  - `tableau/lift_by_segment.csv` (segment, attempts, today_pct, in_app_pct, lift_pp)
  - `data/pay_attempts.csv` for the weekly trend (no joins needed; each sheet uses one source)
- **Sheets:**
  1. *Funnel*: horizontal bar. Rows: `step_name` (sorted by `step_no`). Columns: calculated field
     `Per 1,000 = SUM([attempts]) / {FIXED [segment]: MAX(IF [step_no]=1 THEN [attempts] END)} * 1000`.
     Colour: `removed_in_new_flow` (1 = light grey, 0 = dark grey). Filter: `segment` (single value).
  2. *Lift by segment*: bar. Rows: `segment`. Columns: `lift_pp`. Label: `lift_pp`. No colour.
  3. *Weekly completion*: line. Columns: WEEK(`started_at`). Rows: calculated field
     `Completion = AVG(IF [outcome]="paid" THEN 1 ELSE 0 END)`, filter `is_duplicate` = 0.
     Reference band 11-18 Nov 2026 labelled "Platform migration".
  4. *KPI*: text tile showing `today_pct`, `in_app_pct` and `lift_pp` for the selected segment.
- **Dashboard layout (1200 x 800):** KPI tile across the top (the one number: lift in pp); Funnel on the
  left two-thirds; Lift by segment on the right; Weekly completion along the bottom. Segment filter in one
  row above the charts, applied to Funnel and KPI.
- **Click steps:**
  1. Connect > Text file > `funnel_by_segment.csv`; add `lift_by_segment.csv` and `pay_attempts.csv` as
     separate data sources (Data > New Data Source).
  2. Build sheet 1: drag `step_name` to Rows, sort by field `step_no` ascending; create the `Per 1,000`
     field above and drag it to Columns; drag `removed_in_new_flow` to Colour (set it to Dimension); show
     `segment` filter as a single-value dropdown.
  3. Build sheet 2: `segment` to Rows, `lift_pp` to Columns, Label on.
  4. Build sheet 3: `started_at` to Columns as continuous Week; the `Completion` field to Rows; add
     `is_duplicate` to Filters (keep 0); Analytics pane > Reference Band, from 11 Nov to 18 Nov 2026.
  5. Build sheet 4: `today_pct`, `in_app_pct`, `lift_pp` to Text; filter by `segment`.
  6. New Dashboard 1200 x 800; place sheets as in the layout; on the segment filter choose
     Apply to Worksheets > Selected (Funnel, KPI). Title: "Bill pay: where payers drop (synthetic data)".
  7. File > Save to Tableau Public.
- **Published link:** not published yet. Until then the README shows `report/funnel.png`.
