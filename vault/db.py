import sqlite3
from contextlib import closing
from pathlib import Path

PATH = Path.home() / ".uz_securevault.db"

def _run(sql, args=()):
    with closing(sqlite3.connect(PATH)) as con, con:
        con.execute("CREATE TABLE IF NOT EXISTS history(at TEXT DEFAULT (datetime('now','localtime')), op TEXT, name TEXT)")
        con.execute("CREATE TABLE IF NOT EXISTS settings(k TEXT PRIMARY KEY, v TEXT)")
        return con.execute(sql, args).fetchall()

def log(op, name): _run("INSERT INTO history(op,name) VALUES(?,?)", (op, name))
def history(n=100): return _run("SELECT at,op,name FROM history ORDER BY rowid DESC LIMIT ?", (n,))
def count(op): return _run("SELECT COUNT(*) FROM history WHERE op=?", (op,))[0][0]
def clear(): _run("DELETE FROM history")
def get(k, d=""): r = _run("SELECT v FROM settings WHERE k=?", (k,)); return r[0][0] if r else d
def put(k, v): _run("REPLACE INTO settings VALUES(?,?)", (k, v))
