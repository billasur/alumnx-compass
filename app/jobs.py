"""Ephemeral resume parsing, read-only tools and transparent reranking."""

import asyncio
import io
import logging
import os
import re
import zipfile
from datetime import date
from pathlib import Path

from defusedxml import ElementTree
from dotenv import load_dotenv
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
from pypdf import PdfReader, apply_configuration

load_dotenv()
for logger in ("httpx", "httpcore", "mcp", "pypdf"):
    logging.getLogger(logger).setLevel(logging.CRITICAL)
TECH = "Python|SQL|FastAPI|RAG|LangChain|LangGraph|Docker|AWS|Azure|GCP|AI Agents|MCP|LLMs|LLM APIs|Machine Learning|Vector Databases|Generative AI|OpenAI API|Google ADK|TensorFlow|PyTorch|Pandas|NumPy|Scikit-learn|NLP|Data Engineering|Data Pipelines|Data Science|pytest|JavaScript|TypeScript|React|Next.js|Node.js|Java|Spring Boot|Git|Kubernetes|PostgreSQL|Redis|MongoDB|Go|C++|HTML|CSS|Power BI|Tableau|Excel|Spark|Kafka|Airflow|dbt|Django|Flask|APIs|REST|GraphQL|Computer Vision|Deep Learning|Figma|Product Management|Sales|Marketing|Analytics|Selenium|Automation|Linux|C#|.NET|Rust|Vue|Angular|Scala|Snowflake|BigQuery|DevOps|CI/CD|Terraform|Pinecone|Chroma|Hugging Face|Transformers|Embeddings|Gemini|Prompt Engineering|Workflow Automation|Agent Orchestration|MLOps|ETL|Statistics|Testing|Kotlin|Swift|Ruby|PHP|Salesforce|PowerPoint|Finance|Customer Support|Design|UI/UX|CrewAI|Agno|LangSmith|Ragas|REST APIs|LLM Agents|CI/CD Pipelines|MySQL|S3|Databricks|FastAPI Testing|GitHub Actions|Express.js|Vue.js|Power Query|PySpark|Hadoop|NoSQL|Jira|Tailwind CSS|Fine-tuning|React Native|Flask APIs|Cloud Computing|Playwright|SaaS|Computer Science|FAISS|Qdrant".split(
    "|"
)
ALIASES = {
    "AI Agents": r"agentic ai|ai agent",
    "LLMs": "llm|large language models?",
    "Generative AI": "genai",
    "RAG": "retrieval[- ]augmented generation",
    "JavaScript": r"(?<!\.)js",
    "REST APIs": r"rest(?:ful)?[ -]apis?",
    "Go": r"golang",
    "LLM Agents": r"llm agent",
    "GitHub Actions": r"github actions",
    "MySQL": r"my sql",
    "React": r"react\.?js",
    "Node.js": r"nodejs",
    "Machine Learning": "ml",
    "PostgreSQL": "postgres",
    "APIs": "api",
    "Vector Databases": "vector dbs?",
    "Scikit-learn": "sklearn",
    "AWS": "amazon web services",
    "Google ADK": "adk",
}
PATTERNS = {
    s: re.compile(
        r"(?<!\w)(?:" + re.escape(s) + "|" + ALIASES.get(s, r"(?!)") + r")(?!\w)", re.I
    )
    for s in TECH
}
DEGREES = {
    "B.Tech": r"b\.?\s*tech|bachelor of technology",
    "B.E.": r"B\.E\.?|bachelor of engineering",
    "BA": r"bachelor of arts|b\.a\.",
    "B.Com": r"b\.?com|bachelor of commerce",
    "M.E.": r"m\.e\.|master of engineering",
    "BSc": r"b\.?sc|bachelor of science",
    "M.Tech": r"m\.?tech",
    "MSc": r"m\.?sc|master of science",
    "PhD": r"ph\.?d",
    "MBA": "mba",
    "BCA": "bca",
    "MCA": "mca",
    "BBA": "bba",
    "Diploma": "diploma",
}


def skills(text):
    # Exclude negated and aspirational skills rather than giving undeserved credit.
    text = re.sub(
        r"(?i)\b(?:no (?:prior )?(?:experience (?:with|in) )?|not (?:yet )?(?:familiar with |used )?|never used |want to learn |plan to learn |without |learning next:? )[^.;\n]+",
        " ",
        text,
    )
    return [s for s, p in PATTERNS.items() if p.search(text)]


