from config.diagnostic_config import (
    PRIMARY_EXPANSION_THRESHOLD,
    CONTRIBUTION_THRESHOLD,
)

from tools.rolling_baseline import compare_to_rolling_baseline
from tools.healthcare_metrics import (
    savings_sql,
    audit_volume_sql,
    average_savings_sql,
    hit_rate_sql,
)


class DiagnosticExecutor:

    def __init__(self, schema, sql_executor):
        self.schema = schema
        self.executor = sql_executor
        self.con = self.executor.get_connection()
        self.table = schema.get("table_name", schema.get("table", "claims"))

    def run(self, plan: dict) -> dict:
        metric = plan.get("metric")

        # Backward-compatible taxi diagnostic flow used by tests.
        if self.table == "taxi_analysis_ready":
            return self._run_taxi_diagnostic(plan)

        if metric == "savings":
            return self._run_savings_tree()

        if metric in ["audit_volume", "average_savings", "hit_rate"]:
            return self._run_secondary_tree(metric)

        return {}

    def _run_taxi_diagnostic(self, plan: dict) -> dict:
        metric_name = plan.get("metric", "avg_fare")
        metric_map = {
            "avg_fare": "AVG(fare_amount)",
            "total_fare": "SUM(fare_amount)",
            "avg_trip_distance": "AVG(trip_distance)",
            "trip_count": "COUNT(*)",
        }
        metric_expr = metric_map.get(metric_name, "AVG(fare_amount)")

        period_comparison_sql = f"""
            WITH monthly AS (
                SELECT year_month, {metric_expr} AS metric_value
                FROM {self.table}
                GROUP BY year_month
            ),
            curr AS (
                SELECT year_month, metric_value
                FROM monthly
                ORDER BY year_month DESC
                LIMIT 1
            ),
            prev AS (
                SELECT AVG(metric_value) AS baseline_avg
                FROM (
                    SELECT metric_value
                    FROM monthly
                    ORDER BY year_month DESC
                    OFFSET 1
                    LIMIT 3
                ) t
            )
            SELECT
                curr.year_month AS current_month,
                curr.metric_value AS current_value,
                prev.baseline_avg,
                CASE
                    WHEN prev.baseline_avg IS NULL OR prev.baseline_avg = 0 THEN 0
                    ELSE (curr.metric_value - prev.baseline_avg) / prev.baseline_avg
                END AS pct_change
            FROM curr, prev
        """

        top_contributors_sql = f"""
            SELECT VendorID AS segment, {metric_expr} AS value
            FROM {self.table}
            WHERE year_month = (
                SELECT MAX(year_month) FROM {self.table}
            )
            GROUP BY VendorID
            ORDER BY value DESC
            LIMIT 5
        """

        period_rows = self.con.execute(period_comparison_sql).fetchall()
        period = {}
        if period_rows:
            row = period_rows[0]
            period = {
                "current_month": row[0],
                "current_value": float(row[1]) if row[1] is not None else None,
                "baseline_avg": float(row[2]) if row[2] is not None else None,
                "pct_change": float(row[3]) if row[3] is not None else 0.0,
            }

        contributors_df = self.executor.execute(top_contributors_sql)
        top_contributors = [
            {"segment": row["segment"], "value": float(row["value"])}
            for _, row in contributors_df.iterrows()
        ]

        return {
            "period_comparison": period,
            "top_contributors": top_contributors,
        }

    def _run_savings_tree(self):
        primary = compare_to_rolling_baseline(self.con, savings_sql())

        result = {"primary_metric": primary, "secondary_metrics": {}}

        if abs(primary.get("pct_change", 0)) >= PRIMARY_EXPANSION_THRESHOLD:
            for metric in ["audit_volume", "average_savings", "hit_rate"]:
                result["secondary_metrics"][metric] = self._run_secondary_tree(metric)

        return result

    def _run_secondary_tree(self, metric_name):
        metric_map = {
            "audit_volume": audit_volume_sql,
            "average_savings": average_savings_sql,
            "hit_rate": hit_rate_sql,
        }

        baseline = compare_to_rolling_baseline(self.con, metric_map[metric_name]())

        result = {"baseline": baseline, "dimension_drilldowns": {}}

        if abs(baseline.get("pct_change", 0)) >= PRIMARY_EXPANSION_THRESHOLD:
            for dimension in ["selection_reason", "CC_mcc_type", "drg_code", "mdc_code"]:
                drill = self._compute_dimension_contribution(metric_name, dimension)
                if drill:
                    result["dimension_drilldowns"][dimension] = drill

        return result

    def _compute_dimension_contribution(self, metric_name, dimension):
        current_month_sql = f"""
            SELECT year_month
            FROM {self.table}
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
            """,
        }

        metric_expr = metric_expr_map.get(metric_name)
        if not metric_expr:
            return None

        current_sql = f"""
            SELECT {dimension} AS dim,
                   {metric_expr} AS value
            FROM {self.table}
            WHERE year_month = '{current_month}'
            GROUP BY {dimension}
        """

        df = self.executor.execute(current_sql)
        if df.empty:
            return None

        total_value = df["value"].sum()
        material_segments = []

        for _, row in df.iterrows():
            contribution = row["value"] / total_value if total_value != 0 else 0
            if abs(contribution) >= CONTRIBUTION_THRESHOLD:
                material_segments.append(
                    {"segment": row["dim"], "contribution": float(contribution)}
                )

        return material_segments if material_segments else None
