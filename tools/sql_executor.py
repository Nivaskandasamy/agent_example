import duckdb


class DuckDBExecutor:
    """
    Thin wrapper around DuckDB for executing read-only analytical queries
    against an existing DuckDB database file.
    """

    def __init__(self, db_path: str):
        """
        Initialize a connection to an existing DuckDB database.

        Args:
            db_path (str): Path to DuckDB file (e.g. data/taxi.duckdb)
        """
        self.db_path = db_path
        self.conn = duckdb.connect(
            database=db_path,
            read_only=True
        )

    def execute(self, sql: str):
        """
        Execute a SQL query and return results as a pandas DataFrame.

        Args:
            sql (str): SQL query to execute

        Returns:
            pandas.DataFrame
        """
        return self.conn.execute(sql).df()

    def close(self):
        """
        Close the DuckDB connection.
        """
        if self.conn:
            self.conn.close()
            self.conn = None
