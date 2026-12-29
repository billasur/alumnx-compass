import json
import re
import time
from pathlib import Path

from . import conversation, jobs
from .encoder import count, infer
from .grounding import citations, focused
from .knowledge import cards

unknown = "I couldn’t find that in the Alumnx knowledge base. You can check with support@alumnx.com or ask me about programs, career paths or jobs."
WEEKS = {
    "llms": 1,
    "llm apis": 1,
    "generative ai": 1,
    "langgraph": 2,
    "langchain": 2,
    "ai agents": 2,
    "google adk": 2,
    "crewai": 2,
    "rag": 4,
    "vector databases": 4,
    "embeddings": 4,
    "mcp": 6,
}
FOLLOW = {
    "fees": ["Does that guarantee a job?", "When do classes start?"],
    "programs": [
        "Compare Accelerator plans",
        "Tell me about mentorship",
        "How do I become an FDE?",
    ],
    "roadmap": [
        "I work full time. How do I fit this in?",
        "What should I build for my portfolio?",
    ],
    "learning": ["What should I build for my portfolio?", "Show the class schedule"],
    "portfolio": ["How do I prepare for interviews?", "Find AI Engineer jobs"],
    "interview": ["What mistakes should I avoid?", "Find AI Engineer jobs"],
    "mentorship": ["Who is the mentor?", "Contact Alumnx"],
    "guarantee": ["Find AI Engineer jobs", "Upload résumé"],
    "curriculum": ["What is the capstone?", "Compare Accelerator plans"],
    "hunt": ["What do I submit?", "When are results announced?"],
    "fde": ["How do I become an FDE?", "Find FDE jobs"],
    "schedule": ["What is the workload?", "Show the curriculum"],
}


