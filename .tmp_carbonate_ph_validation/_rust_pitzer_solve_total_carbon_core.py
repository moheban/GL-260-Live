def _rust_pitzer_solve_total_carbon_core(
    total_carbon_m: float,
    total_sodium_m: float,
    pitzer_params: Mapping[str, Any],
    *,
    max_iter: int = 60,
) -> Optional[Dict[str, float]]:
    """Attempt the Rust NaOH-CO2 Pitzer planning core and sanitize output.

    Purpose:
        Bridge planning pH workflows to the Rust Pitzer total-carbon solver.
    Why:
        NaOH-CO2 planning trajectories repeatedly evaluate this chemistry core.
    Inputs:
        total_carbon_m: Total inorganic carbon molality.
        total_sodium_m: Total sodium molality.
        pitzer_params: Compact numeric Pitzer parameter dictionary.
        max_iter: Iteration limit for the root/outer-loop solve.
    Outputs:
        Optional normalized mapping with pH and key species molalities.
    Side Effects:
        May update cached Rust import error state when runtime failures occur.
    Exceptions:
        Extension invocation and payload-validation failures are swallowed.
    """
    kernel_name = "pitzer_solve_total_carbon_core"
    backend = _load_rust_backend()
    if backend is None:
        return None
    resolver = getattr(backend, "pitzer_solve_total_carbon_core", None)
    if not callable(resolver):
        return None
    payload: Any = _run_rust_kernel_with_timeout(
        kernel_name,
        lambda: resolver(
            float(total_carbon_m),
            float(total_sodium_m),
            dict(pitzer_params or {}),
            int(max(max_iter, 1)),
        ),
    )
    if payload is None or not isinstance(payload, Mapping):
        _mark_rust_kernel_session_unhealthy(
            kernel_name,
            reason="invalid_payload",
            details="non-mapping payload",
        )
        return None
    normalized = {
        "ph": _safe_rust_float(payload.get("ph"), float("nan")),
        "m_Na": _safe_rust_float(payload.get("m_Na"), float("nan")),
        "m_H": _safe_rust_float(payload.get("m_H"), float("nan")),
        "m_OH": _safe_rust_float(payload.get("m_OH"), float("nan")),
        "m_HCO3": _safe_rust_float(payload.get("m_HCO3"), float("nan")),
        "m_CO3": _safe_rust_float(payload.get("m_CO3"), float("nan")),
        "m_CO2": _safe_rust_float(payload.get("m_CO2"), float("nan")),
    }
    if any(
        not math.isfinite(value)
        for value in (normalized["ph"], normalized["m_Na"], normalized["m_H"])
    ):
        _mark_rust_kernel_session_unhealthy(
            kernel_name,
            reason="invalid_payload",
            details="non-finite core payload values",
        )
        return None
    if any(
        (not math.isfinite(value) or value < 0.0)
        for key, value in normalized.items()
        if key != "ph"
    ):
        _mark_rust_kernel_session_unhealthy(
            kernel_name,
            reason="invalid_payload",
            details="negative or non-finite species payload values",
        )
        return None
    if total_carbon_m > 0 and normalized["m_HCO3"] <= 0:
        _mark_rust_kernel_session_unhealthy(
            kernel_name,
            reason="carbonate_equilibrium_contract_mismatch",
            details="Native state omitted hydrolysis; using Python equilibrium.",
        )
        return None
    reactive_carbon_resolver = getattr(
        _NAOH_PITZER_MODULE,
        "_effective_reactive_carbon",
        None,
    )
    if callable(reactive_carbon_resolver):
        expected_reactive_carbon = _safe_float(
            reactive_carbon_resolver(float(total_carbon_m), float(total_sodium_m))
        )
        returned_reactive_carbon = (
            normalized["m_HCO3"] + normalized["m_CO3"] + normalized["m_CO2"]
        )
        carbon_tolerance = max(
            1e-8,
            abs(float(expected_reactive_carbon or 0.0)) * 1e-6,
        )
        # Reject stale native extensions that still apply the former hard
        # aqueous-carbon cap; Python fallback then preserves endpoint continuity.
        if (
            expected_reactive_carbon is None
            or abs(returned_reactive_carbon - expected_reactive_carbon)
            > carbon_tolerance
        ):
            _mark_rust_kernel_session_unhealthy(
                kernel_name,
                reason="reactive_carbon_contract_mismatch",
                details=(
                    f"expected={expected_reactive_carbon!r}, "
                    f"returned={returned_reactive_carbon:.12g}"
                ),
            )
            return None
    return normalized
