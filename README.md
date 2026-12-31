# Alumnx Compass

[Open the live app](https://alumnx-compass-eight.vercel.app) · [Interactive benchmarks](https://alumnx-compass-eight.vercel.app/#benchmarks) · [Architecture PDF](docs/compass-architecture.pdf) · [Evaluation](docs/evaluation.md) · [2-minute demo](https://alumnx-compass-eight.vercel.app/walkthrough.mp4) · [Script and direction](docs/demo.md) · [English captions](docs/walkthrough.srt)

An independent entry for the Alumnx AI FDE Talent Hunt. A prospective learner can compare fees, check a placement claim, and find an opening that fits their documented experience. No login is required.

## Try it in two minutes

1. Choose **Explore programs**, then **Compare Accelerator plans**. Ask “Does that guarantee a job?” and “What is the refund policy?” Check the section links and refusal.
2. Rate an answer and reload. Choose the paperclip, then **Use sample résumé**. From a new chat, **Try a sample** runs the same search. The [PDF](samples/sample.pdf) and [Word file](samples/sample.docx) describe a fictional engineer with two years of experience. Use only your own résumé or a made-up one.
3. Open **Compare matches**. Check the portal position, then try one skill in the scenario selector. Switch on **In range with at least two matching skills** to remove weak leads. The scenario stays on this device. **Edit profile** makes a new search. Use the course week to study a gap and **View job** to verify the source.
4. Bookmark two roles. In **Saved**, change the application stage and check which missing skills recur across the listings. **Copy checklist** copies titles, links, stages and missing skills. Changes to stages stay in this browser and never submit an application.
5. Start a second chat and ask “Find React jobs”. Open **Analytics**, filter by conversation, then inspect a response’s token meter. **Export** downloads aggregate JSON without message text or profile fields.
6. Open **Analytics → Benchmarks** to isolate held-out profiles, inspect the 36 test requests and adjust the number of generated replies per chat. **Architecture** shows which requests reach a provider. **My chats** uses only this browser’s history.

Choose **Class schedule** to download the January 2027 Accelerator calendar. It includes 30 weekday classes and six Saturday project sessions in the published time slots. Your calendar app converts the times to your local zone. Use **Ctrl/⌘ K** to search chat history. You can drop a résumé on the page or paste a file into the message box and confirm before sending.

## What changed the result

In a replay of 144 job results for eight fictional profiles, 15 of the portal’s 32 top-four suggestions had both a listed experience fit and at least two skills in common. Compass raised that count to 23. Four profiles were used during development and four were reserved until the formula was frozen. The [breakdown and limitations](docs/evaluation.md) include the weaker cases. These checks describe overlap with documented requirements, not a recruiter’s assessment.

## Run locally

Requires Python 3.12 and curl. Use a clean virtual environment.

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python models.py
python -m app.encoder
python -m uvicorn api.index:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000. The model download is pinned and checked against SHA-256 hashes. The core app runs without an external model account. Regenerate the index after changing the knowledge cards or sentiment examples.

For live jobs, sign in at [Alumnx Jobs](https://alumnx.com/jobs), choose **Connect through MCP**, and put the personal URL in the server environment variable `ALUMNX_MCP_URL` or an ignored local `.env` file. Restart after changing it. Never put this value in the client or a recording. Without it, or after a portal error, results use a dated, clearly labeled snapshot of public Alumnx job metadata. A successful empty live search stays empty.

Optional conversational answers use [Cloudflare Workers AI](https://developers.cloudflare.com/workers-ai/get-started/rest-api/). Set `CLOUDFLARE_ACCOUNT_ID` and `CLOUDFLARE_API_TOKEN` on the server using a Workers AI token limited to the intended account. Keep the account on Workers Free to cap spending. Set both values as sensitive production variables on Vercel. Never put either value in public files or logs.

For automatic backup, create a [Groq API key](https://console.groq.com/keys) on a free project and set `GROQ_API_KEY` as a sensitive server variable. Review [data controls](https://console.groq.com/settings/data-controls) for your organization. To test Groq without affecting the live site, deploy separately with `vercel deploy --prod --skip-domain --env COMPASS_PAUSE_CLOUDFLARE=1`. A normal production deployment tries Cloudflare first.

For deployment, build the weights locally as above, link the directory to a Vercel project, set the service credentials as sensitive production secrets and run `vercel deploy --prod` from that prepared directory. Vercel serves public assets separately and bundles weights with the Python function. A bare Git deployment needs the model preparation steps before packaging.

## How it works

![Agent architecture](docs/compass-architecture.png)

- **Grounding.** [61 reviewed answers](app/knowledge.py) condense the [provided KB](https://docs.google.com/document/d/12lz4L7rbOod86ouZ_ir5pd_uwySbnuw6uUKwNaZcd84/edit?usp=sharing). Prices and guarantees stay fixed. The [router](app/agent.py) uses explicit high-impact intents and conversation topic, then a cosine search over [MiniLM](https://huggingface.co/Xenova/all-MiniLM-L6-v2) representations for paraphrases. A 0.52 threshold and unsupported-topic checks trigger a refusal. The [competition brief](https://docs.google.com/document/d/1NVU4M8PXaVDRnWGv0W6I42bKxEVIOQaNese8r26hJbQ/edit?usp=sharing) is separately identified for hunt logistics and conflicting dates. This small curated corpus needs no hosted vector database. New wording or changed facts require review.
- **Conversation.** For selected questions, [Gemma 4 26B](app/conversation.py) receives a preset question and reviewed knowledge snippets. The router picks snippets for a career stage or a full-time work constraint when relevant. Try “How do I become an FDE while working full time?” followed by “What should I do next?” or “Explain that simply.” The model cannot call tools. The app checks length, topic words, numbers and forbidden claims. Those checks cannot verify every paraphrase. Fees, dates, policies and refusals follow local rules. If Gemma fails or its draft is rejected, Compass tries Groq Qwen3.8-27B, then GPT-OSS-120B. Each draft faces the same checks. Calls have 4.5, 2.5 and 2.5 second timeouts respectively. Missing keys skip the affected provider. Temporary per-process cooldowns skip unavailable models. If all routes fail, Compass returns the reviewed answer. Validated answers can be reused for six hours via memory and Vercel Runtime Cache. Cache keys derive solely from the fixed prompts and reviewed notes. The shared cache is best effort and the app works without it.
- **Tool choice.** The [MCP adapter](app/jobs.py) can only request search_jobs_by_keyword or search_jobs_by_resume. It never asks a model to pick arbitrary tools. A text PDF or DOCX becomes a summary of recognized skills, degree and experience. The parser prefers an overall experience statement, then counts distinct months across dated jobs under a work heading. It excludes education and handles overlapping jobs. A shorter years statement is a fallback. Learners can correct all three fields before repeating the search. Portal results are deduplicated by their original Alumnx URLs. There is no application or posting action.
- **Ranking.** Skill coverage contributes 60 × matches / max(3, requirements), rounded to whole points. The denominator floor limits the impact of sparse listings. Each matched skill adds 5 points, capped at 20 extra. An in-range experience match earns 20. Below range subtracts 35, above range subtracts 20, and unknowns are neutral. Jobs listing skills without a single supported match are removed for profiles. Keyword mode adds up to 30 for title coverage. Location filters use returned fields. Ties retain portal order. Four jobs appear at a time. The comparison shows every supported result and the score components. A one-skill scenario recomputes coverage and depth on the same shortlist without changing the saved profile or calling MCP. This score is a sort key, never a probability of getting hired. A name missing from a résumé does not prove the applicant lacks the skill.
- **Measurement.** The same local encoder compares the user’s turn and previous context with positive and negative examples. It reuses the first embedding when there is no prior message. Low confidence yields neutral. Explicit feedback takes precedence, and charts exclude rated turns from inferred counts. Sentiment is an estimate, especially for sarcasm and mixed language. MiniLM input counts use unpadded token IDs. Local output counts estimate reply length including paginated jobs. Cloudflare and Groq stages use reported input and output tokens, including rejected drafts when usage is available. The estimate assumes free plans, excluding hosting and any upstream portal costs. [Cloudflare list rates](https://developers.cloudflare.com/workers-ai/platform/pricing/) for Gemma 4 are $0.10 per million input tokens and $0.30 per million output tokens before the free allowance. The same estimate uses [Qwen](https://console.groq.com/docs/model/qwen/qwen3.8-27b) at $0.80 and $4.00 and [GPT-OSS](https://console.groq.com/docs/model/openai/gpt-oss-120b) at $0.33 and $0.71 per million input and output tokens, respectively, before discounts. Analytics shows estimates from selected chats in this browser since 00:00 UTC. Provider dashboards show the actual account totals.
- **Data boundary.** The app sends no raw messages, chat history, résumé fields or files to Cloudflare or Groq. The selected guide excerpts can reflect broad context such as career stage. The server processes the uploaded document for one request. It does not save a résumé database or forward raw files to MCP. Form uploads may use temporary request storage. History, profile fields, saved jobs, application stages and feedback persist in this browser’s local storage until deleted or cleared. Deleting a conversation also removes any jobs bookmarked from it. Analytics covers this browser, with no cross-user admin feed. The server processes the current question, recent context and structured profile. Avoid personal information in free text. Public access uses origin checks and a per-instance rate limiter, not authentication. Production expansion would require shared rate limits, authenticated analytics, retention policies and isolated document processing.

## Tests and limits

```sh
python -m pip install pytest
python -m pytest -q
python -m evaluation.benchmark
python -m evaluation.benchmark --holdout
python -m evaluation.report
```

The 152 automated tests cover factual queries, refusals, multi-part questions, contextual turns, both uploads, conflicting dates, sentiment, token accounting, search failure, input validation and ranking. The tests use fictional profiles. [Evaluation notes](docs/evaluation.md) explain the live checks.

English is the intended language. Use text-based PDF files of at most 10 pages or DOCX, up to 3 MB. Scanned PDFs, old binary DOC files and OCR are outside this version. Date estimates need month and year and can miss unconventional headings. The allowlisted skill vocabulary can miss unusual tools. College eligibility remains unverified because the summary excludes college names.

The [three-page report](docs/architecture.py) renders the app’s charts from the saved snapshot. Install Chrome, Poppler (`pdftoppm`) and `python -m pip install playwright pypdf`. Run `python docs/architecture.py` from the repository root to regenerate the PDFs and cover image. Run `python evaluation/insights.py http://127.0.0.1:8000` to check the filters, calculator, PDF and private dashboard at four viewport sizes.

### Motion

The dark home screen uses [a Bloodshot scene](motion/compass_sky.blood) for the meteor. The browser runs its exported keyframes in [the existing stylesheet](public/style.css). The stars and compass use CSS, and the sky stops running when a chat opens. The pause button remembers your choice. Reduced motion and supported data saver settings disable motion automatically.

To reproduce the keyframes, copy the scene into a configured Bloodshot checkout under `src/examples/flagship/`. From that checkout, run `./scripts/bloodshot verify compass_sky` and copy `target/compass_sky.css` over the `@keyframes meteor` block. The 72-frame scene covers the first 1.2 seconds of the 12-second loop. Keep the duration in sync with the scene clock. Bloodshot and rendered frames stay outside the deployment.

With Playwright and Chrome installed, run `python evaluation/motion.py http://127.0.0.1:8000` against a running app to exercise the animations and their disabled states.

### Credits

The frontend bundles DM Sans and Lucide under their respective [font](public/font-license.txt) and [icon](public/icons-license.txt) licenses. The lunar background is AI-generated. The two-minute demo uses real app captures, including a fictional sample résumé and a live Alumnx Jobs search. Gemini 3.8 Flash TTS generated the narration using Kore. HyperFrames animates the walkthrough and Bloodshot supplies the meteor. Job availability may change. This is an independent project, not an official Alumnx service.
