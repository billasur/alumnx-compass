# Alumnx Compass

[Open the live app](https://alumnx-compass-eight.vercel.app) · [Architecture PDF](docs/compass-architecture.pdf) · [Evaluation](docs/evaluation.md) · [Walkthrough](https://alumnx-compass-eight.vercel.app/walkthrough.mp4)

An independent entry for the Alumnx AI FDE Talent Hunt. A prospective learner can compare fees, check a placement claim, and find an opening that fits their documented experience. No login is required.

## Try it in two minutes

1. Choose **Explore programs**, then **Compare Accelerator plans**. Ask “Does that guarantee a job?” and “What is the refund policy?” Check the section links and refusal.
2. Rate an answer. Reload, then choose **Try a sample résumé**. The [PDF](samples/sample.pdf) and [Word file](samples/sample.docx) describe a fictional engineer with two years of experience. Use only your own résumé or a made-up one.
3. Compare the matched and unlisted skills. Where the syllabus covers an unlisted skill, select its week. Open **View job** to verify the original listing. Live jobs change over time.
4. Start a second chat and ask “Find React jobs”. Open **Analytics**, filter by conversation, then inspect a response’s token meter.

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

Open http://127.0.0.1:8000. The model download is pinned and checked against SHA-256 hashes. No external model account is needed. Regenerate the index after changing the knowledge cards or sentiment examples.

For live jobs, sign in at [Alumnx Jobs](https://alumnx.com/jobs), choose **Connect through MCP**, and put the personal URL in the server environment variable `ALUMNX_MCP_URL` or an ignored local `.env` file. Restart after changing it. Never put this value in the client or a recording. Without it, or after a portal error, results use a dated, clearly labeled snapshot of public Alumnx job metadata. A successful empty live search stays empty.

For deployment, build the weights locally as above, link the directory to a Vercel project, set the same variable as a sensitive production secret and run `vercel deploy --prod` from that prepared directory. Vercel serves public assets separately and bundles weights with the Python function. A bare Git deployment needs the model preparation steps before packaging.

## How it works

![Agent architecture](docs/compass-architecture.png)

- **Grounding.** [52 reviewed answers](app/knowledge.py) condense the [provided KB](https://docs.google.com/document/d/12lz4L7rbOod86ouZ_ir5pd_uwySbnuw6uUKwNaZcd84/edit?usp=sharing). Prices and guarantees stay fixed. The [router](app/agent.py) uses explicit high-impact intents and conversation topic, then a cosine search over [MiniLM](https://huggingface.co/Xenova/all-MiniLM-L6-v2) representations for paraphrases. A 0.52 threshold and unsupported-topic checks trigger a refusal. The [competition brief](https://docs.google.com/document/d/1NVU4M8PXaVDRnWGv0W6I42bKxEVIOQaNese8r26hJbQ/edit?usp=sharing) is separately identified for hunt logistics and conflicting dates. This small curated corpus needs no hosted vector database. New wording or changed facts require review.
- **Tool choice.** The [MCP adapter](app/jobs.py) can only request search_jobs_by_keyword or search_jobs_by_resume. It never asks a model to pick arbitrary tools. A text PDF or DOCX becomes a summary of recognized skills, degree and explicitly stated years. Portal results are deduplicated by their original Alumnx URLs. There is no application or posting action.
- **Ranking.** Skill coverage contributes up to 60 points plus 5 per matched skill, capped at 20 extra. An in-range experience match earns 20. Below range subtracts 35, above range subtracts 20, and unknowns are neutral. Jobs listing skills without a single supported match are removed for profiles. Keyword mode adds up to 30 for title coverage. Location filters use returned fields. Ties retain portal order. The four leading results show the evidence. This score is a sort key, never a probability of getting hired. A name missing from a résumé does not prove the applicant lacks the skill.
- **Measurement.** The same local encoder compares the user’s turn and previous context with positive and negative examples. Low confidence yields neutral. Explicit feedback takes precedence, and charts exclude rated turns from inferred counts. Sentiment is an estimate, especially for sarcasm and mixed language. Per-stage input counts are actual unpadded model token IDs, including special tokens. Output counts tokenize the assembled reply and job data. No generative tokens are billed. Model API cost is zero by design, excluding CPU, hosting and any upstream portal cost.
- **Data boundary.** The server processes the uploaded document for one request. It does not save a résumé database or forward raw files to MCP. Form uploads may use temporary request storage. History, profile fields and feedback persist in this browser’s local storage until deleted or cleared. Analytics covers this browser, with no cross-user admin feed. The server processes the current question, recent context and structured profile. Avoid personal information in free text. Public access uses origin checks and a per-instance rate limiter, not authentication. Production expansion would require shared rate limits, authenticated analytics, retention policies and isolated document processing.

## Tests and limits

```sh
python -m pip install pytest
python -m pytest -q
```

The suite covers 32 factual queries, 12 abstentions, contextual turns, both uploads, conflicting dates, sentiment, unpadded token totals, search failure and ranking. The tests use fictional profiles. [Evaluation notes](docs/evaluation.md) explain the live checks.

English is the intended language. Use text-based PDF files of at most 10 pages or DOCX, up to 3 MB. Scanned PDFs, old binary DOC files and OCR are outside this version. Experience is extracted from stated years, not reconstructed from dates. The allowlisted skill vocabulary can miss unusual tools. College eligibility remains unverified because the summary excludes college names.

The frontend bundles DM Sans and Lucide under their respective [font](public/font-license.txt) and [icon](public/icons-license.txt) licenses. The walkthrough uses synthetic narration. This is an independent project, not an official Alumnx service.
