"""Verify batch isolation using production methods and temporary profiles."""

import copy
import json
from types import SimpleNamespace

import pytest

pytest_plugins = ("test_reaction_endpoint_calibration",)


@pytest.fixture
def batch_app(app, tmp_path, monkeypatch):
    """Return a headless batch harness using real persistence and temporary files.

    Takes pytest fixtures, isolates settings and dialogs, and returns a plain
    object with production methods. Writes only temporary profile files; failures
    propagate into the calling test.
    """
    monkeypatch.setattr(app, "settings", {})
    errors = []
    monkeypatch.setattr(
        app.messagebox, "showerror", lambda *args, **kwargs: errors.append(args)
    )
    monkeypatch.setattr(app.messagebox, "showinfo", lambda *args, **kwargs: None)

    class Harness:
        """Exercise batch state transitions without constructing the full GUI."""

        def __init__(self):
            """Initialize a temporary profile and an independent workspace dict."""
            self.path = tmp_path / "job.json"
            self.file_path = "workbook.xlsx"
            self.workspace = {
                "dataset_path": self.file_path,
                "selected_sheet": "Sheet A",
                "column_assignments": {"x": "Time"},
                "plot_settings": {"title": "First"},
                "cycle_markers": {"peaks": [1, 5]},
            }
            self.errors = errors

        def _resolve_current_workspace_profile(self, **kwargs):
            """Return this harness's job name and temporary profile path."""
            return "Job", self.path

        def _read_profile_document_silent(self, path):
            """Read temporary JSON and return document/error without dialogs."""
            try:
                return json.loads(path.read_text(encoding="utf-8")), None
            except Exception as exc:
                return None, exc

        def _serialize_workspace_state(self, include_dataset_path):
            """Copy synthetic workspace state so batch mutations remain isolated."""
            return copy.deepcopy(self.workspace)

        def _restore_workspace_from_profile(self, document):
            """Install a supplied workspace, or reject a deliberately invalid one."""
            if document["payload"].get("fail"):
                return False
            self.workspace = copy.deepcopy(document["payload"])
            self.file_path = self.workspace.get("dataset_path", "")
            return True

        def _profile_timestamp(self):
            """Return a deterministic timestamp for persisted audit fields."""
            return "2026-11-04T12:00:00Z"

        def _batch_refresh(self):
            """Suppress optional widgets; preserve production persistence behavior."""

        def _start_profile_load_splash(self, name):
            """Suppress splash creation for the supplied batch display name."""

        def _maybe_finish_profile_load_splash(self, **kwargs):
            """Suppress splash completion while retaining transition ordering."""

        def _finish_profile_load_splash(self, **kwargs):
            """Suppress splash error display; errors remain in the dialog collector."""

        def _sanitize_value_for_settings(self, value):
            """Return an independent JSON-safe fixture result for persistence."""
            return copy.deepcopy(value)

        def _profile_path(self, name):
            """Resolve the test job name without touching application directories."""
            return self.path

    for name in (
        "_batch_document",
        "_build_profile_document",
        "_write_profile_document",
        "_batch_save",
        "_batch_activate",
        "_batch_new",
        "_persist_latest_analysis_result_to_current_profile",
    ):
        setattr(Harness, name, getattr(app.UnifiedApp, name))
    harness = Harness()
    harness.path.write_text(
        json.dumps({"payload": harness.workspace}), encoding="utf-8"
    )
    return harness