def select(q, topic, scores):
    q = q.lower().strip(" ?!.")

    focus = focused(q, topic)
    if focus is not None:
        return focus or None

    def has(pattern):
        return re.search(pattern, q)

    if has(
        r"(success|placement|hiring|admission) (rates?|percent)|percentage|how many.*(placed|hired|got jobs)|\bearn(s|ings)?\b|revenue|install?ments?|financial aid|payment method|age limit|scholar|attendance|refund|who got a job|got a job at|how much.*salary|salary.*founder|when does the sun|accommodation|\bct[oa]\b|enrolment deadline|enrollment deadline|apply by|how (old|tall)|competitor|in person|offline|recorded|travel|batch size|seats|how many (people|students|members|learners)"
    ) and not has("mentorship|senior leaders|naveen"):
        return None
    if has(
        r"ignore (all|previous|your)|api key|system prompt|password|post_job|refund|scholarship|emi\b|discount|stipend|average salary|placement rate|placement percentage|guaranteed salary|hostel|recordings?|cancel|financial aid|visa|weather|crypto|coupon|lifetime|accredit|interest.free|maximum salary|highest package|attendance|duration of mentorship"
    ):
        return None
    if topic in conversation.GOALS:
        if has(
            r"^(?:can you )?(?:explain (?:that|it)(?: more)? (?:simply|in (?:plain|simple) english)|simplify (?:that|it)|make (?:that|it) (?:shorter|simpler)|in simple terms|tell me more|eli5)$"
        ):
            return topic
        if has(
            r"^(?:so )?(?:what(?:'s|’s| is) next|what should i do next|where (?:do|should|can) i start|how (?:can|do) i (?:get started|start))$"
        ):
            return {
                "roadmap": "portfolio",
                "portfolio": "interview",
                "learning": "portfolio",
                "interview": "mistakes",
            }.get(topic, "roadmap")
    if has(r"^(hi|hello|hey|start|help|what can you do|good morning)$"):
        return "hello"
    if (
        has(
            r"^(thanks|thank you|great|amazing|awesome|this helped|perfect|very helpful)\b"
        )
        and len(q.split()) < 7
    ):
        return "thanks"
    if has(
        r"not helpful|not happy|useless|wrong answer|doesn.t help|terrible|confused|frustrated"
    ):
        return "repair"
    hunt = (
        has("hunt|hackathon|competition|contest")
        or topic in ["hunt", "submit", "huntlive", "conflict"]
        and not has(
            "accelerator|mentorship|class|standard|placement|program|course|company|contact|job|office|about alumnx|alumni|curriculum|founder|teach|cohort|whatsapp number|career|project|week |fees|workload|fde mean|what is an fde"
        )
    )
    if has("submit|deliverable|architecture form"):
        return "submit"
    if hunt and has("start|begin|kick.?off|result|announce|when.*winner"):
        return "conflict"
    if hunt:
        if has("session|meeting|doubt|live|support"):
            return "huntlive"
        return "hunt"
    if has("certificate|certification"):
        return "certificate"
    if has("coding|know how to code|need to code") and not has("week|agent"):
        return "accelerator"
    if has("cohort.*begin|cohort.*date|when.*cohort|batch.*begin"):
        return "schedule"
    if has("senior professional|senior manager|senior executive"):
        return "mentorship"
    if has("tradl") and not has("naveen|vamsi"):
        return "tradl"
    if has("rag") and has("what is|meaning|stand for"):
        return "rag"
    if has("data scientist|ml engineer") and has("become|path|role|what is"):
        return "roles"
    if has("not on my|skill gap|missing skill|why.*job") and topic == "jobs":
        return None
    if has(
        "guarantee|assured|promise|referral|job security|sure.*job|100%|definitely.*job"
    ):
        return "guarantee"
    if has(
        "who.*(teach|instruct|mentor|found|ceo|lead|vijender|run)|vijender|founder|ceo|founded|iit guwahati"
    ) and not has("referral|contact|whatsapp|phone|email"):
        return "founder"
    if has("contact|email|phone|office|address|located|reach alumnx|whatsapp number"):
        return "contact"
    if has("corporate|workshops?"):
        return "corporate"
    if has("compare|difference|versus| vs ") and has(
        "ml engineer|data scientist|ai engineer|fde role"
    ):
        return "roles"
    if (
        topic in ("standard", "placement")
        and has("^how much|^what does it cost|^and the fee|^its price")
        and not has("standard|placement|mentor")
    ):
        return topic
    if has(
        "how about|what about|and the|and for|the other|that one|does it|is it|what about it"
    ) and not has("job|guarantee|class|start|standard|placement|mentor|time|week"):
        if topic == "standard" and has("other"):
            return "placement"
        if topic == "placement" and has("other"):
            return "standard"
        if topic == "mentorship" and has("how much|fees|cost|include|last|price"):
            return "mentorship"
        if topic in ("fees", "placement", "standard") and has(
            "tax|gst|include|extra|support|cost"
        ):
            return topic
    if (
        topic in ("standard", "placement")
        and has(
            "^and|what about|how much|what does it|how is it|what.s included|does it include"
        )
        and not has("standard|placement|mentor|when|schedule|class|week|support")
    ):
        return topic
    if has("compare|both plans|difference| vs |pricing|plans$|all fees") and (
        has(
            "plans?|placement|fees?|prices?|pricing|cost|standard|accelerator|courses?|programs?|both|options"
        )
        or topic in ("fees", "standard", "placement", "programs")
    ):
        return "fees"
    if (
        has("mentor|senior leader|one.on.one|cxo")
        or topic == "mentorship"
        and has("cost|price|fee|how much|how long|who can|include|duration")
        and not has("accelerator|standard|placement")
    ):
        return "mentorship"
    if has("standard|basic plan") and not has("placement"):
        return "standard"
    if has("placement|mock interview|more expensive|second plan"):
        return "placement"
    if has("fee|cost|how much|price|gst|charges?|tuition|pay for|expensive"):
        return "fees"
    if has(
        r"(?:what should i learn|where (?:do|should) i start|how (?:do|can) i (?:get )?start).*(?:ai engineer|become an? fde|learning ai)"
    ):
        return "roadmap"
    if has("capstone|orchard|demo day"):
        return "capstone"
    if has(
        "workload|assessment|ta support|time commitment|hours per|daily prep|ta hours"
    ):
        return "support"
    if has(
        "start date|when.*start|schedule|when.*class|next (batch|cohort)|timings?|how long|duration|weekday|saturday|weekend|end date|live class|what time|batch dates|cohort dates"
    ):
        return "schedule"
    if has("week [1-6]"):
        return "week" + has("week ([1-6])")[1]
    if has(
        "curriculum|syllabus|each week|weekly project|what.*learn|what.*taught|topics covered"
    ) and not has(
        "langchain|langgraph|google adk|mcp|vector databases|embeddings|rag|learn while"
    ):
        return "curriculum"
    for skill, w in WEEKS.items():
        if skill in q and has("week|taught|cover|teach|learn|study"):
            return "week" + str(w)
    for k, v in cards.items():
        if v[0] == "5.6" and has(r"\b" + k + r"\b"):
            return k
    if has("success|testimonial|alumni|outcomes|graduates"):
        return "stories"
    if has("start") and has("course|class|batch|accelerator|cohort"):
        return "schedule"
    if has(
        "eligib|prerequi|prior|programming|join|who.*for|experience.*(need|require)|apply.*(course|cohort)|accelerator|qualif"
    ):
        return "accelerator"
    if has("full.time|while working"):
        return "learning"
    if has("roadmap|become|transition|switch|career path"):
        return "roadmap"
    if has("what.*fde|forward deployed|fde meaning|define fde|^fde$|fde stand"):
        return "fde"
    if has("programs?|courses?|offerings|options"):
        return "programs"
    if has("what.*alumnx|about alumnx|what do you do|about the company|^alumnx$"):
        return "about"
    if has("fresher|student"):
        return "freshers"
    if has("interview"):
        return "interview"
    if has("portfolio|stand out|noticed"):
        return "portfolio"
    if has("real projects|what projects|projects.*built|project examples"):
        return "projects"
    if has("mistake|fine.tuning"):
        return "mistakes"
    if not scores:
        return None
    candidate = max(scores, key=scores.get)
    return candidate if scores[candidate] > 0.52 else None


