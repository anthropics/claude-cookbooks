# sql_utils.py
import re
import sqlite3
from contextlib import closing
from pathlib import Path


def extract_sql(text):
    match = re.search(r"<sql>(.*?)</sql>", text, re.DOTALL)
    return match.group(1).strip() if match else ""


def execute_sql(sql, db_path="../data/data.db"):
    # The SQL comes from a model, so open the sample database read-only.
    # A plain connect lets a generated DDL statement such as drop table
    # persist and destroy the dataset for every later evaluation.
    uri = Path(db_path).resolve().as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as conn:
        cursor = conn.cursor()
        cursor.execute(sql)
        return cursor.fetchall()
