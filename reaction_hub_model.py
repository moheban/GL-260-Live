"""Reaction Hub trace balances and visual reaction definitions, independent of Tk."""

import math
from dataclasses import asdict

import numpy as np

R_L_ATM = 0.082057338
PSI_PER_ATM = 14.6959
Z_MODE_AUTO = "Auto (selected gas)"
Z_MODE_MANUAL = "Manual"
REACTOR_DEFAULTS = {
    "volume_l": "1",
    "liquid_l": "0",
    "pressure": "",
    "temperature": "",
    "pressure_unit": "psig",
    "temperature_unit": "C",
    "atmosphere_atm": "1",
    "z": "1",
    "z_mode": Z_MODE_MANUAL,
    "gas_fraction": "1",
    "enabled": True,
}
PRESSURE_FACTORS = {
    "psig": 1 / PSI_PER_ATM,
    "psia": 1 / PSI_PER_ATM,
    "bar(g)": 1 / 1.01325,
    "bar(a)": 1 / 1.01325,
    "kPa(g)": 1 / 101.325,
    "kPa(a)": 1 / 101.325,
    "atm(a)": 1.0,
}


def finite_number(value, label, *, minimum=None, positive=False):
    """Parse a finite scalar for safe balances; return float or raise ValueError.

    value is text/numeric, label names the input, minimum is inclusive, positive
    excludes zero. No state changes; invalid numbers retain an actionable label.
    """
    try:
        result = float(value)
    except (ValueError, TypeError) as exc:
        raise ValueError(f"{label}: enter a number.") from exc
    if not math.isfinite(result) or (minimum is not None and result < minimum):
        raise ValueError(f"{label}: enter a finite value >= {minimum}.")
    if positive and result <= 0:
        raise ValueError(f"{label}: must be greater than zero.")
    return result


def time_hours_scale(x_label):
    """Return hours per explicit axis unit, or None for ambiguous/non-time axes.

    x_label is a string from Cycle Analysis. Pure parser; unknown units never
    produce invented mol/hour rates. Bare 'Time' is deliberately insufficient.
    """
    value = str(x_label).lower().strip()
    if "minute" in value or "(min)" in value or "[min]" in value:
        return 1 / 60
    if "second" in value or "(s)" in value or "[s]" in value or "(sec)" in value:
        return 1 / 3600
    if "hour" in value or "(h)" in value or "[h]" in value or "(hr)" in value:
        return 1.0
    if "day" in value or "(d)" in value:
        return 24.0
    return None


def selected_gas_model(template, presets):
    """Match a reaction's gas formula to the existing pure-gas VDW presets.
    template is a reaction dataclass, presets maps labels to property dictionaries
    (a in L² atm/mol², b in L/mol). Returns a private gas/property mapping or None
    for an unsupported formula. Does not change selection or settings; malformed
    property values raise ValueError rather than using another gas's constants.
    """
    gas = next(
        (s for s in template.species if s.species_id == template.gas_species_id), None
    )
    if gas is None:
        return None
    subscripts = str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789")
    formula = str(gas.formula).translate(subscripts).replace(" ", "")
    for properties in presets.values():
        if (
            not properties
            or str(properties.get("formula", "")).translate(subscripts).replace(" ", "")
            != formula
        ):
            continue
        return {
            "name": gas.name,
            "formula": gas.formula,
            "a": finite_number(properties.get("a"), "Gas VDW a", minimum=0),
            "b": finite_number(properties.get("b"), "Gas VDW b", positive=True),
            "model": "van der Waals gas root",
        }
    return None


