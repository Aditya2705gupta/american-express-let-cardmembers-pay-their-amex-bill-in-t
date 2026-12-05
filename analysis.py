"""Sizes the bill-pay redirect problem and estimates the lift from an in-app pay flow.
Reads data/*.csv (synthetic). Writes app/data.json (prototype), tableau/*.csv (extracts) and
report/funnel.png (static chart). Run: python analysis.py"""
import json
from pathlib import Path
from statistics import NormalDist

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).parent
REMOVED = [2, 3, 4, 5]  # web page, second login, card number, amount: gone in the in-app flow
RESIDUAL = 0.25  # assumption: the in-app pay screen still loses a quarter of what those steps lose
LATE_FEE = 1000  # assumption in rupees, not Amex's fee schedule; editable in the prototype
CONTACT_COST = 150  # assumption: rupees per payment-related support contact; editable in the prototype
MDE_PP = 3.0  # smallest lift worth detecting in the A/B test, percentage points
MIGRATION = ("2026-11-11", "2026-11-18")


def load():
    a = pd.read_csv(ROOT / "data/pay_attempts.csv", parse_dates=["started_at"])
    s = pd.read_csv(ROOT / "data/statements.csv")
    return a, s


def funnel(attempts: pd.DataFrame) -> list[int]:
    """Attempts reaching steps 1..7 (duplicate payments excluded)."""
    a = attempts[attempts.is_duplicate == 0]
    return [int((a.last_step >= n).sum()) for n in range(1, 8)]


def lift(counts: list[int], residual: float = RESIDUAL) -> dict:
    """Today's completion vs the in-app flow, where the removed steps keep only `residual` of their loss."""
    conv = {n: counts[n - 1] / counts[n - 2] for n in range(2, 8)}
    removed = 1.0
    for n in REMOVED:
        removed *= conv[n]
    today = counts[6] / counts[0]
    new = (1 - residual * (1 - removed)) * conv[6] * conv[7]
    return {"today": today, "new": new, "lift_pp": 100 * (new - today), "removed_pass": removed}


def bill_effects(attempts: pd.DataFrame, statements: pd.DataFrame) -> dict:
    """Late rate and support contacts for bills whose first in-app attempt paid vs did not."""
    a = attempts.sort_values(["started_at", "attempt_id"])
    first = a[a.is_duplicate == 0].groupby("statement_id").outcome.first().eq("paid").rename("first_paid")
    contacts = a.groupby("statement_id").support_contact.sum().rename("contacts")
    b = statements.set_index("statement_id").join(first, how="inner").join(contacts)
    g = b.groupby("first_paid")
    return {
        "late_gap": float(g.paid_late.mean()[False] - g.paid_late.mean()[True]),
        "contact_gap": float(g.contacts.mean()[False] - g.contacts.mean()[True]),
        "late_paid": float(g.paid_late.mean()[True]), "late_not_paid": float(g.paid_late.mean()[False]),
    }


def impact_per_1000(lift_pp: float, effects: dict, late_fee=LATE_FEE, contact_cost=CONTACT_COST) -> dict:
    """Per 1,000 cardmembers who start paying in the app: late bills and contacts avoided, in rupees."""
    moved = lift_pp / 100 * 1000  # payers who now finish on the first try
    late = moved * effects["late_gap"]
    contacts = moved * effects["contact_gap"]
    return {"moved": moved, "late_avoided": late, "contacts_avoided": contacts,
            "rupees": late * late_fee + contacts * contact_cost}


