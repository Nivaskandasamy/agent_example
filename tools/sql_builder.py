ALLOWED_FILTER_OPS = {"=", "!=", ">", ">=", "<", "<="}


def _format_value(value):
    if isinstance(value, str):
        escaped = value.replace("'", "''")
        return f"'{escaped}'"
    return str(value)


def build_sql(plan: dict, schema: dict) -> str:
    """Convert a validated planner JSON into SQL."""
    table = schema["table"]
    metric = plan["metric"]
    group_by = plan.get("group_by", [])
    time_range = plan.get("time_range")
    filters = plan.get("filters", [])

    metric_def = schema["metrics"].get(metric)
    if not metric_def:
        raise ValueError(f"Unsupported metric in SQL builder: {metric}")

    column = metric_def["column"]
    aggregation = metric_def["aggregations"][0]

    if aggregation == "avg":
        metric_expr = f"AVG({column}) AS {metric}"
    elif aggregation == "sum":
        metric_expr = f"SUM({column}) AS {metric}"
    elif aggregation == "count":
        metric_expr = "COUNT(*) AS trip_count"
    else:
        raise ValueError(f"Unsupported aggregation: {aggregation}")

    group_columns = [schema["dimensions"][dim]["column"] for dim in group_by]
    select_clause = ", ".join(group_columns + [metric_expr]) if group_columns else metric_expr

    conditions = []
    time_column = schema["time"]["column"]
    if time_range == "last_month":
        conditions.append(
            f"{time_column} = (SELECT MAX({time_column}) FROM {table})"
        )
    elif time_range == "last_3_months":
        conditions.append(
            f"{time_column} IN (SELECT DISTINCT {time_column} FROM {table} ORDER BY {time_column} DESC LIMIT 3)"
        )
    elif time_range:
        raise ValueError(f"Unsupported time_range: {time_range}")

    allowed_filter_fields = set(schema.get("dimensions", {}).keys()) | set(schema.get("raw_columns", set()))

    for flt in filters:
        field = flt.get("field")
        op = flt.get("op")
        value = flt.get("value")

        if op not in ALLOWED_FILTER_OPS:
            raise ValueError(f"Unsupported filter operator: {op}")
        if field in schema.get("dimensions", {}):
            column_name = schema["dimensions"][field]["column"]
        elif field in allowed_filter_fields:
            column_name = field
        else:
            raise ValueError(f"Unsupported filter field: {field}")

        conditions.append(f"{column_name} {op} {_format_value(value)}")

    sql = f"""
    SELECT {select_clause}
    FROM {table}
    """

    if conditions:
        sql += "\nWHERE " + "\n  AND ".join(conditions)

    if group_columns:
        sql += f"\nGROUP BY {', '.join(group_columns)}"

    return sql.strip()
