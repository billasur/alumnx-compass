from math import atan2, cos, sin

from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.pdfmetrics import Font
from reportlab.pdfgen.canvas import Canvas

for k, f in [("R", "Helvetica"), ("B", "Helvetica-Bold")]:
    pdfmetrics.registerFont(Font(k, f, "WinAnsiEncoding"))
W, H = 1000, 1240
c = Canvas("docs/compass-architecture.pdf", pagesize=(W, H))
c.setTitle("Alumnx Compass | Agent architecture and process flow")
ink = "#123C35"
green = "#086B59"
muted = "#415F59"
mint = "#E1F4EB"
white = "#FFFFFF"
gold = "#F9D488"
line = "#71968A"


def rect(x, y, w, h, bg=white, r=16, edge=None):
    c.setFillColor(HexColor(bg))
    c.setStrokeColor(HexColor(edge or bg))
    c.setLineWidth(1.2)
    c.roundRect(x, H - y - h, w, h, r, stroke=int(bool(edge)), fill=1)


def txt(x, y, s, size=16, b=False, col=ink, center=False):
    c.setFillColor(HexColor(col))
    c.setFont("B" if b else "R", size)
    (c.drawCentredString if center else c.drawString)(x, H - y, s)


def arrow(*points):
    c.setStrokeColor(HexColor(line))
    c.setFillColor(HexColor(line))
    c.setLineWidth(2.4)
    for (x, y), (a, b) in zip(points, points[1:]):
        c.line(x, H - y, a, H - b)
    t = atan2(b - y, a - x)
    p = c.beginPath()
    p.moveTo(a, H - b)
    for d in [-0.55, 0.55]:
        p.lineTo(a - 10 * cos(t + d), H - b + 10 * sin(t + d))
    p.close()
    c.drawPath(p, stroke=0, fill=1)


def node(x, y, w, h, label, lines, dark=False, tint=False):
    rect(
        x,
        y,
        w,
        h,
        green if dark else mint if tint else white,
        15,
        None if dark else "#BFD9D0",
    )
    txt(x + 19, y + 30, label, 19, True, white if dark else ink)
    for i, s in enumerate(lines):
        assert pdfmetrics.stringWidth(s, "R", 15.5) < w - 34, (
            s,
            pdfmetrics.stringWidth(s, "R", 15.5),
        )
        txt(x + 19, y + 55 + i * 21, s, 15.5, False, "#EEFFFA" if dark else muted)


rect(0, 0, W, H, "#F5F9F6", 0)
rect(0, 0, W, 158, ink, 0)
txt(48, 44, "ALUMNX AI LABS    /    AI FDE TALENT HUNT", 14, True, "#A4DFCA")
txt(48, 97, "Compass", 44, True, white)
txt(274, 94, "Agent architecture & process flow", 25, False, white)
txt(
    49,
    132,
    "A learner checks a program claim, compares real roles and chooses what to practise next.",
    18,
    False,
    "#D3E9E2",
)
node(
    180,
    187,
    640,
    86,
    "01   Chat on the learner’s device",
    ["Send a question, attach a PDF or DOCX, or continue a saved conversation."],
)
arrow((500, 273), (500, 305))
node(
    180,
    305,
    640,
    103,
    "02   Compass agent   /   FastAPI",
    [
        "Validate the request. Use the current topic, profile and previous message.",
        "MiniLM encodes intent and sentiment. The router selects the tools.",
    ],
    True,
)
for x in [190, 500, 810]:
    arrow((500, 408), (500, 431), (x, 431), (x, 462))
node(
    45,
    462,
    290,
    158,
    "Program question",
    [
        "Match reviewed KB sections",
        "using keywords and embeddings.",
        "If evidence is weak, say so.",
        "Flag conflicting hunt dates.",
    ],
)
node(
    355,
    462,
    290,
    158,
    "Résumé upload",
    [
        "Parse PDF or DOCX and discard it.",
        "Extract skills and degree. Use",
        "stated years or merge overlapping",
        "work dates. Allow corrections.",
    ],
)
node(
    665,
    462,
    290,
    158,
    "Job search",
    [
        "Extract the requested role and",
        "a location or work mode. Carry",
        "the last search into follow-ups.",
        "Ask for up to 18 live results.",
    ],
)
for x in [190, 500, 810]:
    arrow((x, 620), (x, 652))
node(
    45,
    652,
    290,
    123,
    "Cited answer",
    [
        "Keep prices and policies fixed.",
        "Check the shared cache. Use only",
        "a preset goal and guide excerpts.",
    ],
    tint=True,
)
node(
    355,
    652,
    600,
    123,
    "03   Alumnx Jobs MCP   /   read only",
    [
        "search_jobs_by_resume                 search_jobs_by_keyword",
        "Send a skill summary or a short query. Keep original portal URLs.",
        "On failure, label dated saved results. Never invent an opening.",
    ],
    tint=True,
)
arrow((655, 775), (655, 806))
node(
    355,
    806,
    600,
    106,
    "04   Explain the ranking",
    [
        "Deduplicate links. Score skills and experience. Show portal order.",
        "Simulate one new skill locally and link it to a verified course week.",
    ],
)
arrow((190, 775), (190, 806))
node(
    45,
    806,
    290,
    106,
    "Cloudflare, then Groq",
    [
        "Try Qwen, then GPT-OSS. If both",
        "fail checks, use reviewed text.",
    ],
    tint=True,
)
arrow((190, 912), (190, 929), (355, 929), (355, 954))
arrow((45, 714), (25, 714), (25, 1006), (180, 1006))
arrow((655, 912), (655, 954))
node(
    180,
    954,
    640,
    104,
    "05   Reply, measure and remember",
    [
        "Show citations and next steps. Log model tokens and estimated cost.",
        "Store the thread, extracted profile and ratings in this browser.",
    ],
    True,
)
arrow((500, 1058), (500, 1087))
node(
    90,
    1087,
    820,
    90,
    "06   Analytics   /   all local chats or one conversation",
    [
        "Separate ratings from inferred sentiment. Export usage, gaps, latency and live search counts without chat text."
    ],
)
txt(
    48,
    1213,
    "Server-side keys     /     No raw chat or résumé sent to language models     /     No document storage or posting tool",
    15,
    True,
    muted,
)
c.showPage()
c.save()
