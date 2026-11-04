def _water_ml_from_context(self, planning_context: Dict[str, Any]) -> Optional[float]:
    """Return the solver's water-equivalent mL from entered solvent grams.

    The legacy solver divides this value by 1000 to obtain kg water, so
    explicit water grams must be passed unchanged, without a density or
    solution-volume conversion. Context accepts g and L. Missing mass uses
    the historical dilute-volume estimate; invalid values return None.
    Pure conversion: no input, UI, or settings mutation.
    """
    water_mass_g = _safe_float(planning_context.get("water_mass_g"))
    if water_mass_g is not None:
        return (
            water_mass_g if math.isfinite(water_mass_g) and water_mass_g > 0 else None
        )
    volume_l = _safe_float(planning_context.get("solution_volume_l"))
    if volume_l is not None and math.isfinite(volume_l) and volume_l > 0:
        return volume_l * 1000.0
    return None
