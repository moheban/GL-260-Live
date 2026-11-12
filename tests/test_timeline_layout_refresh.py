"""Check timeline centering, preview spacing, and live wizard refresh routing."""

import textwrap
from pathlib import Path
from types import SimpleNamespace

import pytest

pytest_plugins = ("test_reaction_endpoint_calibration",)


def timeline(app, size, *, preview=False):
    """Build a transient timeline with fixed bottom and draggable top legends.

    app supplies Matplotlib, size is inches, preview enables compact spacing.
    Returns the Figure and bottom legend; mutates local artists only. Renderer
    failures propagate so assertions cannot silently skip invalid geometry.
    """
    fig = app.Figure(figsize=size)
    app.FigureCanvasAgg(fig)
    top, bottom = fig.subplots(2)
    fig.subplots_adjust(left=0.08, right=0.88, bottom=0.32)
    fig._gl260_plot_id = "fig_cycle_timeline"
    fig._gl260_timeline_preview_layout = preview
    top._gl260_axis_role = "primary"
    bottom._gl260_axis_role = "right"
    top.plot([1, 2], [70, 60], label="Species")
    upper = top.legend(loc=(0.3, 0.4))
    upper._cycle_timeline_legend_role = "top"
    bottom.set_xlabel("Cycle")
    bottom.plot([1, 2], [16, 12], label="Equilibrium pH")
    bottom.plot([1, 2], [15, 11], label="Reference pH")
    lower = bottom.legend(ncol=2, loc="upper center", borderaxespad=0)
    lower._cycle_timeline_legend_role = "bottom"
    lower._cycle_timeline_bottom_center_below_xlabel = True
    app.UnifiedApp._position_cycle_timeline_centered_bottom_legend(
        None,
        fig=fig,
        host_axis=bottom,
        legend=lower,
    )
    return fig, lower


def test_fixed_transfer_centers_at_destination_size(app):
    """Copy legends repeatedly between unequal display/preview figures.

    app is isolated; returns None and mutates local figures. Verifies actual
    transfer geometry, fixed drag policy and preserved ordinary top placement.
    """
    display, lower = timeline(app, (17, 8))
    preview, _ = timeline(app, (11, 8.5), preview=True)
    for source, target in ((preview, display), (display, preview), (preview, display)):
        app.UnifiedApp._transfer_plot_legend_positions(None, source, target)
        target.canvas.draw()
        legend = target.axes[1].get_legend()
        bbox = legend.get_window_extent(target.canvas.get_renderer())
        axes_bbox = target.axes[1].get_window_extent()
        assert (bbox.x0 + bbox.x1) / 2 == pytest.approx(
            (axes_bbox.x0 + axes_bbox.x1) / 2,
            abs=0.5,
        )
        assert legend._loc == 9
        assert not legend.get_draggable()
    assert display.axes[0].get_legend()._loc == pytest.approx((0.3, 0.4))
    assert lower is display.axes[1].get_legend()


def test_preview_compaction_honors_wizard_policy(app):
    """Apply real health policy to an export-profile-sized preview lower band.

    Uses an isolated Agg Figure; returns None and verifies measured spacing in
    points. No saved margins change; actual layout errors raise assertions.
    """
    fig, legend = timeline(app, (11, 8.5))
    host = SimpleNamespace(
        _sol_cycle_spec_fig=None,
        _build_cycle_timeline_export_figure=lambda *a, **kw: fig,
        _apply_gl260_legend_sizing=lambda *a, **kw: None,
        _get_cycle_plot_prefs=lambda: {"bottom_legend_center_below_xlabel": True},
    )
    for name in (
        "_reposition_cycle_timeline_centered_bottom_legends",
        "_position_cycle_timeline_centered_bottom_legend",
    ):
        setattr(host, name, getattr(app.UnifiedApp, name).__get__(host))
    assert (
        app.UnifiedApp._build_cycle_timeline_presentation_figure(host, "Analysis")
        is fig
    )
    assert fig._gl260_timeline_preview_layout
    result = app.layout_health_autofix(
        fig,
        "fig_cycle_timeline",
        "export",
        {
            "layout_health_min_gap_pts": 18,
            "layout_health_max_gap_pts": 22,
            "layout_health_max_bottom_whitespace_pts": 12,
            "layout_health_max_passes": 4,
        },
    )
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    bbox = app._layout_health_bbox_in_fig(fig, legend, renderer)
    xlabel = app._layout_health_bbox_in_fig(fig, fig.axes[1].xaxis.label, renderer)
    height_pts = fig.get_size_inches()[1] * 72
    assert 0 <= bbox.y0 * height_pts <= 12.25
    assert (xlabel.y0 - bbox.y1) * height_pts == pytest.approx(18, abs=0.5)
    assert legend._loc == 9
    assert result["fixed_bottom_legend"]["gap_pts"] == pytest.approx(18, abs=0.5)
    assert "timeline_bottom_whitespace_high" not in result["issues"]


