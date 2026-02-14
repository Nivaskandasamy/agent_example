from config.diagnostic_config import (
    PRIMARY_EXPANSION_THRESHOLD,
    CONTRIBUTION_THRESHOLD
)

from tools.rolling_baseline import compare_to_rolling_baseline
from tools.healthcare_metrics import (
    savings_sql,
    audit_volume_sql,
    average_savings_sql,
    hit_rate_sql
)


class DiagnosticExecutor:

    def __init__(self, schema, sql_executor):
        self.schema = schema
        self.executor = sql_executor
        self.con = self.executor.get_connection()

    # ---------------------------------------------------
    # Entry Point
    # ---------------------------------------------------

    def run(self, plan: dict) -> dict:

        metric = plan.get("metric")

        if metric == "savings":
            return self._run_savings_tree()

        if metric in ["audit_volume", "average_savings", "hit_rate"]:
            return self._run_secondary_tree(metric)

        return {}

    # ---------------------------------------------------
    # Primary Savings Diagnostic Tree
    # ---------------------------------------------------

    def _run_savings_tree(self):

        primary = compare_to_rolling_baseline(
            self.con,
            savings_sql()
        )

        result = {
            "primary_metric": primary,
            "secondary_metrics": {}
        }

        # Only expand if material deviation
        if abs(primary.get("pct_change", 0)) >= PRIMARY_EXPANSION_THRESHOLD:

            for metric in [
                "audit_volume",
                "average_savings",
                "hit_rate"
            ]:
                result["secondary_metrics"][metric] = \
                    self._run_secondary_tree(metric)

        return result

    # ---------------------------------------------------
    # Secondary Metric Diagnostic
    # ---------------------------------------------------

    def _run_secondary_tree(self, metric_name):

        metric_map = {
            "audit_volume": audit_volume_sql,
            "average_savings": average_savings_sql,
            "hit_rate": hit_rate_sql
        }

        baseline = compare_to_rolling_baseline(
            self.con,
            metric_map[metric_name]()
        )

        result = {
            "baseline": baseline,
            "dimension_drilldowns": {}
        }

        # Expand only if material
        if abs(baseline.get("pct_change", 0)) >= PRIMARY_EXPANSION_THRESHOLD:

            for dimension in [
                "selection_reason",
                "CC_mcc_type",
                "drg_code",
                "mdc_code"
            ]:
                drill = self._compute_dimension_contribution(
                    metric_name,
                    dimension
                )

                if drill:
                    result["dimension_drilldowns"][dimension] = drill

        return result

    # ---------------------------------------------------
    # Contribution Filtering Logic
    # ---------------------------------------------------

    def _compute_dimension_contribution(self, metric_name, dimension):

        # Get latest month
        current_month_sql = """
            SELECT year_month
            FROM claims
            GROUP BY year_month
            ORDER BY year_month DESC
            LIMIT 1
        """

        current_month = self.con.execute(current_month_sql).fetchone()[0]

        metric_expr_map = {
            "audit_volume": "COUNT(claim_id)",
            "average_savings": "AVG(savings_amount)",
            "hit_rate": """
                SUM(CASE WHEN finding_status = 'yes' THEN 1 ELSE 0 END) * 1.0
                / COUNT(claim_id)
            """
        }

        metric_expr = metric_expr_map.get(metric_name)

        if not metric_expr:
            return None

        current_sql = f"""
            SELECT {dimension} AS dim,
                   {metric_expr} AS value
            FROM claims
            WHERE year_month = '{current_month}'
            GROUP BY {dimension}
        """

        df = self.con.execute(current_sql).fetchdf()

        if df.empty:
            return None

        total_value = df["value"].sum()

        material_segments = []

        for _, row in df.iterrows():

            contribution = (
                row["value"] / total_value
                if total_value != 0 else 0
            )

            if abs(contribution) >= CONTRIBUTION_THRESHOLD:
                material_segments.append({
                    "segment": row["dim"],
                    "contribution": float(contribution)
                })

        return material_segments if material_segments else None
