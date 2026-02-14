def summarize_insights(payload: dict) -> str:
    """
    Deterministic healthcare narrative generator.
    Uses only structured evidence from payload.
    """

    metric = payload.get("metric")
    primary = payload.get("primary_metric", {})
    secondary = payload.get("secondary_metrics", {})

    if not primary:
        return "No sufficient data available for analysis."

    current_month = primary.get("current_month")
    current_value = primary.get("current_value")
    baseline_avg = primary.get("baseline_avg")
    pct_change = primary.get("pct_change", 0)

    summary_parts = []

    # -------------------------------------------------
    # Primary Statement
    # -------------------------------------------------
    summary_parts.append(
        f"For {current_month}, {metric} was {current_value:,.2f}, "
        f"compared to a trailing three-month average of "
        f"{baseline_avg:,.2f}, representing a change of {pct_change:.2%}."
    )

    # -------------------------------------------------
    # Secondary Drivers
    # -------------------------------------------------
    material_secondary_found = False

    for sec_metric, sec_details in secondary.items():

        sec_change = sec_details.get("pct_change", 0)

        if abs(sec_change) >= 0.05:

            material_secondary_found = True

            summary_parts.append(
                f"The metric '{sec_metric}' deviated by {sec_change:.2%} "
                f"relative to its rolling baseline."
            )

            drilldowns = sec_details.get("dimension_drilldowns", {})

            for dim, segments in drilldowns.items():

                if segments:

                    segment_names = [
                        s["segment"] for s in segments
                    ]

                    summary_parts.append(
                        f"Material contribution observed within '{dim}' "
                        f"for segments: {', '.join(segment_names)}."
                    )

    if not material_secondary_found:
        summary_parts.append(
            "No secondary metric exhibited a material deviation."
        )

    return " ".join(summary_parts)
