"""Focused physical-balance, workflow and native Tk checks for the Reaction Hub."""

import copy
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
from test_reaction_endpoint_calibration import app as application_fixture

from reaction_hub_model import (
    R_L_ATM,
    Z_MODE_AUTO,
    Z_MODE_MANUAL,
    analyze_reactors,
    cycle_inventory_drop,
    gas_compressibility_z,
    methyl_formate_definition,
    selected_gas_model,
)


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    """Reuse isolated module loader; return module or propagate import errors.

    The pytest directory factory owns temporary settings; no workspace files change.
    """
    module = application_fixture.__wrapped__(tmp_path_factory)
    # Exercise supported Python-only mode without unrelated toolchain probes.
    # Native parity is checked separately when the optional kernel is installed.
    module.settings["rust_backend_mode"] = "python"
    return module


def fixture_data():
    """Return two row-aligned reactor traces and two explicit imported cycles.

    No inputs/effects. P1 loses 1 atm/cycle at 300 K in a 1 L headspace, while
    P2 cools at constant inventory. Units and sample bounds are intentionally explicit.
    """
    cycles = {
        "cycle_transfer": [
            {
                "cycle_id": 1,
                "peak_index": 0,
                "trough_index": 1,
                "start_x": 0,
                "end_x": 1,
                "x_label": "Time (hours)",
            },
            {
                "cycle_id": 2,
                "peak_index": 2,
                "trough_index": 3,
                "start_x": 2,
                "end_x": 3,
                "x_label": "Time (hours)",
            },
        ]
    }
    columns = {
        "P1": np.array([4.0, 3.0, 4.0, 3.0]),
        "T1": np.full(4, 300.0),
        "P2": np.array([4.0, 3.0, 4.0, 3.0]),
        "T2": np.array([400.0, 300.0, 400.0, 300.0]),
    }
    reactor = {
        "id": "r1",
        "name": "R1",
        "volume_l": 2,
        "liquid_l": 1,
        "pressure": "P1",
        "temperature": "T1",
        "pressure_unit": "atm(a)",
        "temperature_unit": "K",
        "cycles": ["1", "2"],
        "z": 1,
        "gas_fraction": 1,
    }
    return cycles, columns, reactor


@pytest.mark.parametrize("gas_id", ["hydrogen", "carbon_monoxide"])
def test_selected_gas_z_model_and_endpoint_balance(app, gas_id):
    """Verify formula matching and endpoint Z from an independently generated EOS.
    app provides real reaction templates/presets; gas_id selects H2 or CO. Local
    P/T arrays are generated from known densities, avoiding a self-referential
    expected inventory. Checks model provenance, source immutability, unsupported
    gases/mixtures and unchanged legacy manual Z. Returns None; assertions raise
    on wrong gas, roots or balances. No settings writes or UI changes occur.
    """
    template = next(
        t
        for t in app._builtin_reaction_templates().values()
        if t.gas_species_id == gas_id
    )
    model = selected_gas_model(template, app.GAS_PRESETS)
    assert model and model["formula"] in {"H2", "H₂", "CO"}
    density = np.array([2.0, 1.0, 1.5, 0.5])
    temperature = np.array([310.0, 300.0, 320.0, 290.0])
    pressure = R_L_ATM * temperature * density / (1 - model["b"] * density)
    pressure -= model["a"] * density**2
    z = gas_compressibility_z(pressure, temperature, model)
    np.testing.assert_allclose(
        z, pressure / (density * R_L_ATM * temperature), rtol=1e-10
    )
    cycles, _, reactor = fixture_data()
    reactor.update(z_mode=Z_MODE_AUTO, pressure_unit="atm(a)", temperature_unit="K")
    original = copy.deepcopy(reactor)
    columns = {"P1": pressure, "T1": temperature}
    result, audit, warnings = analyze_reactors(
        [reactor], columns, cycles, gas_model=model
    )
    assert result["total_moles_ideal"] == pytest.approx(2.0)
    assert audit[0]["gas_model"] == model and warnings
    assert audit[0]["observations"][0]["start_z"] == pytest.approx(z[0])
    assert audit[0]["observations"][1]["end_z"] == pytest.approx(z[3])
    assert reactor == original
    # Gauge/C conversion must produce the same Z and inventory as absolute/K.
    gauge = {**reactor, "pressure_unit": "psig", "temperature_unit": "C"}
    converted, _, _ = analyze_reactors(
        [gauge],
        {"P1": (pressure - 1) * 14.6959, "T1": temperature - 273.15},
        cycles,
        gas_model=model,
    )
    assert converted["total_moles_ideal"] == pytest.approx(2.0)
    with pytest.raises(ValueError, match="no gas model"):
        analyze_reactors([reactor], columns, cycles)
    with pytest.raises(ValueError, match="mixture"):
        analyze_reactors(
            [{**reactor, "gas_fraction": 0.9}], columns, cycles, gas_model=model
        )
    assert selected_gas_model(template, {}) is None
    manual = {k: v for k, v in reactor.items() if k != "z_mode"}
    legacy, audit, _ = analyze_reactors([manual], columns, cycles, gas_model=model)
    expected = (
        sum(
            pressure[[0, 2]] / temperature[[0, 2]]
            - pressure[[1, 3]] / temperature[[1, 3]]
        )
        / R_L_ATM
    )
    assert legacy["total_moles_ideal"] == pytest.approx(expected)
    assert audit[0]["z_mode"] == Z_MODE_MANUAL and audit[0]["gas_model"] is None


