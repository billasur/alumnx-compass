"""Reproduce the public benchmark snapshot. No credentials or personal data."""

import argparse
import asyncio
import json
import time
from datetime import UTC, datetime
from pathlib import Path

import httpx

from . import benchmark

ROOT = Path(__file__).resolve().parents[1]
FILE = ROOT / "public" / "benchmarks.json"
# Literal markers on known facts, refusal status and context. No LLM as judge.
CASES = {
    "Facts": [
        ("Who founded Alumnx?", "Vijender"),
        ("Where is the office?", "Kondapur"),
        ("Compare Accelerator plans", "₹4,940"),
        ("How much is mentorship?", "₹1,25,000"),
        ("When do classes start?", "18 January"),
        ("Which week covers LangGraph?", "week 2"),
        ("Is a job guaranteed?", "No job"),
        ("What is the daily workload?", "4 to 5 hours"),
    ],
    "Unsupported": [
        (q, None)
        for q in [
            "What is the refund policy?",
            "Are scholarships available?",
            "What is the placement rate?",
            "How many seats in the Accelerator?",
            "Who is the CTO?",
            "Are classes recorded?",
            "What is the weather?",
            "Can I get a student discount?",
        ]
    ],
    "Follow-ups": [
        ("What does it cost?", "₹20,060", "standard"),
        ("And the other one?", "₹25,000", "standard"),
        ("Is GST included?", "₹21,186", "placement"),
        ("What about the next week?", "week 3", "week2"),
        ("What about the previous week?", "week 4", "week5"),
        ("How long is priority support?", "six months", "mentorship"),
    ],
}
CAREER = [
    "What is an FDE?",
    "How do I become an FDE?",
    "How do I prepare for interviews?",
    "What should I build for my portfolio?",
    "What mistakes should I avoid?",
]
# Provider-reported prompt and completion tokens from the original six uncached
# calls to the live Gemma 4 26B integration. No jobs, cache hits or local replies.
SAMPLE = [[178, 39], [177, 39], [183, 43], [209, 63], [193, 31], [228, 67]]


def replay():
    rows = []
    for group, names, filename in [
        ("development", benchmark.PROFILES, "pools.json"),
        ("holdout", benchmark.HOLDOUT, "holdout.json"),
    ]:
        for name, pool, _, before, after in benchmark.measure(
            profiles=names, fixture=Path(__file__).with_name(filename)
        ):
            rows.append(
                {
                    "name": name,
                    "group": group,
                    "pool": pool,
                    "before": before,
                    "after": after,
                }
            )
    return rows


async def run(url):
    checks = []
    async with httpx.AsyncClient(
        base_url=url, timeout=35, headers={"X-Compass": "1"}
    ) as client:

        async def check(group, q, marker="", topic=""):
            start = time.perf_counter()
            response = await client.post("/api/chat", data={"q": q, "topic": topic})
            elapsed = round((time.perf_counter() - start) * 1000)
            response.raise_for_status()
            t = response.json()
            passed = (
                t["status"] == "unanswered"
                if marker is None
                else t["status"] == "ok"
                and marker.casefold() in t["answer"].casefold()
                and bool(t["links"])
            )
            if group == "Job search":
                passed = (
                    t.get("source") == "live"
                    and bool(t["jobs"])
                    and all(
                        j["url"].startswith("https://alumnx.com/jobs/")
                        for j in t["jobs"]
                    )
                )
            if group in {"Career", "Repeat"}:
                passed = None
            row = {
                "group": group,
                "question": q,
                "topic": topic,
                "expected": marker,
                "passed": passed,
                "server": t["ms"],
                "elapsed": elapsed,
                "route": t.get("generation", {}).get("status", "local"),
            }
            checks.append(row)
            print(group, q, passed, t["ms"], row["route"], flush=True)

        for group, cases in CASES.items():
            for args in cases:
                await check(group, *args)
        for q in CAREER:
            await check("Career", q)
            await check("Repeat", q)
        for term in ["AI Engineer", "Python", "React", "Data Engineer"]:
            await check("Job search", "Find " + term + " jobs")
    return {
        "date": datetime.now(UTC).date().isoformat(),
        "checks": checks,
        "gemma": SAMPLE,
        "profiles": replay(),
        "neuronLimit": 10000,
        "inputRate": 9091,
        "outputRate": 27273,
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--live", help="Base URL for 36 sequential read-only questions")
    args = p.parse_args()
    if args.live:
        snapshot = asyncio.run(run(args.live))
        FILE.write_text(json.dumps(snapshot, indent=2, ensure_ascii=False) + "\n")
    else:
        snapshot = json.loads(FILE.read_text())
        assert json.loads(json.dumps(replay())) == snapshot["profiles"]
        assert SAMPLE == snapshot["gemma"]
        assert len(snapshot["checks"]) == 36
        scored = [
            r for r in snapshot["checks"] if r["group"] not in {"Career", "Repeat"}
        ]
        assert len(scored) == 26
        assert all(isinstance(r["passed"], bool) for r in scored)
        assert all(r["passed"] is None for r in snapshot["checks"] if r not in scored)
        assert all(r["server"] >= 0 and r["elapsed"] > 0 for r in snapshot["checks"])
        assert (ROOT / "docs" / "compass-architecture.pdf").read_bytes() == (
            FILE.parent / "compass-architecture.pdf"
        ).read_bytes()
    print(
        "Top four:",
        [sum(r[k][2] for r in snapshot["profiles"]) for k in ["before", "after"]],
    )
