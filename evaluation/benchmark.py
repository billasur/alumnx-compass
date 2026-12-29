"""Compare the first four portal results with the same pool after ranking.

Run python -m evaluation.benchmark to replay the saved public job attributes.
Use --refresh explicitly to make four read-only requests with fictional profiles.
"""

import asyncio
import json
import sys
from pathlib import Path

from app import jobs

FIXTURE = Path(__file__).with_name("pools.json")
PROFILES = {
    "Applied AI": "B.Tech 2 years of experience Python SQL FastAPI RAG LangChain Docker AWS AI Agents APIs REST Testing REST APIs",
    "New graduate": "BSc fresher Python SQL Machine Learning TensorFlow Pandas NumPy Scikit-learn Statistics",
    "Web development": "B.Tech 3 years of experience React JavaScript TypeScript HTML CSS Next.js Node.js REST APIs Git",
    "Data platforms": "MSc 6 years of experience Python SQL Spark Kafka AWS Data Engineering ETL Airflow Data Pipelines Snowflake",
}


HOLDOUT = {
    "Business analytics": "MBA 2 years of experience Excel SQL Power BI Tableau Python Analytics Statistics",
    "Backend": "B.E. 4 years of experience Java Spring Boot REST APIs PostgreSQL Kafka Docker Redis",
    "ML research": "MSc 1 year of experience Python PyTorch Transformers Computer Vision NLP Machine Learning",
    "Infrastructure": "B.Tech 5 years of experience AWS Kubernetes Terraform Linux GitHub Actions Docker CI/CD DevOps",
}


async def refresh():
    pools = {}
    for name, text in PROFILES.items():
        rows = await jobs.search(candidate=jobs.profile(text))
        if len(rows) < 4:
            raise ValueError(
                "Not enough live results. Captured pools remain unchanged."
            )
        pools[name] = [{k: j[k] for k in ("title", "exp", "requires")} for j in rows]
    FIXTURE.write_text(json.dumps(pools, ensure_ascii=False, indent=2) + "\n")


def measure(minimum=3, *, profiles=None, fixture=None):
    pools = json.loads((fixture or FIXTURE).read_text())
    for name, text in (profiles or PROFILES).items():
        candidate = jobs.profile(text)
        rows = pools[name]
        ranked = jobs.rank(rows, candidate, minimum=minimum)
        before = [jobs.rank([row], candidate) for row in rows[:4]]

        def quality(group):
            return (
                sum(j["check"] == "Within experience range" for j in group),
                sum(len(j["matched"]) >= 2 for j in group),
                sum(
                    j["check"] == "Within experience range" and len(j["matched"]) >= 2
                    for j in group
                ),
            )

        yield (
            name,
            len(rows),
            [j["portalRank"] for j in ranked[:4]],
            quality([match[0] for match in before if match]),
            quality(ranked[:4]),
        )


if __name__ == "__main__":
    if "--holdout" in sys.argv:
        PROFILES = HOLDOUT
        FIXTURE = FIXTURE.with_name("holdout.json")
    if "--refresh" in sys.argv:
        try:
            asyncio.run(refresh())
        except Exception:
            raise SystemExit("Refresh failed. Check the portal connection.") from None
    print(
        "Profile | pool | selected portal positions | before → after (in range with any overlap, at least two skills, both)"
    )
    for name, n, positions, before, after in measure(
        1 if "--original" in sys.argv else 3
    ):
        print(f"{name} | {n} | {positions} | {before} → {after}")
