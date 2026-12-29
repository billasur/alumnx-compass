"""Compose career answers using only reviewed text and a bounded set of goals."""

import asyncio
import os
import re
import time

import httpx

from .encoder import count
from .grounding import citations
from .knowledge import cards

# Only reviewed task combinations can enter this cache. No messages or profiles.
_cache = {}
_retry_after = 0.0
MODEL = "@cf/google/gemma-4-26b-a4b-it"
LABEL = "Gemma 4 26B"
# Each pair is a safe paraphrase of an intent and an anchor the answer must retain.
GOALS = {
    "fde": ("What does a Forward Deployed Engineer do?", "customer"),
    "roles": ("How do the AI, ML, data science and FDE roles differ?", "engineer"),
    "roadmap": ("How can I move into AI engineering or become an FDE?", "chatbot"),
    "portfolio": ("What could I build and show in my portfolio?", "demo"),
    "learning": ("How do I learn AI alongside a full-time job?", "minutes"),
    "interview": ("How should I prepare for an AI engineering interview?", "interview"),
    "mistakes": (
        "What mistakes should I avoid when building AI applications?",
        "retrieval",
    ),
    "freshers": ("Where should I start as a fresher?", "github"),
    "early": (
        "What roles and projects should I target early in my career?",
        "associate",
    ),
    "senior": (
        "What roles and skills should I target as an experienced engineer?",
        "solutions",
    ),
    "rag": ("What does RAG mean and where does it fit in the course?", "retrieval"),
    "mcp": ("What does MCP mean and how will I use it?", "model context protocol"),
    "projects": ("What are examples of projects Alumnx has built?", "research"),
    "programs": ("Which Alumnx programs can I choose from?", "mentorship"),
}
SYSTEM = """You are Compass at Alumnx. Write like a colleague responding in chat.
Use only the notes. Answer immediately. For definitions, describe the work and stop. For advice, give the first action and the next step. Prefer concrete verbs. Keep conditions and distinctions.
Do not repeat the question or add generic advice, endorsements, links, new claims, promises, headings, markdown or a closing question. Stop after answering.
Use a single paragraph of at most 55 words unless asked to be shorter."""


def context(key, q, previous, topic):
    # Return only allowlisted keys and a boolean. No free text crosses this boundary.
    keys = [key]
    if key in {
        "roadmap",
        "learning",
        "portfolio",
        "interview",
        "early",
        "senior",
        "freshers",
    }:
        cues = q.lower() + (" " + previous.lower() if topic in GOALS else "")
        if re.search(
            r"full.time|while working|alongside|after work|working professional", cues
        ):
            keys.append("learning")
        years = re.search(r"\b(\d{1,2})\+? (?:years?|yrs?)", cues)
        if key not in {"early", "senior", "freshers"}:
            if re.search(r"fresher|student|new graduate|no (?:work )?experience", cues):
                keys.append("freshers")
            elif years:
                keys.append(
                    "senior"
                    if int(years[1]) >= 4
                    else "early"
                    if int(years[1])
                    else "freshers"
                )
            elif topic in {"early", "senior", "freshers"}:
                keys.append(topic)
        if key == "learning" and re.search(r"become|transition|switch|roadmap", cues):
            keys.append("roadmap")
        if key == "portfolio":
            keys.append("research")
    return tuple(dict.fromkeys(keys)), bool(
        re.search(r"simpl|plain (english|language)|shorter|eli5", q, re.IGNORECASE)
    )


def prompt(keys, simple):
    task = GOALS[keys[0]][0]
    if simple:
        task += " Reply in ONE sentence, at most 25 words, without jargon."
    return "Notes:\n" + "\n".join(cards[k][2] for k in keys) + "\nQuestion: " + task