def parse_file(data, filename):
    if len(data) > 3_000_000:
        raise ValueError("The file exceeds 3 MB.")
    stream = io.BytesIO(data)
    ext = Path(filename).suffix.lower()
    if ext == ".pdf" and data.startswith(b"%PDF-"):
        with apply_configuration(
            zlib_maximum_output_length=12_000_000,
            lzw_maximum_output_length=12_000_000,
            run_length_maximum_output_length=12_000_000,
            stream_decoding_work_maximum_length=24_000_000,
            page_tree_maximum_page_entries=100,
        ):
            pdf = PdfReader(
                stream,
                xref_stream_maximum_entries=50_000,
                xref_rebuild_maximum_entries=50_000,
            )
            if pdf.is_encrypted or len(pdf.pages) > 10:
                raise ValueError("Use an unlocked PDF of up to 10 pages.")
            parts = []
            for page in pdf.pages:
                parts.append(page.extract_text() or "")
                if sum(map(len, parts)) > 100_000:
                    raise ValueError("Too much text.")
            text = "\n".join(parts)
    elif ext == ".docx" and data.startswith(b"PK"):
        with zipfile.ZipFile(stream) as z:
            if (
                len(z.infolist()) > 500
                or sum(f.file_size for f in z.infolist()) > 12_000_000
            ):
                raise ValueError("Document too large.")
            tree = ElementTree.fromstring(z.read("word/document.xml"))
            text = "\n".join(
                "".join(t.text or "" for t in p.iter() if t.tag.endswith("}t"))
                for p in tree.iter()
                if p.tag.endswith("}p")
            )
    else:
        raise ValueError("Please use a PDF or Word .docx file.")
    if len(text.strip()) < 20:
        raise ValueError("No readable text. Export a text-based PDF or Word document.")
    return profile(text[:50000])


MONTH = r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?|0?[1-9]|1[0-2])"
STAMP = rf"({MONTH})[. /-]+((?:19|20)\d{{2}})"
PERIOD = re.compile(
    rf"(?i)\b{STAMP}\s*(?:[-–—]|to)\s*(?:{STAMP}|present|current|now)\b"
)


def month_number(m, y):
    month = (
        int(m)
        if m.isdigit()
        else "jan feb mar apr may jun jul aug sep oct nov dec".split().index(
            m[:3].lower()
        )
        + 1
    )
    return int(y) * 12 + month


def dated_years(text, today=None):
    """Count inclusive, distinct months in an explicitly identified work section."""
    today = today or date.today()
    current = today.year * 12 + today.month
    months = set()
    active = False
    for line in text.splitlines():
        if re.match(
            r"(?i)^\s*(?:(?:professional|employment|work|relevant|industry) )?(experience|employment(?: history)?|work history)\b",
            line,
        ):
            active = True
        if re.match(
            r"(?i)^\s*(education|projects|academic|qualifications|certifications|skills|volunteer|awards)\b",
            line,
        ):
            active = False
        if not active:
            continue
        for m, y, n, z in PERIOD.findall(line):
            start = month_number(m, y)
            end = month_number(n, z) if n else current
            if 0 <= end - start < 720 and end <= current:
                months.update(range(start, end + 1))
    return round(len(months) / 12, 2) if months else None


def profile(text):
    # Prefer an explicit overall declaration to time spent with a single skill.
    m = re.search(
        r"(?i)\b(\d{1,2}(?:\.\d{1,2})?)\+?\s*(?:years?|yrs?)\b(?: of)?(?: total| work| professional| relevant| industry| software engineering){0,3} experience",
        text,
    )
    years = float(m[1]) if m else dated_years(text)
    source = "stated" if m else "work dates" if years is not None else "unknown"
    if years is None:
        brief = re.search(
            r"(?i)\b(\d{1,2}(?:\.\d)?)\+?\s*(?:years?|yrs?)\b(?!\s*(?:old|degree|of (?:college|study|education)|program))",
            text,
        )
        if re.search(r"(?i)\b(?:fresher|new graduate|no work experience)\b", text):
            years, source = 0, "fresher"
        elif brief:
            years, source = float(brief[1]), "stated"
    if years is not None and years > 80:
        years, source = None, "unknown"
    return dict(
        skills=skills(text)[:28],
        basis=source,
        years=years,
        degree=next(
            (
                d
                for d, p in DEGREES.items()
                if re.search(r"\b(?:" + p + r")(?!\w)", text, re.I)
            ),
            None,
        ),
    )


def summary(p):
    parts = [
        p.get("degree"),
        f"{p['years']:g} years of experience" if p.get("years") is not None else None,
        ", ".join(p.get("skills", [])),
    ]
    return " · ".join(filter(None, parts))


