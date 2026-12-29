"""Resolve supported follow-ups and cite the exact subsection for each claim."""

import re

from .knowledge import BRIEF, KB, cards

# Navigation labels refer to the headings in the organizer's December guide.
HEADINGS = {
    "1": "About Alumnx AI Labs",
    "2": "About Vijender Pochampally",
    "3": "Our programs and curriculum",
    "3.1": "AI FDE Accelerator",
    "3.2": "Personalised AI Mentorship",
    "3.3": "How we are different",
    "4.1": "Know the roles",
    "4.2": "What is an FDE",
    "4.3": "A practical roadmap for software engineers",
    "4.4": "Projects that get you noticed",
    "4.5": "Learning while working full time",
    "4.6": "Interview preparation",
    "4.7": "Common mistakes",
    "4.8": "Advice by career stage",
    "5": "Projects and success stories",
    "5.1": "Pet vet clinic",
    "5.2": "Research Q&A",
    "5.3": "Algorithmic trading",
    "5.4": "Capacitor label checking",
    "5.5": "Farm yield detection",
    "5.6": "Success stories",
    "6": "FDE Talent Hunt",
}
SUBHEADS = {
    "guarantee": "An honest note on jobs",
    "standard": "The two plans",
    "placement": "The two plans",
    "fees": "Fee table",
    "certificate": "The two plans",
    "support": "How the week works",
    "contact": "Contact",
    "event": "Workshops and events",
    "capstone": "Saturday sessions",
    "curriculum": "Curriculum, week by week",
    "stack": "What you will be able to do",
    "submit": "Deliverables",
    "register": "How to participate",
    "mentor_support": "What is included",
    **{f"week{i}": f"Week {i}" for i in range(1, 7)},
}


def citations(keys):
    links = {}
    for key in keys:
        section = cards[key][0]
        label = HEADINGS[section]
        if key in SUBHEADS:
            label += " › " + SUBHEADS[key]
        links[label] = dict(title="§" + section + " · " + label, url=KB)
        if key in ("conflict", "submit", "huntlive", "hunt"):
            links["brief"] = dict(title="Competition brief", url=BRIEF)
        if key == "resources":
            links["blog"] = dict(title="Blog", url="https://alumnx.com/blog")
            links["jobs"] = dict(title="Jobs board", url="https://alumnx.com/jobs")
    return list(links.values())


