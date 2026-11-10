"""Guard optimized rebuilds and stable autosave status during background loading."""

import ast
import os
import shutil
import sys
import textwrap
import threading
import tkinter as tk
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest


def load_function(name, namespace, *, method=False):
    """Compile one production function without importing Tk or changing settings.

    Accepts its name, globals and method flag; returns the callable. Reads source
    only; syntax or lookup failures propagate to expose invalid extraction.
    """
    source = Path("GL-260 Data Analysis and Plotter.py").read_text(encoding="utf-8-sig")
    prefix = "\n    def " if method else "\ndef "
    start = source.index(prefix + name + "(") + 1
    end = source.index(prefix, start)
    code = "from __future__ import annotations\n" + textwrap.dedent(source[start:end])
    exec(compile(code, "<startup-production>", "exec"), namespace)
    return namespace[name]


def test_loading_paint_bounds_window_events():
    """Check a perpetual window queue cannot strand the paint caller.

    Takes no inputs; runs the production helper with widget stubs and asserts
    its event cap, timer exclusion and guard cleanup, including Tk failure.
    Mutates only stubs; returns None and raises assertions on regressions.
    """
    paint = load_function(
        "_paint_loading_feedback", {"tk": tk, "threading": threading}, method=True
    )
    app = SimpleNamespace()
    widget = Mock()
    widget.tk.dooneevent.return_value = 1
    paint(app, widget)
    assert widget.tk.dooneevent.call_count == 32
    flags = widget.tk.dooneevent.call_args.args[0]
    assert flags == tk._tkinter.WINDOW_EVENTS | tk._tkinter.DONT_WAIT
    widget.update.assert_not_called()
    assert app._loading_feedback_paint_active is False
    widget.tk.dooneevent.side_effect = tk.TclError("destroyed")
    paint(app, widget)
    assert app._loading_feedback_paint_active is False


def test_loading_paint_preserves_real_tk_timer_queue():
    """Prove painting returns before recurring timers using a hidden Tk root.

    Takes no inputs; queues a finite self-renewing timer and paints through the
    production helper. Asserts timers stay queued until the main event pump.
    Creates/destroys a hidden root; returns None, propagating Tk/assertion errors.
    """
    paint = load_function(
        "_paint_loading_feedback", {"tk": tk, "threading": threading}, method=True
    )
    root = tk.Tk()
    root.withdraw()
    ticks = []

    def tick():
        """Append a tick and renew up to 100 timers to expose nested dispatch.

        Takes no inputs and returns None; mutates ticks and schedules Tk work.
        Scheduling errors propagate to Tk's callback error handler.
        """
        ticks.append(1)
        if len(ticks) < 100:
            root.after(0, tick)

    try:
        root.after(0, tick)
        paint(SimpleNamespace(), root)
        assert not ticks, "Painting must not dispatch restore/workflow timers."
        root.update()
        assert len(ticks) == 100
    finally:
        root.destroy()


@pytest.mark.parametrize("target", [None, "x86_64-pc-windows-gnu"])
def test_rebuild_installs_optimized_extension(target):
    """Capture the real build command for default/GNU targets without building.

    Takes a target token; asserts release optimization and active interpreter
    routing. Uses isolated tool stubs, returns None and raises on regression.
    """
    runner = Mock(return_value=(True, "built"))
    namespace = {
        "MSVC_TOOLCHAIN": "stable-x86_64-pc-windows-msvc",
        "os": os,
        "sys": sys,
        "shutil": shutil,
        "_build_maturin_subprocess_env": lambda **kwargs: {
            "CARGO": "cargo",
            "RUSTC": "rustc",
        },
        "_resolve_active_interpreter_pip_path": lambda: None,
        "_run_command_for_status": runner,
    }
    build = load_function("_run_maturin_develop_build", namespace)
    assert build("rust_ext/Cargo.toml", cwd=".", target_triple=target)[0]
    command = runner.call_args.args[0]
    assert command[:5] == [sys.executable, "-m", "maturin", "develop", "--release"]
    assert command[command.index("--manifest-path") + 1] == "rust_ext/Cargo.toml"
    if target:
        assert command[command.index("--target") + 1] == target