def test_wizard_check_retargets_visible_preview(app, monkeypatch):
    """Run the actual wizard check after a preview Figure/Canvas replacement.

    Fixtures isolate health mutation; returns None and asserts the current
    preview is checked/redrawn while its predecessor remains untouched.
    """
    old, _ = timeline(app, (11, 8.5), preview=True)
    live, _ = timeline(app, (11, 8.5), preview=True)
    checked, drawn, tracking = [], [], []
    host = SimpleNamespace(
        _cycle_timeline_preview_fig=live,
        _cycle_timeline_preview_canvas=live.canvas,
        _layout_health_wizard_policy_from_values=lambda *a, **kw: {},
        _register_cycle_timeline_preview_legend_tracking=lambda *a,
        **kw: tracking.append("preview"),
        _register_cycle_timeline_generated_tab_legend_tracking=lambda *a,
        **kw: tracking.append("tab"),
    )
    target = dict(
        fig=old,
        canvas=old.canvas,
        plot_id="fig_cycle_timeline",
        mode="export",
        source="cycle_timeline_preview",
    )

    def fix(fig, *args):
        """Record the checked figure and apply visible local geometry; no writes."""
        checked.append(fig)
        fig.subplots_adjust(left=0.15)
        return dict(applied=True, issues=[], passes=1)

    monkeypatch.setattr(app, "layout_health_autofix", fix)
    monkeypatch.setattr(live.canvas, "draw_idle", lambda: drawn.append(live))
    monkeypatch.setattr(old.canvas, "draw_idle", lambda: drawn.append(old))
    app.UnifiedApp._run_layout_health_wizard_check(host, [target], {})
    assert checked == drawn == [live]
    assert tracking == ["preview"]
    assert target["fig"] is live and target["canvas"] is live.canvas
    assert live.subplotpars.left == 0.15 and old.subplotpars.left == 0.08


@pytest.mark.parametrize("action", ["_apply_to_settings", "_autofix_now"])
def test_wizard_action_redraws_rebuilt_preview(app, action):
    """Execute production wizard callbacks with a real replacement preview.

    app supplies production methods; action selects the actual nested callback.
    Returns None, simulates only persistence/rebuild boundaries, and checks that
    repeated actions target the visible replacement, not a destroyed canvas.
    """
    old, _ = timeline(app, (11, 8.5), preview=True)
    live, _ = timeline(app, (11, 8.5), preview=True)
    targets = [
        dict(
            fig=old,
            canvas=old.canvas,
            plot_id="fig_cycle_timeline",
            mode="export",
            source="cycle_timeline_preview",
        )
    ]
    checks = []
    host = SimpleNamespace(
        _cycle_timeline_preview_fig=old, _cycle_timeline_preview_canvas=old.canvas
    )
    var = SimpleNamespace(get=lambda: False, set=lambda value: None)

    def check(current_targets, policy):
        """Retarget as the production check does, then draw and record live figures."""
        app.UnifiedApp._retarget_layout_health_wizard_previews(host, current_targets)
        checks.append(current_targets[0]["fig"])
        current_targets[0]["canvas"].draw_idle()
        return ["checked"], 1, False

    def rebuild(**kwargs):
        """Simulate policy persistence replacing the preview; return changed=True."""
        host._cycle_timeline_preview_fig = live
        host._cycle_timeline_preview_canvas = live.canvas
        return True

    host._run_layout_health_wizard_check = check
    source = Path(app.__file__).read_text(encoding="utf-8-sig")
    start = source.index(
        "        def " + action + "(",
        source.index("    def _open_layout_health_wizard("),
    )
    end = source.index("        def ", start + 15)
    callback = textwrap.dedent(source[start:end])
    ns = dict(
        self=host,
        UnifiedApp=app.UnifiedApp,
        targets=targets,
        _current_policy_values=lambda: {},
        _apply_combined_suggestions_from_wizard=lambda **kw: False,
        _apply_timeline_suggestions_from_wizard=rebuild,
        _persist_policy_values=lambda policy: None,
        _run_preview=lambda: check(targets, {}),
        _set_details=lambda lines: None,
        status_var=var,
        make_tweaks_var=var,
        autofix_var=var,
        xaxis_var=var,
    )
    exec(compile(callback, str(app.__file__), "exec"), ns)
    ns[action]()
    assert checks[-1] is live
    assert targets[0]["fig"] is live
    checks.clear()
    ns[action]()
    assert checks and all(fig is live for fig in checks)
