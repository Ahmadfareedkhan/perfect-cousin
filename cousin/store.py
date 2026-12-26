"""Everything a Sprite remembers sits in one SQLite file on its own disk. When the Sprite is copied, so is this."""
from __future__ import annotations

import json
import secrets
import sqlite3
from datetime import datetime, timedelta, timezone

from . import config

TABLES = """
create table if not exists promises (id text primary key, owner text, text text, made_at text);
create table if not exists jobs (id text primary key, promise_id text, state text, error text, started_at text, ended_at text);
create table if not exists steps (n integer primary key autoincrement, job_id text, at text, text text);
create table if not exists homework (id text primary key, promise_id text, job_id text, title text, kind text, body text,
    proof text, made_at text, box_id text);
create table if not exists calls (id text primary key, promise_id text, job_id text, words text, made_at text);
create table if not exists evenings (id text primary key, day text unique, words text, diary text, steps text, made_at text);
create table if not exists excuses (id text primary key, promise_id text, owner text, text text, words text, same text, made_at text);
create table if not exists copied (homework_id text, visitor text, copied_at text, primary key (homework_id, visitor));
create table if not exists tries (n integer primary key autoincrement, day text, visitor text);
"""


def db() -> sqlite3.Connection:
    config.DATA.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(config.DATA / "cousin.db", timeout=15, isolation_level=None)
    con.row_factory = sqlite3.Row
    con.execute("pragma journal_mode=wal")
    con.executescript(TABLES)
    return con


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def new_id() -> str:
    return secrets.token_urlsafe(9)


def add(table: str, **row) -> dict:
    row = {k: json.dumps(v) if isinstance(v, (dict, list)) else v for k, v in row.items()}
    with db() as con:
        con.execute(f"insert into {table} ({','.join(row)}) values ({','.join('?' * len(row))})", list(row.values()))
    return row


def change(table: str, id: str, **row) -> None:
    with db() as con:
        con.execute(f"update {table} set {','.join(k + '=?' for k in row)} where id=?", [*row.values(), id])


def rows(sql: str, *args) -> list[dict]:
    with db() as con:
        return [dict(r) for r in con.execute(sql, args)]


def one(sql: str, *args) -> dict | None:
    found = rows(sql, *args)
    return found[0] if found else None


def allow_try(visitor: str, what: str = "promise") -> str | None:
    """Counts a live try. Returns None if it is allowed, or who has used up today's tries: "you" or "everyone"."""
    each, everyone = config.A_DAY[what]
    day = f"{what} {now()[:10]}"
    if rows("select count(*) c from tries where day=?", day)[0]["c"] >= everyone:
        return "everyone"
    if rows("select count(*) c from tries where day=? and visitor=?", day, visitor)[0]["c"] >= each:
        return "you"
    add("tries", day=day, visitor=visitor)
    return None


def forget_visitors(hours: int = 24) -> dict[str, list[str]]:
    """What visitors typed is deleted after a day. Returns the calls and excuses that also have a sound file or a memory."""
    before = (datetime.now(timezone.utc) - timedelta(hours=hours)).isoformat(timespec="seconds")
    old = [r["id"] for r in rows("select id from promises where owner!=? and made_at<?", config.YOU, before)]
    calls = [r["id"] for i in old for r in rows("select id from calls where promise_id=?", i)]
    excuses = [r["id"] for r in rows("select id from excuses where owner!=? and made_at<?", config.YOU, before)]
    with db() as con:
        con.executemany("delete from steps where job_id in (select id from jobs where promise_id=?)", [(i,) for i in old])
        for table in ("jobs", "homework", "calls"):
            con.executemany(f"delete from {table} where promise_id=?", [(i,) for i in old])
        con.executemany("delete from promises where id=?", [(i,) for i in old])
        con.executemany("delete from excuses where id=?", [(i,) for i in excuses])
    return {"calls": calls, "excuses": excuses}