@pytest.mark.parametrize("autosave_timer", [None, "after-autosave"])
def test_startup_poll_preserves_autosave_message(autosave_timer):
    """Exercise the readiness poll while restore work is pending.

    Takes the autosave timer owner; asserts stable source-specific text and a
    rescheduled poll without premature completion. Uses only in-memory UI stubs.
    """
    poll = load_function(
        "_poll_startup_loading_completion", {"settings": {}}, method=True
    )
    progress = Mock()
    app = SimpleNamespace(
        _startup_loading_overlay=SimpleNamespace(winfo_exists=lambda: True),
        _startup_restore_state="running",
        _startup_ui_built=True,
        _startup_autosave_completion_after_id=autosave_timer,
        _cleanup_stale_startup_loading_overlays=Mock(),
        _raise_startup_loading_overlay=Mock(),
        _startup_interactive_first_enabled=lambda: False,
        _normalize_startup_loading_splash_text=lambda text, **kwargs: text,
        _update_startup_loading_splash_progress=progress,
        _poll_startup_loading_completion=Mock(),
        after=Mock(return_value="after-poll"),
    )
    poll(app)
    assert progress.call_args.kwargs["message"] == (
        "Applying autosave workspace..."
        if autosave_timer
        else "Restoring previous session..."
    )
    assert app._startup_restore_state == "running"
    app.after.assert_called_once_with(140, app._poll_startup_loading_completion)


@pytest.mark.parametrize(
    "filename", ["scripts/install_gl260.py", "scripts/validate_rust_backend.py"]
)
def test_other_install_commands_keep_release_optimization(filename):
    """Check installer/validator command lists without provisioning the machine.

    Takes a source path and returns None; parses its build commands and asserts
    release flags, preventing another entry point from reinstalling slow kernels.
    """
    tree = ast.parse(Path(filename).read_text(encoding="utf-8"))
    commands = []
    for node in ast.walk(tree):
        if isinstance(node, ast.List):
            literals = [
                child.value for child in node.elts if isinstance(child, ast.Constant)
            ]
            if "maturin" in literals and "develop" in literals:
                commands.append(literals)
    assert commands
    assert all("--release" in command for command in commands)


@pytest.mark.parametrize("tab_count", [1, 3])
def test_startup_warmup_finishes_after_slow_final_tab(tab_count):
    """Prove budget yields consume tabs once and complete even after a slow tab.

    Takes a visible-tab count; executes the production method with a clock that
    exceeds each chunk budget. Asserts completion, Data selection and no queued
    continuation. Mutates only UI stubs; assertion failures expose regressions.
    """
    ticks = iter(range(100))
    warmup = load_function(
        "_run_startup_tab_warmup_under_splash",
        {
            "settings": {},
            "time": SimpleNamespace(monotonic=lambda: next(ticks)),
            "STARTUP_BACKGROUND_WARMUP_BUDGET_DEFAULT_MS": 150,
        },
        method=True,
    )
    tabs = [Mock() for _ in range(tab_count)]
    callbacks = []
    app = SimpleNamespace(
        nb=Mock(),
        tab_data=tabs[0],
        _startup_tab_warmup_done=False,
        _startup_visible_tab_widgets=Mock(return_value=tabs),
        _raise_startup_loading_overlay=Mock(),
        _startup_background_warmup_budget_ms=lambda: 150,
        update_idletasks=Mock(),
        after=lambda delay, callback: callbacks.append(callback),
    )
    app._run_startup_tab_warmup_under_splash = lambda **kwargs: warmup(app, **kwargs)
    warmup(app, allow_when_disabled=True)
    # Bound the drain so the original infinite rescheduling fails deterministically.
    for _ in range(tab_count):
        if not callbacks:
            break
        callbacks.pop(0)()
    assert app._startup_tab_warmup_done
    assert not callbacks
    assert not app._startup_pending_warmup_tabs
    app._startup_visible_tab_widgets.assert_called_once()
    assert [call.args[0] for call in app.nb.select.call_args_list if call.args] == [
        *tabs,
        tabs[0],
    ]