def test_switch_roundtrip_and_restart(batch_app):
    """Save two distinct workspaces and prove repeat switching survives disk reload."""
    h = batch_app
    doc = h._batch_save()
    first = copy.deepcopy(doc["payload"])
    second = {
        "dataset_path": "second.xlsx",
        "selected_sheet": "Sheet B",
        "column_assignments": {"x": "Elapsed"},
        "plot_settings": {"title": "Second"},
        "cycle_markers": {"peaks": [8]},
        "analysis_last_result": {"analysis_result": {"cycles": 2}},
    }
    doc["batches"]["Second"] = {"payload": second, "analysis_runs": []}
    assert h._batch_activate(doc, "Second")
    h.workspace["plot_settings"]["title"] = "Changed second"
    doc = h._batch_save()
    assert h._batch_activate(doc, "Batch 1")
    assert h.workspace == first
    doc, error = h._read_profile_document_silent(h.path)
    assert error is None
    assert doc["active_batch"] == "Batch 1"
    assert (
        doc["batches"]["Second"]["payload"]["plot_settings"]["title"]
        == "Changed second"
    )
    assert h._batch_activate(doc, "Second")
    assert h.workspace["analysis_last_result"]["analysis_result"]["cycles"] == 2


def test_new_batch_is_clean(batch_app, app, monkeypatch):
    """Prove new batches inherit plot setup but exclude data, markers and results."""
    h = batch_app
    monkeypatch.setattr(app.simpledialog, "askstring", lambda *args, **kwargs: "New")
    h._batch_new()
    doc = json.loads(h.path.read_text(encoding="utf-8"))
    assert doc["active_batch"] == "New"
    assert doc["payload"]["dataset_required"] is False
    assert "dataset_path" not in doc["payload"]
    assert "cycle_markers" not in doc["payload"]
    assert "column_assignments" not in doc["payload"]
    assert doc["payload"]["plot_settings"]["title"] == "First"
    assert doc["batches"]["Batch 1"]["payload"]["dataset_path"] == "workbook.xlsx"


def test_analysis_runs_stay_with_batch(batch_app):
    """Archive distinct results per active batch and suppress writes during restore."""
    h = batch_app
    h._batch_save()
    for value in (1, 1, 2):
        h._persist_latest_analysis_result_to_current_profile(
            {"analysis_result": {"value": value}}
        )
    doc = json.loads(h.path.read_text(encoding="utf-8"))
    assert len(doc["batches"]["Batch 1"]["analysis_runs"]) == 2
    h._batch_transition = True
    h._persist_latest_analysis_result_to_current_profile(
        {"analysis_result": {"value": 99}}
    )
    assert json.loads(h.path.read_text(encoding="utf-8")) == doc


def test_failed_restore_and_busy_work_preserve_outgoing(batch_app):
    """Reject invalid targets and unfinished tasks without losing the saved batch."""
    h = batch_app
    doc = h._batch_save()
    before = h.path.read_bytes()
    doc["batches"]["Broken"] = {"payload": {"fail": True}}
    assert not h._batch_activate(doc, "Broken")
    assert h.path.read_bytes() == before
    assert h.workspace["selected_sheet"] == "Sheet A"
    h._task_runner = SimpleNamespace(
        _latest_future={"analysis": SimpleNamespace(done=lambda: False)}
    )
    assert h._batch_save() is None
    assert h.path.read_bytes() == before


def test_atomic_write_failure_preserves_profile(batch_app):
    """Reject unserializable state without truncating the previous profile file."""
    h = batch_app
    before = h.path.read_bytes()
    assert not h._write_profile_document(
        h.path, {"payload": {"bad": object()}}, show_errors=False
    )
    assert h.path.read_bytes() == before
    assert not h.path.with_suffix(".json.writing").exists()


def test_compare_loads_requested_inactive_batch(batch_app, app, monkeypatch, tmp_path):
    """Route a qualified comparison selection to its saved inactive batch state.

    Uses temporary source references and stubs only workbook decoding; production
    comparison selection and document loading run unchanged. Returns None.
    """
    h = batch_app
    doc = h._batch_save()
    workbook = tmp_path / "second.xlsx"
    workbook.touch()
    second = {
        "dataset_path": str(workbook),
        "selected_sheet": "Inactive",
        "plot_settings": {"title": "Batch B"},
    }
    doc["batches"]["B"] = {"payload": second, "analysis_runs": []}
    assert h._write_profile_document(h.path, doc)
    monkeypatch.setitem(
        app.settings, "compare_batch_references", {"Job / B": ["Job", "B"]}
    )
    h._read_profile_document = lambda path: h._read_profile_document_silent(path)[0]
    h._deserialize_workspace_state = lambda payload: copy.deepcopy(payload)
    h._compare_build_profile_bundle_from_state = lambda **kwargs: kwargs
    result = app.UnifiedApp._compare_load_profile_bundle_for_side(
        h, "A", "Job / B", prompt_relink=False
    )
    assert result["status"] == "loaded"
    assert result["bundle"]["state"] == second
    assert result["bundle"]["profile_name"] == "Job / B"
    assert json.loads(h.path.read_text(encoding="utf-8"))["active_batch"] == "Batch 1"