def sample_size(p1: float, mde_pp: float = MDE_PP, alpha=0.05, power=0.8) -> int:
    """Attempts per arm for a two-sided two-proportion test."""
    p2 = p1 + mde_pp / 100
    z = NormalDist().inv_cdf
    pbar = (p1 + p2) / 2
    n = (z(1 - alpha / 2) * (2 * pbar * (1 - pbar)) ** 0.5 + z(power) * (p1 * (1 - p1) + p2 * (1 - p2)) ** 0.5) ** 2
    return int(-(-n // (mde_pp / 100) ** 2))


def segments(a: pd.DataFrame) -> dict[str, pd.DataFrame]:
    mig = a.started_at.dt.strftime("%Y-%m-%d").between(*MIGRATION)
    return {"All cardmembers": a, "Android": a[a.device == "Android"], "iOS": a[a.device == "iOS"],
            "Migration week (11-18 Nov)": a[mig], "Other weeks": a[~mig]}


def main():
    a, s = load()
    effects = bill_effects(a, s)
    segs = {name: funnel(df) for name, df in segments(a).items()}
    overall = lift(segs["All cardmembers"])
    impact = impact_per_1000(overall["lift_pp"], effects)
    dup = a[a.outcome == "paid"]
    slow = dup.started_at.dt.strftime("%Y-%m-%d").between("2026-11-12", "2026-11-16")
    days = a[a.is_duplicate == 0].started_at.dt.date.nunique()
    n_arm = sample_size(overall["today"])
    per_day = (a.is_duplicate == 0).sum() / days
    out = {
        "steps": pd.read_csv(ROOT / "data/flow_steps.csv").step_name.tolist(),
        "removed": REMOVED, "segments": segs, "effects": effects,
        "sample_bill": s[s.cycle_month == "2026-11"].iloc[0][["cardmember_id", "amount_due", "min_due", "due_date"]]
        .to_dict() | {"card_product": pd.read_csv(ROOT / "data/cardmembers.csv").card_product[0]},
        "defaults": {"residual": RESIDUAL, "late_fee": LATE_FEE, "contact_cost": CONTACT_COST},
        "duplicates_per_1000": {"slow_posting": round(1000 * dup[slow].is_duplicate.mean(), 1),
                                "other_days": round(1000 * dup[~slow].is_duplicate.mean(), 1)},
        "ab": {"mde_pp": MDE_PP, "per_arm": n_arm, "attempts_per_day": round(per_day),
               "days": int(-(-2 * n_arm // per_day))},
    }
    (ROOT / "app/data.json").write_text(json.dumps(out, indent=1))

    rows = []
    for name, c in segs.items():
        r = lift(c)
        rows.append({"segment": name, "attempts": c[0], "today_pct": round(100 * r["today"], 1),
                     "in_app_pct": round(100 * r["new"], 1), "lift_pp": round(r["lift_pp"], 1)})
    (ROOT / "tableau").mkdir(exist_ok=True)
    pd.DataFrame(rows).to_csv(ROOT / "tableau/lift_by_segment.csv", index=False)
    pd.DataFrame([{"segment": name, "step_no": n, "step_name": out["steps"][n - 1], "attempts": cnt,
                   "removed_in_new_flow": int(n in REMOVED)}
                  for name, c in segs.items() for n, cnt in enumerate(c, 1)]).to_csv(
        ROOT / "tableau/funnel_by_segment.csv", index=False)

    c = segs["All cardmembers"]
    per1000 = [round(1000 * x / c[0]) for x in c]
    fig, ax = plt.subplots(figsize=(7, 3.2), dpi=150)
    colors = ["#b8bcc4" if n in REMOVED else "#3a4250" for n in range(1, 8)]
    bars = ax.barh(out["steps"][::-1], per1000[::-1], color=colors[::-1], height=0.6)
    ax.bar_label(bars, padding=3, fontsize=8, color="#333")
    ax.set_xlim(0, 1100)
    ax.set_title("Out of 1,000 pay attempts, how many reach each step today (synthetic)", fontsize=9, loc="left")
    ax.text(0, -0.22, "Light bars: steps the in-app flow removes", transform=ax.transAxes, fontsize=7.5, color="#555")
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.tick_params(labelsize=8)
    fig.tight_layout()
    fig.savefig(ROOT / "report/funnel.png")

    print(f"attempts={c[0]} today={100*overall['today']:.1f}% in_app={100*overall['new']:.1f}% "
          f"lift={overall['lift_pp']:.1f}pp removed_pass={100*overall['removed_pass']:.1f}%")
    for r in rows:
        print(r)
    print("effects", {k: round(v, 3) for k, v in effects.items()})
    print("impact per 1000", {k: round(v, 1) for k, v in impact.items()})
    print("duplicates", out["duplicates_per_1000"], "ab", out["ab"])


if __name__ == "__main__":
    main()
