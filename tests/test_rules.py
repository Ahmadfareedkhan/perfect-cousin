"""The rules that keep the cousin honest and visitors private. No internet and no AI in here."""
import json

import pytest

from cousin import brain, config, services, store, web


@pytest.fixture
def desk(monkeypatch):
    monkeypatch.setattr(services, "put", lambda folder, name, data: "box-1")
    monkeypatch.setattr(services, "speak", lambda words, voice, lively: f"{lively}".encode())
    return make_desk("I will cancel the gym.")


def make_desk(text, owner=config.YOU):
    promise = store.add("promises", id=store.new_id(), owner=owner, text=text, made_at="2026-12-26T12:00:00+00:00")
    return brain.Desk(brain.new_job(promise), promise)


QUOTE = {"paper": "gym-contract", "exact_words": "agreement with 7 days' written notice instead of 30."}


def test_no_brag_without_homework(desk):
    assert "Save the homework first" in desk.call_home("I did it, cousin.", False)
    assert not desk.finished and store.rows("select * from calls") == []


def test_a_quote_that_is_not_in_the_paper_is_refused(desk):
    said = desk.save_homework("Letter", "letter", "Please end it.", [{**QUOTE, "exact_words": "you may leave whenever you like, dear"}])
    assert said.startswith("NOT SAVED") and desk.homework is None


def test_a_number_from_nowhere_is_refused(desk):
    desk.read_paper("gym-contract")
    assert "$45.00" in desk.save_homework("Letter", "letter", "You took $45.00 from me.", [QUOTE])
    assert "3 March" in desk.save_homework("Letter", "letter", "It ends on 3 March 2027.", [QUOTE])


def test_a_date_from_the_date_tool_is_fine(desk):
    desk.read_paper("gym-contract")
    desk.add_days("2026-12-26", 7)
    assert desk.save_homework("Letter", "letter", "My $39.00 membership ends on 2 January 2027.", [QUOTE]) == "Saved. Now call home."
    assert json.loads(desk.homework["proof"])[0]["line"] == 46
    assert desk.call_home("Seven days, cousin. Not thirty.", False) == "He picked up." and desk.finished


def test_visitors_never_get_samis_papers(desk):
    names = {t["name"] for t in make_desk("I will swim", owner="visitor abc").tools()}
    assert not names & brain.PAPER_TOOLS and "save_homework" in names
    assert brain.PAPER_TOOLS <= {t["name"] for t in desk.tools()}


def finish(desk, title):
    desk.save_homework(title, "plan", "One small step.", [])
    desk.call_home("Done already.", False)
    store.change("jobs", desk.job["id"], state="done", ended_at=store.now())


def test_the_wall_shows_only_finished_work_for_sami(desk):
    finish(desk, "Gym letter")
    unfinished = make_desk("I will run.")
    unfinished.save_homework("Half a plan", "plan", "Step one.", [])
    finish(make_desk("I will leave my wife", owner="visitor abc"), "Private")
    assert [d["homework"]["title"] for d in web.shelf()["done"]] == ["Gym letter"]


def test_visitors_are_forgotten_after_a_day_and_sami_is_not(desk):
    finish(desk, "Gym letter")
    finish(make_desk("something private", owner="visitor abc"), "Private")
    store.add("promises", id="fresh-one", owner="visitor new", text="today", made_at=store.now())
    with store.db() as con:
        con.execute("update promises set made_at='2020-01-01T00:00:00+00:00' where owner like 'visitor abc'")
    store.forget_visitors()
    left = json.dumps([store.rows(f"select * from {t}") for t in ("promises", "jobs", "steps", "homework", "calls")])
    assert "private" not in left.lower() and "Gym letter" in left and "fresh-one" in left


def test_live_tries_have_a_limit(monkeypatch):
    assert [store.allow_try("a") for _ in range(5)] == [None] * 4 + ["you"]
    monkeypatch.setitem(config.A_DAY, "promise", (4, 6))
    assert [store.allow_try(v) for v in "bcd"] == [None, None, "everyone"]
    assert store.allow_try("a", "excuse") is None  # excuses are counted on their own


@pytest.mark.parametrize("id", ["../../.env", "a", "x" * 40, "abc def ghi", "abc;drop"])
def test_strange_ids_are_turned_away(id):
    with pytest.raises(web.HTTPException):
        web.safe(id)