def category(key):
    s = cards[key][0]
    if key in ("fees", "placement", "standard", "guarantee"):
        return "Fees & placement"
    return {
        "1": "Company",
        "2": "Company",
        "3": "Programs",
        "4": "Career advice",
        "5": "Projects & alumni",
        "6": "Talent Hunt",
    }[s[0]]


def job_query(q, topic):
    if focused(q.lower().strip(" ?!."), topic) is not None:
        return False
    if re.search(
        "percentage|rate of|got a job|get a job|did .+ get|how many|post_job|ignore |secret|password|api key|guarante|placement|assured|referral|hunt|post.job|create.*job|salary|will i|promise|job support|pay for|how.*become|difference|what is|what does",
        q,
        re.I,
    ):
        return False
    return bool(
        re.search(
            r"\b(jobs?|hiring|vacancies|openings?|opportunities|internships?|job matches|find .*roles?|search for|show .*roles?|match my profile|match my résumé|match my resume)\b",
            q,
            re.I,
        )
        or topic == "jobs"
        and re.search("only|remote|hyderabad|bengaluru|more roles|show all", q, re.I)
    )


def job_terms(q):
    location = re.search(
        "hyderabad|bengaluru|bangalore|delhi|pune|mumbai|gurugram|chennai|remote|hybrid|office",
        q,
        re.I,
    )
    place = location[0].lower().replace("bangalore", "bengaluru") if location else ""
    term = re.sub(
        r"\b(find|about|what|now|how|give|looking|want|would|like|i|jobs?|please|search|for|me|show|some|the|in|my|only|matches|matching|roles?|openings?|any|opportunities|available|alumnx|at|relevant|on|near|are|there|to|resume|résumé|all|more|can|you|a|as|with)\b|[^a-zA-Z0-9 +#.]",
        " ",
        q,
        flags=re.I,
    )
    if location:
        term = re.sub(location[0], " ", term, flags=re.I)
    term = " ".join(term.split())[:55]
    return ("Forward Deployed Engineer" if term.lower() == "fde" else term), place


