def render_reasoning_trace(trace: dict) -> str:

    lines = []

    lines.append("🧠 Understanding your question...")
    lines.append(f"→ Interpreted as: {trace.get('intent_detected')} analysis\n")

    lines.append("📊 Primary metric selected...")
    lines.append(f"→ {trace.get('metric_selected')}\n")

    lines.append("📈 Comparison method...")
    lines.append("→ Compared current month against trailing 3-month baseline\n")

    if trace.get("expansion_triggered"):
        lines.append("🔎 Material deviation detected.")
        lines.append("→ Expanding into secondary diagnostic metrics:\n")

        for sec in trace.get("secondary_metrics_evaluated", []):
            lines.append(f"   • {sec}")

    else:
        lines.append("✔ No material deviation detected.")
        lines.append("→ No further drilldown performed")

    return "\n".join(lines)