def gas_compressibility_z(pressure_atm, temperature_k, gas_model):
    """Return pure-gas VDW Z values at the supplied absolute P/T endpoints.
    P (atm) and T (K) are aligned arrays; gas_model supplies a (L² atm/mol²) and
    b (L/mol). Solves only the requested endpoints and chooses the largest real Z
    root, the low-density gas branch. Returns a same-shaped float array; no state
    mutation. Invalid P/T, constants or absence of a physical gas root raises
    ValueError. This estimate does not model gas mixtures or phase equilibrium.
    """
    pressure = np.asarray(pressure_atm, dtype=float)
    temperature = np.asarray(temperature_k, dtype=float)
    if pressure.shape != temperature.shape or not (
        np.all(np.isfinite(pressure) & (pressure > 0))
        and np.all(np.isfinite(temperature) & (temperature > 0))
    ):
        raise ValueError(
            "Automatic Z requires aligned positive absolute P/T endpoints."
        )
    a = finite_number(gas_model.get("a"), "Gas VDW a", minimum=0)
    b = finite_number(gas_model.get("b"), "Gas VDW b", positive=True)
    result = np.empty(pressure.size)
    # The VDW cubic in Z avoids solving on the full workbook. Largest real root
    # selects the vapor branch; Z > B enforces positive free molar volume.
    for i, (p, t) in enumerate(zip(pressure.flat, temperature.flat, strict=True)):
        reduced_a = a * p / (R_L_ATM * t) ** 2
        reduced_b = b * p / (R_L_ATM * t)
        roots = np.roots([1, -(1 + reduced_b), reduced_a, -reduced_a * reduced_b])
        physical = [
            float(root.real)
            for root in roots
            if abs(root.imag) <= 1e-9 and root.real > reduced_b
        ]
        if not physical:
            raise ValueError(
                "The selected gas has no physical VDW gas root at this P/T."
            )
        result[i] = max(physical)
    return result.reshape(pressure.shape)


def cycle_inventory_drop(
    pressure_atm,
    temperature_k,
    intervals,
    volume_l,
    z=1.0,
    gas_fraction=1.0,
    native=None,
    *,
    endpoint_z=None,
):
    """Return signed molar inventory changes for isolated peak/trough intervals.
    P is absolute atm, T is kelvin, intervals are integer sample-index pairs,
    volume_l is gas headspace L, z is a fixed compressibility factor and
    gas_fraction is the constant reactant-gas fraction. Negative changes remain
    visible to flag heating/feed/invalid intervals. Native output is checked
    against vectorized Python, with Python used on any missing/unhealthy kernel.
    Returns (numpy array in mol, backend label); no data mutation. Invalid units,
    indices, or nonphysical endpoints raise ValueError rather than invent uptake.
    Optional endpoint_z is an (interval count, 2) Z array for automatic gas/P/T
    correction. Older native modules lacking this argument fall back to Python.
    """
    pressure = np.asarray(pressure_atm, dtype=float)
    temperature = np.asarray(temperature_k, dtype=float)
    bounds = np.asarray(intervals, dtype=int).reshape((-1, 2))
    volume = finite_number(volume_l, "Headspace (L)", positive=True)
    z = finite_number(z, "Compressibility Z", positive=True)
    fraction = finite_number(gas_fraction, "Reactant-gas fraction", positive=True)
    if fraction > 1:
        raise ValueError("Reactant-gas fraction must be <= 1.")
    if pressure.ndim != 1 or pressure.shape != temperature.shape:
        raise ValueError(
            "Pressure and temperature must be aligned one-dimensional traces."
        )
    if not len(bounds):
        raise ValueError("Assign at least one imported cycle to the reactor.")
    if np.any(bounds < 0) or np.any(bounds >= len(pressure)):
        raise ValueError(
            "Cycle boundaries do not match the loaded trace. Re-import cycles."
        )
    if np.any(bounds[:, 1] <= bounds[:, 0]):
        raise ValueError("Each cycle must end after its peak sample.")
    endpoints_p, endpoints_t = pressure[bounds], temperature[bounds]
    if (
        not np.all(np.isfinite(endpoints_p))
        or not np.all(np.isfinite(endpoints_t))
        or np.any(endpoints_p <= 0)
        or np.any(endpoints_t <= 0)
    ):
        raise ValueError(
            "Cycle endpoints need finite positive absolute pressure "
            "and kelvin temperature."
        )
    # Compare inventory at the two endpoints; summing every downward fluctuation
    # would count noise as consumption and overestimate product formation.
    z_values = np.asarray(endpoint_z, dtype=float) if endpoint_z is not None else z
    if endpoint_z is not None and (
        z_values.shape != endpoints_p.shape
        or not np.all(np.isfinite(z_values) & (z_values > 0))
    ):
        raise ValueError("Endpoint Z must contain two positive values per cycle.")
    inventory = endpoints_p * volume * fraction / (R_L_ATM * endpoints_t * z_values)
    fallback = inventory[:, 0] - inventory[:, 1]
    if callable(native):
        try:
            # Marshal only selected endpoints, not millions of unused trace rows.
            # Compact indices keep the native contract identical while avoiding
            # full-workbook Python-list copies for every reactor calculation.
            compact_bounds = [(i * 2, i * 2 + 1) for i in range(len(bounds))]
            arguments = (
                endpoints_p.reshape(-1).tolist(),
                endpoints_t.reshape(-1).tolist(),
                compact_bounds,
                volume,
                z,
                fraction,
            )
            if endpoint_z is not None:
                arguments += (z_values.reshape(-1).tolist(),)
            result = np.asarray(native(*arguments), dtype=float)
            if result.shape == fallback.shape and np.allclose(
                result, fallback, rtol=1e-10, atol=1e-12
            ):
                return result, "rust"
        except Exception:
            # Old extension builds and failed kernels must leave analysis usable.
            pass
    return fallback, "python"


