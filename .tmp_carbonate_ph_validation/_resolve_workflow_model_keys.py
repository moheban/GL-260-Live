def _resolve_workflow_model_keys(
    self, workflow_key: str, form_data: Optional[Dict[str, Any]] = None
) -> Tuple[str, str, bool]:
    """Resolve model keys from a frozen form or the live shared controls.

    Takes a workflow name and optional saved form; returns speciation/pH
    keys and the linking flag. A supplied form retains its historical model
    choices. New runs read the visible selectors before cached attributes,
    so a stale form or tab cannot silently restore Debye-Huckel. No writes;
    absent controls/invalid keys retain the registered-model fallback.
    """
    spec_attr, ph_attr, use_attr = self._workflow_model_attribute_keys(workflow_key)
    setting_spec, setting_ph, setting_use = self._workflow_model_setting_keys(
        workflow_key
    )
    if form_data is None:
        controls = getattr(self, "_workflow_model_vars", {}).get(workflow_key, {})
        display_map = getattr(self, "_workflow_model_display_map", {})
        if controls:
            form_data = {}
            for control_key, setting_key in (
                ("spec_var", setting_spec),
                ("ph_var", setting_ph),
            ):
                variable = controls.get(control_key)
                if variable is not None:
                    value = variable.get()
                    key = display_map.get(value)
                    if key:
                        form_data[setting_key] = key
            linked = controls.get("use_same_var")
            if linked is not None:
                form_data[setting_use] = bool(linked.get())
    use_same = None
    if isinstance(form_data, dict):
        use_same = form_data.get(setting_use.replace("sol_", ""))
        if use_same is None:
            use_same = form_data.get(setting_use)
    if use_same is None:
        use_same = bool(getattr(self, use_attr, True))
    spec_key = None
    ph_key = None
    if isinstance(form_data, dict):
        spec_key = form_data.get(setting_spec.replace("sol_", ""))
        ph_key = form_data.get(setting_ph.replace("sol_", ""))
        if spec_key is None:
            spec_key = form_data.get(setting_spec)
        if ph_key is None:
            ph_key = form_data.get(setting_ph)
    if not spec_key:
        spec_key = getattr(self, spec_attr, None)
    if not ph_key:
        ph_key = getattr(self, ph_attr, None)
    spec_key = self._normalize_speciation_model_key(
        spec_key, fallback=getattr(self, "_sol_model_key", None)
    )
    if use_same:
        ph_key = spec_key
    else:
        ph_key = self._normalize_speciation_model_key(ph_key, fallback=spec_key)
    return spec_key, ph_key, bool(use_same)
