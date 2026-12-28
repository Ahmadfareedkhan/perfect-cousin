"""How the family begins. Run once, in this order:

    python -m cousin.setup home                          on perfect-home: papers, search and the promises
    (copy the Sprite with Fly.io: see scripts/make_cousin.sh)
    python -m cousin.setup born 2026-12-27T15:00:00+00:00 6.0 v3     on perfect-cousin: when and how he was made
    python -m cousin.setup homework                      on perfect-cousin: he starts on the promises
    python -m cousin.setup excuse gym "It was raining."   on perfect-cousin: Sami gives an excuse
"""
from __future__ import annotations

import json
import sys
from concurrent.futures import ThreadPoolExecutor

from . import brain, config, excuses, papers, services, store

PROMISES = [
    "I will cancel the gym.",
    "I will return those shoes.",
    "I will sort out the phone bill.",
    "I will write to Nani.",
    "I will start running. Properly this time.",
]


def home() -> None:
    in_box = services.files(papers.FOLDER)
    for path in sorted((config.ROOT / "papers").glob("*.txt")):
        if path.name not in in_box:
            services.put(papers.FOLDER, path.name, path.read_bytes())
    names = papers.bring_from_box()
    services.make_index()
    pieces = [piece for name in names for piece in papers.pieces(name)]
    services.remember("papers", pieces)
    if not store.one("select 1 from promises where owner=?", config.YOU):
        for text in PROMISES:
            store.add("promises", id=store.new_id(), owner=config.YOU, text=text, made_at=store.now())
    print(len(names), "papers,", len(pieces), "pieces to search,", len(PROMISES), "promises")


def born(at: str, seconds: str, checkpoint: str) -> None:
    (config.DATA / "birth.json").write_text(json.dumps({"at": at, "seconds": float(seconds), "checkpoint": checkpoint}))
    print("born", at)


def homework() -> None:
    """He does every promise that has no homework yet, three at a time."""
    waiting = store.rows("select * from promises where owner=? and id not in (select promise_id from homework) order by made_at", config.YOU)

    def one(promise: dict) -> str:
        job = brain.new_job(promise)
        brain.work(job, promise)
        done = store.one("select title from homework where job_id=?", job["id"])
        return f"{promise['text']} -> {done['title'] if done else store.one('select error from jobs where id=?', job['id'])['error']}"

    with ThreadPoolExecutor(3) as hands:
        for line in hands.map(one, waiting):
            print(line, flush=True)


def excuse(about: str, text: str) -> None:
    """Sami says something. He is made up, and so are his excuses. The answer is real."""
    promise = store.one("select * from promises where owner=? and text like ?", config.YOU, f"%{about}%")
    said = excuses.give(promise, text, config.YOU)
    print(f"{promise['text']} \"{text}\"\n  -> {said['words']}\n  same as: {[s['text'] for s in said['same']]}", flush=True)


def same_words_new_voice() -> None:
    """Records every call again after his voice was changed. The words and the dates stay as they were."""
    said = [r for table in ("calls", "evenings", "excuses") for r in store.rows(f"select id, words from {table}")]
    with ThreadPoolExecutor(4) as hands:
        list(hands.map(lambda r: brain.record(r["words"], id=r["id"]), said))
    print(len(said), "calls recorded again")


if __name__ == "__main__":
    globals()[sys.argv[1]](*sys.argv[2:])
