from planners.planner_runner import run_planner
from planners.planner_validator import validate_plan
from diagnostics.executor import DiagnosticExecutor
from tools.sql_executor import DuckDBExecutor
from insights.schema import build_insight_payload
from insights.summarizer import summarize_insights
from schemas.healthcare_semantic_schema import HEALTHCARE_SCHEMA
from utils.logger import get_logger


logger = get_logger("analyze_question")


def analyze_question(question: str, duckdb_path: str) -> dict:
    """
    End-to-end orchestration:
    - Plan (LLM)
    - Validate
    - Execute diagnostics (healthcare hierarchical logic)
    - Build insight payload
    - Summarize results
    - Build reasoning trace
    """

    # ----------------------------
    # Step 1: Planner
    # ----------------------------
    plan = run_planner(question)

    if plan.get("error"):
        return {"error": plan["error"], "details": plan}

    # ----------------------------
    # Step 2: Validation
    # ----------------------------
    errors = validate_plan(plan, HEALTHCARE_SCHEMA)
    if errors:
        return {
            "error": "INVALID_PLAN",
            "details": errors,
            "plan": plan
        }

    # ----------------------------
    # Step 3: Execute
    # ----------------------------
    executor = DuckDBExecutor(db_path=duckdb_path)

    if plan["intent"] == "descriptive":
        from tools.sql_builder import build_sql

        sql = build_sql(plan, HEALTHCARE_SCHEMA)
        result_df = executor.execute(sql)

        diagnostics = {
            "descriptive_result": result_df
        }

    else:
        diagnostics = DiagnosticExecutor(
            schema=HEALTHCARE_SCHEMA,
            sql_executor=executor
        ).run(plan)

    # ----------------------------
    # Step 4: Build reasoning trace
    # ----------------------------
    reasoning_trace = {
        "intent_detected": plan.get("intent"),
        "metric_selected": plan.get("metric"),
        "comparison_method": "rolling_3_month_baseline",
        "expansion_triggered": False,
        "secondary_metrics_evaluated": []
    }

    # Only applicable for savings diagnostic
    if plan.get("metric") == "savings" and plan.get("intent") == "diagnostic":

        primary = diagnostics.get("primary_metric", {})
        pct_change = primary.get("pct_change", 0)

        if abs(pct_change) >= 0.05:
            reasoning_trace["expansion_triggered"] = True

            secondary_metrics = diagnostics.get("secondary_metrics", {})
            reasoning_trace["secondary_metrics_evaluated"] = list(
                secondary_metrics.keys()
            )

    # ----------------------------
    # Step 5: Build insight payload
    # ----------------------------
    payload = build_insight_payload(plan, diagnostics)

    # ----------------------------
    # Step 6: Summarize insights
    # ----------------------------
    summary = summarize_insights(payload)

    return {
        "plan": plan,
        "diagnostics": diagnostics,
        "summary": summary,
        "reasoning_trace": reasoning_trace
    }
