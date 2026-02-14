def build_insight_payload(plan: dict, diagnostics: dict) -> dict:
    """
    Converts hierarchical diagnostic output into a clean,
    summarizer-friendly payload structure.
    """

    payload = {
        "metric": plan.get("metric"),
        "intent": plan.get("intent"),
        "primary_metric": {},
        "secondary_metrics": {}
    }

    # -----------------------------------------
    # Primary metric (savings baseline result)
    # -----------------------------------------
    primary = diagnostics.get("primary_metric")

    if primary:
        payload["primary_metric"] = {
            "current_month": primary.get("current_month"),
            "current_value": primary.get("current_value"),
            "baseline_avg": primary.get("baseline_avg"),
            "pct_change": primary.get("pct_change")
        }

    # -----------------------------------------
    # Secondary metrics
    # -----------------------------------------
    secondary = diagnostics.get("secondary_metrics", {})

    for metric_name, details in secondary.items():

        baseline = details.get("baseline", {})
        drilldowns = details.get("dimension_drilldowns", {})

        payload["secondary_metrics"][metric_name] = {
            "pct_change": baseline.get("pct_change"),
            "dimension_drilldowns": drilldowns
        }

    return payload
