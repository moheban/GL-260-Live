fn solve_pitzer_total_carbon_impl(
    total_carbon_m: f64,
    total_sodium_m: f64,
    params: PitzerParamsLite,
    max_iter: usize,
) -> Result<(f64, f64, f64, f64, f64, f64, f64), String> {
    if total_sodium_m <= 0.0 {
        return Err("Total sodium molality must be positive.".to_string());
    }
    // Near bicarbonate capacity, only part of newly charged CO2 joins the
    // immediately reactive liquid inventory; the remainder stays in finite-rate
    // gas/liquid transport or headspace inventory.  This smooth asymptote avoids
    // a nonphysical one-cycle jump into the dissolved-CO2 endpoint regime.
    let transition = PITZER_REACTIVE_CARBON_TRANSITION_FRACTION * total_sodium_m;
    let charged_ct = total_carbon_m.max(0.0);
    let ct = if charged_ct <= transition {
        charged_ct
    } else {
        let transition_span = (total_sodium_m - transition).max(1e-30);
        let uptake_above_transition = charged_ct - transition;
        transition + transition_span * (1.0 - (-uptake_above_transition / transition_span).exp())
    };
    // Solve hydrolysis continuously through carbonate equivalence. Zero
    // stoichiometric OH does not mean zero equilibrium hydroxide activity.
    let mut h = 1e-16_f64;
    let mut oh = total_sodium_m.max(1e-12);
    let mut hco3 = 0.0_f64;
    let mut co3 = 0.0_f64;
    let mut co2 = 0.0_f64;
    let mut gammas = pitzer_gamma_set(total_sodium_m, h, oh, hco3, co3, params).0;
    for _ in 0..max_iter.max(1) {
        let root = pitzer_find_root_bisect_on_log10(
            |log10_h| {
                let m_h = 10f64.powf(log10_h);
                let a_h = gammas[1] * m_h;
                let m_oh = PITZER_KW / (a_h.max(1e-30) * gammas[2].max(1e-30));
                let r1 = PITZER_KA1 / (gammas[1] * gammas[3] * m_h.max(1e-30));
                let r23 = PITZER_KA2 * gammas[3] / (gammas[1] * gammas[4] * m_h.max(1e-30));
                let r2 = r1 * r23;
                let m_co2 = ct / (1.0 + r1 + r2);
                let m_hco3 = r1 * m_co2;
                let m_co3 = r2 * m_co2;
                (total_sodium_m + m_h) - (m_oh + m_hco3 + 2.0 * m_co3)
            },
            -18.0,
            0.0,
            260,
        )?;
        h = 10f64.powf(root);
        let a_h = gammas[1] * h;
        oh = PITZER_KW / (a_h.max(1e-30) * gammas[2].max(1e-30));
        let r1 = PITZER_KA1 / (gammas[1] * gammas[3] * h.max(1e-30));
        let r23 = PITZER_KA2 * gammas[3] / (gammas[1] * gammas[4] * h.max(1e-30));
        let r2 = r1 * r23;
        co2 = ct / (1.0 + r1 + r2);
        hco3 = r1 * co2;
        co3 = r2 * co2;

        let next_gammas = pitzer_gamma_set(total_sodium_m, h, oh, hco3, co3, params).0;
        let mut max_delta = 0.0_f64;
        for idx in 0..5 {
            let delta = (next_gammas[idx] / gammas[idx].max(1e-30)).ln().abs();
            if delta > max_delta {
                max_delta = delta;
            }
        }
        gammas = next_gammas;
        if max_delta < 1e-6 {
            break;
        }
    }

    let ph = -(gammas[1] * h).max(1e-30).log10();
    Ok((ph, total_sodium_m, h, oh, hco3, co3, co2))
}
