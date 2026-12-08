"""Theme tokens, launcher arguments, charts and the background job."""

from __future__ import annotations

import threading

from multiverse_studio.core import api
from multiverse_studio.core.runner import Cancelled
from multiverse_studio.gui import charts
from multiverse_studio.gui.jobs import RunJob
from multiverse_studio.gui.launch import server_command, streamlit_args
from multiverse_studio.gui.theme import (
    COLORS,
    css,
    live_tokens,
    streamlit_theme_flags,
    tokens,
)


def test_tokens_and_css():
    light, dark = tokens(False), tokens(True)
    assert light["button"] == dark["button"] == "#256abf"
    assert set(light) == set(COLORS)
    sheet = css(dark=True, scale=1.3)
    assert "zoom: 1.3" in sheet and dark["panel"] in sheet and "color-scheme: dark" in sheet


def test_css_follows_the_shown_theme_not_the_server_guess():
    """Bug 19: after a Light / Dark switch the server still reports the old mode until
    the next rerun, so the sheet must carry both colours and let the browser pick."""
    light, dark = tokens(False), tokens(True)
    assert css(dark=True).split("}", 1)[1] == css(dark=False).split("}", 1)[1]
    assert f"light-dark({light['text']}, {dark['text']})" in css()
    assert live_tokens()["panel"] == f"light-dark({light['panel']}, {dark['panel']})"


def test_streamlit_header_does_not_swallow_clicks():
    """The header lies over the top bar; without this the Display button is dead."""
    sheet = css()
    assert '[data-testid="stHeader"] div { pointer-events: none; }' in sheet
    assert (
        '[data-testid="stHeader"] button, [data-testid="stHeader"] a { pointer-events: auto; }'
        in sheet
    )


def test_launch_is_local_and_themed():
    args = streamlit_args(["--server.port", "8600"])
    assert args[0] == "run" and args[1].endswith("app.py")
    assert "--server.address=localhost" in args
    assert "--browser.gatherUsageStats=false" in args
    assert args[-2:] == ["--server.port", "8600"]
    flags = streamlit_theme_flags()
    assert "--theme.light.primaryColor=#256abf" in flags
    assert "--theme.dark.backgroundColor=#0b1220" in flags
    assert all(f.startswith("--theme.") for f in flags)


def test_window_starts_a_headless_local_server():
    cmd = server_command(8601)
    # with options, the program runs only the server, so the window can show it
    assert cmd[-2:] == ["--server.headless=true", "--server.port=8601"]
    assert "--server.address=localhost" in streamlit_args(cmd[-2:])


def test_curve_frame_and_specs():
    from multiverse_studio.core.types import GuardrailAnswers

    df = api.simulate("collider", n=200, seed=3)
    dec = api.suggest_decisions(api.profile_data(df), "grade", "sleep_hours", df)
    specs = api.build_specs(dec, max_specs=60, seed=3)
    res = api.run_multiverse(df, "grade", "sleep_hours", "linear", dec, specs)
    res = api.mark_validity(
        res, dec, api.assess_controls({"scholarship": GuardrailAnswers(False, True, True)})
    )
    frame = charts.curve_frame(res, dec, 0.05)
    assert list(frame["rank"]) == list(range(1, len(frame) + 1))
    assert frame["estimate"].is_monotonic_increasing
    assert set(frame["fair"]) == {"Fair", "Left out"}
    only_fair = charts.curve_frame(res, dec, 0.05, show_invalid=False)
    assert set(only_fair["fair"]) == {"Fair"}

    spec = charts.to_spec(charts.spec_curve_chart(res, dec, reported_estimate=1.0, dark=True))
    assert "pick" in str(spec) and spec["$schema"].startswith("https://vega.github.io")
    panel = charts.choices_chart(res, dec)
    assert panel is not None
    rows = {d["row"] for d in charts.to_spec(panel)["datasets"].popitem()[1]}
    labels = [charts.row_label(d, o.label) for d in dec if len(d.options) > 1 for o in d.options]
    assert rows <= set(labels) and len(labels) == len(set(labels))  # names never collide
    # bug 13: Streamlit's default "fit" would squeeze the axis padding into a few rows
    assert charts.to_spec(panel)["autosize"] == {"type": "fit-x", "contains": "padding"}
    live = charts.to_spec(charts.live_curve_chart(res[:10], alpha=0.05, dark=False))
    assert "pick" not in str(live)
    assert charts.choices_chart([], dec) is None


def test_job_reports_every_outcome():
    def ok(emit, cancel, *args):
        emit(("hello", 1))

    job = RunJob(None, {}, [], [], task=ok)
    job.start()
    job.wait(5)
    assert job.drain() == [("hello", 1), ("done", None)] and not job.running

    def stops(emit, cancel, *args):
        raise Cancelled()

    job = RunJob(None, {}, [], [], task=stops)
    job.start()
    job.wait(5)
    assert job.drain() == [("cancelled", None)]

    started = threading.Event()

    def waits(emit, cancel, *args):
        started.set()
        cancel.wait(5)

    job = RunJob(None, {}, [], [], task=waits)
    job.start()
    started.wait(5)
    job.cancel()
    job.wait(5)
    assert job.drain()[-1] == ("cancelled", None)
    try:
        job.start()
    except RuntimeError:
        pass
    else:  # pragma: no cover
        raise AssertionError("a job can only start once")


def test_subset_rows_name_their_own_column():
    """Bug 23: one subgroup choice may use several columns; each row names its own."""
    from multiverse_studio.core.types import Decision, DecisionKind, Option

    d = Decision(
        id="subset_rules",
        kind=DecisionKind.SUBSET,
        label="Who to include",
        explanation="",
        options=(
            Option("all", "Everyone", {}),
            Option("r1", "Only status_R1 = Rule R1", {"column": "status_R1", "value": "Rule R1"}),
            Option("r2", "Only status_R2 = Rule R2", {"column": "status_R2", "value": "Rule R2"}),
        ),
    )
    assert [charts.row_label(d, o.label) for o in d.options] == [
        "Who: Everyone",
        "Group status_R1: = Rule R1",
        "Group status_R2: = Rule R2",
    ]
