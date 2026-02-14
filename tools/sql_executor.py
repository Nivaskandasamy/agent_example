import importlib
import sqlite3


_DUCKDB_SPEC = importlib.util.find_spec("duckdb")
duckdb = importlib.import_module("duckdb") if _DUCKDB_SPEC else None


class DuckDBExecutor:
    """Wrapper offering DuckDB-like execution for tests and local runs."""

    def __init__(self, db_path: str | None = None, read_only: bool = False):
        self.db_path = db_path or ":memory:"
        self._is_duckdb = duckdb is not None

        if self._is_duckdb:
            self.conn = duckdb.connect(database=self.db_path, read_only=read_only)
        else:
            self.conn = sqlite3.connect(":memory:")

    def get_connection(self):
        return self.conn

    def register_table(self, table_name: str, dataframe):
        if self._is_duckdb:
            self.conn.register(table_name, dataframe)
        else:
            dataframe.to_sql(table_name, self.conn, if_exists="replace", index=False)

    def execute(self, sql: str):
        if self._is_duckdb:
            return self.conn.execute(sql).df()

        import pandas as pd

        return pd.read_sql_query(sql, self.conn)

    def close(self):
        if self.conn:
            self.conn.close()
            self.conn = None
