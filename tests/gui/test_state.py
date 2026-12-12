"""The workbench controller: the whole GUI workflow without a browser."""

from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from multiverse_studio.core import api
from multiverse_studio.gui.state import RunProgress, Workbench
from multiverse_studio.io.wording import unit_words


@pytest.fixture
def wb(tmp_path) -> Workbench:
    return Workbench(data_dir=tmp_path)


def plan_collider(wb: Workbench, answer: bool = True) -> None:
    """Collider example, question asked, choices kept, scholarship flagged."""
    wb.load_example("collider")
    wb.set_question("grade", "sleep_hours")
    assert wb.confirm_choices()
    if answer:
        wb.set_answer("scholarship", 0, "No")
        wb.set_answer("scholarship", 1, "Yes")
        wb.set_answer("scholarship", 2, "Yes")
    assert wb.confirm_fairness()
    wb.set_run_options(0, 0.05, 1)  # no luck check: keeps the test fast


def run_to_end(wb: Workbench) -> None:
    wb.start_run()
    assert wb.job is not None
    wb.job.wait(120)
    assert wb.poll()


def test_blocks_unlock_in_order(wb):
    assert [wb.block_state(b) for b in ("data", "question", "choices", "fairness")] == [
        "current",
        "locked",
        "locked",
        "locked",
    ]
    wb.load_example("real_effect")
    assert wb.block_state("data") == "done" and wb.block_state("question") == "current"
    assert wb.notice and wb.notice[0] == "info" and "truth" in wb.notice[2]
    assert "grade" in wb.outcome_columns() and "sleep_hours" in wb.factor_columns()
    wb.set_question("grade", "sleep_hours")
    assert wb.session.family == "linear" and wb.block_state("choices") == "current"
    assert wb.open_block == "choices" and wb.suggested
    wb.open("fairness")  # locked blocks can't be opened
    assert wb.open_block == "choices"
    assert wb.confirm_choices() and wb.block_state("fairness") == "current"
    assert wb.confirm_fairness() and wb.ready_to_run()
    assert wb.open_block is None


def test_bad_question_reports_error(wb):
    wb.load_example("real_effect")
    err = wb.set_question("grade", "grade")
    assert err and wb.session.family is None and wb.block_state("choices") == "locked"
    assert wb.set_question("grade", "grade") == err  # unchanged pair: same answer


def test_full_run_with_guardrails(wb):
    plan_collider(wb)
    assert wb.blind_mode and wb.session.blind is None
    fair, total = wb.fair_count()
    assert 0 < fair < total
    assert wb.estimate_seconds() > 0
    run_to_end(wb)
    s = wb.session
    assert s.blind is not None and wb.plan_matches() is True
    assert s.verdict is not None and s.verdict.n_valid + s.verdict.n_repeats == fair
    assert len(s.results) == total and wb.progress.stage == "finished"
    assert wb.job is None and not wb.running
    assert wb.progress.done == total and wb.progress.current
    # importance, detail, cherry-pick
    imp = wb.importance()
    assert imp and all(0 <= share <= 1 for _, share in imp)
    r = s.results[0]
    assert wb.result_by_id(r.spec_id) is r and wb.result_by_id(-1) is None
    compile(wb.single_code(r), "<analysis>", "exec")
    wb.check_cherry(99.0)
    assert s.cherry_pick is not None and s.cherry_pick.flagged
    wb.check_cherry(None)
    assert s.cherry_pick is None and s.reported_estimate is None


def test_cherry_pick_survives_run_again(wb):
    """Bug 17: a reported effect entered before Run again is checked again afterwards."""
    plan_collider(wb)
    run_to_end(wb)
    wb.check_cherry(99.0)
    run_to_end(wb)
    s = wb.session
    assert s.reported_estimate == 99.0
    assert s.cherry_pick is not None and s.cherry_pick.flagged