def test_endpoint_z_native_parity_and_compatibility():
    """Compare varying-Z inventory with native and incompatible/failed extensions.
    Uses local endpoints and the installed native module, returns None. Asserts
    actual Rust execution plus safe Python fallback for an old signature or an
    unhealthy kernel. Direct native errors prove input validation; no state writes.
    """
    native = pytest.importorskip("gl260_rust_ext").reaction_trace_inventory_core
    pressure, temperature, bounds = (
        [20.0, 10.0, 15.0, 5.0],
        [300.0] * 4,
        [(0, 1), (2, 3)],
    )
    endpoint_z = np.array([[1.05, 1.02], [1.04, 1.01]])
    expected, _ = cycle_inventory_drop(
        pressure, temperature, bounds, 1, endpoint_z=endpoint_z
    )
    actual, backend = cycle_inventory_drop(
        pressure, temperature, bounds, 1, native=native, endpoint_z=endpoint_z
    )
    assert backend == "rust"
    np.testing.assert_allclose(actual, expected, rtol=1e-12)
    manual, backend = cycle_inventory_drop(
        pressure, temperature, bounds, 1, native=native
    )
    assert backend == "rust"
    np.testing.assert_allclose(
        manual, cycle_inventory_drop(pressure, temperature, bounds, 1)[0], rtol=1e-12
    )

    def old_kernel(_p, _t, _bounds, _v, _z, _fraction):
        """Represent the old six-argument API; local inputs only, returns bad data."""
        return [999, 999]

    def failed_kernel(*_args):
        """Raise a simulated native error for any inputs, without changing state."""
        raise RuntimeError("unhealthy")

    for kernel in (old_kernel, failed_kernel, lambda *_args: [999, 999]):
        actual, backend = cycle_inventory_drop(
            pressure, temperature, bounds, 1, native=kernel, endpoint_z=endpoint_z
        )
        assert backend == "python"
        np.testing.assert_allclose(actual, expected)
    with pytest.raises(ValueError, match="Endpoint Z"):
        native(pressure, temperature, bounds, 1.0, 1.0, 1.0, [1.0])
    with pytest.raises(ValueError, match="Endpoint Z"):
        cycle_inventory_drop(
            pressure, temperature, bounds, 1, endpoint_z=[[0, 1], [1, 1]]
        )


def test_physical_balance_and_backend_failure():
    """Verify endpoint inventory with thermal changes, invalid T and unhealthy native.

    Pure local arrays, returns None. Assertions fail if noise is accumulated or
    missing/incorrect native output prevents a consistent Python fallback.
    """
    p = [4.0, 3.0, 5.0, 3.0]
    t = [400.0, 300.0, 300.0, 300.0]
    expected = [0, 2 / (R_L_ATM * 300)]
    for native in (None, lambda *_args: [99, 99]):
        actual, backend = cycle_inventory_drop(p, t, [(0, 1), (2, 3)], 1, native=native)
        np.testing.assert_allclose(actual, expected, atol=1e-12)
        assert backend == "python"
    with pytest.raises(ValueError, match="positive"):
        cycle_inventory_drop(p, [0, 300, 300, 300], [(0, 1)], 1)


def test_multi_reactor_provenance_and_duplicate_rejection():
    """Check summed independent headspaces, thermal correction and source immutability.

    Local fixtures only. Duplicate signals and stale indices must fail visibly;
    negative inventory change is not silently clipped to a valid product estimate.
    """
    cycles, columns, reactor = fixture_data()
    original = copy.deepcopy(cycles)
    second = {
        **reactor,
        "id": "r2",
        "name": "R2",
        "pressure": "P2",
        "temperature": "T2",
    }
    payload, audit, warnings = analyze_reactors([reactor, second], columns, cycles)
    assert payload["total_moles_ideal"] == pytest.approx(2 / (R_L_ATM * 300))
    assert audit[1]["uptake_mol"] == pytest.approx(0)
    assert len(audit[0]["observations"]) == 2
    assert payload["cycle_transfer"][0]["uptake_rate_psi_per_hour"] is None
    assert warnings and cycles == original
    gauge = {**reactor, "pressure_unit": "psig", "temperature_unit": "C"}
    equivalent = {
        **columns,
        "P1": (columns["P1"] - 1) * 14.6959,
        "T1": columns["T1"] - 273.15,
    }
    converted, _, _ = analyze_reactors([gauge], equivalent, cycles)
    assert converted["total_moles_ideal"] == pytest.approx(payload["total_moles_ideal"])
    with pytest.raises(ValueError, match="overlapping"):
        analyze_reactors([reactor, {**reactor, "id": "copy"}], columns, cycles)
    with pytest.raises(ValueError, match="stale"):
        analyze_reactors([{**reactor, "cycles": ["9"]}], columns, cycles)
    with pytest.raises(ValueError, match="inventory increases"):
        analyze_reactors([reactor], {**columns, "P1": [3, 4, 3, 4]}, cycles)


def test_trace_scoped_cycles_keep_independent_endpoints():
    """Check repeated IDs on different pressures retain their own chronology.

    Local fixtures only; returns None. Assertions reject cross-trace endpoint reuse,
    lost provenance, changed-source assignments and silent empty selections.
    """
    cycles, columns, reactor = fixture_data()
    second = {**reactor, "id": "r2", "name": "R2", "pressure": "P2", "cycles": ["1"]}
    columns["P2"] = np.array([9.0, 8.0, 7.0, 5.0])
    payload = {
        "trace_cycles": {
            "P1": cycles["cycle_transfer"],
            "P2": [{**cycles["cycle_transfer"][1], "cycle_id": 1}],
        }
    }
    original = copy.deepcopy(payload)
    result, audit, _ = analyze_reactors([reactor, second], columns, payload)
    assert result["total_moles_ideal"] == pytest.approx(4 / (R_L_ATM * 300))
    assert audit[1]["observations"][0]["peak_index"] == 2
    assert len(result["cycle_transfer"]) == 3
    assert [r["cycle_id"] for r in result["cycle_transfer"]] == [1, 2, 3]
    assert result["cycle_transfer"][-1]["source_cycle_id"] == 1
    assert result["cycle_transfer"][-1]["pressure_trace"] == "P2"
    assert payload == original
    with pytest.raises(ValueError, match="pressure trace changed"):
        analyze_reactors([{**second, "cycle_pressure": "P1"}], columns, payload)
    with pytest.raises(ValueError, match="no cycles assigned"):
        analyze_reactors([{**reactor, "cycles": []}], columns, payload)
    with pytest.raises(ValueError, match="stale"):
        analyze_reactors(
            [second], columns, {"trace_cycles": {"P1": cycles["cycle_transfer"]}}
        )