def test_compare_marker_save_targets_inactive_batch(batch_app, app, monkeypatch):
    """Save comparison marker edits to the requested batch without touching its peer.

    Uses production marker normalization and temporary JSON. Returns None; raises
    on wrong-batch writes, protecting active workspace state during comparison.
    """
    h = batch_app
    doc = h._batch_save()
    doc["batches"]["B"] = {
        "payload": copy.deepcopy(doc["payload"]),
        "analysis_runs": [],
    }
    assert h._write_profile_document(h.path, doc)
    outgoing = copy.deepcopy(doc["payload"])
    monkeypatch.setitem(
        app.settings, "compare_batch_references", {"Job / B": ["Job", "B"]}
    )
    h._read_profile_document = lambda path: h._read_profile_document_silent(path)[0]
    marker = {
        "add_peaks": [8],
        "add_troughs": [12],
        "rm_peaks": [],
        "rm_troughs": [],
        "auto_detect_enabled": False,
    }
    assert app.UnifiedApp._compare_save_marker_payload_to_profile(h, "Job / B", marker)
    saved = json.loads(h.path.read_text(encoding="utf-8"))
    assert saved["payload"] == outgoing
    assert saved["batches"]["B"]["payload"]["cycle_markers"]["add_peaks"] == [8]


def test_analysis_input_restore_updates_bound_controls(batch_app, app, monkeypatch):
    """Restore batch chemistry controls without orphaning persistent containers.

    Uses scalar variable substitutes and the real restore helper. Asserts model,
    anchor and cache routing; no chemistry computation or UI files are changed.
    """
    h = batch_app
    original = {"water_mass_g": "100", "old_anchor": "stale"}
    monkeypatch.setitem(app.settings, "solubility_inputs", original)
    values = {}
    variable = SimpleNamespace(set=lambda value: values.update(water=value))
    h._batch_input_bindings = [
        (variable, ("solubility_inputs", "water_mass_g"), "", str)
    ]
    h._solubility_vars = {"water_mass_g": variable}
    models = []
    h._sync_workflow_model_state = lambda workflow, **kwargs: models.append(
        (workflow, kwargs)
    )
    restored = []
    h._analysis_anchor_editor_restore_rows = lambda: restored.append(True)
    app.UnifiedApp._batch_apply_analysis_state(
        h,
        {
            "solubility_inputs": {"water_mass_g": "2500"},
            "solubility_model_key": "naoh_co2_pitzer_hmw",
        },
    )
    assert app.settings["solubility_inputs"] is original
    assert original == {"water_mass_g": "2500"}
    assert values["water"] == "2500"
    assert all(entry[1]["spec_key"] == "naoh_co2_pitzer_hmw" for entry in models)
    assert len(models) == 3 and restored == [True]
    assert h._sol_last_form_data is None


def test_existing_profile_analysis_regressions(app):
    """Run the existing Analysis profile persistence check unchanged.

    Uses the isolated application fixture and its established headless harnesses.
    Returns None; regression assertions propagate to expose compatibility breaks.
    """
    app._regression_test_analysis_result_persists_to_current_profile()


