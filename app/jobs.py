"""Ephemeral resume parsing, read-only tools and transparent reranking."""

import asyncio, io, logging, os, re, zipfile
from pathlib import Path
from defusedxml import ElementTree
from pypdf import PdfReader
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
from dotenv import load_dotenv

load_dotenv()
for logger in ("httpx", "httpcore", "mcp", "pypdf"):
    logging.getLogger(logger).setLevel(logging.CRITICAL)
TECH = "Python|SQL|FastAPI|RAG|LangChain|LangGraph|Docker|AWS|Azure|GCP|AI Agents|MCP|LLMs|LLM APIs|Machine Learning|Vector Databases|Generative AI|OpenAI API|Google ADK|TensorFlow|PyTorch|Pandas|NumPy|Scikit-learn|NLP|Data Engineering|Data Pipelines|Data Science|pytest|JavaScript|TypeScript|React|Next.js|Node.js|Java|Spring Boot|Git|Kubernetes|PostgreSQL|Redis|MongoDB|Go|C++|HTML|CSS|Power BI|Tableau|Excel|Spark|Kafka|Airflow|dbt|Django|Flask|APIs|REST|GraphQL|Computer Vision|Deep Learning|Figma|Product Management|Sales|Marketing|Analytics|Selenium|Automation|Linux|C#|.NET|Rust|Vue|Angular|Scala|Snowflake|BigQuery|DevOps|CI/CD|Terraform|Pinecone|Chroma|Hugging Face|Transformers|Embeddings|Gemini|Prompt Engineering|Workflow Automation|Agent Orchestration|MLOps|ETL|Statistics|Testing|Kotlin|Swift|Ruby|PHP|Salesforce|PowerPoint|Finance|Customer Support|Design|UI/UX".split(
    "|"
)
ALIASES = {
    "AI Agents": r"agentic ai|ai agent",
    "LLMs": "llm|large language models?",
    "Generative AI": "genai",
    "RAG": "retrieval[- ]augmented generation",
    "JavaScript": "js",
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
    "B.E.": r"B\.E\.|bachelor of engineering",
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
    return [s for s, p in PATTERNS.items() if p.search(text)]


def parse_file(data, filename):
    if len(data) > 3_000_000:
        raise ValueError("The file exceeds 3 MB.")
    stream = io.BytesIO(data)
    ext = Path(filename).suffix.lower()
    if ext == ".pdf" and data.startswith(b"%PDF-"):
        pdf = PdfReader(stream)
        if pdf.is_encrypted or len(pdf.pages) > 10:
            raise ValueError("Use an unlocked PDF of up to 10 pages.")
        text = "\n".join(p.extract_text() or "" for p in pdf.pages)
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


def profile(text):
    m = re.search(r"\b(\d{1,2}(?:\.\d)?)\+?\s*(?:years?|yrs?)\b", text, re.I)
    years = (
        float(m[1])
        if m
        else (0 if re.search(r"\bfresher|new graduate", text, re.I) else None)
    )
    return dict(
        skills=skills(text)[:28],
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
        if not sep or not link:
            continue

        def field(name):
            m = re.search(name + r":\s*([^|\n]+)", rest)
            return m[1].strip() if m else ""

        company = rest.split("\n")[0].strip().removeprefix("at ")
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


def rank(rows, p, keyword="", place=""):
    years = p.get("years")
    known = {s.lower() for s in p.get("skills", [])}
    out = []
    for row in rows:
        if place and place.lower() not in (
            row["location"] + " " + row["mode"]
        ).lower().replace("bangalore", "bengaluru"):
            continue
        matches = []
        gaps = []
        for s in row["requires"]:
            (
                matches
                if s.lower() in known
                or any(
                    x.lower() in known and pattern.fullmatch(s)
                    for x, pattern in PATTERNS.items()
                )
                else gaps
            ).append(s)
        nums = [int(n) for n in re.findall(r"\d+", row["exp"])]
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
        if known and row["requires"]:
            points += round(60 * len(matches) / len(row["requires"])) + min(
                20, len(matches) * 5
            )
            if not matches:
                continue
        if keyword:
            words = set(re.findall(r"\w+", keyword.lower()))
            points += round(
                30
                * len(words & set(re.findall(r"\w+", row["title"].lower())))
                / max(1, len(words))
            )
        out.append(dict(row, matched=matches, gaps=gaps, check=check, points=points))
    return sorted(out, key=lambda j: -j["points"])
