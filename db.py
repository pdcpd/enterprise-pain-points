"""Shared database helpers."""

import sqlite3
import os
from flask import g

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(PROJECT_ROOT, 'instance', 'app.db')


def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA journal_mode=WAL")
        g.db.execute("PRAGMA foreign_keys=ON")
    return g.db


def close_db(exception):
    db = g.pop('db', None)
    if db is not None:
        db.close()