@pytest.mark.parametrize("backend_mode", ["python", "native", "failed_native"])
def test_cycle_handoff_preserves_manual_drop_policy(app, monkeypatch, backend_mode):
    """Keep manually accepted cycles visible to the Hub across policy/cache changes.

    app supplies real segmentation, metrics and report-cache methods; monkeypatch
    isolates settings, aligned traces and optional native loading. backend_mode
    selects Python, installed Rust or a failing native kernel. Returns None;
    assertions expose lost cycles, stale cache hits or cross-pressure boundaries.
    No Tk windows, workbook writes or persistent marker changes occur.
    """
    from contextlib import nullcontext
    from types import MethodType

    from reaction_hub import ReactionHub

    native = None
    if backend_mode == "native":
        native = pytest.importorskip("gl260_rust_ext")
        if not hasattr(native, "cycle_segmentation_core"):
            pytest.skip("Installed extension has no segmentation kernel")
    elif backend_mode == "failed_native":

        def fail(*_args):
            """Raise a simulated native failure for any arguments; no side effects."""
            raise RuntimeError("unhealthy native segmentation")

        native = SimpleNamespace(cycle_segmentation_core=fail)
    monkeypatch.setattr(app, "_load_rust_backend", lambda: native)
    monkeypatch.setattr(app, "settings", {"vessel_volume": 1.0})
    monkeypatch.setattr(app, "x", np.arange(4, dtype=float), raising=False)
    monkeypatch.setattr(
        app, "selected_columns", {"x": "Time (hours)", "y1": "P1"}, raising=False
    )
    columns = {
        "P1": np.array([4.0, 3.0, 4.0, 3.0]),
        "P2": np.array([6.0, 6.0, 5.0, 3.0]),
    }
    owner = SimpleNamespace(
        _perf_time=lambda *_args: nullcontext(),
        _cycle_primary_y_trace_choices=lambda: [
            {"key": f"y1::{name}", "column": name, "display": name} for name in columns
        ],
        _get_cycle_temp_series=lambda: np.full(4, 300.0),
        _final_report_reactor_cycle_trace_series=columns.get,
        _resolve_cycle_parallel_snapshot_settings=lambda: (1, False),
        _safe_get_cycle_smoothing_window=lambda: 1,
        _safe_get_cycle_auto_refine_radius=lambda: 1,
        auto_detect_cycles=SimpleNamespace(get=lambda: False),
        min_cycle_drop=SimpleNamespace(get=lambda: 10.0),
        _cycle_active_primary_y_trace_key="y1::P1",
        _cycle_trace_marker_store={
            "y1::P1": {"add_peaks": [2], "add_troughs": [3]},
            "y1::P2": {"add_peaks": [2], "add_troughs": [3]},
        },
        _add_peaks={0, 2},
        _add_troughs={1, 3},
        _cycle_last_ignore_min_drop=False,
    )
    for name in (
        "_normalize_column_choice",
        "_cycle_marker_state_from_live",
        "_analysis_signature_fingerprint",
        "_final_report_reactor_cycle_cache_get",
        "_final_report_reactor_cycle_cache_set",
        "_final_report_reactor_cycle_cache_limit",
        "_final_report_reactor_cycle_contexts",
        "_cycle_primary_y_column_from_key",
        "_compute_cycle_segmentation",
        "_compute_cycle_metrics_from_segmentation",
        "_form_cycles",
    ):
        setattr(owner, name, MethodType(getattr(app.UnifiedApp, name), owner))
    hub = SimpleNamespace(app=owner)
    # Cache a legitimate empty result first, then accept manual edits exactly as
    # Cycle Analysis does. Changing this policy must invalidate that empty entry.
    assert ReactionHub.cycle_payload(hub)["trace_cycles"]["P1"] == []
    owner._cycle_last_ignore_min_drop = True
    segmented = owner._compute_cycle_segmentation(
        app.x,
        columns["P1"],
        np.ones(4, dtype=bool),
        1,
        1,
        1,
        1,
        1,
        10.0,
        False,
        True,
        None,
        {"add_peaks": {0, 2}, "add_troughs": {1, 3}},
        manual_only=True,
    )
    assert segmented["segmentation_backend"] == (
        "rust" if backend_mode == "native" else "python"
    )
    contexts = owner._final_report_reactor_cycle_contexts()
    assert all(c["payload"]["cycle_context"]["ignore_min_drop"] for c in contexts)
    resolved = ReactionHub.cycle_payload(hub)["trace_cycles"]
    assert [(r["peak_index"], r["trough_index"]) for r in resolved["P1"]] == [
        (0, 1),
        (2, 3),
    ]
    assert [(r["peak_index"], r["trough_index"]) for r in resolved["P2"]] == [(2, 3)]
    assert owner._cycle_trace_marker_store["y1::P1"]["add_peaks"] == [2]
    assert owner._add_peaks == {0, 2}
    owner._cycle_last_ignore_min_drop = False
    assert ReactionHub.cycle_payload(hub)["trace_cycles"]["P1"] == []


