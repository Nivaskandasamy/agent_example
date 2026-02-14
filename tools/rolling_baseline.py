import pandas as pd

from config.diagnostic_config import ROLLING_WINDOW


def compare_to_rolling_baseline(con, metric_sql: str):
    """
    metric_sql must return:
    SELECT year_month, value FROM ...
    """

    result = con.execute(metric_sql)
    if hasattr(result, "fetchdf"):
        df = result.fetchdf()
    else:
        df = pd.read_sql_query(metric_sql, con)

    if df.empty:
        return {}

    current_month = df["year_month"].max()

    baseline_df = (
        df[df["year_month"] < current_month]
        .sort_values("year_month", ascending=False)
        .head(ROLLING_WINDOW)
    )

    if baseline_df.empty:
        return {}

    baseline_avg = baseline_df["value"].mean()
    current_value = df[df["year_month"] == current_month]["value"].iloc[0]

    pct_change = (current_value - baseline_avg) / baseline_avg if baseline_avg != 0 else 0

    return {
        "current_month": current_month,
        "current_value": float(current_value),
        "baseline_avg": float(baseline_avg),
        "pct_change": float(pct_change),
    }
