"""One place for the database connection and the project folders."""
import os
from pathlib import Path

import psycopg

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql://postgres@127.0.0.1:5432/olist")


def connect():
    return psycopg.connect(DATABASE_URL)


def run_file(conn, path):
    conn.execute((ROOT / path).read_text(encoding="utf-8"))