def test_partial_fairness_answers_do_not_claim_one_role():
    """Bug 20: 'caused by the factor' alone may be a mediator or a collider."""
    from multiverse_studio.core.types import GuardrailAnswers

    only_x = GuardrailAnswers(None, True, None)
    a = api.assess_control("tiredness", only_x)
    assert not a.keep and "collider" in a.reason
    assert api.role_label(a, only_x) == "mediator or collider"
    sure = GuardrailAnswers(None, True, False)
    b = api.assess_control("tiredness", sure)
    assert api.role_label(b, sure) == "mediator" and "collider" not in b.reason
    only_y = GuardrailAnswers(None, None, True)
    c = api.assess_control("mood", only_y)
    assert api.role_label(c, only_y) == "outcome proxy or collider"
    assert api.role_label(c) == "outcome proxy"


def test_exports_and_reopen(wb, tmp_path):
    plan_collider(wb)
    run_to_end(wb)
    script = wb.script_text()
    compile(script, "reproduce.py", "exec")
    assert "sha256" in script
    report = json.loads(wb.report_text())
    assert report["plan_verified"] is True and report["results_text"]
    assert report["session"]["verdict"]["label"] == wb.session.verdict.label
    saved = wb.session_text().encode("utf-8")
    other = Workbench(data_dir=tmp_path)
    assert other.load_session_file("plan.msession", saved)
    assert other.session.verdict is not None and other.ready_to_run()
    assert other.blind_mode and other.plan_matches() is True
    assert other.progress.stage == "finished"


def test_reopen_failures(wb):
    assert not wb.load_session_file("x.msession", b"not json")
    assert wb.notice[0] == "critical"
    missing = json.dumps({"format": "multiverse-studio-session", "data_path": "/nope.csv"})
    assert not wb.load_session_file("x.msession", missing.encode())


def test_upload(wb, tmp_path):
    assert not wb.load_upload("notes.pdf", b"%PDF")
    assert wb.notice[0] == "critical" and wb.df is None
    assert not wb.load_upload("empty.csv", b"")
    assert wb.notice[0] == "critical"
    assert wb.load_upload("../study.csv", b"a,b\n1,2\n3,4\n5,7\n")
    assert wb.data_name == "study.csv" and (tmp_path / "study.csv").exists()
    assert wb.df.shape == (3, 2) and wb.revision == 1


def test_changing_the_plan_after_results_is_recorded(wb):
    plan_collider(wb)
    run_to_end(wb)
    lock = wb.session.blind.sha256
    d = wb.suggested[0]
    wb.set_ticked(d.id, [d.options[0].id])
    s = wb.session
    assert s.blind is None and s.results == [] and s.verdict is None
    assert lock[:16] in s.notes and "was changed" in s.notes
    assert not wb.choices_confirmed and wb.block_state("choices") == "current"
    assert wb.n_total() < 270 and "×" in wb.formula()


def test_empty_choice_blocks_confirm(wb):
    wb.load_example("real_effect")
    wb.set_question("grade", "sleep_hours")
    d = wb.suggested[0]
    wb.set_ticked(d.id, [])
    assert wb.empty_choices() == [d.label] and not wb.confirm_choices()


def test_answers_and_limits(wb):
    plan_collider(wb, answer=False)
    assert wb.answer_word("scholarship", 0) is None and wb.assessment("scholarship") is None
    wb.set_answer("scholarship", 1, None)  # clearing an unanswered row does nothing
    assert "scholarship" not in wb.session.guardrails and wb.fairness_confirmed
    wb.set_answer("scholarship", 1, "Yes")
    assert wb.answer_word("scholarship", 1) == "Yes" and not wb.fairness_confirmed
    assert wb.assessment("scholarship").keep is False
    wb.set_limit(250)
    assert wb.session.max_specs == 250 and wb.fair_count()[1] == 250
    wb.set_blind(False)
    assert not wb.blind_mode


def test_cancel_and_errors(wb, monkeypatch):
    plan_collider(wb)
    wb.set_run_options(500, 0.05, 1)  # long luck check, so there is time to cancel
    wb.start_run()
    wb.cancel()
    assert wb.job is None and wb.session.verdict is None
    assert wb.notice and wb.notice[1].startswith("Cancelled")

    from multiverse_studio.gui import state as state_mod

    class Boom(state_mod.RunJob):
        def __init__(self, *a, **k):
            def task(emit, cancel, *args):
                raise RuntimeError("no luck")

            super().__init__(*a, task=task, **k)

    monkeypatch.setattr(state_mod, "RunJob", Boom)
    wb.start_run()
    wb.job.wait(10)
    assert wb.poll() and wb.notice == ("critical", "The analysis stopped.", "no luck")
    assert wb.progress == RunProgress()