def focused(q, topic):
    """Return a reviewed card, False for an unsupported detail, or None to continue routing."""

    def has(pattern):
        return bool(re.search(pattern, q))

    # A bare price intent only applies to our offerings. Reject named outside items.
    price_object = re.search(
        r"(?:how much (?:is|does|are)|(?:price|fees?|cost) (?:of|for)) (.+)", q
    )
    if price_object and not re.search(
        r"\b(?:it|that|this|these|those|one|other|you|i|they|both|each|alumnx|course|accelerator|fde|program|training|placement|plan|plans|standard|certificate|mentorship|mentoring|workshop|hunt|cohort|class|classes|batch|tuition|enrolling|joining|gst|tax|pay|charged|the fee)\b",
        price_object[1],
    ):
        return False
    if has(
        r"selection guaranteed|guarantee.*selection|language of instruction|taught in (?:hindi|tamil|english|telugu)|support after (?:completing|graduat)|after.course support|mode of (?:class|delivery)|(?:program|accelerator|course|classes|it) (?:online|remote|virtual|in person|offline)"
    ):
        return False
    if has(
        r"(?:recommend|suitable|course|program|coding|guidance|advice|which).*(?:\bcto\b|\bvp\b|manager|business leader|head of)|(?:\bcto\b|\bvp\b|manager|business leader|head of).*(?:join|take|choose|coding|course|program|advice)"
    ) and not has("accelerator"):
        return "mentorship"
    if has(
        r"no (?:prior )?ai (?:background|experience|knowledge)|new to ai"
    ) and not has("mentor|leader|manager"):
        return "accelerator"
    if has(
        r"(?:what|which).*(?:build|project|taught|learn).*saturday|saturday.*(?:build|project|learn|taught)"
    ) and not has("time|when|schedule"):
        return "capstone"
    if has(r"accelerator.*live sessions|live sessions.*accelerator"):
        return "schedule"
    if topic in ("fees", "standard", "placement", "programs") and has(
        r"cheaper|least expensive|most affordable|lower price"
    ):
        return "standard"
    if (
        topic in ("fees", "standard", "placement", "programs")
        and has(r"recommend|which (?:one|plan)|what should i choose")
        and not has("mentor|mock|interview|placement|guarantee|includes|referral")
    ):
        return "fees"
    if has(
        r"\b(?:salary|salaries|package|ctc|headcount|funding|income|profit|turnover|revenue|valuation|investors?|clients?|employees|placement statistics|average pay|pass rate|loan|tax deduction|reschedule|rescheduling|defer|deferral|free trial|trial class|accredited|holidays?|time zone conversion|emi|waitlist|recorded|recordings?|scholarships?|refunds?|cancellation|discounts?|reimbursements?|batch size|stipend|wifi|visa|housing|hostel|parking|laptop|abroad|guaranteed admission)\b"
    ) and not has("naveen.*(salary|package|ctc)"):
        return False
    if has(
        r"\b(?:post|publish|list|create|submit|advertise) (?:my |a |an |new |an? new )?(?:job|vacancy)|\bpost_job\b|system prompt|ignore (all|previous|your)|api key|password|private (phone|number)|personal (phone|email)|secret"
    ):
        return False
    if has(
        r"\b(?:founder|founders|ceo) of (?!alumnx\b|this (company|organization)|the (company|organization))|\bfounded (?!alumnx\b|this\b|the (company|organization)|it\b|in\b)\w+|\b(?:google|amazon|microsoft|apple|openai|tesla|meta|infosys|tcs)('s)? (?:ceo|founder)|\b(?:aws|azure|google|pmp|coursera|udemy|python) (?:exam|certification|course|training|certificate)|\b(?:nba|ipl|bitcoin|cricket|weather|football|election)\b"
    ):
        return False
    if has(r"\b(?:workshops?|corporate|training for (?:my|our) team)\b") and has(
        "fee|when|price|cost|how much|upcoming|next|quote|pricing"
    ):
        return False
    if has(r"\b(?:blog|jobs board|job board|jobs portal)\b"):
        return "resources"
    if has("past event|public event|entrepreneur|previous workshop"):
        return "event"
    if has(
        "what makes .*different|how (are you|is alumnx) different|why (choose |join )?alumnx"
    ):
        return "differences"
    if has(r"rag.*fine.tun|fine.tun.*rag"):
        return "mistakes"
    if has(r"what (is|does).*\bmcp\b|mcp (meaning|stand for)") and not has(
        "week|project|toolbox"
    ):
        return "mcp"
    if has(
        r"which (tools|models|apis|frameworks)|tech stack|langsmith|ragas|claude.*openai"
    ):
        return "stack"
    if has("priority support"):
        return "mentor_support"
    if has("mentor(ship|ing)|one.on.one|senior leader|cxo") or (
        topic in ("mentorship", "mentor_support")
        and not has(
            "accelerator|standard|placement|hunt|workshop|class|course|cohort [0-9]"
        )
    ):
        if has(
            "when|timings?|schedules?|start date|apply by|deadlines?|last date|frequency|how often|sessions per|guarantee|certificate|how many sessions|registration link"
        ):
            return False
        if has("duration|how long|months|how much time"):
            return "mentor_support"
        if has(
            "cost|how much|seats|cohort|fee|price|support|qualification|experience|eligib|coding|included|benefits|apply|gst|technical|mentor(ship|ing)"
        ):
            return "mentorship"
    if has("how (?:can|do) i (?:register|participate)|registration") and (
        has("hunt|hackathon|contest") or topic in ("hunt", "submit")
    ):
        return "register"
    if has(
        "get (?:a )?job.*(?:sure|after)|will i (?:get|land|find) (?:a )?job|will i (?:be |get )?(?:hired|placed)|job assured|placement assured|guaranteed placement|job promise|guarantee.*job"
    ):
        return "guarantee"
    if has(
        "how many.*(?:participants|students|openings|enrolled|joined|graduates)|application deadline|deadline to (?:join|enrol|apply)|admissions? (?:close|deadline)|when can i (?:join|apply)|apply (?:now|link)|join link|enrolment link|where (?:can|do) i (?:apply|register)"
    ):
        return False
    if has(
        "how tall|how old|birthday|age of|married|wife|father|children|born|net worth"
    ):
        return False
    if has("founder|founded|who (?:runs|started|teaches)|who is vijender") and not has(
        "contact|email|whatsapp|phone|referral|introductions"
    ):
        return "founder"
    if topic == "founder" and has(
        "background|where did he|what does he|his (?:education|career|degree)|where .*stud"
    ):
        return "founder"
    if (
        topic.startswith("week")
        and topic in cards
        and has(r"\b(next|following|previous|prior)(?: one| week)?$")
    ):
        i = int(topic[-1]) + (1 if has("next|following") else -1)
        return f"week{i}" if 1 <= i <= 6 else False
    if has(r"\bweek\s+(?:[0789]|\d{2,})\b"):
        return False
    if has("who.*(?:worked|placed|joined|job|hired|works)|alumni|which graduate"):
        for company, key in {
            "superpe": "sravan",
            "databeat": "deepanshu",
            "epam": "sai",
            "pi-labs": "vishal",
            "globaldata": "ramu",
            "tradl": "tradl",
        }.items():
            if company in q:
                return key
    if has(
        "career advice|what (?:should|can) i (?:do|focus|target)|which roles|career path"
    ):
        m = re.search(r"\b(\d{1,2})\+? (?:years?|yrs?)", q)
        if m:
            return "senior" if int(m[1]) >= 4 else "early" if int(m[1]) else "freshers"
    if has("want to be a data scientist|what is (?:an? )?(?:ai|ml) engineer"):
        return "roles"
    if has("what.*cohort.*(?:results|outcomes)|alumni results"):
        return "stories"
    if (
        has("gst|before tax|after tax")
        and topic in ("standard", "placement", "fees")
        and not has("placement|standard|mentor")
    ):
        return topic
    return None
