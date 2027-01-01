"""The two homes. Both Sprites run this file, and each one shows the home that belongs to it.

Port 8080 is public. Port 8081 is only for the family: Fly.io lets a Sprite in only with the grant `family-homework`."""
from __future__ import annotations

import json
import re
import secrets
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx2 as httpx
from fastapi import Body, Cookie, FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from . import brain, config, excuses, services, store

WEB = config.ROOT / "web"
desk = ThreadPoolExecutor(max_workers=6, thread_name_prefix="homework")
ID = re.compile(r"[\w-]{6,24}")


def safe(id: str) -> str:
    if not ID.fullmatch(id):
        raise HTTPException(404)
    return id


# What the cousin knows ------------------------------------------------------------------------------------------------

def shown(homework: dict | None) -> dict | None:
    return homework and {k: homework[k] for k in ("id", "title", "kind", "body", "made_at")} | {"proof": json.loads(homework["proof"])}


def job_so_far(job_id: str) -> dict:
    job = store.one("select * from jobs where id=?", safe(job_id)) or _missing()
    return {"state": job["state"], "steps": store.rows("select at,text from steps where job_id=? order by n", job_id),
            "homework": shown(store.one("select * from homework where job_id=?", job_id)),
            "call": store.one("select id,words from calls where job_id=?", job_id)}


def shelf() -> dict:
    """Everything he finished for Sami's own promises. What visitors asked for is never shown to anyone else."""
    done = []
    for h in store.rows("select h.* from homework h join promises p on p.id=h.promise_id join jobs j on j.id=h.job_id "
                        "where p.owner=? and j.state='done' order by h.made_at", config.YOU):
        job = store.one("select * from jobs where id=?", h["job_id"])
        done.append({"promise_id": h["promise_id"], "job": h["job_id"], "homework": shown(h), "started_at": job["started_at"],
                     "ended_at": job["ended_at"], "steps": store.rows("select at,text from steps where job_id=? order by n", h["job_id"]),
                     "call": store.one("select id,words from calls where job_id=?", h["job_id"])})
    return {"done": done, "born": born(), "evenings": evenings(), "excuses": samis_excuses()}


def samis_excuses() -> list[dict]:
    """Only Sami's own, newest first. An excuse from a visitor stays between him and the visitor."""
    return [{**e, "same": json.loads(e["same"])} for e in store.rows(
        "select e.id, e.promise_id, e.text, e.words, e.same, e.made_at, p.text promise from excuses e "
        "join promises p on p.id=e.promise_id where e.owner=? order by e.made_at desc", config.YOU)]


def forget() -> None:
    """Deletes what visitors left more than a day ago: words, sounds and memories."""
    old = store.forget_visitors()
    for id in old["calls"] + old["excuses"]:
        (config.DATA / "calls" / f"{id}.mp3").unlink(missing_ok=True)
    if old["excuses"]:
        services.forget("excuses", old["excuses"])


def evenings() -> list[dict]:
    """The voicemails he left, newest first."""
    return [{**e, "steps": json.loads(e["steps"])} for e in store.rows("select * from evenings order by day desc")]


def born() -> dict | None:
    path = config.DATA / "birth.json"
    return json.loads(path.read_text()) if path.exists() else None


def _missing():
    raise HTTPException(404)


# Port 8081: only for the family ---------------------------------------------------------------------------------------

family = FastAPI(title="Family only", docs_url=None, redoc_url=None, openapi_url=None)


@family.post("/do")
def do_it(id: str = Body(), owner: str = Body(), text: str = Body(), made_at: str = Body()) -> dict:
    promise = store.one("select * from promises where id=?", id) or store.add("promises", id=id, owner=owner, text=text, made_at=made_at)
    forget()
    job = brain.new_job(promise)
    desk.submit(brain.work, job, promise)
    return {"job": job["id"]}


@family.post("/excuse")
def an_excuse(promise_id: str = Body(), owner: str = Body(), text: str = Body()) -> dict:
    promise = store.one("select * from promises where id=?", safe(promise_id)) or _missing()
    if promise["owner"] not in (config.YOU, owner):
        _missing()
    return excuses.give(promise, text, owner)


@family.get("/jobs/{job_id}")
def family_job(job_id: str) -> dict:
    return job_so_far(job_id)


@family.get("/shelf")
def family_shelf() -> dict:
    return shelf()


@family.get("/homework/{id}")
def family_homework(id: str) -> dict:
    return shown(store.one("select * from homework where id=?", safe(id))) or _missing()


@family.get("/calls/{id}.mp3")
def family_call(id: str) -> FileResponse:
    return _audio(id)


def _audio(id: str) -> FileResponse:
    path = config.DATA / "calls" / f"{safe(id)}.mp3"
    return FileResponse(path, media_type="audio/mpeg", headers={"Cache-Control": "public, max-age=86400"}) if path.exists() else _missing()


# Port 8080: open to everyone ------------------------------------------------------------------------------------------

public = FastAPI(title="Perfect Cousin", docs_url=None, redoc_url=None, openapi_url=None)
phone_line = httpx.Client(timeout=30)


