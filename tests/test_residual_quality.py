"""Focused comparisons: availability, provenance and unchanged cycle indexing."""

import copy
from types import SimpleNamespace

import pytest

import residual_quality as quality

pytest_plugins = ("test_reaction_endpoint_calibration",)


def series():
    """Return independent two-cycle inputs with stored initial chemistry; no I/O."""
    initial = {
        "cycle_id": 0,
        "co2_g": 0.0,
        "ph": 14.0,
        "fractions": {"HCO3-": 0.0, "CO3^2-": 1.0},
    }
    reference = [
        {
            "cycle_id": 1,
            "cumulative_co2_g": 10.0,
            "ph": 12.0,
            "fractions": {"HCO3-": 0.2, "CO3^2-": 0.8},
            "initial_conditions": initial,
        },
        {
            "cycle_id": 2,
            "cumulative_co2_g": 20.0,
            "ph": 10.0,
            "fractions": {"HCO3-": 0.5, "CO3^2-": 0.5},
        },
    ]
    actual = [
        {
            "cycle_id": 1,
            "cumulative_co2_g": 5.0,
            "ph": 13.0,
            "headline_ph_source": "calculated",
        },
        {
            "cycle_id": 2,
            "cumulative_co2_g": 15.0,
            "ph": 10.7,
            "headline_ph_source": "calculated",
        },
    ]
    return actual, reference


def run_core(app, actual, reference):
    """Call the production Python core; return its payload without persistent writes."""
    return app._python_analysis_dashboard_core(
        actual,
        reference,
        target_ph=10.0,
        reaction_naoh_mass=None,
        initial_naoh_mol=None,
        co2_mw=44.0095,
        naoh_mw=39.997,
    )


def test_initial_snapshot_species_and_cycle_indexing(app):
    """Prove Cycle 0 extends coverage without changing cycle matching or inputs."""
    actual, reference = series()
    before = copy.deepcopy(reference)
    payload = run_core(app, actual, reference)
    rows = payload["comparison_series"]
    assert len(rows) == 2
    assert [row["delta_cycle_ph"] for row in rows] == pytest.approx([1.0, 0.7])
    assert [row["delta_co2_ph"] for row in rows] == pytest.approx([0.0, -0.3])
    assert rows[0]["reference_hco3_pct"] == pytest.approx(10.0)
    trace = quality.reference_trace(reference, 44.0095)
    assert trace["x_co2_g_series"] == [0, 10, 20]
    assert trace["cycle_ph_series"] == [12, 10]
    assert len(trace["cycle_co2_mol_series"]) == 2
    del reference[0]["initial_conditions"]
    assert (
        run_core(app, actual, reference)["comparison_series"][0]["ph_alignment_flag"]
        == "out_of_range"
    )
    reference[0]["initial_conditions"] = before[0]["initial_conditions"]
    assert reference == before


def test_missing_channels_gaps_and_coordinate_pairing(app):
    """Exclude gaps; retain zero pH and pair coordinates with their channels."""
    interpolate = app._python_analysis_interpolate_reference_series_core
    assert interpolate(5, [0, 10], [14, None]) == {
        "value": None,
        "flag": "sparse_reference",
    }
    assert interpolate(10, [0, 10], [None, 0]) == {"value": 0, "flag": "ok"}
    assert interpolate(-1, [0], [14])["flag"] == "out_of_range"
    actual, reference = series()
    for row in reference:
        row.pop("fractions")
    reference[0]["initial_conditions"].pop("fractions")
    # Historical forensic flags must not overwrite current channel availability.
    actual[0]["alignment_quality_flag"] = "sparse_reference"
    reference.insert(1, {"cycle_id": 99, "cumulative_co2_g": None, "ph": 99})
    result = quality.diagnostics(
        run_core(app, actual, reference)["comparison_series"], actual
    )
    assert result["severity_counts"] == {
        "good": 1,
        "watch": 1,
        "high": 0,
        "unavailable": 0,
    }
    assert result["coverage"] == {"in_range": 2}
    assert result["completeness"] == {"missing": 2}
    assert result["rows"][0]["missing_channels"] == ["HCO3-", "CO3^2-"]


def test_statistics_thresholds_and_measurement_provenance():
    """Check missing exclusion, bias and explicit calibration independence."""
    stats = quality.residual_statistics([None, -0.2, -0.3, -0.4, float("nan")])
    assert (stats["valid"], stats["excluded"]) == (3, 2)
    assert stats["mae"] == pytest.approx(0.3)
    assert stats["bias"] == pytest.approx(-0.3)
    assert stats["pattern"].startswith("Sustained")
    assert quality.residual_statistics([None])["mae"] is None
    assert [quality.severity(value) for value in [None, 0.15, -0.4, 0.401]] == [
        "Unavailable",
        "Good",
        "Watch",
        "High",
    ]
    comparisons = [
        {"cycle_id": index, "delta_co2_ph": 0.0, "ph_alignment_flag": "ok"}
        for index in range(1, 5)
    ]
    actual = [
        {
            "cycle_id": 1,
            "actual_observed_ph": 8,
            "analysis_anchor_measured_ph": 8,
            "measurement_independent": True,
        },
        {"cycle_id": 2, "actual_observed_ph": 8, "measurement_independent": True},
        {"cycle_id": 3, "actual_observed_ph": 8},
        {"cycle_id": 4, "headline_ph_source": "calculated"},
    ]
    labels = [
        row["provenance"] for row in quality.diagnostics(comparisons, actual)["rows"]
    ]
    assert labels == [
        "Measured calibration anchor (not independent)",
        "Independent measured pH",
        "Measured pH (independence unverified)",
        "Calculated trajectory",
    ]


