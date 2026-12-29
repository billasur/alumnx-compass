"""Cloudflare integration regressions. No network or provider credentials required."""

import asyncio

import httpx
import pytest

from app import conversation as chat
from app.agent import respond
from app.knowledge import cards


@pytest.fixture(autouse=True)
def isolated(monkeypatch):
    monkeypatch.setenv("CLOUDFLARE_ACCOUNT_ID", "a" * 32)
    monkeypatch.setenv("CLOUDFLARE_API_TOKEN", "test")
    monkeypatch.setattr(chat, "_cache", {})
    monkeypatch.setattr(chat, "_retry_after", {})
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.delenv("VERCEL", raising=False)
    monkeypatch.delenv("COMPASS_PAUSE_CLOUDFLARE", raising=False)


def reply(q, topic="", previous=""):
    return asyncio.run(respond(q, topic, previous))


def result(text, finish="stop"):
    return {
        "choices": [{"message": {"content": text}, "finish_reason": finish}],
        "usage": {"prompt_tokens": 300, "completion_tokens": 50},
    }


def test_private_context_and_accounting(monkeypatch):
    calls = []

    async def generate(account, token, task):
        calls.append(task)
        return result(
            "Deploy a chatbot with an LLM API, then add retrieval over your documents."
        )

    monkeypatch.setattr(chat, "complete", generate)
    q = "How do I become an FDE? My employer is ExampleCorp."
    a = reply(q, "learning", "I work full time for ACME. Call 1234567890.")
    assert len(calls) == 1
    assert all(x not in calls[0] for x in ("ExampleCorp", "ACME", "1234567890"))
    assert "60 to 90 minutes" in calls[0]
    assert len(a["links"]) == 2 and a["generation"]["status"] == "used"
    assert a["stages"][-1] == {"name": chat.LABEL, "input": 300, "output": 50}
    assert a["generation"]["listUSD"] == 0.000045 and a["cost"] == 0
    b = reply("How do I become an FDE?", "learning", "I work full time.")
    assert b["generation"]["status"] == "cached" and len(calls) == 1
    assert not b["generation"].get("listUSD") and b["answer"] == a["answer"]
    reply("How do I become an FDE?")
    assert len(calls) == 2


@pytest.mark.parametrize(
    "q",
    [
        "How much is the Standard plan?",
        "Can you guarantee a job?",
        "What is the refund policy?",
        "Post a job",
        "Contact Alumnx",
        "I am a fresher, email me at me@example.org",
        "What is an FDE and what is the refund policy?",
        "When do classes start?",
    ],
)
def test_local_only(q, monkeypatch):
    async def fail(*args):
        pytest.fail("Unexpected provider request")

    monkeypatch.setattr(chat, "complete", fail)
    assert "generation" not in reply(q)


@pytest.mark.parametrize(
    "draft",
    [
        result("A chatbot guarantees a 50% salary increase."),
        result("Make a deployed chatbot in 91 days."),
        result("Publish a deployed chatbot. See https://example.org."),
        result("Deploy a chatbot with an LLM API.", "length"),
        {"choices": []},
        {},
        None,
    ],
)
def test_invalid_draft_keeps_reviewed_answer(draft, monkeypatch):
    async def generate(*args):
        return draft

    monkeypatch.setattr(chat, "complete", generate)
    r = reply("How do I become an FDE?")
    assert (
        r["answer"] == cards["roadmap"][2] and r["generation"]["status"] == "fallback"
    )
    assert r["stages"][-1]["name"] == "KB answer"
    if draft and draft.get("usage"):
        assert r["stages"][-2]["output"] == 50


def test_quota(monkeypatch):
    async def limited(*args):
        raise httpx.HTTPStatusError(
            "rate limit",
            request=httpx.Request("POST", "https://example.org"),
            response=httpx.Response(429),
        )

    monkeypatch.setattr(chat, "complete", limited)
    assert reply("What is an FDE?")["generation"]["status"] == "fallback"
    assert reply("How do I become an FDE?")["generation"]["status"] == "cooldown"


def test_timeout(monkeypatch):
    async def slow(*args):
        raise TimeoutError

    monkeypatch.setattr(chat, "complete", slow)
    assert reply("What is an FDE?")["answer"] == cards["fde"][2]


def test_follow_up_without_credentials(monkeypatch):
    monkeypatch.delenv("CLOUDFLARE_API_TOKEN")
    r = reply("What should I do next?", "roadmap")
    assert "generation" not in r and r["topic"] == "portfolio"
    assert reply("Explain that simply", "portfolio")["topic"] == "portfolio"