def call_cousin(method: str, path: str, **kwargs) -> httpx.Response:
    """Home rings the cousin's Sprite. If he is asleep, this wakes him."""
    try:
        answer = phone_line.request(method, config.cousin_url() + path, **kwargs)
    except httpx.HTTPError:
        raise HTTPException(503, "He is still waking up. Try again in a few seconds.")
    if answer.status_code >= 400:
        raise HTTPException(answer.status_code if answer.status_code == 404 else 502, "He did not pick up. Try again in a few seconds.")
    return answer


@public.get("/")
def front_door(visitor: str | None = Cookie(None)):
    page = FileResponse(WEB / ("cousin.html" if config.is_cousin() else "home.html"), headers={"Cache-Control": "no-cache"})
    if not visitor:
        page.set_cookie("visitor", secrets.token_urlsafe(12), max_age=30 * 86400, httponly=True, samesite="lax", secure=not config.on_laptop())
    return page


@public.get("/api/family")
def the_family(visitor: str | None = Cookie(None)) -> dict:
    if not config.is_cousin():
        store.forget_visitors()  # he does his own side every evening
    his = shelf() if config.is_cousin() else call_cousin("GET", "/shelf").json()
    done = {d["promise_id"]: d for d in his["done"]}
    copied = {r["homework_id"] for r in store.rows("select homework_id from copied where visitor=?", visitor or "")}
    given = lambda id: [e for e in his["excuses"] if e["promise_id"] == id]
    promises = [{**p, "excuses": given(p["id"]), "his": done.get(p["id"]), "copied": p["id"] in done and done[p["id"]]["homework"]["id"] in copied}
                for p in store.rows("select id,text,made_at from promises where owner=? order by made_at", config.YOU)]
    return {"you": config.YOU, "him": config.HIM, "born": his["born"], "evenings": his["evenings"], "promises": promises}


def check(text: str, visitor: str | None) -> str:
    if config.is_cousin():
        raise HTTPException(404)
    if not visitor:
        raise HTTPException(400, "Please allow cookies. They only count how many times you tried this today.")
    text = re.sub(r"\s+", " ", text).strip()[:config.LONGEST_PROMISE]
    if len(text) < 4:
        raise HTTPException(400, "Say a little more than that.")
    return text


@public.post("/api/excuse")
def give_excuse(promise_id: str = Body(), text: str = Body(), visitor: str | None = Cookie(None)) -> dict:
    text = check(text, visitor)
    if stopped := store.allow_try(visitor, "excuse"):
        raise HTTPException(429, {"you": "That is a lot of excuses for one day. Come back tomorrow with fresh ones.",
                                  "everyone": "He has heard 150 excuses today and is lying down. Try again tomorrow."}[stopped])
    return call_cousin("POST", "/excuse", json={"promise_id": safe(promise_id), "owner": f"visitor {visitor}", "text": text}).json()


@public.post("/api/promise")
def make_promise(text: str = Body(embed=True), visitor: str | None = Cookie(None)) -> dict:
    text = check(text, visitor)
    if stopped := store.allow_try(visitor):
        raise HTTPException(429, {"you": "Four promises in one day? Keep one of them first. Come back tomorrow, or look at Sami's.",
                                  "everyone": "He has done 50 promises for visitors today and put the phone on silent. Look at Sami's instead."}[stopped])
    store.forget_visitors()
    promise = store.add("promises", id=store.new_id(), owner=f"visitor {visitor}", text=text, made_at=store.now())
    return {"promise": promise["id"], **call_cousin("POST", "/do", json=promise).json()}


@public.get("/api/jobs/{job_id}")
def follow(job_id: str) -> dict:
    return job_so_far(job_id) if config.is_cousin() else call_cousin("GET", f"/jobs/{safe(job_id)}").json()


@public.post("/api/copy/{homework_id}")
def copy_homework(homework_id: str, visitor: str | None = Cookie(None)) -> dict:
    """Takes the cousin's file from his Sprite and puts it on this one."""
    paper = call_cousin("GET", f"/homework/{safe(homework_id)}").json()
    if visitor and not store.one("select 1 from copied where homework_id=? and visitor=?", homework_id, visitor):
        store.add("copied", homework_id=homework_id, visitor=visitor, copied_at=store.now())
    return paper


@public.post("/api/listen")
async def hear(request: Request, visitor: str | None = Cookie(None)) -> dict:
    audio = await request.body()
    if not visitor or not 1000 < len(audio) < 2_000_000:
        raise HTTPException(400, "I could not hear that. Hold the button while you speak.")
    if store.allow_try(visitor, "voice"):
        raise HTTPException(429, "The microphone is resting today. Typing works.")
    kind = request.headers.get("content-type", "audio/webm").split(";")[0]
    return {"text": services.listen(audio, kind if kind.startswith("audio/") else "audio/webm")[:config.LONGEST_PROMISE]}


@public.get("/calls/{id}.mp3")
def call_audio(id: str):
    path = config.DATA / "calls" / f"{safe(id)}.mp3"
    if not path.exists() and not config.is_cousin():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(call_cousin("GET", f"/calls/{id}.mp3").content)
    return _audio(id)


@public.get("/video")
def video() -> FileResponse:
    """The film about him. GitHub does not play videos, so his home does."""
    path = config.ROOT / "docs" / "perfect-cousin.mp4"
    return FileResponse(path, media_type="video/mp4", headers={"Cache-Control": "public, max-age=3600"}) if path.exists() else _missing()


public.mount("/", StaticFiles(directory=WEB), name="web")
