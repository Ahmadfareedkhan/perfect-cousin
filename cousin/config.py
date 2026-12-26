"""Who am I, and what are the limits? Nothing secret lives here."""
from __future__ import annotations

import functools
import json
import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = Path(os.environ.get("COUSIN_DATA", ROOT / "data"))
MODEL = os.environ.get("COUSIN_MODEL", "claude-opus-5-6")
INDEX = "perfect-cousin"  # our own Pinecone index, and the only one this app ever names

HOME, COUSIN = "perfect-home", "perfect-cousin"
YOU, HIM = "Sami", "Bilal"

# Visitors may try it live, but only this much. After that they see the saved promises.
A_DAY = {"promise": (4, 50), "excuse": (8, 150), "voice": (20, 200)}  # what: (one visitor, everyone together)
LONGEST_PROMISE = 200


def run(*command: str) -> str:
    return subprocess.run(command, capture_output=True, text=True, timeout=20, check=True).stdout


def on_laptop() -> bool:
    return "COUSIN_SPRITE" in os.environ


@functools.cache
def sprite() -> dict:
    """The role comes from the Sprite's own name. A copy has the same files, so a file could not tell the two apart."""
    if on_laptop():
        return {"name": os.environ["COUSIN_SPRITE"]}
    return json.loads(run("sprite-env", "info"))


def is_cousin() -> bool:
    return sprite()["name"] == COUSIN


def cousin_url() -> str:
    """Where home finds the cousin. On Fly.io this only works because of the service grant `family-homework`."""
    return os.environ.get("COUSIN_URL", f"http://homework--{COUSIN}.sprite.internal")
