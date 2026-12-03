from __future__ import annotations

import pytest

from multiverse_studio.core import api
from multiverse_studio.core.types import GuardrailAnswers, Session
from tests.conftest import make_result


def test_blind_view_shuffles_y_only_and_is_seeded(real_df):
    a = api.blind_view(real_df, "grade", seed=5)
    b = api.blind_view(real_df, "grade", seed=5)
    assert a["grade"].tolist() == b["grade"].tolist()
    assert sorted(a["grade"].dropna()) == sorted(real_df["grade"].dropna())
    assert a["grade"].tolist() != real_df["grade"].tolist()
    assert a["sleep_hours"].equals(real_df["sleep_hours"])


def _session(tmp_path, real_run):
    df, decisions, _, _ = real_run
    f = tmp_path / "data.csv"
    df.to_csv(f, index=False)
    return Session(
        data_path=str(f),
        y="grade",
        x="sleep_hours",
        family="linear",
        decisions=list(decisions),
        guardrails={"study_hours": GuardrailAnswers(True, False, False)},
    )


def test_lock_and_verify_plan(tmp_path, real_run):
    s = _session(tmp_path, real_run)
    lock = api.lock_plan(s)
    assert len(lock.sha256) == 64 and lock.locked_at.endswith("+00:00")
    assert lock.plan["data_sha256"] and api.verify_plan(s, lock)
    s.alpha = 0.10  # tamper with the plan
    assert not api.verify_plan(s, lock)


def test_editing_the_data_breaks_the_lock(tmp_path, real_run):
    s = _session(tmp_path, real_run)
    lock = api.lock_plan(s)
    with open(s.data_path, "a", encoding="utf-8") as f:
        f.write("1,2,3,no,1,1,1\n")
    assert not api.verify_plan(s, lock)


def test_results_do_not_change_the_plan_hash(tmp_path, real_run):
    s = _session(tmp_path, real_run)
    h = api.plan_hash(s)
    s.results = list(real_run[3])
    assert api.plan_hash(s) == h


def test_cherry_pick():
    rs = [make_result(i, float(i), 0.01) for i in range(1, 21)]  # 1..20
    hi = api.cherry_pick_check(rs, 25.0)
    assert hi.flagged and hi.share_weaker == 1.0 and "stronger than all" in hi.explanation
    mid = api.cherry_pick_check(rs, 10.5)
    assert not mid.flagged and mid.share_weaker == pytest.approx(0.5)
    neg = api.cherry_pick_check([make_result(i, -float(i), 0.01) for i in range(1, 21)], -19.5)
    assert neg.flagged
    with pytest.raises(ValueError):
        api.cherry_pick_check([make_result(0, 1, 0.1, valid=False)], 1.0)


def test_importance_finds_the_decision_that_matters():
    rs = []
    for i, (a, b) in enumerate([(a, b) for a in "xy" for b in "pq"] * 3):
        est = (5.0 if a == "y" else 0.0) + (0.1 if b == "q" else 0.0)
        rs.append(make_result(i, est, 0.01, choices={"A": a, "B": b}))
    from multiverse_studio.core.types import Decision, DecisionKind, Option

    decs = [
        Decision("A", DecisionKind.CONTROLS, "A", (Option("x", "x"), Option("y", "y"))),
        Decision("B", DecisionKind.OUTLIERS, "B", (Option("p", "p"), Option("q", "q"))),
    ]
    imp = api.decision_importance(rs, decs)
    assert list(imp) == ["A", "B"] and imp["A"] > 0.99
    assert api.decision_importance([], decs) == {"A": 0.0, "B": 0.0}
    flat = [make_result(i, 1.0, 0.01, choices={"A": "x", "B": "p"}) for i in range(3)]
    assert api.decision_importance(flat, decs)["A"] == 0.0


def _mix(n_negative, n_positive):
    estimates = [-0.6] * n_negative + [0.32] * n_positive
    return [make_result(i, e, 0.01) for i, e in enumerate(estimates)]


@pytest.mark.parametrize(
    "negative, positive, reported, says",
    [
        (9, 0, 0.3, "None of the 9 fair analyses points the same way as the reported +0.3"),
        (9, 3, 0.3, "Only 3 of the 12 fair analyses point the same way as the reported +0.3"),
        (0, 9, -0.3, "None of the 9 fair analyses points the same way as the reported -0.3"),
    ],
)
def test_cherry_pick_flags_a_report_that_goes_against_most_analyses(
    negative, positive, reported, says
):
    check = api.cherry_pick_check(_mix(negative, positive), reported)
    assert check.flagged and says in check.explanation
    assert "opposite direction" in check.explanation and "Check the sign" in check.explanation
    assert "stronger than" not in check.explanation and "weaker" not in check.explanation


def test_cherry_pick_does_not_call_an_even_split_opposite():
    check = api.cherry_pick_check(_mix(6, 6), 0.3)
    assert not check.flagged and "opposite" not in check.explanation


def test_results_text_does_not_call_an_opposite_report_stronger():
    results = _mix(9, 3)
    s = Session(y="y", x="x", family="linear", results=results)
    s.verdict = api.summarize(results)
    s.cherry_pick = api.cherry_pick_check(results, 0.3)
    text = api.results_paragraph(s)
    assert "opposite sign to 9 of 12 retained specifications" in text
    assert "exceeded" not in text
    s.cherry_pick = api.cherry_pick_check(results, -2.0)
    assert "exceeded" in api.results_paragraph(s)


def _two_choices():
    from multiverse_studio.core.types import Decision, DecisionKind, Option

    return [
        Decision(
            "A",
            DecisionKind.CONTROLS,
            "Keep equal",
            (Option("x", "Nothing"), Option("y", "weight")),
        ),
        Decision(
            "B", DecisionKind.OUTLIERS, "Extremes", (Option("p", "Keep all"), Option("q", "Drop"))
        ),
    ]


def test_option_effects_explains_a_vanishing_effect():
    """mtcars-like: big effect with nothing kept equal, gone once weight is kept equal."""
    rs = []
    for i, (a, b) in enumerate([(a, b) for a in "xy" for b in "pq"] * 3):
        est = 7.0 if a == "x" else 0.05
        rs.append(make_result(i, est, 0.001 if a == "x" else 0.8, choices={"A": a, "B": b}))
    effects = api.option_effects(rs, _two_choices())
    assert [e["id"] for e in effects] == ["A", "B"]
    a = effects[0]
    assert [(o["label"], o["n"], o["significant"]) for o in a["options"]] == [
        ("Nothing", 6, 6),
        ("weight", 6, 0),
    ]
    assert "almost disappears" in a["sentence"] and '"weight"' in a["sentence"]
    assert effects[1]["sentence"] == "Every option gives a similar effect."


def test_option_effects_flip_size_and_empty():
    rs = []
    for i, (a, b) in enumerate([(a, b) for a in "xy" for b in "pq"] * 3):
        rs.append(make_result(i, 3.0 if a == "x" else -2.5, 0.01, choices={"A": a, "B": b}))
    flip = api.option_effects(
        rs + [make_result(99, 3.0, 0.01, choices={"A": "x", "B": "p"})], _two_choices()
    )
    assert "points the other way" in flip[0]["sentence"]
    rs = [
        make_result(i, 4.0 if a == "x" else 1.0, 0.01, choices={"A": a, "B": "p"})
        for i, a in enumerate("xyxy")
    ]
    size = api.option_effects(rs, _two_choices())
    assert size and "size depends on this choice" in size[0]["sentence"]
    assert api.option_effects([], _two_choices()) == []