def test_start_over_keeps_seed(wb):
    plan_collider(wb)
    wb.start_over()
    assert wb.df is None and wb.session.seed == 1 and wb.revision == 2


def _assert_lock_not_claimed_as_first(wb: Workbench) -> None:
    methods = api.methods_paragraph(wb.session)
    assert wb.session.notes.strip(), "seeing results before the lock must be recorded"
    assert "locked before results were viewed" not in methods
    assert "after earlier results had already been viewed" in methods


def _rerun(wb: Workbench) -> None:
    if not wb.choices_confirmed:
        assert wb.confirm_choices()
    if not wb.fairness_confirmed:
        assert wb.confirm_fairness()
    run_to_end(wb)
    assert wb.session.blind is not None


def test_first_locked_run_claims_the_lock_came_first(wb):
    plan_collider(wb)
    run_to_end(wb)
    assert wb.session.notes == ""
    assert "locked before results were viewed" in api.methods_paragraph(wb.session)


def test_turning_blind_mode_on_after_seeing_results_is_recorded(wb):
    plan_collider(wb)
    wb.set_blind(False)
    run_to_end(wb)
    wb.set_blind(True)
    _rerun(wb)
    _assert_lock_not_claimed_as_first(wb)


def test_relocking_after_a_change_is_not_claimed_as_first(wb):
    plan_collider(wb)
    run_to_end(wb)
    wb.set_run_options(0, 0.01, 1)
    _rerun(wb)
    _assert_lock_not_claimed_as_first(wb)


def test_results_seen_then_cancelled_still_count(wb):
    plan_collider(wb)
    wb.set_run_options(500, 0.05, 1)  # long luck check: results arrive, then we cancel
    wb.start_run()
    deadline = time.monotonic() + 60
    while not wb.progress.live and time.monotonic() < deadline:
        time.sleep(0.05)
        wb.poll()
    assert wb.progress.live, "expected live results before cancelling"
    wb.cancel()
    wb.set_run_options(0, 0.05, 1)
    _rerun(wb)
    _assert_lock_not_claimed_as_first(wb)


def test_new_data_starts_with_a_clean_record(wb):
    plan_collider(wb)
    wb.set_blind(False)
    run_to_end(wb)
    wb.set_blind(True)
    plan_collider(wb)  # loads the example again: a new analysis
    run_to_end(wb)
    assert wb.session.notes == ""


TRIAL_CSV = (
    "group,score\n"
    + "".join(
        f"{'drug' if i % 2 else 'placebo'},{50 + 2 * (i % 2) + (i % 7) * 0.3:.1f}\n"
        for i in range(80)
    )
).encode()


def _trial(wb: Workbench) -> None:
    assert wb.load_upload("trial.csv", TRIAL_CSV)
    wb.set_question("score", "group")


def test_two_word_factor_asks_which_word_and_stays_on_the_question(wb):
    _trial(wb)
    (choice,) = wb.level_choices()
    assert choice.options[0].params["value"] == "placebo" and wb.open_block == "question"
    wb.set_level(choice.id, "drug")
    assert wb.level_choices()[0].options[0].label == "drug compared with placebo"
    wb.set_question("score", None)  # changing the question must not forget the pick
    wb.set_question("score", "group")
    assert wb.level_choices()[0].options[0].params["value"] == "drug"


def test_the_chosen_word_reaches_results_wording_and_exports(wb):
    _trial(wb)
    wb.set_level("level_x", "drug")
    assert wb.confirm_choices() and wb.confirm_fairness()
    wb.set_run_options(0, 0.05, 1)
    run_to_end(wb)
    s = wb.session
    assert s.verdict.median_estimate > 1.5
    assert unit_words(s) == "change in score, group = drug compared with placebo"
    assert "value': 'drug'" in wb.script_text()
    assert "compares group = drug with placebo" in api.methods_paragraph(s)


