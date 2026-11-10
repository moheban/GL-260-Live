"""Guard optimized rebuilds and stable autosave status during background loading."""

import ast
import os
import shutil
import sys
import textwrap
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