def test_native_parity_or_safe_fallback(app, monkeypatch):
    """Check compatible native results or missing/older-extension safe fallback."""
    actual, reference = series()
    kwargs = dict(
        target_ph=10.0,
        reaction_naoh_mass=None,
        initial_naoh_mol=None,
        co2_mw=44.0095,
        naoh_mw=39.997,
    )
    native = app._rust_analysis_dashboard_core(actual, reference, **kwargs)
    if native is not None:
        assert app._rust_analysis_dashboard_core_parity(
            native, run_core(app, actual, reference)
        )
    monkeypatch.setattr(app, "_load_rust_backend", lambda: SimpleNamespace())
    assert app._rust_analysis_dashboard_core(actual, reference, **kwargs) is None
    assert (
        app._rust_analysis_interpolate_reference_series_core(5, [0, 10], [14, None])
        is None
    )
    monkeypatch.setattr(app, "_load_rust_backend", lambda: None)
    assert app._rust_analysis_dashboard_core(actual, reference, **kwargs) is None


def test_signed_chart_preserves_missing_gaps_and_single_points(app):
    """Render production chart into a recording canvas; assert signed ticks and gaps."""
    calls = []
    canvas = SimpleNamespace(
        delete=lambda *a: None, winfo_width=lambda: 400, winfo_height=lambda: 200
    )
    for method in ("create_line", "create_oval", "create_text", "create_rectangle"):
        setattr(
            canvas,
            method,
            lambda *args, _method=method, **kw: calls.append((_method, args, kw)),
        )
    app.UnifiedApp._draw_sol_workspace_residual_chart(
        None,
        canvas,
        cycle_ids=[1, 2, 3],
        cycle_residuals=[-0.3, None, 0.2],
        co2_residuals=[None, 0.1, None],
    )
    assert sum(name == "create_oval" for name, args, kw in calls) == 3
    assert not any(
        name == "create_line" and kw.get("width") == 2 for name, args, kw in calls
    )
    assert any(
        name == "create_text" and kw.get("text", "").startswith("-")
        for name, args, kw in calls
    )


def test_dense_analytics_repairs_legacy_channels_and_labels(app, monkeypatch):
    """Exercise real refresh with in-memory widgets; preserve accepted cached data.

    Uses app/monkeypatch fixtures. Returns None; captures rendered text and rows
    without Tk or disk writes. Assertions expose stale flags or zero-filled stats.
    """

    class Value:
        """Minimal StringVar replacement whose mutations stay in memory."""

        def __init__(self):
            """Initialize empty widget text without creating a Tcl interpreter."""
            self.value = ""

        def set(self, value):
            """Store display text; return None without external side effects."""
            self.value = value

    monkeypatch.setattr(app.tk, "StringVar", Value)
    actual, reference = series()
    # Reproduce historical reference normalization losing top-level fractions.
    for row in reference:
        row["raw"] = {"fractions": row.pop("fractions")}
    dashboard = {
        "actual_cycle_series": actual,
        "reference_cycle_series": reference,
        "comparison_series": [
            {"cycle_id": 1, "alignment_quality_flag": "sparse_reference"}
        ],
        "summary": {},
    }
    before = copy.deepcopy(dashboard)
    charts, tables = {}, []
    host = SimpleNamespace(
        _analysis_dashboard_data=dashboard,
        _sol_workspace_kpi_strip_vars={
            key: Value() for key in ("primary", "secondary", "tertiary", "quaternary")
        },
        _sol_workspace_distribution_tree=object(),
        _sol_workspace_distribution_columns=("metric", "value", "range", "status"),
        _sol_workspace_distribution_note_var=Value(),
        _draw_sol_workspace_residual_chart=lambda canvas, **kw: charts.update(
            residual=kw
        ),
        _draw_sol_workspace_quality_chart=lambda canvas, **kw: charts.update(
            quality=kw
        ),
        _populate_treeview=lambda tree, rows, columns: tables.extend(rows),
    )
    app.UnifiedApp._refresh_sol_output_workspace_dense_analytics(
        host, workflow_key="Analysis"
    )
    assert charts["quality"]["alignment_counts"] == {
        "good": 1,
        "watch": 1,
        "high": 0,
        "unavailable": 0,
    }
    assert charts["residual"]["co2_residuals"] == pytest.approx([0, -0.3])
    assert "trajectory comparisons" in host._sol_workspace_distribution_note_var.value
    assert "application thresholds" in host._sol_workspace_distribution_note_var.value
    assert any(
        row["metric"] == "Required reference channels" and row["value"] == "2"
        for row in tables
    )
    assert dashboard == before
    host._analysis_dashboard_data = {
        "actual_cycle_series": [],
        "comparison_series": [{"cycle_id": 1, "delta_co2_ph": None}],
    }
    app.UnifiedApp._refresh_sol_output_workspace_dense_analytics(
        host, workflow_key="Analysis"
    )
    assert "Unavailable" in host._sol_workspace_kpi_strip_vars["primary"].value
