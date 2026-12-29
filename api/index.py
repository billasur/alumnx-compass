import asyncio
import json
import os
import re
import time
from collections import defaultdict, deque

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.agent import respond
from app.jobs import DEGREES, TECH, parse_file

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
rates = defaultdict(deque)


@app.middleware("http")
async def guard(request, call_next):
    if request.method == "POST":
        if (
            request.headers.get("sec-fetch-site", "same-origin")
            not in ("same-origin", "none")
            or request.headers.get("x-compass") != "1"
        ):
            return JSONResponse({"detail": "Open the app to send a message."}, 403)
        size = request.headers.get("content-length", "")
        if len(size) > 9 or not size.isdigit() or int(size) > 3_100_000:
            return JSONResponse({"detail": "Use a file up to 3 MB."}, 413)
        now = time.monotonic()
        if len(rates) > 3000:
            rates.clear()
        bucket = rates[request.headers.get("x-real-ip") or request.client.host]
        while bucket and bucket[0] < now - 60:
            bucket.popleft()
        if len(bucket) >= 40:
            return JSONResponse(
                {"detail": "Please wait a minute before trying again."}, 429
            )
        bucket.append(now)
    res = await call_next(request)
    res.headers["Cache-Control"] = "no-store"
    return res


@app.get("/api/health")
def health():
    return {"ready": True, "portalConfigured": bool(os.getenv("ALUMNX_MCP_URL"))}


@app.get("/api/profile-options")
def profile_options():
    return dict(skills=sorted(TECH), degrees=list(DEGREES))


@app.post("/api/chat")
async def chat(request: Request):
    start = time.monotonic()
    async with request.form(max_files=1, max_fields=8, max_part_size=16000) as form:
        q = str(form.get("q", "")).strip()[:800]
        file = form.get("file")
        if file:
            try:
                p = await asyncio.to_thread(
                    parse_file, await file.read(3_000_001), file.filename
                )
            except Exception:
                raise HTTPException(
                    422,
                    "Use an unlocked, text-based PDF or Word .docx file up to 3 MB and 10 pages.",
                ) from None
            q = "Match my résumé"
        else:
            try:
                p = json.loads(form.get("profile", "null"))
                if p is not None:
                    if not isinstance(p, dict) or not isinstance(p.get("skills"), list):
                        raise ValueError
                    y = p.get("years")
                    p = dict(
                        skills=[s for s in TECH if s in p.get("skills", [])][:28],
                        degree=p.get("degree") if p.get("degree") in DEGREES else None,
                        years=y if type(y) in (float, int) and 0 <= y <= 80 else None,
                    )
            except Exception:
                raise HTTPException(422, "Invalid profile.") from None
        if not q:
            raise HTTPException(422, "Enter a question.")
        last = re.sub(r"[^A-Za-z0-9 +#.]", "", str(form.get("last", "")))[:55]
        result = await respond(
            q,
            str(form.get("topic", ""))[:36],
            str(form.get("previous", ""))[:200],
            p,
            bool(file),
            last,
        )
        if not file and form.get("edit") == "1" and p and p["skills"]:
            result["profile"] = p
        result["ms"] = round((time.monotonic() - start) * 1000)
        return result


if os.path.isdir("public"):
    app.mount("/", StaticFiles(directory="public", html=True), name="site")