def test_batch_controls_build_with_real_tk(batch_app, app):
    """Build real batch selectors and actions against a temporary profile.

    Uses a withdrawn Tk root, then destroys it in all cases. Returns None;
    widget-construction and callback-wiring errors propagate to the test.
    """
    h = batch_app
    h._batch_save()
    root = app.tk.Tk()
    root.withdraw()
    try:
        for name in (
            "_batch_controls",
            "_batch_refresh",
            "_batch_document",
            "_batch_switch",
            "_batch_new",
            "_batch_rename",
            "_batch_save",
            "_batch_compare",
            "_batch_runs",
        ):
            setattr(root, name, getattr(app.UnifiedApp, name).__get__(root))
        root._resolve_current_workspace_profile = h._resolve_current_workspace_profile
        root._read_profile_document_silent = h._read_profile_document_silent
        frame = app.ttk.Frame(root)
        frame.pack()
        root._batch_controls(frame)
        root.update_idletasks()
        assert root._batch_name_var.get() == "Batch 1"
        assert tuple(root._batch_combo["values"]) == ("Batch 1",)
    finally:
        root.destroy()


def test_planning_output_persists_and_restores(batch_app, app):
    """Round-trip accepted Planning output through disk and production restore.

    Uses isolated fixtures; verifies batch ownership, cached output rendering,
    and typed solver reconstruction without invoking chemistry. Temporary JSON
    writes are confined to the fixture directory; assertions propagate failures.
    """
    h = batch_app
    h._batch_save()
    document = json.loads(h.path.read_text(encoding="utf-8"))
    document["batches"]["Other"] = {"payload": {"untouched": True}}
    h.path.write_text(json.dumps(document), encoding="utf-8")
    h._settings_dict = lambda: {}
    h._sanitize_value_for_settings = (
        app.UnifiedApp._sanitize_value_for_settings.__get__(h)
    )
    h._resolve_workflow_model_keys = lambda workflow: ("ideal", "ideal", True)
    h._workflow_model_setting_keys = lambda workflow: (
        f"sol_{workflow.lower()}_spec_model_key",
        f"sol_{workflow.lower()}_ph_model_key",
        f"sol_{workflow.lower()}_use_same_model",
    )
    h._sol_cycle_payloads = {"Planning": {"carbonate_forecast": {"status": "ready"}}}
    h._sol_cycle_results_map = {"Planning": {"rows": [[1, 2.5]]}}
    params = app.SolubilityInputs(
        mass_na_hco3_g=0.0, water_mass_g=2500.0, temperature_c=42.0
    )
    h._live_planning_form = {
        "workflow_key": "Planning",
        "water_mass_g": 2500,
        "params": params,
    }
    app.UnifiedApp._persist_planning_workspace(h)
    document = json.loads(h.path.read_text(encoding="utf-8"))
    assert document["batches"]["Other"]["payload"] == {"untouched": True}
    state = document["batches"]["Batch 1"]["payload"]["batch_analysis_state"]
    assert state["planning_workspace"]["results"] == {"rows": [[1, 2.5]]}
    assert state["planning_workspace"]["form"]["params"]["temperature_c"] == 42.0
    assert h._live_planning_form["params"] is params
    h._sol_cycle_payloads = {}
    h._sol_cycle_results_map = {}
    h._current_solubility_workflow = lambda: "Planning"
    h._prepare_solver_inputs = app.UnifiedApp._prepare_solver_inputs.__get__(h)
    rendered = []
    h._update_cycle_solubility_widgets = lambda result, **kw: rendered.append(result)
    app.UnifiedApp._batch_apply_analysis_state(h, state)
    assert h._sol_cycle_results == {"rows": [[1, 2.5]]}
    assert isinstance(h._live_planning_solver_inputs, app.SolubilitySolverInputs)
    assert h._live_planning_solver_inputs.params == params
    assert h._planning_latest_forecast == {"status": "ready"}
    assert rendered == [h._sol_cycle_results]
    h._batch_transition = True
    before = h.path.read_bytes()
    app.UnifiedApp._persist_planning_workspace(h)
    assert h.path.read_bytes() == before