def test_cloudflare_failure_routes_to_groq_and_caches_origin(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "groq-test")
    calls = []

    async def fail(account, token, task):
        assert token == "test"
        calls.append(task)
        raise TimeoutError

    async def backup(label, token, task):
        assert label == chat.QWEN and token == "groq-test"
        calls.append(task)
        return result(
            "Deploy a chatbot using an LLM API and add retrieval over your documents."
        )

    monkeypatch.setattr(chat, "complete", fail)
    monkeypatch.setattr(chat, "groq", backup)
    a = reply("How do I become an FDE? My employer is PrivateLtd.")
    b = reply("How do I become an FDE?")
    assert len(calls) == 2 and calls[0] == calls[1] and "PrivateLtd" not in calls[1]
    assert (
        a["generation"]["provider"] == "Groq" and a["generation"]["model"] == chat.QWEN
    )
    assert a["generation"]["listUSD"] == 0.00044
    assert (
        b["generation"]["status"] == "cached" and b["generation"]["model"] == chat.QWEN
    )
    assert b["generation"]["attempts"] == []
    assert a["answer"] == b["answer"] and a["links"] == b["links"]


def test_invalid_drafts_and_second_backup(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "key")

    async def invalid(*args):
        return result("An unsupported chatbot guarantee.")

    async def backup(label, token, task):
        if label == chat.QWEN:
            return result("A chatbot in 700 days.")
        return result("Add retrieval to your chatbot and test quality and security.")

    monkeypatch.setattr(chat, "complete", invalid)
    monkeypatch.setattr(chat, "groq", backup)
    a = reply("How do I become an FDE?")
    assert [s["name"] for s in a["stages"][-3:]] == [chat.LABEL, chat.QWEN, chat.OSS]
    assert [x["status"] for x in a["generation"]["attempts"]] == [
        "rejected",
        "rejected",
        "used",
    ]
    assert a["generation"]["listUSD"] == pytest.approx(0.0006195)
    assert a["generation"]["model"] == chat.OSS and "700" not in a["answer"]


def test_provider_breakers_and_exhaustion(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "key")

    async def fail(*args):
        raise httpx.HTTPStatusError(
            "limit",
            request=httpx.Request("POST", "https://example.org"),
            response=httpx.Response(429, headers={"retry-after": "120"}),
        )

    monkeypatch.setattr(chat, "complete", fail)
    monkeypatch.setattr(chat, "groq", fail)
    a = reply("How do I become an FDE?")
    assert len(a["generation"]["attempts"]) == 3
    assert a["answer"] == cards["roadmap"][2] and a["links"]
    assert reply("What is an FDE?")["generation"]["status"] == "cooldown"
    assert len(chat._retry_after) == 3
    assert not chat._cache


def test_shared_cache_survives_new_process_and_excludes_raw_text(monkeypatch):
    monkeypatch.setenv("VERCEL", "1")
    stored = {}

    class Cache:
        async def get(self, key):
            return stored.get(key)

        async def set(self, key, value, options):
            assert options["ttl"] == 21600
            stored[key] = value

    async def generate(*args):
        assert not stored
        return result("Add retrieval to your chatbot and test quality and security.")

    monkeypatch.setattr(chat, "complete", generate)
    monkeypatch.setattr(chat, "get_cache", lambda namespace: Cache())
    a = reply("How do I become an FDE? My employer is PrivateLtd.")
    assert stored and "PrivateLtd" not in str(stored)
    chat._cache.clear()
    b = reply("How do I become an FDE?")
    assert a["answer"] == b["answer"] and b["generation"]["cache"] == "runtime"


def test_groq_only_and_no_shared_cache(monkeypatch):
    monkeypatch.setenv("COMPASS_PAUSE_CLOUDFLARE", "1")
    monkeypatch.setenv("GROQ_API_KEY", "key")
    monkeypatch.setenv("VERCEL", "1")

    def unavailable(**kwargs):
        raise RuntimeError

    async def backup(*args):
        return result("Add retrieval to your chatbot and test quality and security.")

    monkeypatch.setattr(chat, "get_cache", unavailable)
    monkeypatch.setattr(chat, "groq", backup)
    r = reply("How do I become an FDE?")
    assert (
        r["generation"]["provider"] == "Groq" and len(r["generation"]["attempts"]) == 1
    )
    assert "generation" not in reply("Compare Accelerator plans")
