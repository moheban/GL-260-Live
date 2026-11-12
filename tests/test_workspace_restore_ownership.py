"""Check batch-owned completed Analysis and single-pass restore orchestration."""

import copy
import json
import textwrap
from collections.abc import Mapping
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

SOURCE = Path(__file__).resolve().parents[1] / "GL-260 Data Analysis and Plotter.py"
RESULT_KEY = "sol_analysis_last_result_v2"


@pytest.fixture
def host(tmp_path):
    """Load owning production methods into an isolated, file-backed batch host.

    Uses pytest's temporary directory and returns host/settings. Compiles only
    selected methods, avoiding startup/UI side effects; syntax errors propagate.
    """
    settings = {}
    production = type("Production", (), {})
    namespace = {
        "copy": copy,
        "Mapping": Mapping,
        "json": json,
        "settings": settings,
        "SOL_ANALYSIS_LAST_RESULT_SETTINGS_KEY": RESULT_KEY,
        "SOL_ANALYSIS_PROFILE_LAST_RESULT_PAYLOAD_KEY": "analysis_last_result",
        "SOL_WORKFLOW_COMPARISON_STATE_SETTINGS_KEY": "comparison",
        "UnifiedApp": production,
        "messagebox": Mock(),
        "tk": SimpleNamespace(END="end"),
    }
    source = SOURCE.read_text(encoding="utf-8-sig")
    for name in (
        "_batch_document",
        "_collect_analysis_workspace",
        "_persist_latest_analysis_result_to_current_profile",
        "_persist_latest_analysis_result_to_settings",
        "_apply_profile_analysis_last_result",
        "_cycle_state_for",
        "_analysis_saved_workspace_matches_current",
        "_restore_workspace_from_profile",
        "_set_multi_sheet_enabled",
        "_set_selected_sheets",
    ):
        start = source.index("\n    def " + name + "(") + 1
        end = source.index("\n    def ", start)
        code = "from __future__ import annotations\n" + textwrap.dedent(
            source[start:end]
        )
        exec(compile(code, str(SOURCE), "exec"), namespace)
        setattr(production, name, namespace[name])
    h = production()
    h.path = tmp_path / "profile.json"
    h._settings_dict = lambda: settings
    h._sanitize_value_for_settings = copy.deepcopy
    h._resolve_current_workspace_profile = lambda **kw: ("Job", h.path)
    h._profile_timestamp = lambda: "2026-11-12T12:00:00Z"
    h._schedule_save_settings = Mock()
    h._read_profile_document_silent = lambda path: (
        json.loads(path.read_text(encoding="utf-8")),
        None,
    )

    def write(path, document, **kwargs):
        """Write a supplied JSON document to the temporary path; return success.

        Keyword UI options are ignored; file/serialization failures propagate.
        """
        path.write_text(json.dumps(document), encoding="utf-8")
        return True

    h._write_profile_document = write
    h._sol_cycle_payloads = {"Analysis": {"cycle_transfer": [{"cycle_id": 1}]}}
    h._sol_cycle_results_map = {"Analysis": {"timeline": [{"ph": 11.2}]}}
    return h, settings


def test_completion_updates_active_batch_and_restart_keeps_result(host):
    """Round-trip completion into an active batch with a detached root payload.

    Uses temporary JSON, changes draft fingerprints, and verifies historical
    output and cycle payload survive restart without invoking chemistry. Returns
    None; writes only temporary files and raises on ownership/data loss.
    """
    h, settings = host
    document = {
        "active_batch": "B",
        "payload": {"old_root": True},
        "batches": {
            "A": {"payload": {"untouched": True}, "analysis_runs": []},
            "B": {"payload": {"draft": 1}, "analysis_runs": []},
        },
    }
    h.path.write_text(json.dumps(document), encoding="utf-8")
    envelope = {
        "context_fingerprint": json.dumps(
            {
                "dataset_path": "example.xlsx",
                "profile_name": "Job",
                "columns": {"x": "Time"},
            }
        ),
        "input_signature": "completed-run-inputs",
        "cycle_signature": "completed-run-cycles",
        "analysis_result": h._sol_cycle_results_map["Analysis"],
    }
    h._persist_latest_analysis_result_to_settings(
        envelope["analysis_result"],
        context_fingerprint=envelope["context_fingerprint"],
        input_signature=envelope["input_signature"],
        cycle_signature=envelope["cycle_signature"],
    )
    saved = json.loads(h.path.read_text(encoding="utf-8"))
    payload = saved["batches"]["B"]["payload"]
    assert saved["payload"] == payload
    assert payload["analysis_last_result"] == envelope
    assert payload["batch_analysis_state"][RESULT_KEY] == envelope
    assert saved["batches"]["A"] == document["batches"]["A"]
    h._sol_cycle_payloads = {}
    h._sol_cycle_results_map = {}
    h._analysis_saved_workspace = None
    h._restoring_analysis_workspace = payload["batch_analysis_state"][
        "analysis_workspace"
    ]
    h._apply_profile_analysis_last_result(payload["analysis_last_result"])
    h._analysis_workspace_context_fingerprint = lambda: json.dumps(
        {
            "dataset_path": "example.xlsx",
            "profile_name": "Job",
            "columns": {"x": "Edited draft"},
        }
    )
    h._current_solubility_workflow = lambda: "Analysis"
    h._restore_persisted_analysis_result_if_matching = Mock(
        side_effect=AssertionError("Completed batch result must not rerun/revalidate")
    )
    h._analysis_result_context_fingerprint = envelope["context_fingerprint"]
    restored = h._cycle_state_for("Analysis")
    assert restored["results"] == envelope["analysis_result"]
    assert restored["payload"] == {"cycle_transfer": [{"cycle_id": 1}]}
    assert settings[RESULT_KEY] == envelope
    h._sol_cycle_payloads["Analysis"] = {"cycle_transfer": [{"cycle_id": 2}]}
    assert h._collect_analysis_workspace()["payload"] == restored["payload"]
    # A cleared/pending runtime result retains the last accepted output.
    h._sol_cycle_results_map["Analysis"] = None
    assert h._cycle_state_for("Analysis")["results"] == envelope["analysis_result"]
    h._sol_cycle_results_map["Analysis"] = {"timeline": [{"ph": 10.8}]}
    newer = dict(envelope, analysis_result=h._sol_cycle_results_map["Analysis"])
    h._persist_latest_analysis_result_to_settings(
        newer["analysis_result"],
        context_fingerprint=newer["context_fingerprint"],
        input_signature=newer["input_signature"],
        cycle_signature=newer["cycle_signature"],
    )
    saved = json.loads(h.path.read_text(encoding="utf-8"))
    assert saved["batches"]["B"]["payload"]["analysis_last_result"] == newer
    assert len(saved["batches"]["B"]["analysis_runs"]) == 2
    h._analysis_workspace_context_fingerprint = lambda: json.dumps(
        {"dataset_path": "different.xlsx", "profile_name": "Job"}
    )
    h._restore_persisted_analysis_result_if_matching = Mock(return_value=None)
    assert h._cycle_state_for("Analysis")["results"] is None


