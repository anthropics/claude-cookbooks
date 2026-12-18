"""Regression tests: model-generated SQL must not mutate the sample db."""

import sqlite3

import pytest
from utils import execute_sql


@pytest.fixture()
def db_path(tmp_path):
    path = tmp_path / "data.db"
    conn = sqlite3.connect(path)
    conn.execute("create table employees (name text, salary real)")
    conn.execute("insert into employees values ('Julia Clark', 103699.17)")
    conn.commit()
    conn.close()
    return str(path)


def test_select_still_works(db_path):
    rows = execute_sql("select name, salary from employees", db_path=db_path)
    assert rows == [("Julia Clark", 103699.17)]


@pytest.mark.parametrize(
    "sql",
    [
        "update employees set salary = 1",
        "delete from employees",
        "drop table employees",
        "create table extra (x integer)",
    ],
)
def test_write_statements_are_rejected(db_path, sql):
    with pytest.raises(sqlite3.OperationalError):
        execute_sql(sql, db_path=db_path)
    rows = execute_sql("select name, salary from employees", db_path=db_path)
    assert rows == [("Julia Clark", 103699.17)]
