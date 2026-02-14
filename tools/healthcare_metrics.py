def savings_sql():
    return """
        SELECT year_month,
               SUM(savings_amount) AS value
        FROM claims
        GROUP BY year_month
    """


def audit_volume_sql():
    return """
        SELECT year_month,
               COUNT(claim_id) AS value
        FROM claims
        GROUP BY year_month
    """


def avg_savings_sql():
    return """
        SELECT year_month,
               AVG(savings_amount) AS value
        FROM claims
        GROUP BY year_month
    """


def average_savings_sql():
    """Backward-compatible alias used by diagnostics.executor."""
    return avg_savings_sql()


def hit_rate_sql():
    return """
        SELECT year_month,
               SUM(CASE WHEN finding_status = 'yes' THEN 1 ELSE 0 END) * 1.0
               / COUNT(claim_id) AS value
        FROM claims
        GROUP BY year_month
    """
