"""Every evening at eight he wakes up, works out what waiting has cost Sami today, and leaves a voicemail.

Fly.io starts this on a schedule: see scripts/evenings.sh. It does nothing if tonight is already done."""
from __future__ import annotations

from datetime import date

from . import brain, config, store, sums, web


class Evening(brain.Desk):
    uses = brain.PAPER_TOOLS | brain.SUM_TOOLS | {"leave_voicemail"}
    nudge = "You are not finished. Leave the voicemail."

    def __init__(self):
        self.job, self.homework, self.own, self.finished, self.steps = {"id": ""}, None, True, False, []
        self.shelf = web.shelf()["done"]
        self.before = store.rows("select day,diary from evenings order by day")
        self.day = brain.date_in_lahore().isoformat()
        # Everything here was checked when he wrote it, so tonight he may repeat it.
        self.known = "\n".join([self.day, *(d["homework"]["body"] for d in self.shelf)])

    def step(self, text: str) -> None:
        self.steps.append({"at": store.now(), "text": text})

    def brief(self) -> str:
        born = web.born() or {"at": self.day}
        evening = (date.fromisoformat(self.day) - date.fromisoformat(born["at"][:10])).days + 1
        todo = "\n".join(f"- \"{p['text']}\" You finished it: {d['homework']['title']}" for d in self.shelf
                         for p in [store.one("select text from promises where id=?", d["promise_id"])])
        diary = "\n".join(f"- {sums.say(date.fromisoformat(b['day']))}: {b['diary']}" for b in self.before[-6:]) or "- nothing yet"
        excuses = "\n".join(f"- about \"{e['promise']}\": \"{e['text']}\"" for e in web.samis_excuses()[:8]) or "- none yet"
        return brain.today() + f"""It is eight in the evening, evening {evening} since you were copied. {config.YOU} has not sent any of your letters or
started any of your plans. He is not picking up the phone, so tonight you leave a voicemail.

What he promised, and what is waiting for him:
{todo}

Your diary so far. Do not repeat yourself:
{diary}

Excuses he gave you since the copy:
{excuses}

Look at what waiting costs him today: a date that moved, a fee that comes closer, someone who is waiting. Check it in the papers
and with the date tools. Choose the one thing that matters most tonight. The voicemail is two or three short spoken sentences,
under 45 words. The diary line is one honest sentence for yourself, and it may be kind."""

    def leave_voicemail(self, words: str, diary: str) -> str:
        if invented := sums.made_up(f"{words}\n{diary}", self.known):
            self.step(f"Checked my numbers. {', '.join(invented)} came from nowhere, so I am fixing that")
            return "NOT SAVED. These are not in any paper you read or any tool answer: " + ", ".join(invented)
        if len(words.split()) > 60:
            return "Too long for a voicemail. Say it in under 45 words."
        self.step("He did not pick up. Left a voicemail")
        store.add("evenings", id=brain.record(words), day=self.day, words=words, diary=diary, steps=self.steps, made_at=store.now())
        self.finished = True
        return "Saved. Good night."


def tonight() -> str:
    web.forget()  # what visitors left more than a day ago
    evening = Evening()
    if any(b["day"] == evening.day for b in evening.before):
        return "Tonight is already done."
    brain.think(evening)
    return store.one("select words from evenings where day=?", evening.day)["words"]


if __name__ == "__main__":
    print(tonight() if config.is_cousin() else "Only the cousin does evenings.")
