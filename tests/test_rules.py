"""The rules that keep the cousin honest and visitors private. No internet and no AI in here."""
import json

import pytest

from cousin import brain, config, services, store, web


@pytest.fixture
def desk(monkeypatch):
    monkeypatch.setattr(services, "put", lambda folder, name, data: "box-1")
    monkeypatch.setattr(services, "speak", lambda words, voice: b"mp3")
    return make_desk("I will cancel the gym.")


def make_desk(text, owner=config.YOU):
    promise = store.add("promises", id=store.new_id(), owner=owner, text=text, made_at="2026-12-26T12:00:00+00:00")
    return brain.Desk(brain.new_job(promise), promise)


QUOTE = {"paper": "gym-contract", "exact_words": "agreement with 7 days' written notice instead of 30."}


def test_no_brag_without_homework(desk):
    assert "Save the homework first" in desk.call_home("I did it, cousin.")
    assert not desk.called and store.rows("select * from calls") == []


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
    assert desk.call_home("Seven days, cousin. Not thirty.") == "He picked up." and desk.called


def test_visitors_never_get_samis_papers(desk):
    names = {t["name"] for t in make_desk("I will swim", owner="visitor abc").tools()}
    assert not names & brain.PAPER_TOOLS and "save_homework" in names
    assert brain.PAPER_TOOLS <= {t["name"] for t in desk.tools()}


def finish(desk, title):
    desk.save_homework(title, "plan", "One small step.", [])
    desk.call_home("Done already.")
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
    monkeypatch.setattr(config, "EVERYONE_A_DAY", 6)
    assert [store.allow_try(v) for v in "bcd"] == [None, None, "everyone"]


@pytest.mark.parametrize("id", ["../../.env", "a", "x" * 40, "abc def ghi", "abc;drop"])
def test_strange_ids_are_turned_away(id):
    with pytest.raises(web.HTTPException):
        web.safe(id)
