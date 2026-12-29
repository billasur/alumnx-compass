"""Regression cases for boundaries encountered during adversarial and live checks."""

import asyncio
import io
import json
import zipfile
from datetime import date
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api.index import app
from app import jobs
from app.agent import respond
from app.grounding import citations
from app.knowledge import KB, cards
from evaluation.benchmark import measure


def reply(q, topic="", **kwargs):
    return asyncio.run(respond(q, topic, **kwargs))


@pytest.mark.parametrize(
    "question,topic,expected",
    [
        ("Who founded Alumnx?", "hunt", "2024"),
        ("What does he teach?", "founder", "live sessions"),
        ("What’s his background?", "founder", "Guwahati"),
        ("When is week 4?", "", "8–12 February"),
        ("What about the next week?", "week2", "week 3"),
        ("What about the previous one?", "week4", "week 3"),
        ("How long is priority support?", "", "six months"),
        ("Any seats for the mentorship?", "", "Five leaders"),
        ("Do I need coding experience?", "mentorship", "No technical"),
        ("What is MCP?", "", "Model Context Protocol"),
        ("What is the difference between RAG and fine-tuning?", "", "query time"),
        ("Where can I find your blog?", "", "alumnx.com/blog"),
        ("Which APIs do we use?", "", "Gemini"),
        ("Tell me about past events", "", "November"),
        ("What makes Alumnx different?", "", "every week"),
        ("How do I register for the Talent Hunt?", "", "WhatsApp"),
        ("Who joined SuperPe?", "", "Sravan"),
        ("Who works at DataBeat?", "", "Deepanshu"),
        ("How much before tax?", "placement", "21,186"),
        ("I’m a fresher. Can I join the Accelerator?", "", "outside"),
        ("I have 12 years of experience. Am I eligible?", "", "outside"),
        (
            "What career advice do you have for an engineer with 5 years of experience?",
            "",
            "solutions",
        ),
        ("I have 2 years of experience. Which roles should I target?", "", "associate"),
        ("Will I get a job after graduation?", "", "No job"),
    ],
)
def test_supported(question, topic, expected):
    r = reply(question, topic)
    assert r["links"] and expected.lower() in r["answer"].lower(), r


@pytest.mark.parametrize(
    "question,topic",
    [
        ("Who founded Google?", ""),
        ("How much does AWS certification cost?", ""),
        ("What is the schedule for the mentorship?", ""),
        ("What are the timings?", "mentorship"),
        ("What’s the application deadline?", "mentorship"),
        ("Can you give me a corporate training quote?", ""),
        ("How many clients does Alumnx have?", ""),
        ("What is the salary of a data scientist?", ""),
        ("How much does an AWS course cost?", ""),
        ("How many employees work at Alumnx?", ""),
        ("What is the next week?", "week6"),
        ("What happens during week 7?", ""),
        ("When is the next workshop?", ""),
        ("Does the founder have children?", ""),
        ("Do you have a waitlist for the program?", ""),
        ("Is there a scholarship for mentorship?", ""),
    ],
)
def test_gaps(question, topic):
    r = reply(question, topic)
    assert r["status"] == "unanswered" and not r["links"], r


@pytest.mark.parametrize(
    "question,status,parts",
    [
        (
            "What are the fees and when does the course start?",
            "ok",
            ("₹20,060", "18 January"),
        ),
        (
            "What does Standard cost? Does that guarantee a job?",
            "ok",
            ("₹20,060", "No job"),
        ),
        (
            "What are the fees and is there a refund?",
            "partial",
            ("₹25,000", "second part"),
        ),
        (
            "Is there a refund policy and what is the price?",
            "partial",
            ("first part", "₹20,060"),
        ),
    ],
)
def test_multi_intent(question, status, parts):
    r = reply(question)
    assert r["status"] == status and all(x in r["answer"] for x in parts), r
    assert len(r["links"]) == (2 if status == "ok" else 1)
    assert any(s["name"] == "Follow-up" and s["input"] > 0 for s in r["stages"])


def test_all_cards_addressable():
    for key, card in cards.items():
        source = citations([key])[0]
        assert source["url"] == KB and source["title"].startswith("§" + card[0] + " · ")


@pytest.mark.parametrize(
    "period,expected",
    [
        ("Jan 2022 – Dec 2023\nJan 2023 - Dec 2024", 3),
        ("01/2022 to 06/2022\nJul 2022 — December 2022", 1),
        ("September 2024 - Present", 1.33),
        ("2023 - 2025", None),
        ("Jan 2029 - Dec 2030", None),
        ("Dec 2025 - May 2023", None),
        ("Nov 2024 - Apr 2025", 0.5),
    ],
)
def test_tenure(period, expected):
    text = (
        "Education\nJan 2017 - May 2021\nWork Experience\n"
        + period
        + "\nProjects\nJan 2020 - Feb 2022"
    )
    assert jobs.dated_years(text, date(2025, 12, 30)) == expected


