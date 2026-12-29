"""Audited answer cards derived from the organizer's KB. Each claim has a section."""

KB = "https://docs.google.com/document/d/12lz4L7rbOod86ouZ_ir5pd_uwySbnuw6uUKwNaZcd84/edit?usp=sharing"
BRIEF = "https://docs.google.com/document/d/1NVU4M8PXaVDRnWGv0W6I42bKxEVIOQaNese8r26hJbQ/edit?usp=sharing"
# id, section, search paraphrases, response
cards = {}


def add(key, section, hints, text):
    cards[key] = (section, hints, text)


add(
    "about",
    "1",
    "What is Alumnx AI Labs? company history mission overview location",
    "Alumnx AI Labs is a Hyderabad company founded by Vijender Pochampally. It teaches applied AI, builds AI products and runs workshops, corporate training and a jobs board.",
)
add(
    "founder",
    "2",
    "Who founded Alumnx? CEO instructor background alumni qualifications who teaches Vijender Pochampally",
    "Vijender Pochampally founded Alumnx AI Labs in 2024 and teaches its live sessions. He holds a B.Tech from IIT Guwahati and an MBA from SIBM Pune. His 20+ years in technology include roles at Deloitte, BuzzBoard and HighRadius.",
)
add(
    "contact",
    "1",
    "office address phone number email WhatsApp contact support Hyderabad",
    "Reach Alumnx at support@alumnx.com or +91 99490 14298 on WhatsApp. The office is on the 5th floor of CS Coworking Spaces, Whitefields, Kondapur, Hyderabad 500084.",
)
add(
    "corporate",
    "1",
    "corporate training workshops events for businesses teams",
    "Alumnx offers hands-on generative AI and agent workshops for companies, online or onsite in Hyderabad. The team can tailor a workshop to your tools and use cases.",
)
add(
    "programs",
    "3",
    "Explore programs courses offerings what can I learn options",
    "Alumnx offers a six-week AI FDE Accelerator for engineers, with Standard and Placement Support plans. Senior professionals can apply for one-on-one AI mentorship with Vijender.",
)
add(
    "fees",
    "3",
    "compare plans pricing cost charges fees price difference GST how much does it cost",
    "Standard costs ₹20,060 and Placement Support costs ₹25,000, both including GST. The extra ₹4,940 adds placement training, mock interviews and Vijender’s support for deserving candidates. Both include the same six-week curriculum and daily interview prep.",
)
add(
    "standard",
    "3.1",
    "Standard plan included price cost basic",
    "Standard costs ₹20,060 including GST (₹17,000 before tax). It includes live classes, TA support, daily interview prep, Saturday projects and a certificate. Mock interviews and placement training are in the other plan.",
)
add(
    "placement",
    "3.1",
    "placement support plan included price career assistance",
    "Placement Support costs ₹25,000 including GST (₹21,186 before tax). It adds placement training, mock interviews and Vijender’s placement support for deserving candidates. Neither plan guarantees a job.",
)
add(
    "guarantee",
    "3.1",
    "job guarantee assured placement referral top graduates hiring promise",
    "No job is guaranteed. Both plans include daily interview prep. The top 10 graduates of each cohort receive a personal referral from Vijender. The Placement Support plan also includes mock interviews and placement training.",
)
add(
    "accelerator",
    "3.1",
    "AI FDE Accelerator batch cohort eligibility prerequisites who can join need experience programming beginner",
    "The AI FDE Accelerator is a live six-week program for engineers with 1 to 8 years of experience. You should be comfortable programming. No prior AI experience is required. You build with LLM APIs, agents, RAG and MCP.",
)
add(
    "schedule",
    "3.1",
    "Accelerator timings dates duration schedule start date next cohort hours weekdays live class end weekend sessions",
    "The Accelerator runs from 18 January to 26 February 2027. Live classes run Monday to Friday, 9 to 10 PM IST. Saturday projects run 11 AM to 4 PM IST. Demo day is Saturday, 27 February.",
)
add(
    "support",
    "3.1",
    "TA support doubts time commitment workload daily assessments interview prep",
    "Allow 4 to 5 hours per weekday. TA help runs 11 AM to 1 PM and 5 to 7 PM IST. Daily assessment and interview prep run 7:30 to 8 PM, then class runs 9 to 10 PM IST.",
)
add(
    "mentorship",
    "3.2",
    "personalised mentorship senior managers leaders CXO eligibility cost how much fees duration one on one",
    "Personalised AI Mentorship costs ₹1,25,000 including GST (₹1,05,932 before tax). Five leaders per cohort join by application. It includes one-on-one sessions with Vijender, an AI roadmap, introductions and six months of priority support. No technical background is required.",
)
add(
    "curriculum",
    "3.1",
    "what do I learn curriculum syllabus week by week topics technologies",
    "Week 1 covers LLMs and APIs, week 2 agents, week 3 production and security, week 4 RAG, week 5 enterprise retrieval and week 6 MCP. On Saturdays you build the AI Orchard Agent.",
)
add(
    "capstone",
    "3.1",
    "capstone Saturday final project computer vision Orchard Agent demo day",
    "You build the AI Orchard Agent over six Saturdays. It plans a farm survey, detects ripe fruit with computer vision and creates a harvest report. Demo day is 27 February 2027.",
)
for i, line in enumerate(
    [
        "Learn LLM basics, call generative AI APIs and deploy an eCommerce chatbot.",
        "Build a pet store WhatsApp agent. Explore LangChain, LangGraph, CrewAI, Google ADK, Agno, observability and agent evaluations.",
        "Build an agentic application with memory and multiple agents. Cover deployment, coding agents, security and guardrails.",
        "Build a RAG chatbot with embeddings, vector databases, chunking, multimodal retrieval and persistent memory.",
        "Build an enterprise knowledge base. Evaluate retrieval, add observability, explore hybrid and graph RAG, and secure the pipeline.",
        "Build an MCP toolbox. Connect local and remote MCP servers to agents and learn to secure them.",
    ],
    1,
):
    add(
        "week" + str(i),
        "3.1",
        "What is taught in week " + str(i) + "? " + line,
        f"Accelerator week {i} · "
        + [
            "18–22 January",
            "25–29 January",
            "1–5 February",
            "8–12 February",
            "15–19 February",
            "22–26 February",
        ][i - 1]
        + " 2027. "
        + line,
    )