def parse_jobs(text):
    result = {}
    for block in re.split(r"(?m)^\s*\d+\.\s+\*\*", text)[1:]:
        title, sep, rest = block.partition("**")
        link = re.search(r"https://alumnx\.com/jobs/[\w-]+(?=\s|$)", rest)
        if not sep or not link or not title.strip():
            continue

        def field(name):
            m = re.search(name + r":\s*([^|\n]+)", rest)
            return m[1].strip()[:400] if m else ""

        company = rest.split("\n")[0].strip().removeprefix("at ")
        if link[0] in result:
            continue
        result[link[0]] = dict(
            title=title[:120],
            company=company[:100],
            url=link[0],
            location=field("Location"),
            mode=field("Mode"),
            exp=field("Experience"),
            requires=[s.strip() for s in field("Skills").split(",") if s.strip()],
        )
    return list(result.values())


async def search(keyword="", candidate=None):
    url = os.getenv("ALUMNX_MCP_URL", "")
    if not url.startswith("https://api.alumnx.com/mcp/"):
        raise RuntimeError("Portal disconnected")
    name, args = (
        ("search_jobs_by_resume", {"resumeText": summary(candidate)})
        if candidate
        else ("search_jobs_by_keyword", {"keyword": keyword[:65]})
    )
    async with asyncio.timeout(16):
        async with streamable_http_client(url) as (r, w, _):
            async with ClientSession(r, w) as session:
                await session.initialize()
                answer = await session.call_tool(name, {**args, "topN": 18})
                if answer.isError:
                    raise RuntimeError("Search failed")
                raw = "\n".join(x.text for x in answer.content if x.type == "text")
                rows = parse_jobs(raw)
                if not rows and ("Apply:" in raw or "http" in raw):
                    raise RuntimeError("Unexpected portal response")
                return rows


def skill_points(matches, listed, minimum=3):
    """Sparse listings have little evidence. One advertised skill can earn at most 20 coverage points."""
    return round(60 * matches / max(minimum, listed)), min(20, matches * 5)


def rank(rows, p, keyword="", place="", *, minimum=3):
    years = p.get("years")
    known = {s.lower() for s in p.get("skills", [])}
    out = []
    for position, row in enumerate(rows, 1):
        if known and not row["requires"]:
            continue
        if place and place.lower() not in (
            row["location"] + " " + row["mode"]
        ).lower().replace("bangalore", "bengaluru"):
            continue
        matches = []
        gaps = []
        requirements = list({v.casefold(): v for v in row["requires"]}.values())
        for s in requirements:
            (
                matches
                if s.lower() in known
                or any(
                    x.lower() in known and pattern.fullmatch(s)
                    for x, pattern in PATTERNS.items()
                )
                else gaps
            ).append(s)
        nums = [float(n) for n in re.findall(r"\d+(?:\.\d+)?", row["exp"])]
        if "month" in row["exp"].lower():
            nums = [n / 12 for n in nums]
        if len(nums) == 1 and re.search(r"(?i)up to|maximum|max\b", row["exp"]):
            nums.insert(0, 0)
        if "fresher" in row["exp"].lower():
            nums = [0, 0]
        check = "Experience unverified"
        points = 0
        if nums and years is not None:
            if years < nums[0]:
                check = "Below listed experience"
                points = -35
            elif len(nums) > 1 and years > nums[1]:
                check = "Above listed range"
                points = -20
            else:
                check = "Within experience range"
                points = 20
        experience = points
        coverage = depth = title = 0
        if known and requirements:
            coverage, depth = skill_points(len(matches), len(requirements), minimum)
            points += coverage + depth
            if not matches:
                continue
        if keyword:
            words = set(re.findall(r"\w+", keyword.lower()))
            title = round(
                30
                * len(words & set(re.findall(r"\w+", row["title"].lower())))
                / max(1, len(words))
            )
            points += title
        gain = 0
        if known and gaps:
            gain = (
                sum(skill_points(len(matches) + 1, len(requirements), minimum))
                - coverage
                - depth
            )
        out.append(
            dict(
                row,
                oneMore=gain,
                matched=matches,
                gaps=gaps,
                check=check,
                points=points,
                portalRank=position,
                breakdown=dict(
                    coverage=coverage, depth=depth, experience=experience, title=title
                ),
            )
        )
    return sorted(out, key=lambda j: -j["points"])


def sensitive(text):
    return bool(
        re.search(
            r"@|https?://|www\.|(?:\d[\s().+-]*){6}|\b(?:my name|contact me|call me|email me|phone number|password|token|address|aadhaar|passport|api key)\b",
            text,
            re.I,
        )
    )