def usable(text, keys):
    notes = " ".join(cards[k][2] for k in keys).lower()
    words = set(re.findall(r"[a-z]{4,}", text.lower()))
    if not 5 <= len(text.split()) <= 85 or GOALS[keys[0]][1] not in text.lower():
        return False
    if re.search(
        r"https?:|www\.|[@<>₹$*#]|guarantee|salary|placement rate|refund|scholarship|\b(?:INR|USD)\b",
        text,
        re.IGNORECASE,
    ):
        return False
    if keys[0] == "programs" and "accelerator" not in text.lower():
        return False
    if (
        keys[0] == "learning"
        and "accelerator" in text.lower()
        and not re.search(r"4 (?:to|or) 5|4[–-]5|four to five", text.lower())
    ):
        return False
    return (
        text.endswith((".", "!"))
        and set(re.findall(r"\d+(?:\.\d+)?", text))
        <= set(re.findall(r"\d+(?:\.\d+)?", notes))
        and len(words.intersection(re.findall(r"[a-z]{4,}", notes))) >= 3
    )


async def complete(account, token, task):
    async with httpx.AsyncClient(timeout=6, trust_env=False) as client:
        response = await client.post(
            f"https://api.cloudflare.com/client/v4/accounts/{account}/ai/v1/chat/completions",
            headers={"Authorization": "Bearer " + token},
            json={
                "model": MODEL,
                "messages": [
                    {"role": "system", "content": SYSTEM},
                    {"role": "user", "content": task},
                ],
                "max_tokens": 220,
                "temperature": 0.25,
                "chat_template_kwargs": {"enable_thinking": False},
            },
        )
        response.raise_for_status()
        return response.json()


async def compose(out, q, previous, topic):
    global _retry_after
    key = out["topic"]
    account = os.getenv("CLOUDFLARE_ACCOUNT_ID", "").strip()
    token = os.getenv("CLOUDFLARE_API_TOKEN", "").strip()
    if (
        not token
        or not re.fullmatch("[a-fA-F0-9]{32}", account)
        or out["status"] != "ok"
        or key not in GOALS
        or out["answer"] != cards[key][2]
    ):
        return out

    keys, simple = context(key, q, previous, topic)
    started = time.monotonic()
    info = out["generation"] = {"model": LABEL, "status": "fallback"}
    cached = _cache.get((keys, simple))
    if cached and cached[0] > started:
        info.update(status="cached", ms=0)
        out.update(answer=cached[1], links=citations(keys))
        out["stages"][-1] = {
            "name": "Cached reply",
            "input": 0,
            "output": count(cached[1]),
        }
        return out
    if started < _retry_after:
        info.update(status="cooldown", ms=0)
        return out
    try:
        result = await asyncio.wait_for(
            complete(account, token, prompt(keys, simple)), timeout=7
        )
        usage = result["usage"]
        n, m = usage["prompt_tokens"], usage["completion_tokens"]
        if not all(type(v) is int and v > 0 for v in (n, m)):
            return out
        # Count provider tokens even if validation discards a draft.
        info["listUSD"] = round((n * 0.10 + m * 0.30) / 1_000_000, 8)
        stage = {"name": LABEL, "input": n, "output": m}
        out["stages"].insert(-1, stage)
        choice = result["choices"][0]
        text = (choice["message"]["content"] or "").strip()
        if simple:
            text = re.split(r"(?<=[.!?])\s+", text, maxsplit=1)[0]
        if choice["finish_reason"] == "stop" and usable(text, keys):
            info["status"] = "used"
            out.update(answer=text, links=citations(keys))
            out["stages"].pop()
            _cache[(keys, simple)] = (started + 900, text)
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code == 429:
            _retry_after = time.monotonic() + 60
    except (
        httpx.HTTPError,
        TimeoutError,
        ValueError,
        TypeError,
        KeyError,
        IndexError,
        AttributeError,
    ):
        # Never expose provider payloads, request URLs or headers in chat.
        pass
    finally:
        info["ms"] = round((time.monotonic() - started) * 1000)
    return out
