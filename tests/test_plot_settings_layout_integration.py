"""Focused integration checks for Plot Settings and layout-profile application."""

import copy
import textwrap
from pathlib import Path
from types import SimpleNamespace

import pytest
from matplotlib import ticker

pytest_plugins = ("test_reaction_endpoint_calibration",)


@pytest.mark.parametrize("mode", ["display", "export"])
def test_profile_padding_and_axis_swap(app, monkeypatch, mode):
    """Apply saved padding through real profile/manager paths in both modes.

    Fixtures isolate settings and mode selects the profile. Returns None; only
    transient figures change. Assertions expose ignored pads and incorrect
    semantic mirroring when temperature occupies the detached axis.
    """
    monkeypatch.setattr(app, "settings", copy.deepcopy(app.settings))
    plot_id = "fig_combined_triple_axis"
    profile = app._get_layout_profile(plot_id)
    profile[mode]["axis_labelpads"] = {
        "x": 11.0,
        "primary": 17.0,
        "temperature": 29.0,
        "derivative": 23.0,
    }
    profile[mode]["detached_labelpad"] = 31.0
    fig = app.Figure(figsize=(11, 8.5))
    app.FigureCanvasAgg(fig)
    primary = fig.subplots()
    attached, detached = primary.twinx(), primary.twinx()
    for axis, role, semantic in (
        (primary, "primary", "pressure"),
        (attached, "right", "derivative"),
        (detached, "third", "temperature"),
    ):
        axis._gl260_axis_role = role
        axis._gl260_axis_semantic = semantic
        axis.set_ylabel(semantic)
    primary.set_xlabel("Elapsed Time")
    try:
        for mirror, expected in ((False, 31.0), (True, 23.0)):
            profile["mirror_detached_labelpad"] = mirror
            app._apply_layout_profile_to_figure(fig, plot_id, mode)
            fig.canvas.draw()
            assert primary.xaxis.labelpad == 11.0
            assert primary.yaxis.labelpad == 17.0
            assert attached.yaxis.labelpad == 23.0
            assert detached.yaxis.labelpad == expected
    finally:
        app.plt.close(fig)


def test_layout_signature_tracks_ranges_ticks_and_spine(app):
    """Verify every bound/tick interval and spine edit invalidates reuse.

    Uses isolated app methods and scalar render inputs; returns None without
    mutations to app state. Stable inputs retain cache reuse; failures raise.
    """
    values = [0.0, 100.0] * 4 + [False] * 4 + ["Title", "Subtitle"]
    values += [10.0, 2.0] * 4 + [True, True]
    config = {"base_args": tuple(values), "deriv_offset": 1.15}
    signature = app.UnifiedApp._combined_layout_signature
    baseline = signature(None, config, (), (11, 8.5))
    for index in (*range(8), *range(14, 22)):
        changed = list(values)
        changed[index] += 1
        assert (
            signature(None, {**config, "base_args": tuple(changed)}, (), (11, 8.5))
            != baseline
        )
    assert signature(None, {**config, "deriv_offset": 1.3}, (), (11, 8.5)) != baseline
    assert signature(None, dict(config), (), (11, 8.5)) == baseline


def test_existing_settings_layout_contracts(app):
    """Run existing contracts for distinct settings and layout integrations.

    Uses app's isolated production harnesses; returns None. Covers clamping,
    timeline preference retention, Compare side refresh and combined suggestion
    ownership. Harness failures propagate; no production settings are saved.
    """
    for name in (
        "_regression_test_plot_layout_manager_xlabel_clamp_band",
        "_regression_test_cycle_timeline_layout_reset_preserves_nonlayout_prefs",
        "_regression_test_cycle_timeline_plot_settings_merge_preserves_traces",
        "_regression_test_compare_side_plot_settings_finalize_requests_side_rerender",
        "_regression_test_combined_layout_suggestion_apply_updates_profile_only",
    ):
        getattr(app, name)()


def test_manual_minor_tick_blocks(app):
    """Execute all seven edited production locator blocks against real axes.

    Reads exact source blocks to include legacy and preview paths without GUI
    startup. The app fixture supplies Matplotlib; returns None. Only transient
    axes change. Verifies manual X/Y intervals survive, plus automatic Y mode;
    source/locator errors propagate rather than silently accepting a fallback.
    """
    source = (
        (Path(__file__).resolve().parents[1] / "GL-260 Data Analysis and Plotter.py")
        .read_text(encoding="utf-8-sig")
        .splitlines()
    )
    marker = "# Explicit minor locators above preserve the requested tick spacing."
    blocks = []
    for index, line in enumerate(source):
        if line.strip() != marker:
            continue
        start = index - 1
        while (
            not source[start].lstrip().startswith(("if auto_", "if self.auto_y_ticks"))
        ):
            start -= 1
        blocks.append(textwrap.dedent("\n".join(source[start : index + 1])))
    assert len(blocks) == 7
    for block in blocks:
        for automatic in (False, True):
            fig = app.Figure()
            axis = fig.subplots()
            axis.xaxis.set_minor_locator(ticker.MultipleLocator(0.3))
            namespace = dict(
                ax=axis,
                ax_two=axis,
                axis=axis,
                auto_y_ticks=automatic,
                auto_flag=automatic,
                ymaj_tick=5.0,
                ymin_tick=1.3,
                major_tick=5.0,
                minor_tick=1.3,
                AutoLocator=ticker.AutoLocator,
                AutoMinorLocator=ticker.AutoMinorLocator,
                MultipleLocator=ticker.MultipleLocator,
                self=SimpleNamespace(
                    auto_y_ticks=SimpleNamespace(get=lambda: automatic),
                    ymaj_tick=SimpleNamespace(get=lambda: 5.0),
                    ymin_tick=SimpleNamespace(get=lambda: 1.3),
                ),
            )
            try:
                exec(compile(block, "<production tick block>", "exec"), namespace)
                assert isinstance(
                    axis.xaxis.get_minor_locator(), ticker.MultipleLocator
                )
                assert axis.xaxis.get_minor_locator().tick_values(0, 1)[
                    1
                ] == pytest.approx(0)
                if automatic:
                    assert isinstance(
                        axis.yaxis.get_minor_locator(), ticker.AutoMinorLocator
                    )
                else:
                    locator = axis.yaxis.get_minor_locator()
                    assert isinstance(locator, ticker.MultipleLocator)
                    assert locator.tick_values(0, 5)[2] == pytest.approx(1.3)
            finally:
                app.plt.close(fig)
