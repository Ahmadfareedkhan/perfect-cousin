"""The four outside services. On a Sprite every call goes through a Fly.io connector, so no key is ever on this computer.

On a laptop (only for development) the same calls go straight to each service with keys from the environment."""
from __future__ import annotations

import functools
import json
import os
import re
import time

import anthropic
import httpx2 as httpx

from . import config

http = httpx.Client(timeout=60)


class ServiceError(Exception):
    pass


@functools.cache
def gateway(provider: str) -> str:
    found = json.loads(config.run("sprite-env", "connectors", "find", provider))
    if found.get("match") != "connected":
        raise ServiceError(f"{provider} is not connected: {found.get('match')}")
    return found["connector"]["gateway_base_url"]


def ask(method: str, url: str, **kwargs) -> httpx.Response:
    """One request. If the line is bad for a moment, it tries twice more before it gives up."""
    for wait in (0.6, 2, None):
        try:
            answer = http.request(method, url, **kwargs)
            problem = f"{answer.status_code}: {answer.text[:200]}" if answer.status_code >= 400 else None
            again = answer.status_code in (429, 502, 503, 504)
        except httpx.TransportError as lost:
            problem, again = f"nothing ({type(lost).__name__})", True
        if not problem:
            return answer
        if wait is None or not again:
            raise ServiceError(f"{method} {re.sub(r'^https?://[^/]+', '', url)[:90]} said {problem}")
        time.sleep(wait)


# Claude: the cousin's brain -------------------------------------------------------------------------------------------

@functools.cache
def claude() -> anthropic.Anthropic:
    if config.on_laptop():
        return anthropic.Anthropic()
    # The library wants some key. The connector throws this one away and adds the real one.
    return anthropic.Anthropic(base_url=gateway("anthropic"), api_key="kept-by-the-connector")


# Deepgram: his voice, and your promises -------------------------------------------------------------------------------

def _deepgram() -> dict:
    if config.on_laptop():
        return {"base": "https://api.deepgram.com", "headers": {"Authorization": f"Token {os.environ['DEEPGRAM_API_KEY']}"}}
    return {"base": gateway("deepgram"), "headers": {}}


def speak(words: str, voice: str, lively: int) -> bytes:
    """Flux voices are made for talking, not for reading aloud. `lively` goes from -2 (calm) to 2."""
    d = _deepgram()
    return ask("POST", f"{d['base']}/v2/speak", params={"model": voice, "expressivity": lively}, json={"text": words}, headers=d["headers"]).content


def listen(audio: bytes, kind: str) -> str:
    d = _deepgram()
    heard = ask("POST", f"{d['base']}/v1/listen", params={"model": "nova-3", "smart_format": "true"}, content=audio,
                headers={**d["headers"], "Content-Type": kind}).json()
    return heard["results"]["channels"][0]["alternatives"][0]["transcript"].strip()


# Pinecone: his memory -------------------------------------------------------------------------------------------------

PINECONE = {"X-Pinecone-Api-Version": "2025-10"}


@functools.cache
def _pinecone() -> tuple[str, dict]:
    if not config.on_laptop():
        return f"{gateway('pinecone')}/indexes/{config.INDEX}", PINECONE
    headers = {**PINECONE, "Api-Key": os.environ["PINECONE_API_KEY"]}
    host = ask("GET", f"https://api.pinecone.io/indexes/{config.INDEX}", headers=headers).json()["host"]
    return f"https://{host}", headers


def make_index() -> None:
    base = gateway("pinecone") if not config.on_laptop() else "https://api.pinecone.io"
    headers = PINECONE if not config.on_laptop() else {**PINECONE, "Api-Key": os.environ["PINECONE_API_KEY"]}
    if config.INDEX in [i["name"] for i in ask("GET", f"{base}/indexes", headers=headers).json()["indexes"]]:
        return
    ask("POST", f"{base}/indexes/create-for-model", headers=headers, json={
        "name": config.INDEX, "cloud": "aws", "region": "us-east-1",
        "embed": {"model": "llama-text-embed-v2", "field_map": {"text": "text"}}})


def _space(name: str) -> str:
    """Practice on a laptop never mixes with what the real cousin remembers."""
    return f"laptop-{name}" if config.on_laptop() and name == "excuses" else name


def remember(space: str, records: list[dict]) -> None:
    base, headers = _pinecone()
    ask("POST", f"{base}/records/namespaces/{_space(space)}/upsert", headers={**headers, "Content-Type": "application/x-ndjson"},
        content="\n".join(json.dumps(r) for r in records))


def recall(space: str, text: str, how_many: int = 4, only: dict | None = None) -> list[dict]:
    base, headers = _pinecone()
    query = {"inputs": {"text": text}, "top_k": how_many} | ({"filter": only} if only else {})
    hits = ask("POST", f"{base}/records/namespaces/{_space(space)}/search", headers=headers, json={"query": query}).json()["result"]["hits"]
    return [{"id": h["_id"], "score": round(h["_score"], 3), **h["fields"]} for h in hits]


def forget(space: str, ids: list[str]) -> None:
    base, headers = _pinecone()
    ask("POST", f"{base}/vectors/delete", headers=headers, json={"ids": ids, "namespace": _space(space)})


# Box: the family's paper drawer ---------------------------------------------------------------------------------------

@functools.cache
def folder(name: str) -> str:
    if config.on_laptop():
        path = config.DATA / "box" / name
        path.mkdir(parents=True, exist_ok=True)
        return str(path)
    base = f"{gateway('box')}/2.0/folders"
    for item in ask("GET", f"{base}/0/items", params={"limit": 200}).json()["entries"]:
        if item["type"] == "folder" and item["name"] == name:
            return item["id"]
    return ask("POST", base, json={"name": name, "parent": {"id": "0"}}).json()["id"]


def files(folder_name: str) -> dict[str, str]:
    if config.on_laptop():
        from pathlib import Path
        return {p.name: str(p) for p in sorted(Path(folder(folder_name)).iterdir())}
    items = ask("GET", f"{gateway('box')}/2.0/folders/{folder(folder_name)}/items", params={"limit": 500}).json()["entries"]
    return {i["name"]: i["id"] for i in items if i["type"] == "file"}


def fetch(file_id: str) -> bytes:
    if config.on_laptop():
        return open(file_id, "rb").read()
    return ask("GET", f"{gateway('box')}/2.0/files/{file_id}/content", follow_redirects=True).content


def put(folder_name: str, file_name: str, data: bytes) -> str:
    """Saves a file. A second save with the same name becomes a new version of the same file."""
    if config.on_laptop():
        path = f"{folder(folder_name)}/{file_name}"
        open(path, "wb").write(data)
        return path
    known = files(folder_name).get(file_name)
    where = f"{gateway('box')}/upload/files/" + (f"{known}/content" if known else "content")
    about = json.dumps({"name": file_name, "parent": {"id": folder(folder_name)}})
    return ask("POST", where, files=[("attributes", (None, about)), ("file", (file_name, data))]).json()["entries"][0]["id"]