def test_changing_the_word_after_results_is_recorded(wb):
    _trial(wb)
    assert wb.confirm_choices() and wb.confirm_fairness()
    wb.set_run_options(0, 0.05, 1)
    run_to_end(wb)
    before = wb.session.verdict.median_estimate
    wb.set_level("level_x", "drug")
    s = wb.session
    assert s.results == [] and s.blind is None and "Your question" in s.notes
    assert wb.choices_confirmed and wb.fairness_confirmed and wb.ready_to_run()
    run_to_end(wb)
    assert wb.session.verdict.median_estimate == pytest.approx(-before)


def test_number_factor_still_goes_straight_to_the_choices(wb):
    wb.load_example("real_effect")
    wb.set_question("grade", "sleep_hours")
    assert wb.level_choices() == [] and wb.open_block == "choices"
    assert unit_words_for(wb) == "change in grade for each one-unit increase in sleep_hours"


def unit_words_for(wb: Workbench) -> str:
    wb.confirm_choices()
    return unit_words(wb.session)


# ------------------------------------------------ reopening when the data changed


def saved_run(wb: Workbench, blind: bool) -> bytes:
    wb.set_blind(blind)
    plan_collider(wb)
    run_to_end(wb)
    return wb.session_text().encode("utf-8")


def rewrite_data(path: str, change) -> None:
    change(pd.read_csv(path)).to_csv(path, index=False)


@pytest.mark.parametrize("blind", [True, False])
def test_reopen_with_changed_data_drops_the_results(wb, tmp_path, blind):
    saved = saved_run(wb, blind)
    old_lock = wb.session.blind
    rewrite_data(wb.session.data_path, lambda df: df.iloc[:-20])
    other = Workbench(data_dir=tmp_path)
    assert other.load_session_file("plan.msession", saved)
    s = other.session
    assert s.results == [] and s.verdict is None and s.blind is None
    assert other.progress.stage == "idle" and other.ready_to_run()
    assert other.notice[0] == "warning" and "has changed" in other.notice[1]
    assert "data file changed" in s.notes and s.profile.n_rows == len(other.df)
    if blind:
        assert old_lock.sha256[:16] in s.notes
    run_to_end(other)
    assert max(r.n_obs for r in s.results) == len(other.df)
    if blind:
        assert s.blind.sha256 != old_lock.sha256
        assert "after earlier results had already been viewed" in api.methods_paragraph(s)


@pytest.mark.parametrize(
    "change",
    [
        lambda df: df.drop(columns="scholarship"),  # a choice needs this column
        lambda df: df.assign(grade=(df.grade > df.grade.median()).astype(int)),  # now yes/no
        lambda df: df.assign(grade=df.year.map(lambda y: f"class {y}")),  # now words
    ],
)
def test_reopen_when_the_plan_no_longer_fits(wb, tmp_path, change):
    saved = saved_run(wb, True)
    rewrite_data(wb.session.data_path, change)
    other = Workbench(data_dir=tmp_path)
    assert other.load_session_file("plan.msession", saved)
    assert other.session.results == [] and other.session.decisions == []
    assert other.open_block == "question" and not other.ready_to_run()
    assert "no longer fits" in other.notice[2]
    assert other.set_question("study_hours", "sleep_hours") is None  # the way forward works
    assert other.confirm_choices() and other.confirm_fairness()
    other.set_run_options(0, 0.05, 1)
    run_to_end(other)
    assert other.session.verdict is not None and "data file changed" in other.session.notes


def test_reopen_when_the_two_words_changed(wb, tmp_path):
    trial = pd.DataFrame(
        {"score": [i % 7 + i / 100 for i in range(60)], "group": ["drug", "placebo"] * 30}
    )
    assert wb.load_upload("trial.csv", trial.to_csv(index=False).encode())
    wb.set_question("score", "group")
    assert wb.confirm_choices() and wb.confirm_fairness()
    wb.set_run_options(0, 0.05, 1)
    run_to_end(wb)
    saved = wb.session_text().encode("utf-8")
    rewrite_data(wb.session.data_path, lambda df: df.replace("placebo", "control"))
    other = Workbench(data_dir=tmp_path)
    assert other.load_session_file("plan.msession", saved)
    assert "no longer fits" in other.notice[2] and other.session.decisions == []


