def _predict_planning_ph_for_model(
    model: Optional[SpeciationModel],
    *,
    planning_context: Dict[str, Any],
    cumulative_co2_moles: float,
    cycle_index: int,
    fallback_ph: Optional[float] = None,
) -> Tuple[Optional[float], Optional[Dict[str, float]], Optional[str], Optional[str]]:
    """Predict pH at cumulative CO2 mol, optionally using a learned response.

    Takes a model, chemistry context, one-based cycle and optional fallback pH.
    Returns pH, uncalibrated model species, source and warning. Compatible
    response knots in context adjust pH only, including endpoint inversion.
    No inventory is changed; model failures return the supplied fallback and
    warning. Invalid response knots raise ValueError rather than corrupt doses.
    """
    source = "ledger" if fallback_ph is not None else None
    if model is None:
        return fallback_ph, None, source, None
    predictor = getattr(model, "predict_planning_ph", None)
    if not callable(predictor):
        return fallback_ph, None, source, None
    try:
        result = predictor(
            planning_context=planning_context,
            cumulative_co2_moles=cumulative_co2_moles,
            cycle_index=cycle_index,
        )
    except Exception as exc:
        warning = f"Planning pH model failed: {exc}"
        return fallback_ph, None, source, warning
    ph_value = None
    species = None
    if isinstance(result, tuple):
        if result:
            ph_value = result[0]
        if len(result) > 1:
            species = result[1]
    else:
        ph_value = result
    if ph_value is None or not math.isfinite(ph_value):
        warning = "Planning pH model returned an invalid pH value."
        return fallback_ph, species, source, warning
    points = planning_context.get("ph_response_points") or []
    if points:
        from ph_anchor_calibration import observed_response_ph

        backend = (
            _load_rust_backend() if _current_rust_backend_mode() != "python" else None
        )
        ph_value = observed_response_ph(
            cumulative_co2_moles,
            ph_value,
            points,
            planning_context.get("ph_observation_points") or [],
            getattr(backend, "ph_anchor_response_core", None),
        )
        source = "measured_anchor_response"
    else:
        source = "planning_model"
    return float(ph_value), species, source, None
