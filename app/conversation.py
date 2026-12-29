"""Compose career answers using only reviewed text and a bounded set of goals."""

import asyncio
import os
import re
import time

import httpx
from vercel.cache.aio import get_cache

from .encoder import count
from .grounding import citations
from .knowledge import cards

# Only reviewed task combinations can enter this cache. No messages or profiles.
_cache = {}
_retry_after = {}
_SHARED_TTL = 6 * 3600
MODEL = "@cf/google/gemma-4-26b-a4b-it"
LABEL = "Gemma 4 26B"
QWEN = "Qwen3.8 27B"
OSS = "GPT-OSS 120B"
# Provider, model ID, per-million input/output USD before allowances, timeout.
MODELS = {
    LABEL: ("Cloudflare", MODEL, 0.10, 0.30, 4.5),
    QWEN: ("Groq", "qwen/qwen3.8-27b", 0.80, 4.00, 2.5),
    OSS: ("Groq", "openai/gpt-oss-120b", 0.33, 0.71, 2.5),
}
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


async def request(url, token, task, model, **options):
    async with httpx.AsyncClient(timeout=5, trust_env=False) as client:
        response = await client.post(
            url,
            headers={"Authorization": "Bearer " + token},
            json={
                "model": model,
                "messages": [
                    {"role": "system", "content": SYSTEM},
                    {"role": "user", "content": task},
                ],
                "temperature": 0.25,
                **options,
            },
        )
        response.raise_for_status()
        return response.json()


async def complete(account, token, task):
    return await request(
        f"https://api.cloudflare.com/client/v4/accounts/{account}/ai/v1/chat/completions",
        token,
        task,
        MODEL,
        max_tokens=220,
        chat_template_kwargs={"enable_thinking": False},
    )


async def groq(label, token, task):
    options = (
        {"reasoning_effort": "none"}
        if label == QWEN
        else {"reasoning_effort": "low", "include_reasoning": False}
    )
    return await request(
        "https://api.groq.com/openai/v1/chat/completions",
        token,
        task,
        MODELS[label][1],
        max_completion_tokens=480,
        **options,
    )


async def shared(task, value=None):
    """Read/write only validated answers to preset questions, never user data."""
    if not os.getenv("VERCEL"):
        return None
    try:
        cache = get_cache(namespace="compass-v1")
        key = SYSTEM + "\n" + task
        async with asyncio.timeout(0.45):
            if value is None:
                return await cache.get(key)
            await cache.set(key, value, {"ttl": _SHARED_TTL})
    except (RuntimeError, ValueError, TypeError, KeyError, OSError, TimeoutError):
        # The cache is optional. SDK and transport failures must not break chat.
        return None


async def lookup(task, keys, allowed):
    entry = _cache.get(task)
    origin = "memory"
    if not entry or entry["expires"] <= time.time():
        entry = await shared(task)
        origin = "runtime"
    if (
        isinstance(entry, dict)
        and isinstance(entry.get("model"), str)
        and entry["model"] in allowed
        and isinstance(entry.get("expires"), (float, int))
        and entry["expires"] > time.time()
        and isinstance(entry.get("answer"), str)
        and usable(entry["answer"], keys)
    ):
        _cache[task] = entry
        return entry, origin
    return None, None


def draft(data, attempt, out, keys, simple):
    usage = data["usage"]
    n, m = usage["prompt_tokens"], usage["completion_tokens"]
    if not all(type(v) is int and v > 0 for v in (n, m)):
        return None
    label = attempt["model"]
    _, _, price_in, price_out, _ = MODELS[label]
    cost = round((n * price_in + m * price_out) / 1_000_000, 8)
    attempt.update(input=n, output=m, listUSD=cost)
    info = out["generation"]
    info["listUSD"] = round(info.get("listUSD", 0) + cost, 8)
    # Preserve the cost of rejected drafts alongside the final answer.
    out["stages"].insert(-1, {"name": label, "input": n, "output": m})
    choice = data["choices"][0]
    text = (choice["message"]["content"] or "").strip()
    if simple:
        text = re.split(r"(?<=[.!?])\s+", text, maxsplit=1)[0]
    if choice["finish_reason"] == "stop" and usable(text, keys):
        return text
    return None


def cooldown(label, error):
    code = error.response.status_code
    if code in (401, 403):
        for name, model in MODELS.items():
            if model[0] == MODELS[label][0]:
                _retry_after[name] = time.monotonic() + 300
    elif code == 429:
        seconds = error.response.headers.get("retry-after", "")
        delay = int(seconds) if seconds.isdigit() and len(seconds) < 7 else 60
        _retry_after[label] = time.monotonic() + min(3600, max(1, delay))
    else:
        _retry_after[label] = time.monotonic() + 20


async def compose(out, q, previous, topic):
    key = out["topic"]
    if out["status"] != "ok" or key not in GOALS or out["answer"] != cards[key][2]:
        return out
    account = os.getenv("CLOUDFLARE_ACCOUNT_ID", "").strip()
    token = os.getenv("CLOUDFLARE_API_TOKEN", "").strip()
    backup = os.getenv("GROQ_API_KEY", "").strip()
    allowed = []
    if (
        token
        and re.fullmatch("[a-fA-F0-9]{32}", account)
        and os.getenv("COMPASS_PAUSE_CLOUDFLARE") != "1"
    ):
        allowed.append(LABEL)
    if backup:
        allowed.extend([QWEN, OSS])
    if not allowed:
        return out
    keys, simple = context(key, q, previous, topic)
    task = prompt(keys, simple)
    started = time.monotonic()
    info = out["generation"] = {"status": "fallback", "attempts": []}
    cached, origin = await lookup(task, keys, allowed)
    if cached:
        text = cached["answer"]
        info.update(
            status="cached",
            cache=origin,
            model=cached["model"],
            provider=MODELS[cached["model"]][0],
        )
        out.update(answer=text, links=citations(keys))
        out["stages"][-1] = {"name": "Cached reply", "input": 0, "output": count(text)}
    else:
        for label in allowed:
            provider, _, _, _, limit = MODELS[label]
            start = time.monotonic()
            if start < _retry_after.get(label, 0):
                continue
            attempt = {"model": label, "provider": provider, "status": "unavailable"}
            info["attempts"].append(attempt)
            try:
                call = (
                    complete(account, token, task)
                    if label == LABEL
                    else groq(label, backup, task)
                )
                data = await asyncio.wait_for(call, timeout=limit)
                text = draft(data, attempt, out, keys, simple)
                if not text:
                    attempt["status"] = "rejected"
                    continue
                attempt["status"] = "used"
                info.update(status="used", model=label, provider=provider)
                out.update(answer=text, links=citations(keys))
                out["stages"].pop()
                entry = {
                    "model": label,
                    "answer": text,
                    "expires": time.time() + _SHARED_TTL,
                }
                _cache[task] = entry
                await shared(task, entry)
                break
            except httpx.HTTPStatusError as exc:
                cooldown(label, exc)
                if exc.response.status_code == 429:
                    attempt["status"] = "limited"
            except (TimeoutError, httpx.RequestError):
                _retry_after[label] = time.monotonic() + 20
            except (ValueError, TypeError, KeyError, IndexError, AttributeError):
                attempt["status"] = "rejected"
            finally:
                attempt["ms"] = round((time.monotonic() - start) * 1000)
        if not info["attempts"]:
            info["status"] = "cooldown"
    info["ms"] = round((time.monotonic() - started) * 1000)
    return out