def test_changed_data_without_results_adds_no_note(wb, tmp_path):
    plan_collider(wb)
    saved = wb.session_text().encode("utf-8")
    rewrite_data(wb.session.data_path, lambda df: df.iloc[:-5])
    other = Workbench(data_dir=tmp_path)
    assert other.load_session_file("plan.msession", saved)
    assert other.session.notes == "" and "has changed" in other.notice[1]


@pytest.mark.parametrize("blind", [True, False])
def test_reopen_with_unchanged_data(wb, tmp_path, blind):
    saved = saved_run(wb, blind)
    other = Workbench(data_dir=tmp_path)
    assert other.load_session_file("plan.msession", saved)
    assert other.session.results and other.session.notes == ""
    assert other.notice[0] == "good" and "unchanged" in other.notice[2]


def test_old_file_without_a_fingerprint_stays_unchecked(wb, tmp_path):
    old = json.loads(saved_run(wb, False))
    del old["data_sha256"]
    other = Workbench(data_dir=tmp_path)
    assert other.load_session_file("plan.msession", json.dumps(old).encode("utf-8"))
    assert other.session.results and other.notice[0] == "warning"
    assert "can't check" in other.notice[2]
    # saving again must not vouch for data that was never compared with these results
    assert json.loads(other.session_text())["data_sha256"] is None
    run_to_end(other)
    assert json.loads(other.session_text())["data_sha256"]


def test_a_changed_upload_does_not_overwrite_the_earlier_copy(wb, tmp_path):
    first, second = b"a,b\n1,2\n3,4\n5,7\n", b"a,b\n9,9\n8,8\n7,6\n"
    assert wb.load_upload("study.csv", first)
    old_path = wb.session.data_path
    assert wb.load_upload("study.csv", second)
    new_path = wb.session.data_path
    assert old_path != new_path and Path(new_path).name == "study.csv"
    assert Path(old_path).read_bytes() == first and Path(new_path).read_bytes() == second
    assert wb.load_upload("study.csv", second) and wb.session.data_path == new_path
    assert wb.load_upload("study.csv", first) and wb.session.data_path == old_path


def test_an_example_with_another_seed_keeps_the_earlier_copy(wb):
    wb.load_example("collider")
    first = Path(wb.session.data_path)
    before = first.read_bytes()
    wb.session.seed += 1
    wb.load_example("collider")
    assert Path(wb.session.data_path) != first and first.read_bytes() == before


# ------------------------------------------------ fairness answers belong to a question


def answered(wb: Workbench) -> list[str | None]:
    return [wb.answer_word("scholarship", i) for i in range(3)]


def test_a_new_question_starts_blank_and_an_old_one_comes_back(wb):
    plan_collider(wb)
    first = answered(wb)
    assert first == ["No", "Yes", "Yes"]
    wb.set_question("study_hours", "coffee_cups")
    assert answered(wb) == [None, None, None] and wb.session.assessments == []
    assert wb.confirm_choices() and "scholarship" in wb.variables()
    assert wb.assessment("scholarship") is None
    assert wb.fair_count()[0] == wb.fair_count()[1]  # nothing left out on old answers
    wb.set_answer("scholarship", 0, "Yes")
    wb.set_question("grade", "sleep_hours")
    assert answered(wb) == first
    wb.set_question("study_hours", "coffee_cups")
    # one answer given: the shared type reads the other two as "Not sure"
    assert answered(wb) == ["Yes", "Not sure", "Not sure"]


def test_changing_one_column_at_a_time_keeps_pairs_apart(wb):
    plan_collider(wb)
    wb.set_question("grade", None)  # the factor box emptied on the way to another pair
    assert answered(wb) == [None, None, None]
    wb.set_question("grade", "coffee_cups")
    assert answered(wb) == [None, None, None]
    wb.set_question("grade", "sleep_hours")
    assert answered(wb) == ["No", "Yes", "Yes"]


