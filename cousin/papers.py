"""Sami's papers. They live in Box. Each Sprite keeps a copy on its disk so it can check every quote word for word."""
from __future__ import annotations

import re

from . import config, services

FOLDER = f"{config.YOU}'s papers"


def _drawer():
    path = config.DATA / "papers"
    path.mkdir(parents=True, exist_ok=True)
    return path


def bring_from_box() -> list[str]:
    for name, file_id in services.files(FOLDER).items():
        (_drawer() / name).write_bytes(services.fetch(file_id))
    return names()


def names() -> list[str]:
    return sorted(p.stem for p in _drawer().glob("*.txt"))


def read(paper: str) -> list[str]:
    if paper not in names():
        raise ValueError(f"There is no paper called {paper!r}. The papers are: {', '.join(names())}")
    return (_drawer() / f"{paper}.txt").read_text(encoding="utf-8").splitlines()


def numbered(paper: str) -> str:
    return "\n".join(f"{n:>3}  {line}" for n, line in enumerate(read(paper), 1))


def pieces(paper: str) -> list[dict]:
    """Cuts a paper into small pieces for the search: one numbered clause, or one paragraph, at a time."""
    title, heading, out, block = read(paper)[0], "", [], []

    def close():
        if block and len(" ".join(t for _, t in block)) > 25:
            text = " ".join(t for _, t in block)
            out.append({"_id": f"{paper}:{block[0][0]}", "paper": paper, "line": block[0][0],
                        "text": f"{title}. {heading}. {text}" if heading else f"{title}. {text}"})
        block.clear()

    for n, line in enumerate(read(paper), 1):
        text = line.strip()
        if not text:
            close()
        elif re.fullmatch(r"(\d+\. )?[A-Z][A-Z' ,&-]{3,}(\(.*\))?", text):
            close()
            heading = text.title()
        else:
            if re.match(r"\d+\.\d+ |- ", text):
                close()
            block.append((n, text))
    close()
    return out


def find_quote(paper: str, quote: str) -> int | None:
    """The line where these exact words start, or None. Line breaks and spaces do not matter. The words do."""
    squash = lambda s: re.sub(r"\s+", " ", s.replace("\u2019", "'").replace("\u201c", '"').replace("\u201d", '"')).strip().lower()
    wanted = squash(quote)
    lines = [(n, squash(line)) for n, line in enumerate(read(paper), 1) if line.strip()]
    at = " ".join(words for _, words in lines).find(wanted) if len(wanted) >= 8 else -1
    for n, words in lines if at >= 0 else []:
        if at < len(words) + 1:
            return n
        at -= len(words) + 1
    return None
