"""Reference preparation and descriptive diagnostics; no chemistry is fitted here."""

import math
from collections import Counter
from collections.abc import Mapping


def finite(value):
    """Return a finite float or None for a missing/invalid scalar; no side effects."""
    try:
        result = float(value)
        return result if math.isfinite(result) else None
    except (TypeError, ValueError, OverflowError):
        return None


def reference_rows(rows):
    """Copy reference mappings, recovering stored channels without inventing values.

    Inputs are normalized or saved reference rows. Returns new dictionaries with
    fractions and initial snapshot retained from raw records when necessary.
    Invalid records are skipped; callers and persisted settings are never mutated.
    """
    result = []
    for item in rows or ():
        if not isinstance(item, Mapping):
            continue
        row = dict(item)
        raw = row.get("raw")
        if isinstance(raw, Mapping):
            for key in ("fractions", "initial_conditions", "equivalence_reached"):
                if row.get(key) is None:
                    row[key] = raw.get(key)
        result.append(row)
    return result


def reference_trace(rows, co2_mw):
    """Build paired interpolation channels and separate real-cycle arrays.

    rows are normalized reference mappings; co2_mw is g/mol. A stored initial
    snapshot may extend interpolation to cycle zero but never changes cycle-array
    indexing or counts. Missing channels remain None. Returns a new trace mapping,
    without mutations; invalid scalar fields remain unavailable.
    """
    co2_mw = finite(co2_mw)
    co2_mw = co2_mw if co2_mw is not None and co2_mw > 0 else 44.0095
    cycles = reference_rows(rows)
    points = list(cycles)
    initial = cycles[0].get("initial_conditions") if cycles else None
    if isinstance(initial, Mapping):
        # The simulation owns this snapshot. Do not reconstruct initial chemistry
        # from later cycles or silently extrapolate below the reference domain.
        initial = dict(initial)
        initial["cumulative_co2_g"] = initial.get("co2_g")
        points.insert(0, initial)
    points = [row for row in points if finite(row.get("cumulative_co2_g")) is not None]
    points.sort(key=lambda row: float(row["cumulative_co2_g"]))
    trace = {"trace_id": "planning_baseline", "equivalence_co2_g": None}
    for key, field in (
        ("ph_series", "ph"),
        ("hco3_series", "HCO3-"),
        ("co3_series", "CO3^2-"),
    ):
        values = []
        cycle_values = []
        for source, target in ((points, values), (cycles, cycle_values)):
            for row in source:
                fractions = row.get("fractions")
                fractions = fractions if isinstance(fractions, Mapping) else {}
                value = (
                    row.get("calculated_ph", row.get("ph"))
                    if field == "ph"
                    else fractions.get(field)
                )
                target.append(finite(value))
        trace[key] = values
        trace["cycle_" + key] = cycle_values
    trace["x_co2_g_series"] = [finite(row.get("cumulative_co2_g")) for row in points]
    trace["cumulative_co2_mol_series"] = [
        finite(row.get("cumulative_co2_g")) / co2_mw
        if finite(row.get("cumulative_co2_g")) is not None
        else None
        for row in cycles
    ]
    trace["cycle_co2_mol_series"] = [
        finite(row.get("co2_cycle_g")) / co2_mw
        if finite(row.get("co2_cycle_g")) is not None
        else None
        for row in cycles
    ]
    trace["final_co2_g"] = (
        finite(cycles[-1].get("cumulative_co2_g")) if cycles else None
    )
    return trace


def severity(value):
    """Classify finite pH magnitude using application cutoffs, or Unavailable.

    Accepts signed/absolute pH differences. Returns a display label, without side
    effects; missing/nonfinite values never become Good or High.
    """
    value = finite(value)
    if value is None:
        return "Unavailable"
    return "Good" if abs(value) <= 0.15 else "Watch" if abs(value) <= 0.40 else "High"


def residual_statistics(values):
    """Summarize signed pH differences without zero-filling excluded observations.

    Returns valid/excluded counts, MAE, signed bias, absolute P90/max and a
    descriptive pattern. A sustained offset requires three consecutive valid
    same-sign differences above 0.15 pH; gaps break runs. This is descriptive,
    not a significance test. No mutations; malformed scalars are excluded.
    """
    cleaned = [finite(value) for value in values]
    valid = [value for value in cleaned if value is not None]
    absolute = sorted(abs(value) for value in valid)
    longest = run = previous = 0
    for value in cleaned:
        sign = 0 if value is None or abs(value) <= 0.15 else (1 if value > 0 else -1)
        run = run + 1 if sign and sign == previous else int(bool(sign))
        longest = max(longest, run)
        previous = sign
    return {
        "valid": len(valid),
        "excluded": len(cleaned) - len(valid),
        "mae": sum(absolute) / len(valid) if valid else None,
        "bias": sum(valid) / len(valid) if valid else None,
        "p90": absolute[round(0.9 * (len(valid) - 1))] if valid else None,
        "max": absolute[-1] if valid else None,
        "pattern": "Sustained signed offset (3+ cycles)"
        if longest >= 3
        else "Isolated deviations"
        if any(value > 0.15 for value in absolute)
        else "Within application threshold"
        if valid
        else "Unavailable",
    }


def diagnostics(comparisons, actual_rows):
    """Describe residual severity, coverage, completeness and pH provenance.

    Inputs are freshly computed comparison and actual cycle mappings. Returns a
    diagnostics dictionary and per-cycle detail without mutating inputs. Missing
    channels are reported separately from residuals; observation independence is
    never assumed when calibration provenance is absent. No exceptions for missing
    scalar data; this function neither fits nor changes chemistry.
    """
    actual = {row.get("cycle_id"): row for row in actual_rows}
    counts = Counter({key: 0 for key in ("good", "watch", "high", "unavailable")})
    coverage = Counter()
    completeness = Counter()
    sources = Counter()
    details = []
    for row in comparisons:
        source = actual.get(row.get("cycle_id"), {})
        measured = finite(source.get("actual_observed_ph"))
        if measured is None:
            provenance = (
                "Calibrated trajectory"
                if source.get("headline_ph_source") == "calibrated"
                else "Calculated trajectory"
            )
        elif finite(source.get("analysis_anchor_measured_ph")) is not None:
            provenance = "Measured calibration anchor (not independent)"
        elif source.get("measurement_independent") is True:
            provenance = "Independent measured pH"
        else:
            provenance = "Measured pH (independence unverified)"
        sources[provenance] += 1
        ph_flag = row.get("ph_alignment_flag", "sparse_reference")
        coverage[row.get("reference_coverage_flag", "unavailable")] += 1
        missing = [
            name
            for name, key in (
                ("pH", "reference_co2_aligned_ph"),
                ("HCO3-", "reference_hco3_pct"),
                ("CO3^2-", "reference_co3_pct"),
            )
            if finite(row.get(key)) is None
        ]
        completeness["missing" if missing else "complete"] += 1
        delta = finite(row.get("delta_co2_ph")) if ph_flag == "ok" else None
        status = severity(delta)
        counts[status.lower()] += 1
        details.append(
            {
                **row,
                "delta_co2_ph": delta,
                "absolute_co2_ph": abs(delta) if delta is not None else None,
                "residual_severity": status,
                "missing_channels": missing,
                "provenance": provenance,
            }
        )
    return {
        "rows": details,
        "severity_counts": dict(counts),
        "coverage": dict(coverage),
        "completeness": dict(completeness),
        "sources": dict(sources),
        "cycle": residual_statistics([row.get("delta_cycle_ph") for row in details]),
        "co2": residual_statistics([row.get("delta_co2_ph") for row in details]),
    }