def analyze_reactors(
    reactors, columns, cycle_payload, *, x_label="Cycle", native=None, gas_model=None
):
    """Build a private cycle payload from reactor-specific trace assignments.
    reactors contains geometry, unit choices and selected cycle IDs; columns maps
    Columns-tab names to row-aligned numeric arrays; cycle_payload supplies global
    peak/trough indices, optionally in trace_cycles keyed by pressure column.
    Charges represent one reaction-wide material inventory. Trace-scoped rows keep
    source IDs in provenance and receive unique chronological output cycle IDs.
    Returns (cloned payload, per-reactor audit rows, warnings). Source data and
    imported cycle amounts are untouched. Invalid, overlapping, duplicated or
    missing assignments raise ValueError to prevent silent partial totals.
    gas_model optionally supplies selected-reactant gas VDW properties for
    reactors in automatic Z mode. Legacy reactors retain fixed manual Z; automatic
    mode requires a supported pure gas. Audit rows retain endpoint Z and model.
    """
    raw_cycles = list((cycle_payload or {}).get("cycle_transfer") or [])
    trace_cycles = (cycle_payload or {}).get("trace_cycles")
    if not raw_cycles and not trace_cycles:
        raise ValueError(
            "Import completed Cycle Analysis cycles before analyzing reactors."
        )
    events, audit, warnings, claimed = {}, [], [], {}
    for reactor in reactors:
        if not reactor.get("enabled", True):
            continue
        name = reactor.get("name") or "Reactor"
        total = finite_number(
            reactor.get("volume_l"), f"{name} vessel volume", positive=True
        )
        liquid = finite_number(
            reactor.get("liquid_l", 0), f"{name} displacement", minimum=0
        )
        if liquid >= total:
            raise ValueError(
                f"{name}: liquid + internals must be less than vessel volume."
            )
        p_name, t_name = reactor.get("pressure"), reactor.get("temperature")
        # IDs restart for each pressure trace; never resolve a reactor against
        # another signal's cycle numbers or combine asynchronous cycle endpoints.
        source_rows = (
            trace_cycles.get(p_name, []) if trace_cycles is not None else raw_cycles
        )
        by_id = {str(row.get("cycle_id")): row for row in source_rows}
        if len(by_id) != len(source_rows):
            raise ValueError(f"{name}: imported cycle IDs are not unique for {p_name}.")
        if reactor.get("cycle_pressure", p_name) != p_name:
            raise ValueError(
                f"{name}: pressure trace changed; assign its cycles again."
            )
        if p_name not in columns:
            raise ValueError(f"{name}: assign a pressure trace from Columns.")
        if t_name not in columns:
            raise ValueError(f"{name}: assign a temperature trace from Columns.")
        unit = reactor.get("pressure_unit", "psig")
        if unit not in PRESSURE_FACTORS:
            raise ValueError(f"{name}: choose an explicit pressure unit.")
        atmosphere = finite_number(
            reactor.get("atmosphere_atm", 1),
            f"{name} atmospheric pressure",
            positive=True,
        )
        pressure = np.asarray(columns[p_name], dtype=float) * PRESSURE_FACTORS[unit]
        if unit.endswith("g") or unit.endswith("(g)"):
            pressure = pressure + atmosphere
        temperature = np.asarray(columns[t_name], dtype=float)
        t_unit = reactor.get("temperature_unit", "C")
        if t_unit == "C":
            temperature = temperature + 273.15
        elif t_unit == "F":
            temperature = (temperature - 32) * 5 / 9 + 273.15
        elif t_unit != "K":
            raise ValueError(f"{name}: choose C, K, or F for temperature.")
        chosen = [str(value) for value in reactor.get("cycles", [])]
        if not chosen:
            raise ValueError(
                f"{name}: no cycles assigned. Open Assign cycles and Apply cycles."
            )
        if len(set(chosen)) != len(chosen):
            raise ValueError(
                f"{name}: duplicate cycle selections; assign cycles again."
            )
        if any(key not in by_id for key in chosen):
            raise ValueError(
                f"{name}: saved cycle assignments are stale. Assign current cycles."
            )
        rows = [by_id[key] for key in chosen]
        intervals = []
        for row in rows:
            start = finite_number(
                row.get("peak_index"), f"{name} cycle peak index", minimum=0
            )
            end = finite_number(
                row.get("trough_index"), f"{name} cycle trough index", minimum=0
            )
            if int(start) != start or int(end) != end:
                raise ValueError("Cycle sample indices must be integers.")
            interval = (int(start), int(end))
            # A pressure signal observes one gas inventory. Reusing overlapping
            # intervals under a second reactor name would duplicate consumption.
            claimed.setdefault(p_name, []).append(interval)
            intervals.append(interval)
        z_mode = reactor.get("z_mode", Z_MODE_MANUAL)
        if z_mode not in (Z_MODE_MANUAL, Z_MODE_AUTO):
            raise ValueError(f"{name}: choose automatic or manual Z.")
        endpoint_z = None
        if z_mode == Z_MODE_AUTO:
            if gas_model is None:
                raise ValueError(
                    f"{name}: no gas model for the selected reactant gas; use Manual Z."
                )
            if finite_number(reactor.get("gas_fraction", 1), "Gas fraction") != 1:
                raise ValueError(
                    f"{name}: automatic Z supports pure gas; "
                    "use Manual Z for a mixture."
                )
            # Validate before indexing: stale cycle samples must be reported as
            # assignment errors instead of escaping as NumPy indexing failures.
            bounds = np.asarray(intervals, dtype=int)
            if pressure.shape != temperature.shape or np.any(bounds >= len(pressure)):
                raise ValueError("Cycle boundaries do not match the loaded P/T traces.")
            endpoint_z = gas_compressibility_z(
                pressure[bounds], temperature[bounds], gas_model
            )
            warnings.append(
                f"{name}: automatic Z uses the pure-gas "
                "van der Waals gas-root estimate "
                f"for {gas_model['name']}; phase equilibrium is not modeled."
            )
        fixed_z = reactor.get("z", 1) if z_mode == Z_MODE_MANUAL else 1.0
        drops, backend = cycle_inventory_drop(
            pressure,
            temperature,
            intervals,
            total - liquid,
            fixed_z,
            reactor.get("gas_fraction", 1),
            native,
            endpoint_z=endpoint_z,
        )
        reactor_total, observations = 0.0, []
        for index, (row, drop, (start, end)) in enumerate(
            zip(rows, drops, intervals, strict=True)
        ):
            if drop < -1e-10:
                raise ValueError(
                    f"{name}, cycle {row['cycle_id']}: gas inventory increases; "
                    "check cycle bounds, feeds, units, and temperature."
                )
            amount = max(float(drop), 0.0)
            reactor_total += amount
            key = (
                (p_name, str(row["cycle_id"]))
                if trace_cycles is not None
                else str(row["cycle_id"])
            )
            event = events.setdefault(
                key,
                {
                    **row,
                    "source_cycle_id": row["cycle_id"],
                    "pressure_trace": p_name,
                    "selected_moles": 0.0,
                    "reactors": [],
                    "pressure_slope_psi_per_hour": None,
                    "uptake_rate_psi_per_hour": None,
                },
            )
            event["selected_moles"] += amount
            event["reactors"].append(name)
            scale = time_hours_scale(row.get("x_label") or x_label)
            elapsed = None
            if (
                scale is not None
                and row.get("end_x") is not None
                and row.get("start_x") is not None
            ):
                elapsed = (float(row["end_x"]) - float(row["start_x"])) * scale
            rate = None
            if elapsed is not None and elapsed > 0:
                rate = (pressure[start] - pressure[end]) * PSI_PER_ATM / elapsed
            if len(event["reactors"]) == 1:
                event["uptake_rate_psi_per_hour"] = rate
                event["pressure_slope_psi_per_hour"] = (
                    -rate if rate is not None else None
                )
            else:
                # PSI rates for distinct vessels cannot be summed meaningfully.
                event["uptake_rate_psi_per_hour"] = None
                event["pressure_slope_psi_per_hour"] = None
            observations.append(
                {
                    **row,
                    "cycle_id": row["cycle_id"],
                    "pressure_trace": p_name,
                    "reactor_id": reactor.get("id"),
                    "reactor": name,
                    "uptake_rate_psi_per_hour": rate,
                    "pressure_slope_psi_per_hour": -rate if rate is not None else None,
                    "peak_index": start,
                    "trough_index": end,
                    "start_pressure_atm": pressure[start],
                    "end_pressure_atm": pressure[end],
                    "start_temperature_k": temperature[start],
                    "end_temperature_k": temperature[end],
                    "start_z": float(endpoint_z[index, 0])
                    if endpoint_z is not None
                    else float(fixed_z),
                    "end_z": float(endpoint_z[index, 1])
                    if endpoint_z is not None
                    else float(fixed_z),
                    "uptake_mol": amount,
                    "uptake_rate_mol_per_hour": amount / elapsed
                    if elapsed and elapsed > 0
                    else None,
                }
            )
        audit.append(
            {
                **reactor,
                "headspace_l": total - liquid,
                "uptake_mol": reactor_total,
                "backend": backend,
                "z_mode": z_mode,
                "gas_model": dict(gas_model) if endpoint_z is not None else None,
                "cycle_count": len(rows),
                "observations": observations,
            }
        )
    if not audit:
        raise ValueError("Add and enable at least one reactor.")
    # Sort once per signal instead of comparing every pair of cycle intervals.
    # This keeps validation practical for long runs with thousands of cycles.
    for signal, intervals in claimed.items():
        intervals.sort()
        if any(
            later[0] < earlier[1]
            for earlier, later in zip(intervals, intervals[1:], strict=False)
        ):
            raise ValueError(f"overlapping cycles reuse pressure trace '{signal}'.")
    cumulative, rows = 0.0, []
    ordered = sorted(events.values(), key=lambda row: float(row["trough_index"]))
    for index, row in enumerate(ordered, start=1):
        cumulative += row["selected_moles"]
        rows.append(
            {
                **row,
                "cycle_id": index if trace_cycles is not None else row["cycle_id"],
                "moles_ideal": row["selected_moles"],
                "moles_vdw": None,
                "cumulative_moles": cumulative,
                "x_label": row.get("x_label") or x_label,
                "moles_basis": "reactor_temperature_corrected",
            }
        )
    warnings.append(
        "Gas inventory loss is estimated uptake: leakage, dissolution, vapor "
        "pressure changes, feeds and side reactions are not separated. "
        "Product and completion assume the defined stoichiometry and selectivity."
    )
    return (
        {
            **cycle_payload,
            "cycle_transfer": rows,
            "total_moles_vdw": None,
            "total_moles_ideal": cumulative,
        },
        audit,
        warnings,
    )


