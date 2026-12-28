"""You give an excuse. He remembers every one you ever gave him, by what it means and not by how you said it."""
from __future__ import annotations

from datetime import datetime

from . import brain, config, services, store, sums

TIMES = {1: "This is the first time.", 2: "Counting this one, that is twice."}


class Excuse(brain.Desk):
    uses = {"same_excuse", "answer_excuse"}
    nudge = "You are not finished. Answer the excuse."

    def __init__(self, promise: dict, text: str, owner: str, earlier: list[dict]):
        self.promise, self.text, self.owner, self.earlier = promise, text, owner, earlier
        self.job, self.homework, self.own, self.finished = {"id": ""}, None, owner == config.YOU, False
        self.same: list[dict] | None = None
        self.saved: dict | None = None
        paper = store.one("select body from homework where promise_id=?", promise["id"])
        self.done = bool(paper)
        self.known = "\n".join([promise["text"], text, store.now()[:10], paper["body"] if paper else "", *(e["text"] for e in earlier)])

    def step(self, text: str) -> None:
        pass  # an answer takes seconds, so there is nothing to follow

    def brief(self) -> str:
        who = config.YOU if self.own else "Your cousin (a visitor, name unknown)"
        list_of = "\n".join(f"{n}. \"{e['text']}\" ({_day(e['made_at'])}, about \"{e['promise']}\")" for n, e in enumerate(self.earlier, 1))
        return brain.today() + f"""{who} promised: "{self.promise['text']}" {"You finished that homework already. It is waiting for them." if self.done else ""}
Now they give you this excuse: "{self.text}"

Earlier excuses, closest in meaning first:
{list_of or "none"}

First call same_excuse. Two excuses are the same when the reason behind them is the same, even with other words and about
another promise. Then answer with answer_excuse: one or two short spoken sentences, under 30 words. If they used it before, say
so with the count the tool gives you, and quote the old one. Be funny about the excuse and kind to the person. End with a tiny
next step, or the homework that is ready.

If the excuse is about something serious, such as illness, a death, fear, or no money, drop the jokes. Be gentle, say the
promise can wait, and do not count."""

    def same_excuse(self, numbers: list[int]) -> str:
        if wrong := [n for n in numbers if not 1 <= n <= len(self.earlier)]:
            raise ValueError(f"There is no excuse number {wrong[0]}")
        self.same = [self.earlier[n - 1] for n in sorted(set(numbers))]
        times = len(self.same) + 1
        answer = TIMES.get(times, f"Counting this one, that is {times} times.") + "".join(
            f" On {_day(e['made_at'])}: \"{e['text']}\"." for e in self.same)
        self.known += "\n" + answer
        return answer

    def answer_excuse(self, words: str, serious: bool) -> str:
        if self.same is None:
            return "First call same_excuse, even if the list is empty."
        if invented := sums.made_up(words, self.known):
            return "NOT SAID. These came from nowhere: " + ", ".join(invented)
        if len(words.split()) > 45:
            return "Too long. Say it in under 30 words."
        id = brain.record(words, calm=serious)
        same = [{"text": e["text"], "made_at": e["made_at"]} for e in self.same]
        self.saved = store.add("excuses", id=id, promise_id=self.promise["id"], owner=self.owner, text=self.text, words=words, same=same, made_at=store.now())
        services.remember("excuses", [{"_id": id, "text": self.text, "who": self.owner, "promise": self.promise["text"], "made_at": self.saved["made_at"]}])
        self.finished = True
        return "Said."


def _day(when: str) -> str:
    return sums.say(datetime.fromisoformat(when).astimezone(brain.LAHORE).date())


def earlier(text: str, owner: str) -> list[dict]:
    """What he remembers: Sami's old excuses and this visitor's own, closest in meaning first.

    The search needs a few seconds before it knows a new excuse, so the newest ones also come straight from the disk."""
    found = services.recall("excuses", text, 5, {"who": {"$in": sorted({config.YOU, owner})}})
    fresh = store.rows("select e.id, e.text, e.made_at, p.text promise from excuses e join promises p on p.id=e.promise_id "
                       "where e.owner=? order by e.made_at desc limit 3", owner)
    known = {f["id"] for f in found}
    return [{k: e[k] for k in ("text", "made_at", "promise")} for e in found + [f for f in fresh if f["id"] not in known]]


def give(promise: dict, text: str, owner: str) -> dict:
    talk = Excuse(promise, text, owner, earlier(text, owner))
    brain.think(talk)
    return {"id": talk.saved["id"], "text": text, "words": talk.saved["words"], "made_at": talk.saved["made_at"],
            "same": [{"text": e["text"], "made_at": e["made_at"]} for e in talk.same]}
