"""Retry policy of the Gemini wrapper (no network)."""

from types import SimpleNamespace

import httpx
import pytest

from uniagent import llm


@pytest.fixture
def fake_client(monkeypatch):
    monkeypatch.setattr(llm, "MIN_SECONDS_BETWEEN_CALLS", 0)
    monkeypatch.setattr(llm.time, "sleep", lambda s: None)

    def install(outcomes):
        it = iter(outcomes)

        def generate_content(**kw):
            o = next(it)
            if isinstance(o, Exception):
                raise o
            return o

        monkeypatch.setattr(llm, "client", lambda: SimpleNamespace(models=SimpleNamespace(generate_content=generate_content)))

    return install


def test_network_drop_and_rate_limit_are_retried(fake_client):
    fake_client([httpx.ConnectError("getaddrinfo failed"), RuntimeError("429 RESOURCE_EXHAUSTED"), "ok"])
    assert llm.generate("m", "p") == "ok"


def test_other_errors_are_raised_at_once(fake_client):
    fake_client([ValueError("400 INVALID_ARGUMENT: prompt of 1500 tokens"), "never reached"])
    with pytest.raises(ValueError):
        llm.generate("m", "p")