add(
    "fde",
    "4.2",
    "what is an FDE forward deployed engineer job role responsibilities",
    "A Forward Deployed Engineer works directly with a customer. They identify a workflow worth improving, build a prototype, connect it to existing systems, evaluate it and deploy it in the customer’s environment.",
)
add(
    "roles",
    "4.1",
    "compare roles difference between AI engineer ML engineer data scientist FDE",
    "An AI engineer builds apps on existing models. An ML engineer trains and deploys models at scale. A data scientist uses data to guide decisions. An FDE builds and deploys AI inside a customer’s workflow.",
)
add(
    "roadmap",
    "4.3",
    "how do I become an AI engineer FDE career roadmap path switch to AI",
    "Start with an LLM API and a deployed chatbot. Add retrieval over your own documents, then agent tools. Test quality and security, connect through MCP and publish two or three projects with clear READMEs.",
)
add(
    "portfolio",
    "4.4",
    "project ideas portfolio what hiring managers want how to stand out",
    "Solve a real workflow, show ingestion through monitoring, and publish a demo and README. Include an evaluation, even a set of 30 questions, and explain which design decisions you would change.",
)
add(
    "learning",
    "4.5",
    "learn while working full time schedule tips",
    "Protect 60 to 90 minutes daily for independent learning. Pick one project, apply it to a task at work and share what you learn. The Accelerator itself asks for 4 to 5 hours per weekday.",
)
add(
    "interview",
    "4.6",
    "how to prepare for interviews system design",
    "Practise explaining a project’s model, chunk size, evaluation and failures. Review embeddings, RAG versus fine-tuning, monitoring, latency and cost. Try a mock interview and explain the design to a non-engineer.",
)
add(
    "mistakes",
    "4.7",
    "common mistakes RAG versus fine tuning",
    "Avoid jumping between tutorials and skipping evaluation. RAG supplies knowledge at query time, while fine-tuning changes model behaviour. Start with retrieval for most business problems and test for data leakage.",
)
add(
    "freshers",
    "4.8",
    "student fresher career advice what should I build",
    "For students and freshers, focus on programming fundamentals, one or two deployed projects and a visible GitHub profile. Internships and open-source work count too.",
)
add(
    "projects",
    "5",
    "what real projects has Alumnx built success examples",
    "Alumnx describes a WhatsApp vet assistant, research Q&A across PDFs, stock strategy backtesting, factory label checks and a farm drone for yield estimation.",
)
for i, (key, line) in enumerate(
    [
        (
            "vet",
            "A WhatsApp assistant answers pet owners, accepts photos and books an appointment when human help is needed.",
        ),
        (
            "research",
            "Researchers search hundreds of papers through chunking, embeddings, vector retrieval and answers grounded in the source passages. The team evaluates both retrieval and faithfulness.",
        ),
        (
            "trading",
            "The team tests rule-based stock screens against historical data, including costs. This is a research and education project.",
        ),
        (
            "factory",
            "Cameras check capacitor labels and count parts entering boxes to catch mislabelling and packing mistakes.",
        ),
        (
            "drone",
            "The farm drone uses computer vision to estimate yield. The team is exploring autonomous flight and solar power for longer missions.",
        ),
    ],
    1,
):
    add(key, f"5.{i}", key + " " + line, line)
