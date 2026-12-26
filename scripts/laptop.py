"""Development only. Runs something with keys from a .env file outside this repo, without a Sprite.

    COUSIN_ENV=../../.env python scripts/laptop.py promise "I will cancel the gym"
"""
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault("COUSIN_SPRITE", "perfect-cousin")
for line in Path(os.environ["COUSIN_ENV"]).read_text(encoding="utf-8-sig").splitlines():
    if "=" in line and not line.startswith("#"):
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip())

from cousin import brain, config, papers, services, store  # noqa: E402


def index():
    services.make_index()
    print("index ready:", config.INDEX)


def drawer():
    for path in sorted((config.ROOT / "papers").glob("*.txt")):
        services.put(papers.FOLDER, path.name, path.read_bytes())
    names = papers.bring_from_box()
    pieces = [p for name in names for p in papers.pieces(name)]
    services.remember("papers", pieces)
    print(len(names), "papers,", len(pieces), "pieces to search")


def promise(text, owner=config.YOU):
    start = time.time()
    p = store.add("promises", id=store.new_id(), owner=owner, text=text, made_at=store.now())
    job = brain.new_job(p)
    brain.work(job, p)
    for s in store.rows("select text from steps where job_id=? order by n", job["id"]):
        print("  -", s["text"])
    done = store.one("select * from homework where job_id=?", job["id"])
    call = store.one("select words from calls where job_id=?", job["id"])
    print(f"\n[{done['kind']}] {done['title']}\n{done['body']}\n\nproof: {done['proof']}" if done else "NO HOMEWORK")
    print("\non the phone:", call["words"] if call else None, f"\n({time.time() - start:.0f} s)", store.one("select state,error from jobs where id=?", job["id"]))


if __name__ == "__main__":
    globals()[sys.argv[1]](*sys.argv[2:])
