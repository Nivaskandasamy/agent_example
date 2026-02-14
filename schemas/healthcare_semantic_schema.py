HEALTHCARE_SCHEMA = {

    # --------------------------
    # Table metadata
    # --------------------------
    "table_name": "claims",

    # --------------------------
    # Raw columns in datamart
    # --------------------------
    "raw_columns": [
        "claim_id",
        "year_month",
        "selection_reason",
        "finding_status",
        "CC_mcc_type",
        "drg_code",
        "mdc_code",
        "savings_amount",
        "provider"
    ],

    # --------------------------
    # Business metrics
    # --------------------------
    "metrics": [
        "savings",
        "audit_volume",
        "hit_rate",
        "average_savings"
    ],

    # --------------------------
    # Dimensions allowed
    # --------------------------
    "dimensions": [
        "selection_reason",
        "CC_mcc_type",
        "drg_code",
        "mdc_code",
        "provider"
    ],

    # --------------------------
    # Time handling
    # --------------------------
    "time": {
        "column": "year_month",
        "supported_ranges": [
            "last_month",
            "last_3_months"
        ]
    }
}