def test_loading_other_data_forgets_the_answers(wb):
    plan_collider(wb)
    wb.load_example("collider")
    wb.set_question("grade", "sleep_hours")
    assert answered(wb) == [None, None, None]


def test_answers_return_after_reopening_data_the_plan_no_longer_fits(wb, tmp_path):
    saved = saved_run(wb, True)
    rewrite_data(
        wb.session.data_path, lambda df: df.drop(columns="tiredness")
    )  # a column the plan uses
    other = Workbench(data_dir=tmp_path)
    assert other.load_session_file("plan.msession", saved)
    assert other.session.y is None and other.session.guardrails == {}
    other.set_question("grade", "sleep_hours")
    assert answered(other) == ["No", "Yes", "Yes"]


# ------------------------------------------------ a yes/no outcome written as 1 and 2


def test_an_outcome_coded_one_and_two_asks_which_and_runs(wb, tmp_path):
    rng = np.random.default_rng(1)
    hours = rng.normal(5, 1.5, 200).round(2)
    passed = 1 + (rng.random(200) < 1 / (1 + np.exp(-(hours - 5)))).astype(int)
    table = pd.DataFrame({"hours": hours, "passed": passed})
    assert wb.load_upload("school.csv", table.to_csv(index=False).encode())
    wb.set_question("passed", "hours")
    assert wb.open_block == "question"  # stays open so the choice is seen
    assert [d.options[0].params["value"] for d in wb.level_choices()] == ["2"]
    assert wb.confirm_choices() and wb.confirm_fairness()
    wb.set_run_options(0, 0.05, 1)
    run_to_end(wb)
    assert wb.session.verdict is not None and wb.session.verdict.median_estimate > 0
    wb.set_level("level_y", "1")
    run_to_end(wb)
    assert wb.session.verdict.median_estimate < 0
    saved = wb.session_text().encode("utf-8")
    rewrite_data(wb.session.data_path, lambda df: df.iloc[:-10])
    other = Workbench(data_dir=tmp_path)
    assert other.load_session_file("plan.msession", saved)
    assert "Check your plan" in other.notice[2]  # the two numbers are still the same


def test_count_outcome_can_use_linear_regression(wb):
    """Bug 11: a whole-number score is read as a count, but the reader may pick linear."""
    wb.load_example("collider")
    count_cols = [c.name for c in wb.session.profile.columns if c.kind.value == "count"]
    assert count_cols, "the example needs a whole-number column"
    y = count_cols[0]
    wb.set_question(y, "sleep_hours")
    assert wb.session.family == "poisson" and wb.family_options() == ["poisson", "negbin", "linear"]
    assert wb.open_block == "question"  # the model choice is not folded away unseen
    wb.set_family("linear")
    assert wb.session.family == "linear" and wb.suggested and not wb.choices_confirmed
    wb.set_family("logistic")  # not offered for a count: ignored
    assert wb.session.family == "linear"
    wb.set_question("grade", "sleep_hours")
    assert wb.family_options() == ["linear"]


def test_shared_files_hold_no_local_path(wb):
    """Bug 18: the script and the snippet name the data file, which Save & share offers."""
    plan_collider(wb)
    run_to_end(wb)
    folder = str(Path(wb.session.data_path).parent)
    assert folder not in wb.script_text() and folder not in wb.single_code(wb.session.results[0])
    assert folder not in wb.report_text().replace("\\\\", "\\")
    name, data = wb.data_file()
    assert (
        name == Path(wb.session.data_path).name and data == Path(wb.session.data_path).read_bytes()
    )
    wb.invalidate_plan("choices")  # a change after results were seen is recorded...
    assert "after results had been shown" in wb.script_text()  # ...and the script says so


