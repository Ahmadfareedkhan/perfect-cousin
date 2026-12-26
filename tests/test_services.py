import httpx2 as httpx
import pytest

from cousin import services


def answers(monkeypatch, *script):
    """A phone line that gives these answers, one after the other."""
    asked = []

    def request(method, url, **kwargs):
        asked.append(url)
        step = script[len(asked) - 1]
        if isinstance(step, Exception):
            raise step
        return httpx.Response(step, text="hello")
    monkeypatch.setattr(services.http, "request", request)
    monkeypatch.setattr(services.time, "sleep", lambda s: None)
    return asked


def test_a_bad_moment_is_tried_again(monkeypatch):
    asked = answers(monkeypatch, 502, httpx.ConnectError("lost"), 200)
    assert services.ask("GET", "https://x.example/a").text == "hello" and len(asked) == 3


def test_a_real_no_is_not_tried_again(monkeypatch):
    asked = answers(monkeypatch, 403, 200)
    with pytest.raises(services.ServiceError, match="403"):
        services.ask("GET", "https://x.example/a")
    assert len(asked) == 1


def test_it_gives_up_after_three(monkeypatch):
    asked = answers(monkeypatch, 503, 503, 503, 200)
    with pytest.raises(services.ServiceError, match="/a said 503"):
        services.ask("GET", "https://x.example/a")
    assert len(asked) == 3