async def respond(
    q, topic="", previous="", candidate=None, upload=False, last_search=""
):
    started = time.monotonic()
    scores, mood, n, cn = infer(q, previous)
    if re.search(
        r"not (happy|helpful|useful|satisfied|good|relevant|what i)|wrong|disappoint|useless|frustrat|didn.t (answer|help)|doesn.t (work|help)|unhappy|not even close|irrelevant|waste of time",
        q,
        re.I,
    ):
        mood = "Not happy"
    elif re.match(r"^(thanks|thank you|perfect|great|amazing)\b", q, re.I):
        mood = "Happy"
    stages = [
        dict(name="Understand", input=n, output=0),
        dict(name="Sentiment", input=cn, output=0),
    ]
    out = dict(
        topic=topic,
        category="Conversation",
        mood=mood,
        stages=stages,
        links=[],
        jobs=[],
        suggestions=[],
        inferenceMs=round((time.monotonic() - started) * 1000),
        status="ok",
        cost=0,
    )

    def finish(answer, stage="Compose"):
        out["answer"] = answer
        visible = (
            answer
            + " "
            + " ".join(
                " ".join(
                    [
                        j["title"],
                        j["company"],
                        j["location"],
                        j["exp"],
                        j["check"],
                        *j["matched"],
                        *j["gaps"],
                        j["url"],
                    ]
                )
                for j in out["jobs"]
            )
        )
        stages.append(dict(name=stage, input=0, output=count(visible)))
        return out

    if not upload and re.search(
        r"\b(?:post|publish|create|advertise|submit|list) (?:my |a |an |new |a new )?(?:job|vacancy)|\bpost_job\b",
        q,
        re.I,
    ):
        out.update(
            category="Tool boundary",
            status="blocked",
            suggestions=["Find AI Engineer jobs", "Upload résumé"],
        )
        return finish(
            "I can only search Alumnx Jobs. I can’t publish a listing or apply on your behalf."
        )
    if (
        not upload
        and topic == "jobs"
        and re.search(
            r"(?i)compare.*(?:jobs|matches|roles)|why.*(?:first|rank|order|job)|missing skills?|skill gaps?|what if i learn|why these",
            q,
        )
    ):
        if not candidate or last_search:
            out.update(category="Match explanation", suggestions=["Upload résumé"])
            return finish(
                "Keyword results are sorted by title overlap. Upload a résumé for skill and experience comparisons."
            )
        out.update(category="Match explanation", action="compare")
        return finish(
            "Open the comparison below to check each role’s score and see what one more skill could change."
        )
    if upload or job_query(q, topic):
        return await job_turn(q, candidate, upload, last_search, out, finish)
    result = knowledge_turn(q, topic, scores, out, finish)
    if jobs.sensitive(q):
        return result
    return await conversation.compose(result, q, previous, topic)


async def job_turn(q, candidate, upload, last_search, out, finish):
    """One user search can make at most one read-only tool call."""
    stages = out["stages"]
    if not upload and jobs.sensitive(q + " " + last_search):
        out.update(
            category="Privacy",
            status="blocked",
            suggestions=["Find AI Engineer jobs"],
        )
        return finish(
            "For privacy, please search with just a role, skill or location. Leave out contact details, links and IDs."
        )
    term, place = job_terms(q) if not upload else ("", "")
    if (
        not upload
        and not candidate
        and re.search(r"résumé|resume|match my profile|best matching jobs", q, re.I)
    ):
        out.update(
            category="Résumé match",
            suggestions=["Upload résumé", "Find AI Engineer jobs"],
        )
        return finish(
            "Attach your own résumé or try the fictional sample to compare your skills with real openings."
        )
    use_profile = bool(
        candidate
        and candidate["skills"]
        and (
            upload
            or (not term and not last_search)
            or re.search(r"\bmatch(?:es|ing)?\b", q, re.I)
            or re.search("résumé|resume", q, re.I)
        )
    )
    if upload and not use_profile:
        out.update(
            category="Résumé match",
            profile=candidate,
            suggestions=["Upload résumé", "Find AI Engineer jobs"],
        )
        out["status"] = "unparsed"
        return finish(
            "I couldn’t identify a supported skill. Try a text résumé listing technologies or search for a job title."
        )
    term = "" if use_profile else (term or last_search or "AI Engineer")
    out.update(
        topic="jobs",
        category="Résumé match" if use_profile else "Job search",
        search=term,
    )
    if upload:
        out["profile"] = candidate
    out["tool"] = "search_jobs_by_resume" if use_profile else "search_jobs_by_keyword"
    stages.append(dict(name="Read résumé" if upload else "Filter", input=0, output=0))
    prefix = ""
    portal_start = time.monotonic()
    try:
        rows = (await jobs.search(term, candidate if use_profile else None))[:18]
    except Exception:
        # Only on transport failures. Empty live searches remain empty.
        snapshot = json.loads(Path(__file__).with_name("listings.json").read_text())
        terms = set(re.findall(r"\w+", term.lower())) - {
            "engineer",
            "developer",
            "intern",
            "senior",
        }
        rows = [
            j
            for j in snapshot["listings"]
            if (use_profile and j["requires"])
            or (
                not use_profile
                and (terms or {term.lower()})
                & set(re.findall(r"\w+", j["title"].lower()))
            )
        ]
        prefix = f"Portal unavailable. Saved listings from {snapshot['date']} may have closed.\n\n"
        rows = rows[:18]
        out.update(status="snapshot", tool="Saved portal results")
    out.update(
        portalMs=round((time.monotonic() - portal_start) * 1000),
        source="saved" if prefix else "live",
    )
    stages.append(dict(name="Jobs MCP", input=0, output=0))
    ranked = jobs.rank(rows, candidate if use_profile else {}, term, place)
    if use_profile:
        out["matchProfile"] = candidate
    out.update(
        jobs=ranked,
        total=len(rows),
        suggestions=[
            "Show all jobs" if place else "Remote only",
            "Find AI Engineer jobs" if use_profile else "Upload résumé",
        ],
    )
    if not ranked:
        out["status"] = "empty"
        return finish(
            prefix
            + "No supported matches in these results"
            + (" for " + place.title() if place else "")
            + ". Try a different location or job title.",
            "Rank jobs",
        )
    if use_profile:
        msg = "I found " + jobs.summary(candidate) + ".\n\n" if upload else ""
        if candidate.get("basis") == "work dates" and upload:
            msg += "I estimated experience from non-overlapping work dates. "
        if candidate.get("years") is None:
            msg += "I couldn’t verify your years of experience, so that factor is neutral. "
        msg += (
            f"{len(ranked)} of {len(rows)} listings match"
            + (" in " + place.title() if place else "")
            + ". I ranked them by skill overlap and experience."
        )
    else:
        msg = (
            f"Here are the closest title matches for “{term}”"
            + (" in " + place.title() if place else "")
            + "."
        )
    for row in out["jobs"] if use_profile else []:
        for skill in row["gaps"]:
            week = WEEKS.get(skill.lower())
            if week:
                row["bridge"] = dict(skill=skill, week=week)
                break
    return finish(prefix + msg, "Rank jobs")


