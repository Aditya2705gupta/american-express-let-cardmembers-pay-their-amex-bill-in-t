# More cardmembers finish paying their bill when payment stays inside the app

An independent project on **American Express**, built with public information by Aditya Gupta, B.Tech, NSUT.
It is not affiliated with or endorsed by American Express.

**Live prototype:** https://american-express-let-cardmembers-pa.vercel.app  |  **Report:** [report/report.pdf](report/report.pdf)

> Synthetic data, generated to match public facts. Findings are illustrative, not the company's real numbers.

**Headline:** on the synthetic data, 57.9% of in-app pay attempts finish today. Removing the web redirect,
the second login and the card number re-entry lifts the estimate to 84.6%, **+26.7 percentage points**.

## Problem

In the Amex India app, tapping Pay opens a web page, asks the cardmember to log in again and to type the
full card number, sometimes twice, plus the amount. In the roughly 12 recent Play Store reviews that were
readable, about 6 complained about this, which makes it the top theme in that sample
([Play Store](https://play.google.com/store/apps/details?id=com.americanexpress.android.acctsvcs.in&hl=en_IE),
[AppBrain](https://www.AppBrain.com/app/amex-india/com.americanexpress.android.acctsvcs.in)). The app is
rated 4.5-4.6 with about 26,000 reviews, so the complaint sits inside an app people otherwise rate well.

It got worse in November 2026. Amex India completed a platform upgrade on 15 Nov, parts of the app and
website were offline 11-18 Nov, and cardmembers reported login failures, missing OTPs and payments not
reflecting ([Amex India update](https://www.americanexpress.com/en-in/support/digital/consumer-experience-updates/),
[CreditCardRanker](https://www.creditcardranker.com/blog/american-express-india-platform-upgrade-november-2026)).

## The customer

A logged-in cardmember who opens the app to pay this month's bill. Their journey today:

1. Opens the app, sees the amount due, taps Pay.
2. Lands on a web page outside the app.
3. Logs in again: user ID, password, OTP. After the November relaunch this is the step that failed most.
4. Types the full 15-digit card number, which the app does not show, so they need the physical card.
5. Types the amount, submits, and gets no status for when the payment will show.
6. If it does not show, they worry about a late fee, pay again or call support.

In their words:

> "You can't pay credit card bill from app (need to enter credit card details, which are again not
> available on app)." ([Play Store review, 15 May 2026](https://play.google.com/store/apps/details?id=com.americanexpress.android.acctsvcs.in&hl=en_IE))

> "When trying to pay credit card bills, it redirects to a web page where I'm required to log in
> again—this extra step is unnecessary and frustrating." ([Play Store review, 23 June 2025](https://play.google.com/store/apps/details?id=com.americanexpress.android.acctsvcs.in&hl=en_IE))

## Product thinking

- **Why this first:** paying the bill is the one job every cardmember does every month, missing it costs
  them a late fee, and it is the top complaint in the review sample. The fix needs no new product, only
  removing steps for someone who is already logged in.
- **Success metric:** share of in-app pay attempts that end in a confirmed payment (57.9% today here).
- **Guardrail:** failed and duplicate payments must not rise. On 12-16 Nov, when payments were slow to
  reflect, the synthetic data has 98.7 duplicate payments per 1,000 against 1.4 on other days, so the new
  flow shows posting status ("Received", "Posting to your card") to stop people paying twice.
- **Smallest version to ship:** one screen with the outstanding amount pre-filled (total or minimum due),
  the cardmember's own card masked, one Pay button, then an in-app confirmation with posting status.
- **Trade-off:** UPI pay, which reviewers also ask for, waits for v2. It adds a second payment rail and its
  own failure modes; the saved-card flow fixes the steps that lose the most people with less to build.
- **A/B test:** 50/50 split of cardmembers on the Pay screen, new flow vs current redirect. Primary metric:
  completion rate; secondary: payment-related support contacts; guardrail: failed and duplicate payments.
  Detecting a 3 pp lift (alpha 0.05, power 0.8) needs 4,205 attempts per arm. At the synthetic volume
  (115 attempts a day) that is 74 days; real volume is far higher, so expect days, not months. Decision
  rule: ship if completion rises by 3 pp or more and duplicates do not rise.
- **What to test next:** UPI as a second option on the same screen, and a reminder that opens straight on
  the pay screen a few days before the due date.

## Business questions

1. Of cardmembers who tap Pay in the app, how many finish, and at which step are the rest lost?
2. How much of that loss sits in steps an in-app flow would remove?
3. Did the November migration make it worse, and for whom?
4. What happens to a bill when the first attempt fails: is it paid late, paid elsewhere, or not at all?
5. What is the estimated completion lift, and what is it worth in late bills and support contacts?

## Findings

![Funnel](report/funnel.png)

1. **57.9% of 10,593 pay attempts finish.** The second login loses 2,081 attempts (19.6% of all starts)
   and the card number entry loses 1,246 more. Together with the page load and amount entry, the four
   steps the in-app flow removes lose 38% of everyone who taps Pay.
2. **The second login is the biggest leak on both devices** (19.6% of Android starts, 19.7% of iOS).
   Card number entry is second, and worse on Android (12.8% vs 9.4%).
3. **The migration week cut completion to 43.6%** (11-18 Nov) from 60.3% in other weeks. In the week of
   9 Nov only 60.9% of attempts got past the second login, against 80-85% in September and October.
4. **A failed first attempt is costly.** 30.4% of those bills end up late against 4.9% when the first
   attempt pays; 53.6% are paid outside the app and 14.1% are still unpaid. 82.1% of bills paid in the app
   are paid on the first try.
5. **Support load follows failure.** Bills not paid in the app generate 128.4 support contacts per 1,000
   against 48.2 for bills that were.
6. **Estimated lift: +26.7 pp (57.9% → 84.6%)**, assuming the in-app screen still keeps a quarter of the
   loss the removed steps cause today. At half, the lift is +17.8 pp; at three quarters, +8.9 pp. In the
   migration week the lift would have been +37.7 pp.
7. **Per 1,000 cardmembers who tap Pay**, that is 267 more who finish on the first try, about 68 fewer
   late bills and 28 fewer support contacts. At an assumed ₹1,000 late fee and ₹150 per contact, that is
   ₹72,230 per 1,000 payers per cycle. Both rupee inputs are assumptions you can change in the prototype.

## Recommendations

1. **Replace the redirect with a one-screen in-app pay flow for logged-in cardmembers.** Owner: India
   consumer digital and servicing product team. Expected impact: +26.7 pp completion in this model (range
   +8.9 to +35.6 pp depending on how much loss the new screen keeps). Test: 50/50 A/B as above.
2. **Show posting status after every payment.** Owner: payments team. Expected impact: fewer duplicate
   payments and "has my payment gone through" contacts, the guardrail that spiked on 12-16 Nov. Test: track
   duplicates per 1,000 payments in both A/B arms.
3. **Until the new flow ships, pre-fill the card number on the web page for app sessions.** Owner: payments
   team. It removes the second-largest leak (11.8% of starts) without the full build. Test: shadow mode
   first, comparing step 4 pass rates.

## SQL queries

All in [sql/queries.sql](sql/queries.sql), run on Neon Postgres by `helpers.py`.

| Query | Purpose | Rows |
|---|---|---|
| `step_funnel` | Attempts reaching each step, lost per step, conversion with LAG and FIRST_VALUE | 7 |
| `drop_off_by_device` | Where unfinished attempts stop, ranked with RANK within each device | 12 |
| `completion_by_week` | Weekly completion and second-login pass rate, flags the migration weeks | 14 |
| `first_attempt_cohort` | Bills by first-attempt outcome (ROW_NUMBER): late, paid elsewhere, unpaid | 2 |
| `attempts_until_paid` | The try on which a bill got paid, with a cumulative share | 3 |
| `posting_delay_by_day` | Daily median hours to reflect (PERCENTILE_CONT) and duplicate payments, November | 29 |
| `support_contacts_per_1000` | Support contacts per 1,000 bills, paid in app vs not | 2 |
| `late_bills_running_total` | Late bills by due date with a running total per billing cycle | 30 |

## Walkthrough

1. Open the prototype. It opens dark (a **Dark theme** switch is in the header) on the **Customer view**,
   with the Today/Fix flowchart on top. The phone shows **Pay in app**: pick total or minimum due; the button
   updates to "Pay ₹36,129" or "Pay ₹1,806". Tap it and see the confirmation with posting status. One screen.
2. Switch the version to **Today's app** and click through the seven screens: bill, web page, log in again,
   card number, amount, submit, submitted. Next to the phone, a counter shows how many of 1,000 cardmembers
   are still there at each screen (1,000 → 579).
3. Flip the switch to the **American Express team view**. Change **Cardmembers** to the migration week:
   today's bar drops to 436 of 1,000 and the lift rises to +37.7 pp.
4. Move the share of the removed steps' loss that stays to see how the lift depends on that assumption, and
   move the late fee and contact cost to see the rupee figure change.
5. The table shows today's funnel per 1,000, with the steps the fix removes marked. **Check the numbers**
   links to the SQL lines and CSV files behind every number.

## Tested with

`pytest` (8 tests, all pass) covers the three scenarios from PLAN.md plus the data and SQL:

1. **Hand-built funnel of 100 attempts** with known drops: completion 27%, removed steps pass 54%, lift
   +17.25 pp, matching the hand calculation.
2. **No loss at the removed steps:** lift is exactly 0; and if the new screen kept all of today's loss
   (residual 100%), lift is 0 too.
3. **Migration week only:** completion is more than 10 points lower than other weeks, the lift is larger,
   and duplicate payments on 12-16 Nov are more than 10 times the rate on other days.

Also: the data regenerates identically, every SQL query returns rows on Neon, the SQL funnel equals the
Python funnel, and the A/B sample size matches the textbook value for 50% vs 60% (388 per arm).

## How I used AI

Claude (Claude Code) wrote the first drafts of the data generator, the SQL, the analysis module, the
prototype and this README from my plan. I checked the funnel numbers by hand against the CSVs, checked
that every figure here appears in the output of `python analysis.py` or `python helpers.py`, and checked
screenshots of the prototype at desktop and phone width in headless Chrome. One correction: the first version of `completion_by_week`
measured the login pass rate one step too late (it divided attempts past the card number step by attempts
past the login), which showed no migration dip at all. I fixed it to compare attempts past the login with
attempts that reached it, and the dip (60.9% vs 80-85%) appeared.

## Decisions

- **Seven steps for today's flow**, taken from the review descriptions (redirect, fresh login, card number,
  amount). The exact screens of the real flow are not public.
- **Step pass rates are assumptions** chosen so overall completion is near 58%, consistent with about half
  of the sampled reviews complaining. They are not measured.
- **Residual loss of 25%** as the default: the in-app screen still needs a session and can still fail, so
  the estimate does not assume removed steps lose nobody. The prototype lets you change it.
- **Late fee ₹1,000 and ₹150 per support contact** are placeholders, not Amex figures; RESEARCH.md has no
  source for either, so both are inputs in the prototype.
- **Impact per 1,000 uses the paid vs not-paid first-attempt gap** for late bills and contacts, the same for
  every segment.
- **No ML model:** the question is a funnel sizing and a lift estimate; a model would not answer it better.
- **The prototype repeats the lift formula in JavaScript** so the sliders recompute instantly; a test pins
  the Python version, and the default view matches its output.

## Limitations

- Synthetic data: real numbers will differ. Step pass rates, the late fee and the support cost are
  assumptions.
- The review evidence is a sample of about 12 readable reviews, not the full review set.
- The late-bill and support gaps compare bills whose first attempt paid with those whose did not; part of
  that gap may come from who the cardmembers are, not the flow, so the rupee figure is an upper bound.
- The lift assumes the remaining steps (submit, confirm) keep today's pass rates in the new flow.
- Only the saved-card flow is modelled; UPI and auto-debit are out of scope.

## Reproduce

Needs a Postgres connection string in `.env` as `DATABASE_URL` (a free Neon database works).

```bash
pip install -r requirements.txt
python generate_dataset.py      # writes data/*.csv (fixed seed)
python helpers.py               # loads the CSVs into Postgres and runs every query in sql/queries.sql
python analysis.py              # funnel, lift, rupee impact, A/B size; writes app/data.json, tableau/, report/funnel.png
python -m pytest -q
```

Tableau: extracts in `tableau/` and the click-by-click spec in [tableau/dashboard_spec.md](tableau/dashboard_spec.md).
