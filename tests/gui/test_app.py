"""The Streamlit script itself, driven headlessly with Streamlit's AppTest."""

from __future__ import annotations

from pathlib import Path

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

from multiverse_studio.gui.state import Workbench  # noqa: E402

APP = str(Path(__file__).resolve().parents[2] / "src" / "multiverse_studio" / "gui" / "app.py")


@pytest.fixture
def at(tmp_path) -> AppTest:
    app = AppTest.from_file(APP, default_timeout=60)
    app.session_state["wb"] = Workbench(data_dir=tmp_path)
    app.run()
    assert not app.exception
    return app


def test_welcome_then_full_workflow(at):
    assert at.button(key="run").disabled
    at.radio[0].set_value("collider").run()
    at.button(key="use_example_0").click().run()
    wb: Workbench = at.session_state["wb"]
    assert wb.data_name == "example_collider.csv" and not at.exception

    at.selectbox(key="q_y_1").set_value("grade").run()
    at.selectbox(key="q_x_1").set_value("sleep_hours").run()
    assert wb.session.family == "linear"
    at.button(key="confirm_choices_1").click().run()
    for j, word in enumerate(["No", "Yes", "Yes"]):
        at.button_group(key=f"g_1_scholarship_{j}").set_value(word).run()
    assert wb.assessment("scholarship").keep is False
    at.button(key="confirm_fair_1").click().run()
    at.selectbox(key="perm_1").set_value("Skip").run()
    assert not at.button(key="run").disabled

    at.button(key="run").click().run()
    assert wb.session.blind is not None
    wb.job.wait(120)
    at.run()
    at.run()
    assert not at.exception
    assert wb.session.verdict is not None
    assert len(at.get("download_button")) == 5  # script, data, JSON, analysis file, PDF
    page = " ".join(str(h.proto) for h in at.get("html"))
    assert "Before and after the fairness check" in page  # scholarship was left out
    assert wb.pdf_bytes().startswith(b"%PDF")
    at.number_input(key=f"reported_{wb.run_id}").set_value(99.0).run()
    assert wb.session.cherry_pick.flagged and not at.exception

    at.button(key="start_over").click().run()
    assert wb.df is None and not at.exception


def test_bad_upload_shows_error(at):
    wb: Workbench = at.session_state["wb"]
    wb.load_upload("data.pdf", b"x")
    at.run()
    assert not at.exception and wb.notice[0] == "critical"


def test_two_word_factor_shows_the_choice_and_applies_it(at):
    wb: Workbench = at.session_state["wb"]
    rows = "".join(
        f"{'drug' if i % 2 else 'placebo'},{50 + 2 * (i % 2) + i % 5}\n" for i in range(60)
    )
    assert wb.load_upload("trial.csv", ("group,score\n" + rows).encode())
    at.run()
    at.selectbox(key="q_y_1").set_value("score").run()
    at.selectbox(key="q_x_1").set_value("group").run()
    radio = at.radio(key="level_x_1_group")
    assert radio.value == "placebo" and not at.exception
    radio.set_value("drug").run()
    assert wb.level_choices()[0].options[0].label == "drug compared with placebo"
    assert at.radio(key="level_x_1_group").value == "drug" and not at.exception
    assert any("drug compared with placebo" in c.value for c in at.caption)


def test_effect_that_depends_on_another_column(at):
    """D-20: the optional interaction question, through to the verdict's wording."""
    at.radio[0].set_value("real_effect").run()
    at.button(key="use_example_0").click().run()
    wb: Workbench = at.session_state["wb"]
    at.selectbox(key="q_y_1").set_value("grade").run()
    at.selectbox(key="q_x_1").set_value("sleep_hours").run()
    at.selectbox(key=f"moderator_{wb.revision}").set_value("has_job").run()
    assert wb.moderator_column == "has_job" and not at.exception
    assert any("grows when has_job = yes rather than no" in c.value for c in at.caption)
    wb.set_limit(12)
    at.run()
    at.button(key=f"confirm_choices_{wb.revision}").click().run()
    at.button(key=f"confirm_fair_{wb.revision}").click().run()
    at.selectbox(key=f"perm_{wb.revision}").set_value("Skip").run()
    at.button(key="run").click().run()
    wb.job.wait(120)
    at.run()
    at.run()
    assert not at.exception and wb.session.verdict is not None
    page = " ".join(str(h.proto) for h in at.get("html"))
    assert "change in the effect of" in page and "How the effect changes with" in page
