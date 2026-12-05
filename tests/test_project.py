import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
from generate_dataset import generate  # noqa: E402
from helpers import load as load_db, queries, run  # noqa: E402


def test_data_reproduces():
    assert generate().read_text() == generate().read_text()


def test_queries_are_named():
    assert queries(), "sql/queries.sql has no '-- name:' queries"


@pytest.mark.skipif(not os.environ.get("DATABASE_URL") and not (Path(__file__).parent.parent / ".env").exists(),
                    reason="needs DATABASE_URL (Neon)")
def test_every_query_runs_on_neon():
    generate()
    load_db()
    for name in queries():
        assert len(run(name)), f"{name} returned no rows"


# --- analysis: funnel and lift ---
import pandas as pd  # noqa: E402
from analysis import bill_effects, funnel, impact_per_1000, lift, load, sample_size, segments  # noqa: E402


def test_hand_built_funnel_lift():
    # Scenario 1: 100 attempts; removed steps 2-5 pass 90%, 80%, 75%, 100%; submit 100%, confirm 50%.
    counts = [100, 90, 72, 54, 54, 54, 27]
    r = lift(counts, residual=0.25)
    assert r["today"] == 0.27
    assert abs(r["removed_pass"] - 0.54) < 1e-9
    assert abs(r["new"] - (1 - 0.25 * 0.46) * 0.5) < 1e-9  # 0.4425 by hand
    assert abs(r["lift_pp"] - 17.25) < 1e-9


def test_no_loss_at_removed_steps_means_no_lift():
    # Scenario 2: the removed steps lose nobody, so removing them cannot help.
    assert abs(lift([200, 200, 200, 200, 200, 180, 171])["lift_pp"]) < 1e-9
    # and if the in-app flow kept all of today's loss, lift is zero too
    assert abs(lift([100, 90, 72, 54, 54, 54, 27], residual=1.0)["lift_pp"]) < 1e-9


def test_migration_week_is_worse_and_gains_more():
    # Scenario 3: 11-18 Nov, after the platform relaunch.
    generate()
    a, s = load()
    seg = segments(a)
    mig, other = lift(funnel(seg["Migration week (11-18 Nov)"])), lift(funnel(seg["Other weeks"]))
    assert mig["today"] < other["today"] - 0.1
    assert mig["lift_pp"] > other["lift_pp"]
    paid = a[a.outcome == "paid"]
    slow = paid.started_at.dt.strftime("%Y-%m-%d").between("2026-11-12", "2026-11-16")
    assert paid[slow].is_duplicate.mean() > 10 * paid[~slow].is_duplicate.mean()


def test_impact_and_sample_size():
    generate()
    a, s = load()
    e = bill_effects(a, s)
    assert e["late_not_paid"] > e["late_paid"]
    assert impact_per_1000(0, e)["rupees"] == 0
    assert abs(sample_size(0.5, 10) - 388) <= 1  # textbook value for 50% vs 60%


@pytest.mark.skipif(not os.environ.get("DATABASE_URL") and not (Path(__file__).parent.parent / ".env").exists(),
                    reason="needs DATABASE_URL (Neon)")
def test_sql_funnel_matches_python():
    generate()
    load_db()
    sql = run("step_funnel").attempts.tolist()
    assert sql == funnel(pd.read_csv(Path(__file__).parent.parent / "data/pay_attempts.csv"))