def test_evening_voicemail_may_only_use_real_numbers(desk, monkeypatch):
    from cousin import evening
    monkeypatch.setenv("COUSIN_TODAY", "2026-12-31")
    finish(desk, "Gym letter")
    night = evening.Evening()
    assert "evening" in night.brief() and "Gym letter" in night.brief()
    assert "$52.00" in night.leave_voicemail("They took $52 from you, cousin.", "He will laugh.")
    night.read_paper("gym-contract")
    assert night.leave_voicemail("They take $39 tomorrow, cousin.", "He will laugh.") == "Saved. Good night."
    saved = web.evenings()
    assert [e["day"] for e in saved] == ["2026-12-31"] and "came from nowhere" in saved[0]["steps"][0]["text"]
    with store.db() as con:
        con.execute("insert into promises values ('old-visitor', 'visitor abc', 'something private', '2020-01-01T00:00:00+00:00')")
    assert evening.tonight() == "Tonight is already done."  # a second alarm on the same evening does nothing
    assert not store.one("select 1 from promises where id='old-visitor'")  # but old visitors are forgotten every evening


def test_the_evening_can_only_end_with_a_voicemail():
    from cousin import evening
    names = {t["name"] for t in evening.Evening().tools()}
    assert "leave_voicemail" in names and not names & {"save_homework", "call_home"}
    assert "leave_voicemail" not in {t["name"] for t in make_desk("I will run").tools()}


@pytest.fixture
def memory(monkeypatch):
    """A small stand-in for Pinecone: it finds everything the right people said, and forgets when told."""
    from cousin import excuses
    kept = {}
    monkeypatch.setattr(services, "remember", lambda space, records: kept.update({r["_id"]: r for r in records}))
    monkeypatch.setattr(services, "recall", lambda space, text, n, only: [{**r, "id": i} for i, r in kept.items() if r["who"] in only["who"]["$in"]])
    monkeypatch.setattr(services, "forget", lambda space, ids: [kept.pop(i) for i in ids])
    return kept


def say(desk, text, same, words="Again, cousin?", owner=config.YOU):
    from cousin import excuses
    talk = excuses.Excuse(desk.promise, text, owner, excuses.earlier(text, owner))
    counted = talk.same_excuse(same)
    assert talk.answer_excuse(words, False) == "Said."
    return counted


def test_code_counts_the_excuses(desk, memory):
    assert say(desk, "It was raining.", []) == "This is the first time."
    assert "that is twice" in say(desk, "Too cold outside.", [1])
    counted = say(desk, "The weather again.", [1, 2, 2])
    assert "that is 3 times" in counted and "It was raining." in counted and "Too cold outside." in counted


def test_he_must_think_back_before_he_answers(desk, memory):
    from cousin import excuses
    talk = excuses.Excuse(desk.promise, "It was raining.", config.YOU, [])
    assert "First call same_excuse" in talk.answer_excuse("Rain, cousin?", False)
    with pytest.raises(ValueError, match="no excuse number 1"):
        talk.same_excuse([1])
    talk.same_excuse([])
    assert "$80.00" in talk.answer_excuse("That rain cost you $80, cousin.", False) and not talk.finished


def test_a_visitors_excuse_stays_private_and_is_forgotten(desk, memory):
    say(desk, "It was raining.", [])
    say(desk, "my divorce", [], owner="visitor abc")
    assert [e["text"] for e in web.samis_excuses()] == ["It was raining."]
    from cousin import excuses
    assert "my divorce" not in str(excuses.earlier("x", "visitor other")) and "my divorce" in str(excuses.earlier("x", "visitor abc"))
    with store.db() as con:
        con.execute("update excuses set made_at='2020-01-01T00:00:00+00:00'")
    web.forget()
    assert [r["text"] for r in memory.values()] == ["It was raining."] and len(list((config.DATA / "calls").glob("*.mp3"))) == 1


def test_he_is_calm_about_serious_things(desk, memory):
    from cousin import excuses
    for serious, sound in ((False, b"1"), (True, b"0")):
        talk = excuses.Excuse(desk.promise, "x", config.YOU, [])
        talk.same_excuse([])
        talk.answer_excuse("I am here, cousin.", serious)
        assert (config.DATA / "calls" / f"{talk.saved['id']}.mp3").read_bytes() == sound


def test_he_has_a_voice_for_urdu_and_hindi(monkeypatch):
    used = []
    monkeypatch.setattr(services, "speak", lambda words, voice, lively: used.append(voice) or b"mp3")
    for words in ("Done already, cousin.", "\u0627\u0633\u0646\u0648\u0632 \u06a9\u0627 \u0628\u0679\u0646", "Nani says \u0686\u0646\u062f\u0627, cousin. Post the letter.", "\u0928\u092e\u0938\u094d\u0924\u0947"):
        brain.record(words)
    assert used == ["flux-rohan-en", "flux-usman-ur", "flux-rohan-en", "flux-nikhil-hi"]
