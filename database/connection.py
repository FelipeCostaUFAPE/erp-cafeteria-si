from contextlib import contextmanager
import psycopg2
from psycopg2.extras import RealDictCursor
import streamlit as st


def get_db_url() -> str:
    return st.secrets["database"]["url"]


@contextmanager
def get_connection():
    conn = psycopg2.connect(get_db_url())
    try:
        yield conn
    finally:
        conn.close()


@contextmanager
def get_cursor(commit: bool = False):
    with get_connection() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            try:
                yield cur
                if commit:
                    conn.commit()
            except Exception:
                conn.rollback()
                raise


def fetch_all(query: str, params=None) -> list[dict]:
    with get_cursor() as cur:
        cur.execute(query, params)
        return [dict(row) for row in cur.fetchall()]


def fetch_one(query: str, params=None, commit: bool = False) -> dict | None:
    with get_cursor(commit=commit) as cur:
        cur.execute(query, params)
        row = cur.fetchone()
        return dict(row) if row else None


def execute_query(query: str, params=None) -> None:
    with get_cursor(commit=True) as cur:
        cur.execute(query, params)


def testar_conexao() -> dict:
    return fetch_one(
        """
        SELECT
            NOW() AS data_servidor,
            (SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = 'public') AS total_tabelas,
            (SELECT COUNT(*) FROM clientes) AS total_clientes
        """
    )