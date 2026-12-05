"""Synthetic bill-pay data for the Amex India app. Fixed seed, so it reproduces exactly.
SYNTHETIC: no real cardmembers or real Amex numbers. Shaped to public facts from RESEARCH.md:
- Bill pay redirects to a web page, asks for a fresh login and full card number re-entry; the top review
  complaint (about 6 of ~12 sampled reviews).
  https://play.google.com/store/apps/details?id=com.americanexpress.android.acctsvcs.in&hl=en_IE
- Platform upgrade completed 15 Nov 2026; parts of the app/website offline 11-18 Nov; login failures and
  payments not reflecting afterwards.
  https://www.americanexpress.com/en-in/support/digital/consumer-experience-updates/
  https://www.creditcardranker.com/blog/american-express-india-platform-upgrade-november-2026
- Spend per card about Rs 47,516 a month (RBI data, Aug 2026). https://blog.monzy.co/credit-card-issuers-india/credit-card-issuers-india
Step conversion rates below are assumptions, not observed figures."""
import csv
import math
import random
from datetime import date, datetime, timedelta
from pathlib import Path

SEED = 42
DATA = Path(__file__).parent / "data"
LAST_DAY = date(2026, 12, 4)  # data ends the day before the research date
MIGRATION = (date(2026, 11, 11), date(2026, 11, 18))  # app partly offline, login failures
SLOW_POSTING = (date(2026, 11, 12), date(2026, 11, 16))  # payments took longer to reflect

STEPS = [  # step_no, name, kept in the proposed in-app flow
    (1, "Tap Pay in app", 1),
    (2, "Web page loads", 0),
    (3, "Log in again", 0),
    (4, "Enter card number", 0),
    (5, "Enter amount", 0),
    (6, "Submit payment", 1),
    (7, "Payment confirmed", 1),
]


def _in(d, window):
    return window[0] <= d <= window[1]


def step_rates(device: str, day: date) -> dict[int, float]:
    """Chance of passing step n given step n-1 was reached, in today's redirect flow (assumed)."""
    return {
        2: 0.95,
        3: 0.60 if _in(day, MIGRATION) else 0.82,
        4: 0.83 if device == "Android" else 0.88,
        5: 0.97,
        6: 0.98,
        7: 0.96,
    }


def generate(cardmembers: int = 4000) -> Path:
    rng = random.Random(SEED)
    DATA.mkdir(exist_ok=True)
    members, statements, attempts = [], [], []
    for cid in range(1, cardmembers + 1):
        device = "Android" if rng.random() < 0.7 else "iOS"
        members.append([cid, rng.choice(["Membership Rewards Credit Card", "Platinum Travel Card"]),
                        rng.choice(["Gurugram", "Delhi", "Mumbai", "Bengaluru", "Hyderabad"]),
                        device, rng.randint(3, 120), rng.randint(1, 10)])
    for cid, _, _, device, _, bill_day in members:
        for month in (9, 10, 11):
            sid = len(statements) + 1
            st_date = date(2026, month, bill_day)
            due = st_date + timedelta(days=20)
            amount = round(math.exp(rng.gauss(math.log(40000), 0.6)))
            paid_date, channel = None, "unpaid"
            if rng.random() < 0.70:  # starts in the app
                day = st_date + timedelta(days=rng.randint(3, 21))
                tries = 0
                while day <= LAST_DAY and tries < 3:
                    tries += 1
                    rates, step = step_rates(device, day), 1
                    while step < 7 and rng.random() < rates[step + 1]:
                        step += 1
                    outcome = "paid" if step == 7 else "failed" if step == 6 else "abandoned"
                    posting = None
                    if outcome == "paid":
                        median = 36 if _in(day, SLOW_POSTING) else 3
                        posting = round(math.exp(rng.gauss(math.log(median), 0.5)), 1)
                    contact = rng.random() < (0.10 if outcome != "paid" else 0.20 if posting > 24 else 0.01)
                    started = datetime.combine(day, datetime.min.time()) + timedelta(minutes=rng.randint(420, 1380))
                    attempts.append([len(attempts) + 1, sid, cid, device, started.isoformat(sep=" "), step,
                                     outcome, posting, 0, int(contact)])
                    if outcome == "paid":
                        paid_date, channel = day, "app"
                        if posting > 24 and rng.random() < 0.15:  # not reflected yet, pays again
                            attempts.append([len(attempts) + 1, sid, cid, device,
                                             (started + timedelta(hours=rng.randint(6, 20))).isoformat(sep=" "),
                                             7, "paid", posting, 1, int(rng.random() < 0.5)])
                        break
                    if rng.random() >= 0.5:
                        break
                    day += timedelta(days=rng.randint(0, 3))
                if channel == "unpaid" and rng.random() < 0.8:
                    paid_date, channel = day + timedelta(days=rng.randint(0, 6)), "other"
            else:
                paid_date, channel = st_date + timedelta(days=rng.randint(5, 19)), "other"
            if paid_date and paid_date > LAST_DAY:
                paid_date, channel = None, "unpaid"
            late = 1 if (paid_date is None and due <= LAST_DAY) or (paid_date and paid_date > due) else 0
            statements.append([sid, cid, st_date.strftime("%Y-%m"), st_date, due, amount, round(amount * 0.05),
                               paid_date, channel, late])

    def write(name, header, rows):
        with (DATA / f"{name}.csv").open("w", newline="") as f:
            w = csv.writer(f)
            w.writerow(header)
            w.writerows(rows)

    write("cardmembers", ["cardmember_id", "card_product", "city", "device", "tenure_months", "billing_day"], members)
    write("statements", ["statement_id", "cardmember_id", "cycle_month", "statement_date", "due_date",
                         "amount_due", "min_due", "paid_date", "paid_channel", "paid_late"], statements)
    write("pay_attempts", ["attempt_id", "statement_id", "cardmember_id", "device", "started_at", "last_step",
                           "outcome", "posting_hours", "is_duplicate", "support_contact"], attempts)
    write("flow_steps", ["step_no", "step_name", "kept_in_new_flow"], STEPS)
    return DATA / "pay_attempts.csv"


if __name__ == "__main__":
    print(f"wrote {generate()}")