@pytest.mark.parametrize("optional", ["reaction_dashboard", "solubility_new"])
def test_startup_readiness_respects_hidden_optional_tab(optional):
    """Check hidden-tab readiness and cache invalidation through real methods.

    Takes an optional tab key; changes its visibility and attachment in UI stubs.
    Asserts hidden tabs permit readiness, visible missing tabs block, and newly
    attached tabs recover after a forced probe. Returns None; assertions propagate.
    """
    namespace = {
        "time": SimpleNamespace(monotonic=lambda: 1.0),
        "Mapping": dict,
        "STARTUP_REQUIRED_TAB_KEYS": ("data", optional),
        "STARTUP_INTERACTIVE_TAB_KEYS": ("data",),
        "STARTUP_HEAVY_CHECK_THROTTLE_MS": 280,
    }
    methods = {}
    for name in (
        "_startup_visible_tabs_ready_for_interaction",
        "_startup_visible_tabs_ready_for_interaction_cached",
        "_set_startup_tab_readiness_failure",
        "_tab_is_visible",
    ):
        methods[name] = load_function(name, namespace, method=True)
    data = Mock()
    data.__str__ = Mock(return_value="data")
    extra = Mock()
    extra.__str__ = Mock(return_value=optional)
    app = SimpleNamespace(
        _startup_ui_built=True,
        _reaction_dashboard_tab_visible=False,
        _solubility_new_tab_visible=False,
        _startup_readiness_signature_cache={},
        nb=Mock(),
        _tab_frame_for_key=lambda key: data if key == "data" else extra,
        _tab_label_for_key=lambda key: key,
        update_idletasks=Mock(),
    )
    for name, method in methods.items():
        setattr(app, name, method.__get__(app))
    app.nb.tabs.return_value = ("data",)
    ready = app._startup_visible_tabs_ready_for_interaction_cached
    assert ready(include_heavy_checks=False)
    assert ready(include_heavy_checks=True)
    setattr(app, f"_{optional}_tab_visible", True)
    assert not ready(include_heavy_checks=True)
    assert app._startup_tab_readiness_reason == f"{optional} tab not attached"
    setattr(app, f"_{optional}_tab_visible", False)
    assert ready(include_heavy_checks=True)
    setattr(app, f"_{optional}_tab_visible", True)
    app.nb.tabs.return_value = ("data", optional)
    # Heavy widget validation is independent of the optional attachment policy.
    assert ready(include_heavy_checks=False, force_heavy_check=True)
    setattr(app, f"_{optional}_tab_visible", False)
    poll = load_function("_poll_startup_loading_completion", namespace, method=True)
    app._startup_loading_overlay = Mock()
    app._startup_restore_state = "success"
    app._startup_restore_post_refresh_done = True
    app._startup_rust_preflight_completed = True
    app._startup_interactive_first_enabled = lambda: True
    app._startup_tab_warmup_done = False
    app._run_startup_tab_warmup_under_splash = lambda **kwargs: setattr(
        app, "_startup_tab_warmup_done", True
    )
    for name in (
        "_cleanup_stale_startup_loading_overlays",
        "_raise_startup_loading_overlay",
        "_update_startup_loading_splash_progress",
        "_finalize_startup_to_data_tab",
        "_clear_startup_loading_splash",
    ):
        setattr(app, name, Mock())
    namespace["settings"] = {}
    poll(app)
    app._finalize_startup_to_data_tab.assert_called_once()
    app._startup_loading_overlay.after.assert_called_once_with(
        60, app._clear_startup_loading_splash
    )