def test_cycle_pairing_excludes_reused_troughs(app, monkeypatch):
    """Verify exclusive cycle formation and fallback from overlapping old kernels.

    app supplies production pairing/bridge functions; monkeypatch isolates native
    lookup. Local pressure arrays include redundant peaks and a rejected small
    drop. Returns None; assertions expose duplicated inventory or lost cycles.
    No workbook, settings, or source markers are changed.
    """
    pressure = np.array([5.0, 4.5, 3.0, 3.1, 5.0, 2.0])
    peaks, troughs = [0, 1, 3, 4], [2, 5]
    rows, total = app.UnifiedApp._form_cycles(None, pressure, peaks, troughs, 1.5)
    assert [(r["peak_idx"], r["trough_idx"]) for r in rows] == [(0, 2), (4, 5)]
    assert total == pytest.approx(5.0)
    cycles = {
        "trace_cycles": {
            "P1": [
                {
                    "cycle_id": i,
                    "peak_index": r["peak_idx"],
                    "trough_index": r["trough_idx"],
                }
                for i, r in enumerate(rows, 1)
            ]
        }
    }
    _, columns, reactor = fixture_data()
    columns.update(P1=pressure, T1=np.full(len(pressure), 300.0))
    payload, _, _ = analyze_reactors([reactor], columns, cycles)
    assert payload["total_moles_ideal"] == pytest.approx(5 / (R_L_ATM * 300))
    old_rows = [rows[0], {**rows[0], "peak_idx": 1}, rows[1]]
    native_payload = dict(
        peaks=peaks,
        troughs=troughs,
        plot_peaks=peaks,
        plot_troughs=troughs,
        cycles=old_rows,
        total_drop=6.5,
        selection_size=len(pressure),
    )
    monkeypatch.setattr(
        app,
        "_load_rust_backend",
        lambda: SimpleNamespace(cycle_segmentation_core=lambda *_args: native_payload),
    )
    kwargs = dict(
        y_arr=pressure,
        mask_arr=np.ones(len(pressure), dtype=bool),
        auto_peaks=set(),
        auto_troughs=set(),
        add_peaks=set(peaks),
        add_troughs=set(troughs),
        rm_peaks=set(),
        rm_troughs=set(),
        min_cycle_drop=1.5,
        ignore_min_drop=False,
        manual_only=True,
    )
    assert app._rust_cycle_segmentation_core(**kwargs) is None
    # Exercise the owning dispatcher, not only the bridge's rejection result.
    owner = SimpleNamespace(
        _form_cycles=lambda *args: app.UnifiedApp._form_cycles(None, *args)
    )
    segmented = app.UnifiedApp._compute_cycle_segmentation(
        owner,
        np.arange(len(pressure)),
        pressure,
        kwargs["mask_arr"],
        1,
        1,
        1,
        1,
        1,
        1.5,
        False,
        False,
        None,
        {"add_peaks": set(peaks), "add_troughs": set(troughs)},
        manual_only=True,
    )
    assert segmented["segmentation_backend"] == "python"
    assert segmented["cycles"] == rows
    assert set(segmented["plot_peaks"]) == set(peaks)
    native_payload.update(cycles=rows, total_drop=total)
    accepted = app._rust_cycle_segmentation_core(**kwargs)
    assert accepted["cycles"] == rows and accepted["total_drop"] == total


def test_methyl_formate_stoichiometry_and_profile_state(app):
    """Exercise actual template parser/core routing and JSON state normalizer.

    app fixture isolates settings. Confirms catalyst remains available, methanol
    sets completion, and named run source inputs preserve reactor/sketch JSON.
    """
    template = app._reaction_template_from_dict(methyl_formate_definition())
    assert template is not None
    rows = [copy.deepcopy(s.__dict__) for s in template.species]
    for row in rows:
        row["initial_moles"] = {"methanol": 10, "sodium_methoxide": 0.25}.get(
            row["species_id"], 0
        )
    kwargs = dict(
        gas_uptake_mol=2.5,
        gas_species_id=template.gas_species_id,
        yield_species_id=template.yield_basis.product_species_id,
        target_reactant_species_id="methanol",
        actual_yield_mass_g=None,
    )
    for core in (app._python_reaction_dashboard_core, app._run_reaction_dashboard_core):
        result = core(rows, [s.__dict__ for s in template.steps], **kwargs)
        assert result["completion_pct"] == pytest.approx(25)
        assert result["theoretical_yield_g"] == pytest.approx(2.5 * 60.052)
        assert result["final_inventory_mol"]["sodium_methoxide"] == pytest.approx(0.25)
    state = json.dumps({"reactors": [fixture_data()[2]], "structures": {}})
    normalized = app._normalize_reaction_dashboard_state_payload(
        {
            "template_id": template.template_id,
            "source_mode": "reactor_traces",
            "source_inputs": {"reaction_hub_state": state},
        }
    )
    assert normalized["runs"][0]["source_inputs"]["reaction_hub_state"] == state
    assert normalized["source_mode"] == "reactor_traces"