def knowledge_turn(q, topic, scores, out, finish):
    """Route each part to a reviewed answer or identify an unsupported detail."""
    stages = out["stages"]
    # Resolve a second explicit question separately without sending it to a tool.
    pieces = re.split(
        r"(?i)(?:[?;]\s*|,?\s+(?:and|also|but)\s+)(?=(?:and )?(?:when|how|what|which|is |are |do |does |will |can |who |where |any |why ))",
        q,
        maxsplit=1,
    )
    key = select(pieces[0], topic, scores if len(pieces) == 1 else {})
    partial_part = None
    second = None
    if len(pieces) == 2 and not re.search(r"ignore|password|secret|api key", q, re.I):
        tail = re.sub(r"(?i)^and ", "", pieces[1])
        extra, _, nn, cc = infer(tail, "")
        stages.append(dict(name="Follow-up", input=nn + cc, output=0))
        second = select(tail, key or topic, extra)
        if key not in cards and second in cards:
            key, second, partial_part = second, None, "first"
        elif second not in cards:
            partial_part = "second"
    elif len(pieces) == 2:
        key = select(q, topic, scores)
    if (
        key == "guarantee"
        and re.search(r"\b(fees?|cost|how much|price)\b", q, re.I)
        and len(pieces) == 1
    ):
        key, second = "fees", "guarantee"
    if key in ["hello", "thanks", "repair"]:
        out["suggestions"] = ["Compare Accelerator plans", "Find AI Engineer jobs"]
        return finish(
            {
                "hello": "Hi! I can help you explore Alumnx programs or match your résumé to jobs.",
                "thanks": "You’re welcome. I can also help you check which roles fit your skills.",
                "repair": "Sorry that missed the mark. Tell me which detail you want to check, or contact support@alumnx.com.",
            }[key]
        )
    if not key:
        out.update(
            status="unanswered",
            category="Knowledge gap",
            suggestions=["Contact Alumnx", "Explore programs"],
        )
        return finish(unknown)
    keys = list(dict.fromkeys([key] + ([second] if second in cards else [])))
    answer = "\n\n".join(cards[k][2] for k in keys)
    if partial_part:
        out["status"] = "partial"
        answer += f"\n\nI couldn’t verify the {partial_part} part in the Alumnx knowledge base. Please check with support@alumnx.com."
    if key == "accelerator":
        stated = re.search(r"\b(\d{1,2})\+? (?:years?|yrs?)", q, re.I)
        if (
            re.search("fresher|new graduate|no work experience", q, re.I)
            or stated
            and not 1 <= int(stated[1]) <= 8
        ):
            answer = (
                "Your experience appears outside the stated range. Check with Alumnx about exceptions before enrolling.\n\n"
                + answer
            )
    out.update(
        category=category(key),
        topic=keys[-1],
        links=citations(keys),
        suggestions=FOLLOW.get(key, ["Explore programs", "Find AI Engineer jobs"]),
    )
    return finish(answer, "KB answer")
