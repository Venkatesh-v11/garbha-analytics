"""SQLite warehouse. Tables are loaded with pandas, then the SQL views are created."""
import sqlite3
from contextlib import closing
import pandas as pd
from garbha.config import DB_PATH, SQL_VIEWS


def load_warehouse(tables, db_path=DB_PATH):
    db_path = type(DB_PATH)(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(db_path)) as con:
        for name, frame in tables.items():
            frame.to_sql(name, con, if_exists="replace", index=False)
        con.executescript(SQL_VIEWS.read_text(encoding="utf-8"))
        con.commit()
    return db_path


def query(sql, db_path=DB_PATH):
    with closing(sqlite3.connect(db_path)) as con:
        return pd.read_sql_query(sql, con)