def test_before_and_after_the_fairness_check(wb):
    plan_collider(wb)
    run_to_end(wb)
    before, after = wb.before_after()
    assert after is wb.session.verdict
    # every fitted analysis counts before the check, each distinct one once (D-18)
    assert before.n_valid + before.n_repeats == after.n_ok > after.n_valid
    # the collider trap: counting the unfair analyses makes the effect look real
    assert before.share_significant > after.share_significant


def test_no_before_and_after_when_nothing_is_left_out(wb):
    plan_collider(wb, answer=False)
    run_to_end(wb)
    assert wb.before_after() is None


def test_user_picks_columns_to_keep_equal(wb):
    """Bug 26: choose which columns are kept equal, and in which order."""
    wb.load_example("real_effect")
    wb.set_question("grade", "sleep_hours")
    wb.ensure_suggestions()
    assert wb.control_columns()[0] == "study_hours"
    assert set(wb.control_columns()) < set(wb.control_candidates())
    wb.set_ticked("outliers", ["none"])
    assert wb.confirm_choices()
    wb.set_control_columns(["has_job", "study_hours"])
    assert not wb.choices_confirmed
    assert wb.control_columns() == ["has_job", "study_hours"]
    assert wb.ticked["outliers"] == {"none": True, "sd3": False, "iqr": False}  # kept
    controls = next(d for d in wb.suggested if d.id == "controls")
    assert [o.label for o in controls.options] == ["Nothing", "has_job", "has_job + study_hours"]
    assert wb.confirm_choices()
    assert wb.variables() == ["has_job", "study_hours"] or set(wb.variables()) >= {
        "has_job",
        "study_hours",
    }
    wb.set_control_columns([])
    assert not any(d.id == "controls" for d in wb.suggested)
    wb.set_control_columns(["study_hours"])
    assert wb.control_columns() == ["study_hours"]


def test_fourth_question_marks_a_common_cause(wb):
    wb.load_example("confounded")
    wb.set_question("grade", "sleep_hours")
    assert wb.confirm_choices()
    everything = wb.fair_count()[0]
    for j, word in enumerate(["Yes", "No", "No", "Yes"]):
        wb.set_answer("study_hours", j, word)
    assert wb.answer_word("study_hours", 3) == "Yes"
    assert wb.assessment("study_hours").role.value == "confounder"
    assert 0 < wb.fair_count()[0] < everything


def test_moderator_question_changes_what_is_estimated(wb, tmp_path):
    """D-20: the optional "does the effect depend on ...?" in the question step."""
    wb.load_example("real_effect")
    wb.set_question("grade", "sleep_hours")
    assert "has_job" in wb.moderator_options() and wb.moderator_column is None
    first = wb.suggested[0]
    wb.set_ticked(first.id, [first.options[0].id])
    wb.set_moderator("has_job")
    assert wb.ticked[first.id][first.options[1].id] is False  # the user's ticks are kept
    ids = [d.id for d in wb.suggested]
    assert "moderator" in ids and "subset_has_job" not in ids  # one group: nothing to compare
    assert wb.suggested[-1].options[0].params == {
        "column": "has_job",
        "value": "yes",
        "other": "no",
    }
    assert wb.confirm_choices() and "has_job" in wb.variables()
    assert "grows when has_job = yes rather than no" in unit_words(wb.session)
    wb.set_moderator("study_hours")  # a number: per one-unit increase
    assert wb.suggested[-1].options[0].params == {"column": "study_hours"}
    wb.set_moderator(None)
    assert "moderator" not in [d.id for d in wb.suggested]
    wb.set_moderator("tiredness")
    wb.set_question("grade", "study_hours")  # a new question starts without one
    assert wb.moderator_column is None


def test_reopened_analysis_keeps_its_moderator(wb, tmp_path):
    wb.load_example("real_effect")
    wb.set_question("grade", "sleep_hours")
    wb.set_moderator("study_hours")
    wb.set_limit(20)
    wb.set_run_options(0, 0.05, 1)
    assert wb.confirm_choices() and wb.confirm_fairness()
    run_to_end(wb)
    other = Workbench(data_dir=tmp_path)
    assert other.load_session_file("plan.msession", wb.session_text().encode("utf-8"))
    assert other.moderator_column == "study_hours" and other.plan_matches() is True