add(
    "stories",
    "5.6",
    "alumni cohort success stories placements testimonials results",
    "Deepanshu Sonwane became an AI engineer at DataBeat, Sravan Kumar Potharaju joined SuperPe as an SDE 1, and Sowjanya transitioned to GenAI architecture. These are individual outcomes. Alumnx makes no job guarantee.",
)
for name, role in [
    ("Deepanshu Sonwane", "Artificial Intelligence Engineer at DataBeat"),
    ("Sravan Kumar Potharaju", "SDE 1 at SuperPe Marketplace"),
    ("Sai Santhosh Mandava", "SDE at EPAM"),
    ("Sowjanya", "GenAI Architect"),
    ("Naveen Hemanth", "Frontend Developer at Tradl AI at 7.2 LPA"),
    ("Vamsi Vardhan", "Full Stack AI Engineer at Tradl"),
    ("Vishal Pund", "AI Engineer at Pi-Labs"),
    ("Ramu Nukavarapu", "Python Developer at GlobalData"),
    (
        "Saathvik Sheerla",
        "GATE qualifier with opportunities at IIT Hyderabad and IIT Madras",
    ),
]:
    add(
        name.split()[0].lower(),
        "5.6",
        name + " " + role,
        f"The alumni section lists {name} as {role}. This is an individual result.",
    )
add(
    "hunt",
    "6",
    "AI FDE Talent Hunt hackathon competition solo prize reward internship winners deadline",
    "The FDE Talent Hunt is a free solo challenge. The top two win paid two-month internships, ranks 3 to 5 get a personal referral and the top 10 get interview calls. Submit by 3 January 2027 at 11:59:59 PM IST.",
)
add(
    "submit",
    "6",
    "what to submit deadline architecture form deliverables requirements",
    "Share a flowchart of the agent and its tools by 2 January. Submit your GitHub link, deployed app and a 2 to 3 minute explanation video by 3 January 2027 at 11:59:59 PM IST. The architecture deadline comes from the competition brief.",
)
add(
    "conflict",
    "6",
    "hunt start results announced dates winners announcement",
    "The sources disagree. The knowledge base lists a 28 December start and results by 6 January. The competition brief lists 29 December 2026 at 11 AM IST and results on 7 January 2027. Follow the brief for submission logistics and confirm with the organizer.",
)
add(
    "huntlive",
    "6",
    "daily hunt meeting support doubts session",
    "The hunt includes daily live support with Vijender, career counselling and WhatsApp Q&A. The competition brief gives the live session time as 8:30 to 9 PM IST.",
)
add(
    "certificate",
    "3.1",
    "Is there a completion certificate?",
    "Both Accelerator plans include a certificate with the Saturday sessions and AI agent project.",
)
add(
    "tradl",
    "5.6",
    "Tradl alumni hiring",
    "Alumnx lists Naveen Hemanth as a Frontend Developer at Tradl AI and Vamsi Vardhan as a Full Stack AI Engineer at Tradl.",
)
add(
    "rag",
    "3.1",
    "What does RAG stand for?",
    "RAG means Retrieval-Augmented Generation. The Accelerator covers embeddings, chunking, vector databases and a RAG chatbot in week 4.",
)

add(
    "mcp",
    "3.1",
    "What is Model Context Protocol? what does MCP mean",
    "MCP stands for Model Context Protocol. In week 6 you build local and remote MCP servers, connect them to agents and learn how to secure them.",
)
add(
    "resources",
    "1",
    "Where is the Alumnx blog or job board?",
    "Read Alumnx guides on AI careers, agents and RAG at alumnx.com/blog. Search AI, data science and software openings at alumnx.com/jobs.",
)
add(
    "differences",
    "3.3",
    "What makes Alumnx different from other courses?",
    "You build and deploy a project every week, then work on one larger Saturday project. Both plans include daily interview preparation. Placement Support adds mock interviews and individual guidance for deserving candidates.",
)
add(
    "mentor_support",
    "3.2",
    "How long is priority support? how is mentorship delivered?",
    "Priority support runs for six months over WhatsApp and email. The guide does not specify the length or frequency of the one-on-one sessions.",
)
add(
    "early",
    "4.8",
    "Advice for an early career engineer with 1 to 3 years experience",
    "With 1 to 3 years of experience, move from tutorials to deployed projects. Add AI to a workflow you know at work and target AI engineer or associate FDE roles.",
)
add(
    "senior",
    "4.8",
    "Career advice for mid and senior engineers with 4 or more years experience",
    "For engineers with 4 or more years of experience, the guide suggests adding LLM, agent, RAG and MCP skills to your engineering background. Consider FDE, solutions or AI lead roles.",
)
add(
    "register",
    "6",
    "How can I register for the Talent Hunt?",
    "Register with your name, phone, email, LinkedIn and relevant projects, then join the official WhatsApp group for the problem statement. The guide does not give a registration URL.",
)
add(
    "stack",
    "3.1",
    "Which tools and models APIs do I learn? Claude Gemini OpenAI",
    "You build with Gemini, Claude and OpenAI APIs. The agent frameworks include LangChain, LangGraph, CrewAI, Google ADK and Agno. The guide also lists LangSmith for observability and Ragas for evaluation.",
)
add(
    "event",
    "1",
    "Which public events did you run in Hyderabad?",
    "Alumnx runs online and Hyderabad workshops on RAG, agents, MCP, Claude automation and spec-driven development. A four-hour workshop for entrepreneurs and business leaders took place in Hyderabad on 28 November 2026.",
)
