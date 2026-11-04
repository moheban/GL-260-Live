finite_pitzer_analysis = bool(
    workflow_key in {"Planning", "Analysis"}
    and selected_model_key == ph_model_key
    and isinstance(selected_model, NaohCo2PitzerHmwModel)
    and not reprocessing_mode
)
live_controls = getattr(self, "_workflow_model_vars", {}).get(workflow)
spec_key, ph_key, use_same = self._resolve_workflow_model_keys(
    workflow, None if live_controls else form_data
)
if (current_spec, current_ph, current_use) != (
    resolved_spec,
    resolved_ph,
    resolved_use_same,
):
    self._sol_last_form_data = None
ph_response_basis = "water_mass_finite_carbonate_equilibrium"
context["ph_model_basis"] = getattr(model, "ph_response_basis", None)
planning_context = {"ph_model_basis": getattr(ph_model, "ph_response_basis", None)}
