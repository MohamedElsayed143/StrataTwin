def determine_status(flagged_features):
    """Initial statistical/rule-based status; not an ML model or a diagnosis."""
    if flagged_features:
        return "POTENTIAL_ANOMALY"
    return "NORMAL"