def test_labeled_nitrobenzene_hydrogenation(app):
    """Verify registered labeled chemistry through Python and routed core paths.

    Uses the isolated app fixture and local inventories; returns None. Checks
    isotope-aware masses, hydrogen demand, water, catalyst exclusion, completion
    and isolated yield. Assertion failures expose parser or solver regressions.
    """
    template = app._builtin_reaction_templates()["nitrobenzene_13c6_to_aniline"]
    assert (
        app._reaction_template_from_dict(app._reaction_template_to_dict(template))
        == template
    )
    species = {item.species_id: item for item in template.species}
    assert species["nitrobenzene_13c6"].molar_mass_g_mol == pytest.approx(129.13513)
    assert species["aniline_13c6"].molar_mass_g_mol == pytest.approx(99.15313)
    assert species["pd_c"].role == "catalyst"
    catalyst_field = next(
        item for item in template.input_fields if item.field_id == "catalyst_mass_g"
    )
    assert catalyst_field.quantity == "scalar"
    assert catalyst_field.target_species_id is None
    rows = [copy.deepcopy(item.__dict__) for item in template.species]
    rows[0]["initial_moles"] = 2
    steps = [item.__dict__ for item in template.steps]
    assert "pd_c" not in steps[0]["stoichiometry"]
    # Partial, complete and excess uptake must share the same substrate capacity.
    for uptake, product in ((0, 0), (3, 1), (6, 2), (9, 2)):
        for core in (
            app._python_reaction_dashboard_core,
            app._run_reaction_dashboard_core,
        ):
            result = core(
                rows,
                steps,
                gas_uptake_mol=uptake,
                gas_species_id="hydrogen",
                yield_species_id="aniline_13c6",
                target_reactant_species_id="nitrobenzene_13c6",
                actual_yield_mass_g=99.15313,
            )
            inventory = result["final_inventory_mol"]
            assert inventory["aniline_13c6"] == pytest.approx(product)
            assert inventory["water"] == pytest.approx(2 * product)
            assert inventory["nitrobenzene_13c6"] == pytest.approx(2 - product)
            assert inventory["hydrogen"] == pytest.approx(uptake - 3 * product)
            assert inventory["pd_c"] == 0
            assert result["completion_pct"] == pytest.approx(50 * product)
            assert result["theoretical_yield_g"] == pytest.approx(product * 99.15313)
            if product:
                assert result["actual_yield_pct"] == pytest.approx(100 / product)
            else:
                assert result["actual_yield_pct"] is None


def test_forecast_withholds_stalled_progress(app):
    """Validate owning forecast path for recent stalls and normal time progression.

    Inputs are percentage cycle histories; no state mutation. A stalled latest
    cycle cannot inherit a previous positive-only optimistic completion estimate.
    """
    rows = [
        {"completion_pct": n, "x": i, "x_label": "Time (hours)"}
        for i, n in enumerate([10, 20, 30, 30])
    ]
    assert app._reaction_dashboard_forecast(rows, 30)["remaining_cycles"] is None
    rows[-1]["completion_pct"] = 40
    result = app._reaction_dashboard_forecast(rows, 40)
    assert result["remaining_cycles"] == pytest.approx(6)
    assert result["remaining_time"] == pytest.approx(6)


def test_native_inventory_if_installed():
    """Compare new native kernel with Python when available; otherwise skip explicitly.

    No files/state changed. Existing extension versions without this optional
    kernel intentionally exercise Python fallback in the other focused checks.
    """
    gl260_rust_ext = pytest.importorskip("gl260_rust_ext")

    kernel = getattr(gl260_rust_ext, "reaction_trace_inventory_core", None)
    if kernel is None:
        kernel = getattr(
            getattr(gl260_rust_ext, "gl260_rust_ext", None),
            "reaction_trace_inventory_core",
            None,
        )
    if kernel is None:
        pytest.skip("Installed extension predates reaction_trace_inventory_core")
    values, backend = cycle_inventory_drop(
        [4, 3], [400, 300], [(0, 1)], 1, native=kernel
    )
    assert backend == "rust"
    assert values[0] == pytest.approx(0)


