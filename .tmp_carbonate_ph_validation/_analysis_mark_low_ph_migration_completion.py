def _analysis_mark_low_ph_migration_completion(
    self,
    result_payload: Dict[str, Any],
    *,
    status: str,
    note: str,
    recomputed: bool,
) -> Dict[str, Any]:
    """Stamp migration completion metadata onto one Analysis result payload.

    Purpose:
        Record migration outcome for persisted Analysis payloads.
    Why:
        Restore-time migration must be one-shot and should not rerun on every
        load once an outcome has been recorded.
    Inputs:
        result_payload: Mutable Analysis result payload map.
        status: Terminal migration status token (`completed` or `failed`).
        note: Human-readable outcome detail.
        recomputed: Whether rows were recomputed from current inputs.
    Outputs:
        Dict[str, Any]: The tagged payload map.
    Side Effects:
        Mutates `result_payload` in place.
    Exceptions:
        None.
    """
    migration_meta = dict(result_payload.get("analysis_payload_migration") or {})
    migration_meta["low_ph_naoh_contradiction_fix"] = str(status).strip() or "failed"
    migration_meta["completed_utc"] = (
        datetime.now(timezone.utc)
        .replace(microsecond=0)
        .isoformat()
        .replace("+00:00", "Z")
    )
    migration_meta["recomputed"] = bool(recomputed)
    migration_meta["note"] = str(note or "").strip()
    result_payload["analysis_payload_migration"] = migration_meta
    return result_payload
