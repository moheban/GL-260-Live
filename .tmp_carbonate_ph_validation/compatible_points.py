def compatible_points(record, model_key, context):
    """Return saved knots only for matching model, NaOH, volume and temperature.

    Inputs are a stored record and current model/context mappings in g, L and C.
    Returns a new list; missing/invalid/mismatched state returns no calibration.
    This conservative gate prevents unrelated runs inheriting cycle-index fits.
    Water mass and model basis must also match when present, because stored
    residuals cannot be reused after changing the solvent basis or equilibrium
    equations. No state is changed; malformed persisted values do not raise.
    """
    try:
        if record.get("model_key") != model_key:
            return []
        if record.get("ph_model_basis") != context.get("ph_model_basis"):
            return []
        if (
            record.get("water_mass_g") is not None
            or context.get("water_mass_g") is not None
        ):
            if not math.isclose(
                float(record["water_mass_g"]),
                float(context["water_mass_g"]),
                rel_tol=1e-6,
                abs_tol=1e-6,
            ):
                return []
        for key in ("naoh_mass_g", "solution_volume_l", "temperature_c"):
            if not math.isclose(
                float(record[key]), float(context[key]), rel_tol=1e-6, abs_tol=1e-6
            ):
                return []
        points = list(record.get("points") or [])
        response_ph(0.0, 7.0, points)
        return points
    except (KeyError, TypeError, ValueError, OverflowError):
        return []
