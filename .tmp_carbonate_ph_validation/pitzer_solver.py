def solve_pH_for_total_carbon(
    CT_m: float, NaT_m: float, p: PitzerParams, max_iter: int = 60
) -> Tuple[float, Dict[str, float]]:
    """Solve focused Pitzer pH for cumulative CO2 and sodium inventories.

    Purpose:
        Calculate pH and Na/OH/HCO3/CO3/CO2 molalities for the NaOH-CO2 system.
    Why:
        Planning and Analysis workflows require a high-ionic-strength carbonate
        solve that also respects finite reactive uptake near bicarbonate capacity.
    Inputs:
        CT_m: Cumulative charged CO2 molality (mol/kg water).
        NaT_m: Total sodium molality (mol/kg water).
        p: Focused Pitzer interaction parameters.
        max_iter: Maximum activity-coefficient iterations.
    Outputs:
        Tuple of pH and a species-molality mapping.
    Side Effects:
        None.
    Exceptions:
        RuntimeError when a charge-balance root cannot be bracketed.
    """
    CT_m = _effective_reactive_carbon(CT_m, NaT_m)
    # Solve carbonate hydrolysis on both sides of the 2 OH : 1 CO2 point.
    # A stoichiometric OH remainder becomes zero there, but aqueous carbonate
    # still generates OH; the old shortcut produced an artificial acidic dip.
    # start with naive strongly basic guess
    comp = {"Na+": NaT_m, "H+": 1e-16, "OH-": NaT_m, "HCO3-": 0.0, "CO3-2": 0.0}
    gam, _ = pitzer_gammas(comp, p)

    for _ in range(max_iter):

        def resid(log10_mH: float, gam=gam) -> float:
            """Return molal charge residual at log10(H molality).

            Captures this iteration's activity coefficients for the bracketed
            root solve. Returns cation-minus-anion molality; no mutations.
            Numeric errors propagate to the enclosing equilibrium solve.
            """
            mH = 10**log10_mH
            aH = gam["H+"] * mH

            mOH = KW / (aH * gam["OH-"])
            # carbonate distribution from CT:
            if CT_m <= 0.0:
                mCO2 = mHCO3 = mCO3 = 0.0
            else:
                # ratios in molality using activities
                r1 = KA1 / (gam["H+"] * gam["HCO3-"] * mH)  # mHCO3 / mCO2
                r23 = (
                    KA2 * gam["HCO3-"] / (gam["H+"] * gam["CO3-2"] * mH)
                )  # mCO3 / mHCO3
                r2 = r1 * r23  # mCO3 / mCO2
                mCO2 = CT_m / (1.0 + r1 + r2)
                mHCO3 = r1 * mCO2
                mCO3 = r2 * mCO2

            return (NaT_m + mH) - (mOH + mHCO3 + 2.0 * mCO3)

        log_mH = _find_root_bisect_on_log10(resid, lo=-18.0, hi=0.0)
        mH = 10**log_mH
        aH = gam["H+"] * mH
        mOH = KW / (aH * gam["OH-"])

        if CT_m <= 0.0:
            mCO2 = mHCO3 = mCO3 = 0.0
        else:
            r1 = KA1 / (gam["H+"] * gam["HCO3-"] * mH)
            r23 = KA2 * gam["HCO3-"] / (gam["H+"] * gam["CO3-2"] * mH)
            r2 = r1 * r23
            mCO2 = CT_m / (1.0 + r1 + r2)
            mHCO3 = r1 * mCO2
            mCO3 = r2 * mCO2

        comp_new = {"Na+": NaT_m, "H+": mH, "OH-": mOH, "HCO3-": mHCO3, "CO3-2": mCO3}
        gam_new, _ = pitzer_gammas(comp_new, p)

        # convergence in log activity coefficients
        if max(abs(math.log(gam_new[k] / gam[k])) for k in gam.keys()) < 1e-6:
            comp = comp_new
            gam = gam_new
            break
        comp = comp_new
        gam = gam_new

    pH = -math.log10(gam["H+"] * comp["H+"])
    # add CO2(aq) to returned dict for convenience
    # (computed consistently with final H using CT relationship)
    if CT_m <= 0.0:
        comp["CO2"] = 0.0
    else:
        r1 = KA1 / (gam["H+"] * gam["HCO3-"] * comp["H+"])
        r23 = KA2 * gam["HCO3-"] / (gam["H+"] * gam["CO3-2"] * comp["H+"])
        r2 = r1 * r23
        comp["CO2"] = CT_m / (1.0 + r1 + r2)
    return pH, comp
