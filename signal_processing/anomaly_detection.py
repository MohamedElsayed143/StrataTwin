def determine_status(flagged_features, baseline_available=True):
    """Initial statistical/rule-based status; not an ML model or a diagnosis."""
    if not baseline_available:
        return "BASELINE_UNAVAILABLE"
    if flagged_features:
        return "POTENTIAL_ANOMALY"
    return "NORMAL"