@pytest.mark.parametrize("reader", ["rust", "python"])
def test_restore_stages_all_mappings_before_one_sheet_read(host, reader):
    """Exercise the production restore sequence with backend-tagged read spies.

    Reader labels represent either unchanged Excel backend. Returns None; asserts
    each included sheet is requested once after final maps and checks active-batch
    selection/history recovery. No workbook or chemistry work is performed.
    """
    h, settings = host
    for name in (
        "_clear_workspace_state",
        "_batch_apply_analysis_state",
        "_apply_profile_identifiers",
        "_apply_profile_plot_settings",
        "_apply_profile_reaction_basis",
        "_apply_profile_reaction_dashboard_state",
        "_apply_profile_cycle_markers",
        "_apply_profile_column_trace_legend_labels",
        "_update_operation_splash",
        "_update_data_tab_mode",
        "_refresh_multi_sheet_lists",
        "_refresh_columns_ui",
        "_mark_columns_dirty",
        "_migrate_active_combined_exclusions_to_timestamps",
    ):
        setattr(h, name, Mock())
    h._deserialize_workspace_state = copy.deepcopy
    h._resolve_profile_dataset_path = lambda path: path
    h._load_sheet_names = Mock()
    h._normalize_profile_restore_sheet_selection = lambda state: True
    h.multi_sheet_enabled = False
    h.selected_sheets = []
    h.selected_sheet = SimpleNamespace(get=lambda: "Old")
    h.sheet_names = ["One", "Two"]
    h.df = None
    h._ensure_multi_sheet_stitched_data = Mock(
        side_effect=AssertionError("Restore must not stitch intermediate selections")
    )
    reads = []

    def apply(**kwargs):
        """Simulate the single final load after asserting complete restore inputs.

        Accepts apply options; appends backend/sheet pairs and returns None.
        Assertion failures expose premature loading or incomplete mappings.
        """
        assert h.columns == {"dt": "Timestamp", "x": "Time"}
        assert settings["per_sheet_column_map"] == {"Two": {"dt": "Clock"}}
        reads.extend((reader, name) for name in h.selected_sheets)

    h._apply_column_selection = apply
    envelope = {"analysis_result": {"timeline": [{"ph": 11.2}]}}
    payload = {
        "dataset_path": "example.xlsx",
        "dataset_required": True,
        "multi_sheet_enabled": True,
        "selected_sheets": ["One", "Two"],
        "column_assignments": {"dt": "Timestamp", "x": "Time"},
        "per_sheet_mapping": {"Two": {"dt": "Clock"}},
        "batch_analysis_state": {},
    }
    document = {
        "active_batch": "B",
        "payload": {"wrong": "root"},
        "batches": {"B": {"payload": payload, "analysis_runs": [{"result": envelope}]}},
    }
    assert h._restore_workspace_from_profile(document)
    assert reads == [(reader, "One"), (reader, "Two")]
    assert h._sol_cycle_results_map["Analysis"] == envelope["analysis_result"]
    h._ensure_multi_sheet_stitched_data.assert_not_called()


def test_interactive_mode_switch_still_builds_data(host):
    """Keep normal mode switching eager while restore explicitly defers reads.

    Uses local controls and build spy; returns None and mutates only host state.
    Assertions propagate if the new restore option changes ordinary behavior.
    """
    h, _settings = host
    h.selected_sheets = ["One"]
    h.df = None
    h._update_data_tab_mode = Mock()
    h._refresh_multi_sheet_lists = Mock()
    h._ensure_multi_sheet_stitched_data = Mock()
    h._set_multi_sheet_enabled(True, persist=False)
    h._ensure_multi_sheet_stitched_data.assert_called_once()
