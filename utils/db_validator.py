"""
DBValidator — cross-verifies API responses against PostgreSQL source-of-truth.
"""

import psycopg2
import psycopg2.extras
from typing import Optional, List, Dict, Any


class DBValidator:
    def __init__(self, dsn: str):
        self.conn = psycopg2.connect(dsn)
        self.conn.autocommit = True

    def fetch_one(self, query: str, params: List[Any] = None) -> Optional[Dict]:
        with self.conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(query, params or [])
            row = cur.fetchone()
            return dict(row) if row else None

    def fetch_all(self, query: str, params: List[Any] = None) -> List[Dict]:
        with self.conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(query, params or [])
            return [dict(r) for r in cur.fetchall()]

    def assert_record_exists(self, table: str, conditions: Dict[str, Any]) -> bool:
        where = " AND ".join(f"{k} = %s" for k in conditions)
        values = list(conditions.values())
        result = self.fetch_one(f"SELECT 1 FROM {table} WHERE {where}", values)
        return result is not None

    def assert_record_absent(self, table: str, conditions: Dict[str, Any]) -> bool:
        return not self.assert_record_exists(table, conditions)

    def count_rows(self, table: str, conditions: Dict[str, Any] = None) -> int:
        if conditions:
            where = " AND ".join(f"{k} = %s" for k in conditions)
            values = list(conditions.values())
            result = self.fetch_one(f"SELECT COUNT(*) as cnt FROM {table} WHERE {where}", values)
        else:
            result = self.fetch_one(f"SELECT COUNT(*) as cnt FROM {table}")
        return int(result["cnt"]) if result else 0

    def close(self):
        if self.conn:
            self.conn.close()