def test_real_tk_workspace_and_sketch(app, tmp_path):
    """Build production Tk workspace, analyze physical traces and restore saved setup.
    Uses real app reaction methods with minimal host initialization, local settings
    and one Tk interpreter. Exercises geometry, molar outputs, sketch persistence,
    profile variable restore, stale export protection and vector plot generation.
    Also verifies automatic/manual Z widget routing, gas selection, model-backed
    analysis and saved-mode round trips without changing legacy manual runs.
    Screenshot is written only to pytest temp storage. Tk errors fail the test.
    """
    import tkinter as tk
    from contextlib import nullcontext
    from tkinter import ttk
    from unittest.mock import patch

    from reaction_hub import SchemeEditor, StructureEditor

    root = app.UnifiedApp.__new__(app.UnifiedApp)
    tk.Tk.__init__(root)
    root.geometry("1280x940+40+40")
    root.title("Reaction Hub validation")
    errors = []
    root.report_callback_exception = lambda *args: errors.append(args)
    try:
        root._reaction_templates = app._builtin_reaction_templates()
        root._reaction_template_var = tk.StringVar(root, "methanol_co_methyl_formate")
        root._reaction_source_vars = {}
        root._reaction_input_vars = {}
        root._reaction_run_records = []
        root._reaction_active_run_id = ""
        root._reaction_run_selector = None
        root._reaction_source_mode_var = tk.StringVar(root, "reactor_traces")
        root._reaction_ph_enabled_var = tk.BooleanVar(root, False)
        root._reaction_limiting_reagent_override_var = tk.StringVar(root, "")
        root._reaction_run_display_var = tk.StringVar(root, "Current reaction")
        root._reaction_run_name_var = tk.StringVar(root, "Carbonylation validation")
        root._reaction_dashboard_last_result = None
        root._reaction_dashboard_mousewheel_bound = set()
        root._reaction_dashboard_scroll_wheel_remainder = 0
        root._reaction_warnings_var = tk.StringVar(root, "")
        root._reaction_cycle_focus_var = tk.StringVar(root, "Latest")
        root._reaction_limiting_reagent_display_var = tk.StringVar(
            root, "Auto (calculated)"
        )
        root._reaction_limiting_reagent_display_to_id = {}
        root._reaction_limiting_reagent_selector = None
        root._reaction_kpi_vars = {}
        root._reaction_template_name_var = tk.StringVar(root, "")
        root._reaction_equation_var = tk.StringVar(root, "")
        root._reaction_endpoint_status_var = tk.StringVar(root, "")
        root._reaction_charge_basis_var = tk.StringVar(root, "")
        root._reaction_backend_var = tk.StringVar(root, "")
        root._reaction_status_var = tk.StringVar(root, "")
        root._reaction_next_action_var = tk.StringVar(root, "")
        root._reaction_advanced_editor_visible = False
        root._attach_tooltip = lambda *_args: None
        root._create_persistent_solubility_var = lambda _key, default="": tk.StringVar(
            root, default
        )
        root._reaction_endpoint_calibration = {}
        root._reaction_input_widgets_by_field = {}
        root._reaction_input_labels_by_field = {}
        root._reaction_input_fields_by_species = {}
        root._reaction_steps_text = tk.Text(root)
        root._reaction_species_tree = ttk.Treeview(root, columns=tuple(range(7)))
        root._reaction_species_edit_vars = {}
        template = root._reaction_active_template()
        for species in template.species:
            root._reaction_species_tree.insert(
                "",
                "end",
                values=(
                    species.species_id,
                    species.name,
                    species.formula,
                    species.phase,
                    species.role,
                    species.molar_mass_g_mol,
                    species.initial_moles,
                ),
            )
        root._reaction_steps_text.insert(
            "1.0", json.dumps([s.__dict__ for s in template.steps])
        )
        root._reaction_input_vars = {
            f.field_id: tk.StringVar(root, "") for f in template.input_fields
        }
        root._reaction_input_vars["methanol_mass_g"].set("32.042")
        root._reaction_input_vars["catalyst_mass_g"].set("1")
        cycles, columns, reactor = fixture_data()
        root.df = pd.DataFrame(columns)
        root.columns = {"y1": "P1", "z": "T1"}
        root._get_column_trace_groups = lambda: {"y1": ["P1", "P2"], "z": ["T1", "T2"]}
        root._cycle_last_transfer_payload = cycles
        root._final_report_reactor_cycle_contexts = lambda: [
            {"column": name, "payload": cycles} for name in ("P1", "P2")
        ]
        root._find_plot_tab_canvas = lambda _key: (None, None)
        app.trace_groups = {}
        app.x = np.arange(4)
        app.selected_columns = {"x": "Time (hours)"}
        root.tab_reaction_dashboard = ttk.Frame(root)
        root.tab_reaction_dashboard.pack(fill="both", expand=True)
        root._build_tab_reaction_dashboard()
        hub = root._reaction_hub
        root._reaction_input_vars["methanol_mass_g"].set("32.042")
        root._reaction_input_vars["catalyst_mass_g"].set("1")
        hub.reactors = [reactor]
        hub.persist()
        hub.draw_reactors()
        root.update()
        # Invoke the real button with missing charge, then repair via existing vars.
        analyze_button = next(
            w
            for w in hub.winfo_children()[0].winfo_children()
            if isinstance(w, tk.Button) and w.cget("text") == "Analyze reaction"
        )
        root._reaction_input_vars["methanol_mass_g"].set("")
        analyze_button.invoke()
        root.update()
        assert hub.result is None
        assert "Methanol" in hub.status.get()
        status_widget = next(
            w
            for w in hub.winfo_children()
            if isinstance(w, tk.Label)
            and str(w.cget("textvariable")) == str(hub.status)
        )
        assert status_widget.winfo_y() < hub.scroll.winfo_y()
        root._reaction_input_vars["methanol_mass_g"].set("32.042")
        # The second trace deliberately has a different number of cycles.
        root._final_report_reactor_cycle_contexts = lambda: [
            {"column": "P1", "payload": cycles},
            {
                "column": "P2",
                "payload": {"cycle_transfer": cycles["cycle_transfer"][1:]},
            },
        ]
        second = {**reactor, "id": "r2", "name": "R2", "pressure": "P2", "cycles": []}
        hub.reactors.append(second)
        hub.show_reactor(second)
        hub.assign_cycles(second)
        popup = next(w for w in hub.winfo_children() if isinstance(w, tk.Toplevel))
        listing = next(w for w in popup.winfo_children() if isinstance(w, tk.Listbox))
        assert listing.size() == 1
        assert "Cycle 2" in listing.get(0)
        listing.selection_set(0)
        buttons = [
            w
            for frame in popup.winfo_children()
            for w in frame.winfo_children()
            if isinstance(w, tk.Button)
        ]
        next(w for w in buttons if w.cget("text") == "Apply cycles").invoke()
        assert second["cycles"] == ["2"] and second["cycle_pressure"] == "P2"
        hub.reactors.remove(second)
        hub.show_charge()
        analyze_button.invoke()
        root.update()
        assert hub.scroll.yview()[0] > 0
        hub.calculate()
        assert hub.result is not None, hub.status.get()
        assert hub.result["core"]["gas_uptake_mol"] == pytest.approx(
            2 / (R_L_ATM * 300)
        )
        assert hub.result["core"]["completion_pct"] == pytest.approx(
            200 / (R_L_ATM * 300)
        )
        assert hub.kpi_vars["Product estimate"].get() != "—"
        # Independent vessels share only their supply source. Repeated cycle IDs
        # must resolve against each vessel's own trace, never the combined series.
        second = {
            **reactor,
            "id": "r2",
            "name": "R1",
            "pressure": "P2",
            "temperature": "T1",
            "cycles": ["2"],
        }
        hub.reactors.append(second)
        hub.calculate()
        combined = hub.result
        unit = 1 / (R_L_ATM * 300)
        assert combined["core"]["gas_uptake_mol"] == pytest.approx(3 * unit)
        assert "cycle_gas_delta_mol" in hub.tables["Cycles"]["columns"]
        names = list(hub._scope_ids)
        assert len(names) == 3 and names[1] != names[2]
        hub.scope.set(names[2])
        hub.scope_picker.event_generate("<<ComboboxSelected>>")
        root.update()
        vessel = hub.view_result()
        assert vessel["core"]["gas_uptake_mol"] == pytest.approx(unit)
        assert [row["cycle_id"] for row in vessel["cycle_series"]] == [2]
        assert vessel["cycle_series"][0]["cycle_gas_delta_mol"] == pytest.approx(unit)
        assert vessel["cycle_series"][0]["pressure_trace"] == "P2"
        assert hub.kpi_vars["Completion estimate"].get() == "—"
        assert hub.kpi_vars["Product estimate"].get() == "—"
        assert not hub.tables["Materials"].get_children()
        assert "Shared-charge" in hub.scope_note.get()
        assert (
            hub.result is combined and root._reaction_dashboard_last_result is combined
        )
        hub.metric.set("Cycle uptake")
        axis = hub.plot_metric(hub.figure, "Cycle uptake")
        np.testing.assert_allclose(axis.lines[0].get_ydata(), [unit])
        assert "P2" in axis.get_title(loc="left")
        tab_figure = root._build_reaction_dashboard_plot_tab_figure(
            mode="display", fig_size=None
        )
        np.testing.assert_allclose(tab_figure.axes[0].lines[0].get_ydata(), [unit])
        tab_figure.clear()
        folder = tmp_path / "reactor-export"
        folder.mkdir()
        with patch("reaction_hub.filedialog.askdirectory", return_value=str(folder)):
            hub.export()
            popup = next(w for w in hub.winfo_children() if isinstance(w, tk.Toplevel))
            next(
                w
                for w in popup.winfo_children()
                if isinstance(w, tk.Button)
                and w.cget("text") == "All metric plots + audit bundle"
            ).invoke()
        exported = json.loads((folder / "reaction-analysis.json").read_text())
        assert exported["analysis_scope"] == names[2]
        assert exported["analysis"]["core"]["gas_uptake_mol"] == pytest.approx(unit)
        assert exported["whole_reaction_analysis"]["core"][
            "gas_uptake_mol"
        ] == pytest.approx(3 * unit)
        csv_text = (folder / "reaction-cycles.csv").read_text(encoding="utf-8-sig")
        assert "cycle_gas_delta_mol" in csv_text and len(csv_text.splitlines()) == 2
        assert (folder / "reaction-metrics.pdf").stat().st_size > 1000
        hub.scope.set(names[1])
        hub.change_scope()
        assert hub.view_result()["core"]["gas_uptake_mol"] == pytest.approx(2 * unit)
        assert len(hub.view_result()["cycle_series"]) == 2
        hub.scope.set("All reactors")
        hub.change_scope()
        assert hub.kpi_vars["Product estimate"].get() != "—"
        assert hub.view_result()["core"]["gas_uptake_mol"] == pytest.approx(3 * unit)
        assert hub.kpi_vars["Latest cycle uptake"].get() != "—"
        second["temperature"] = "T2"
        hub.calculate()
        hub.scope.set(names[2])
        hub.change_scope()
        assert hub.view_result()["core"]["gas_uptake_mol"] == pytest.approx(0)
        assert hub.view_result()["cycle_series"][0][
            "cycle_gas_delta_mol"
        ] == pytest.approx(0)
        hub.reactors.remove(second)
        hub.calculate()
        assert hub.scope.get() == "All reactors"
        assert len(hub._scope_ids) == 2
        hub.show_reactor(reactor)
        for row in hub.inspector.winfo_children():
            widgets = row.winfo_children()
            if any(
                isinstance(w, tk.Label) and w.cget("text") == "Vessel volume (L)"
                for w in widgets
            ):
                entry = next(w for w in widgets if isinstance(w, ttk.Entry))
                entry.delete(0, "end")
                entry.insert(0, "3")
        assert hub._reactor_dirty
        hub.calculate()
        assert reactor["volume_l"] == "3"
        assert hub.result is not None, (
            hub.status.get(),
            root._reaction_warnings_var.get(),
            errors,
        )
        assert hub.result["core"]["gas_uptake_mol"] == pytest.approx(
            4 / (R_L_ATM * 300)
        )
        reactor["volume_l"] = "2"
        hub.persist()
        assert hub.scheme.winfo_width() > 900
        assert not errors, errors
        hub.plot_metric(hub.figure, "Completion")
        hub.figure.savefig(tmp_path / "completion.svg")
        assert (tmp_path / "completion.svg").stat().st_size > 1000
        captured = []
        editor = StructureEditor(root, {"atoms": [], "bonds": []}, captured.append)
        root.update()
        editor.tool.set("Atom")
        editor.press(SimpleNamespace(x=200, y=120))
        editor.press(SimpleNamespace(x=260, y=120))
        assert len(editor.graph["atoms"]) == 2
        editor.tool.set("Bond")
        editor.press(SimpleNamespace(x=200, y=120))
        editor.press(SimpleNamespace(x=260, y=120))
        assert editor.graph["bonds"] == [[0, 1, 1]]
        editor.save()
        assert captured[0]["bonds"] == [[0, 1, 1]]
        saved = hub.state_var.get()
        hub.state_var.set("{}")
        root.update()
        assert hub.reactors == []
        hub.state_var.set(saved)
        root.update()
        assert hub.reactors[0]["name"] == "R1"
        state = root._reaction_dashboard_current_run_fields()
        root._apply_profile_reaction_dashboard_state(
            {"template_id": template.template_id}
        )
        root.update()
        assert hub.reactors == []
        root._apply_profile_reaction_dashboard_state(state)
        root.update()
        assert hub.reactors[0]["name"] == "R1"
        hub.calculate()
        root._reaction_input_vars["methanol_mass_g"].set("64.084")
        assert not hub.check_freshness()
        assert root._reaction_dashboard_last_result is None
        hub.calculate()
        root.update()
        # Exercise the real definition-save callback and keep built-ins intact.
        draft = SchemeEditor(hub, root._reaction_active_template())
        draft.name.set("Methyl formate validation copy")
        draft.save()
        assert not draft.winfo_exists()
        assert root._reaction_active_template().name == "Methyl formate validation copy"
        assert "methanol_co_methyl_formate" in root._reaction_templates
        root._reaction_input_vars["methanol_mass_g"].set("64.084")
        root._reaction_input_vars["catalyst_mass_g"].set("1")
        hub.calculate()
        # Exercise the actual shared resolver with different manual marker sets.
        del root._final_report_reactor_cycle_contexts
        root._debug_enabled = False
        root._perf_noop = nullcontext()
        root._cycle_primary_y_trace_choices = lambda: [
            {"key": f"y1::{name}", "column": name, "display": name}
            for name in ("P1", "P2")
        ]
        root._get_cycle_temp_series = lambda: columns["T1"]
        root._final_report_reactor_cycle_trace_series = lambda name: columns[name]
        root._cycle_trace_marker_store = {
            "y1::P1": {"add_peaks": [0, 2], "add_troughs": [1, 3]},
            "y1::P2": {"add_peaks": [2], "add_troughs": [3]},
        }
        root._cycle_active_primary_y_trace_key = ""
        root.auto_detect_cycles = tk.BooleanVar(root, False)
        root.pk_prominence = tk.DoubleVar(root, 0.1)
        root.pk_distance = tk.IntVar(root, 1)
        root.pk_width = tk.IntVar(root, 1)
        root.min_cycle_drop = tk.DoubleVar(root, 0.1)
        resolved = hub.cycle_payload()["trace_cycles"]
        assert len(resolved["P1"]) == 2 and len(resolved["P2"]) == 1
        assert resolved["P2"][0]["peak_index"] == 2
        # Full selected temperature text and dropdown width survive long names.
        long_name = "External Reactor Temperature 2 (Probe in liquid, degrees C)"
        root.df[long_name] = columns["T1"]
        root._get_column_trace_groups = lambda: {"y1": ["P1", "P2"], "z": [long_name]}
        hub.show_reactor({**reactor, "temperature": long_name})
        assert any(
            isinstance(w, tk.Label)
            and w.cget("textvariable")
            and root.getvar(str(w.cget("textvariable"))) == long_name
            for w in hub.inspector.winfo_children()
        )
        temperature_picker = next(
            w
            for row in hub.inspector.winfo_children()
            for w in row.winfo_children()
            if isinstance(w, ttk.Combobox) and w.get() == long_name
        )
        popdown = root.tk.call("ttk::combobox::PopdownWindow", temperature_picker)
        assert int(root.tk.call(f"{popdown}.f.l", "cget", "-width")) >= len(long_name)
        # A new reactor follows the selected gas; fixed Z becomes editable only
        # in manual mode. Invoke real Tk variable traces and Apply callbacks.
        hub.add_reactor()
        new_reactor = hub.reactors[-1]
        assert new_reactor["z_mode"] == Z_MODE_AUTO
        fields = {
            row.winfo_children()[0].cget("text"): row.winfo_children()[1]
            for row in hub.inspector.winfo_children()
            if isinstance(row, tk.Frame)
            and len(row.winfo_children()) == 2
            and isinstance(row.winfo_children()[0], tk.Label)
        }
        assert str(fields["Manual Z"].cget("state")) == "disabled"
        fields["Compressibility Z"].set(Z_MODE_MANUAL)
        assert str(fields["Manual Z"].cget("state")) == "normal"
        fields["Manual Z"].delete(0, "end")
        fields["Manual Z"].insert(0, "1.07")
        assert hub.commit_reactor_edits()
        assert new_reactor["z"] == "1.07" and new_reactor["z_mode"] == Z_MODE_MANUAL
        fields["Compressibility Z"].set(Z_MODE_AUTO)
        assert hub.commit_reactor_edits()
        # Save/restore must preserve the requested mode and the manual override.
        saved_z = hub.state_var.get()
        hub.restore()
        assert hub.reactors[-1]["z_mode"] == Z_MODE_AUTO
        assert hub.reactors[-1]["z"] == "1.07"
        assert json.loads(saved_z)["reactors"][-1]["z_mode"] == Z_MODE_AUTO
        # Analyze an existing mapped reactor through the real Hub dispatcher.
        hub.reactors = [{**reactor, "z_mode": Z_MODE_AUTO}]
        hub._analysis = None
        _, audit, _ = hub.resolve_analysis()
        assert audit[0]["gas_model"]["formula"] == "CO"
        assert audit[0]["observations"][0]["start_z"] > 0
        previous_z = audit[0]["observations"][0]["start_z"]
        hydrogen_id = next(
            key
            for key, item in root._reaction_templates.items()
            if item.gas_species_id == "hydrogen"
        )
        hub.template_name.set(
            next(
                name for name, key in hub.template_lookup.items() if key == hydrogen_id
            )
        )
        hub.choose_template()
        assert hub._analysis is None
        _, audit, _ = hub.resolve_analysis()
        assert audit[0]["gas_model"]["formula"] in {"H2", "H₂"}
        assert audit[0]["observations"][0]["start_z"] != pytest.approx(previous_z)
        from PIL import ImageGrab

        hwnd = root.winfo_id()
        import ctypes

        outer = ctypes.windll.user32.GetParent(hwnd)
        ImageGrab.grab(window=outer or hwnd).save(tmp_path / "workspace.png")
        print("Workspace screenshot:", Path(tmp_path / "workspace.png"))
        assert not errors, errors
    finally:
        root.destroy()