def methyl_formate_definition():
    """Return the standalone catalytic carbonylation template payload.

    No inputs, effects or exceptions. Methanol + CO forms methyl formate;
    sodium methoxide is retained as catalyst rather than consumed stoichiometrically.
    """
    return {
        "template_id": "methanol_co_methyl_formate",
        "name": "Methyl formate · CO carbonylation",
        "version": "1.0",
        "readonly": True,
        "reaction_family": "CO carbonylation",
        "description": "Methanol + CO → methyl formate, catalyzed by sodium methoxide. "
        "Pressure-derived product is a stoichiometric estimate, not an assay.",
        "gas_species_id": "carbon_monoxide",
        "species": [
            {
                "species_id": "methanol",
                "name": "Methanol",
                "formula": "CH4O",
                "phase": "liquid",
                "role": "reactant",
                "molar_mass_g_mol": 32.042,
            },
            {
                "species_id": "carbon_monoxide",
                "name": "Carbon monoxide",
                "formula": "CO",
                "phase": "gas",
                "role": "reactant_gas",
                "molar_mass_g_mol": 28.0101,
            },
            {
                "species_id": "methyl_formate",
                "name": "Methyl formate",
                "formula": "C2H4O2",
                "phase": "liquid",
                "role": "product",
                "molar_mass_g_mol": 60.052,
            },
            {
                "species_id": "sodium_methoxide",
                "name": "Sodium methoxide",
                "formula": "CH3ONa",
                "phase": "solution",
                "role": "catalyst",
                "molar_mass_g_mol": 54.024,
            },
        ],
        "steps": [
            {
                "step_id": "carbonylation",
                "name": "Methanol carbonylation",
                "stoichiometry": {
                    "methanol": -1,
                    "carbon_monoxide": -1,
                    "methyl_formate": 1,
                },
            }
        ],
        "input_fields": [
            {
                "field_id": "methanol_mass_g",
                "label": "Methanol charge",
                "units": "g",
                "required": True,
                "target_species_id": "methanol",
                "quantity": "mass_g",
                "group": "charge",
            },
            {
                "field_id": "catalyst_mass_g",
                "label": "Sodium methoxide catalyst",
                "units": "g",
                "target_species_id": "sodium_methoxide",
                "quantity": "mass_g",
                "group": "charge",
            },
            {
                "field_id": "actual_product_mass_g",
                "label": "Isolated methyl formate",
                "units": "g",
                "target_species_id": "methyl_formate",
                "quantity": "actual_mass_g",
                "group": "results",
            },
        ],
        "yield_basis": {
            "product_species_id": "methyl_formate",
            "target_reactant_species_id": "methanol",
            "actual_mass_field_id": "actual_product_mass_g",
        },
        "equation_display": ["CH3OH + CO → HCOOCH3   (NaOCH3 catalyst)"],
    }