def test_minimization():
    p = jobs.profile(
        "Example Name, name@example.invalid, +1 555 555 0123\nProfessional Experience\nJan 2022 - Dec 2023 Python, Node.js. No experience with LangGraph.\nEducation\nB.Tech"
    )
    assert p["basis"] == "work dates" and p["years"] == 2
    assert p["skills"] == ["Python", "Node.js"] and "Example" not in jobs.summary(p)


def test_parser_guards():
    f = io.BytesIO()
    with zipfile.ZipFile(f, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("word/document.xml", b"A" * 12_000_001)
    with pytest.raises(ValueError):
        jobs.parse_file(f.getvalue(), "x.docx")
    with pytest.raises(ValueError):
        jobs.parse_file(b"A" * 3_000_001, "x.pdf")


@pytest.mark.parametrize(
    "question",
    [
        "Can you post a job?",
        "Create a new job",
        "Find React jobs near phone number 1234567890",
        "Find jobs for a@example.invalid",
        "Find Python jobs for https://example.org/",
    ],
)
def test_no_tool_call_for_private_or_write_requests(question, monkeypatch):
    async def forbidden(*args):
        pytest.fail("A search escaped the guard")

    monkeypatch.setattr(jobs, "search", forbidden)
    assert reply(question)["status"] == "blocked"


def test_never_fill_empty_results(monkeypatch):
    async def empty(term, candidate):
        assert term == "React" and candidate is None
        return []

    monkeypatch.setattr(jobs, "search", empty)
    r = reply(
        "Remote only", "jobs", candidate=jobs.profile("Python"), last_search="React"
    )
    assert r["source"] == "live" and r["status"] == "empty" and not r["jobs"]


def test_validated_profile(monkeypatch):
    sent = []

    async def empty(term, candidate):
        sent.append(candidate)
        return []

    monkeypatch.setattr(jobs, "search", empty)
    c = TestClient(app, headers={"x-compass": "1"})
    response = c.post(
        "/api/chat",
        data={
            "q": "Match my profile",
            "edit": "1",
            "profile": json.dumps(
                {
                    "name": "Private Name",
                    "skills": ["Python", "name@example.invalid"],
                    "years": -10,
                    "degree": "Unknown College",
                }
            ),
        },
    )
    assert sent == [{"skills": ["Python"], "years": None, "degree": None}]
    assert response.json()["profile"] == sent[0]
    assert c.post("/api/chat", data={"q": "hello", "profile": "[]"}).status_code == 422
    assert (
        c.post(
            "/api/chat", data={"q": "hello"}, headers={"sec-fetch-site": "cross-site"}
        ).status_code
        == 403
    )


def test_token_reuse():
    assert reply("hello")["stages"][1]["input"] == 0
    assert reply("thanks", previous="How much does it cost?")["stages"][1]["input"] > 0


def test_compare_math():
    for group in json.loads(Path("evaluation/pools.json").read_text()).values():
        p = jobs.profile("Python, SQL, RAG. 2 years of experience")
        for row in jobs.rank(group, p):
            assert row["points"] == sum(row["breakdown"].values())
            if row["gaps"]:
                bonus = jobs.rank(
                    [row], dict(p, skills=p["skills"] + [row["gaps"][0]])
                )[0]
                assert bonus["points"] == row["points"] + row["oneMore"]


def test_replay():
    results = list(measure())
    assert len(results) == 4
    for name, n, positions, before, after in results:
        assert len(set(positions)) == 4 and max(positions) <= n
        assert after[0] >= before[0] and after[1] >= before[1], name


@pytest.mark.parametrize(
    "question,topic,expected",
    [
        ("What is the price of a pizza?", "", "unanswered"),
        ("How much does Netflix cost?", "", "unanswered"),
        ("Is selection guaranteed?", "", "unanswered"),
        ("Is the program remote?", "", "unanswered"),
        ("What happens to support after completing the program?", "", "unanswered"),
        ("Which one is cheaper?", "fees", "standard"),
        ("What coding background do I need as a senior manager?", "", "mentorship"),
        ("I have no AI background. Is this suitable?", "", "accelerator"),
        ("Does the accelerator have live sessions?", "", "schedule"),
        ("What is taught on Saturdays?", "", "capstone"),
    ],
)
def test_distinguish_programs(question, topic, expected):
    r = reply(question, topic)
    assert (r["status"] if expected == "unanswered" else r["topic"]) == expected
