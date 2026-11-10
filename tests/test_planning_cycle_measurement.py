"""Verify the Planning measurement action is available before or after guard."""

from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from test_startup_release_restore import load_function


@pytest.mark.parametrize("cycle_count", [1, 3])
@pytest.mark.parametrize("choose_ph", [True, False])
def test_measurement_action_accepts_any_completed_cycle(cycle_count, choose_ph):
    """Exercise pH and cumulative-mass dialogs for arbitrary completed cycles.

    Accepts cycle count and measurement type; invokes the production action with
    isolated UI stubs. Asserts the measurement interval and preserves payload and
    guidance when entry is cancelled. Returns None; assertion errors propagate.
    """
    dialogs = SimpleNamespace(
        askyesnocancel=Mock(return_value=choose_ph),
        showinfo=Mock(),
        showerror=Mock(),
    )
    entry = SimpleNamespace(askfloat=Mock(return_value=None))
    namespace = {
        "copy": SimpleNamespace(deepcopy=lambda value: dict(value)),
        "messagebox": dialogs,
        "simpledialog": entry,
    }
    action = load_function("_prompt_planning_guard_measurement", namespace, method=True)
    payload = {"cycle_transfer": [{} for _ in range(cycle_count)]}
    app = SimpleNamespace(
        _real_cycle_analysis_payload=payload,
        _live_planning_form={},
        _live_planning_solver_inputs=object(),
        _planning_guard_continuation="existing guidance",
    )
    action(app)
    assert f"cycle {cycle_count}" in dialogs.askyesnocancel.call_args.args[0]
    prompt = entry.askfloat.call_args.args[1]
    assert (
        f"after cycle {cycle_count}" if choose_ph else f"all {cycle_count} completed"
    ) in prompt
    assert app._real_cycle_analysis_payload is payload
    assert app._planning_guard_continuation == "existing guidance"
    dialogs.showinfo.assert_not_called()
    dialogs.showerror.assert_not_called()