def nitrobenzene_13c6_hydrogenation_definition():
    """Return the built-in 13C6 nitrobenzene/Pd-C hydrogenation payload.

    No inputs, side effects or expected exceptions; returns a fresh JSON-safe
    mapping for the shared Python/Rust stoichiometric solver. Six labeled carbon
    atoms are retained in aniline. Pd/C is a supported catalyst with no defined
    composite molar mass; its optional charge is recorded in grams only.
    """
    return {
        "template_id": "nitrobenzene_13c6_to_aniline",
        "name": "13C6 Aniline · Pd/C hydrogenation",
        "version": "1.0",
        "readonly": True,
        "reaction_family": "H2 hydrogenation",
        "description": "13C6 Nitrobenzene + 3 H2 → 13C6 Aniline + 2 H2O, "
        "catalyzed by Pd/C. All six carbon labels are retained. "
        "Pressure-derived product is a stoichiometric estimate, not an assay.",
        "gas_species_id": "hydrogen",
        "species": [
            {
                "species_id": "nitrobenzene_13c6",
                "name": "13C6 Nitrobenzene",
                "formula": "[13C]6H5NO2",
                "phase": "liquid",
                "role": "reactant",
                # Average H/N/O masses with six 13C atoms, not natural carbon.
                "molar_mass_g_mol": 129.13513,
            },
            {
                "species_id": "hydrogen",
                "name": "Hydrogen",
                "formula": "H2",
                "phase": "gas",
                "role": "reactant_gas",
                "molar_mass_g_mol": 2.016,
            },
            {
                "species_id": "aniline_13c6",
                "name": "13C6 Aniline",
                "formula": "[13C]6H7N",
                "phase": "liquid",
                "role": "product",
                "molar_mass_g_mol": 99.15313,
            },
            {
                "species_id": "water",
                "name": "Water",
                "formula": "H2O",
                "phase": "liquid",
                "role": "byproduct",
                "molar_mass_g_mol": 18.015,
            },
            {
                "species_id": "pd_c",
                "name": "Pd/C",
                "formula": "Pd/C",
                "phase": "solid",
                "role": "catalyst",
                # Zero denotes an unspecified composite MW, never Pd/C moles.
                "molar_mass_g_mol": 0.0,
            },
        ],
        "steps": [
            {
                "step_id": "hydrogenation",
                "name": "Nitro group hydrogenation",
                "stoichiometry": {
                    "nitrobenzene_13c6": -1,
                    "hydrogen": -3,
                    "aniline_13c6": 1,
                    "water": 2,
                },
            }
        ],
        "input_fields": [
            {
                "field_id": "nitrobenzene_mass_g",
                "label": "13C6 Nitrobenzene charge",
                "units": "g",
                "required": True,
                "target_species_id": "nitrobenzene_13c6",
                "quantity": "mass_g",
                "group": "charge",
            },
            {
                "field_id": "catalyst_mass_g",
                "label": "Pd/C catalyst charge",
                "units": "g",
                "quantity": "scalar",
                "tooltip": "Total supported Pd/C mass; recorded only. "
                "Catalyst loading and composite molar mass are unspecified.",
                "group": "charge",
            },
            {
                "field_id": "actual_product_mass_g",
                "label": "Isolated 13C6 Aniline",
                "units": "g",
                "target_species_id": "aniline_13c6",
                "quantity": "actual_mass_g",
                "group": "results",
            },
        ],
        "yield_basis": {
            "product_species_id": "aniline_13c6",
            "target_reactant_species_id": "nitrobenzene_13c6",
            "actual_mass_field_id": "actual_product_mass_g",
        },
        "equation_display": [
            "[13C]6H5NO2 + 3 H2 → [13C]6H7N + 2 H2O   (Pd/C catalyst)"
        ],
    }


def template_payload(template):
    """Convert a dataclass template into editable JSON data without mutating it.

    Takes a ReactionTemplate; returns its recursively copied mapping. Type errors
    propagate to the editor. The original definition remains available unchanged.
    """
    return asdict(template)
