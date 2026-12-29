# How to verify Compass

These checks follow the [organizer’s judging criteria, section 6](https://docs.google.com/document/d/1NVU4M8PXaVDRnWGv0W6I42bKxEVIOQaNese8r26hJbQ/edit?usp=sharing). The points are the organizer’s weights. Only judges award points.

| Criterion | Weight | What to inspect |
|---|---:|---|
| Working product | 30 | [Live app](https://alumnx-compass-eight.vercel.app). Start a conversation, rate an answer, reload, run the sample, edit the profile and open Analytics. |
| Answer and match quality | 25 | Check the section labels, a partial refusal and the exact placement caveat. Compare the portal order and reranked results below. |
| Technical decisions | 20 | [Routing](../app/agent.py), [source labels and boundaries](../app/grounding.py), [ranking](../app/jobs.py), [acceptance tests](../tests/test_acceptance.py) and [automated checks](../.github/workflows/check.yml). |
| Architecture and explanation | 15 | [Architecture, measurements and capacity](compass-architecture.pdf) and [captioned walkthrough](https://alumnx-compass-eight.vercel.app/walkthrough.mp4). The learner checks a claim, inspects current openings and chooses one skill to practise. |
| Cost and security | 10 | Inspect query and thread totals and export aggregate metrics. Test an unsupported upload, a private keyword query and a write request against a stub. The live MCP client exposes two searches. |

## Interactive report

[Benchmarks](https://alumnx-compass-eight.vercel.app/#benchmarks) uses a [public snapshot](../public/benchmarks.json). [My chats](https://alumnx-compass-eight.vercel.app/#personal) shows only activity stored in the current browser. The [architecture view](https://alumnx-compass-eight.vercel.app/#architecture) follows the three response paths and the provider fallback order.

On 29 December 2026 UTC (30 December IST), one client sent 36 sequential requests to the deployed app. Eight fact checks and six follow-ups required an expected phrase and at least one source link. The follow-ups supplied the prior topic directly. Eight unsupported questions required an unanswered status. Four searches required live results with Alumnx job URLs. All 26 scripted checks passed. These checks cover selected examples and cannot establish overall answer accuracy.

Five career questions were each asked twice. Six of those ten requests hit the shared cache, including all five repeats. They contribute to timing only. The sample intentionally overrepresents repeats. The round-trip timer includes the client network, while the app timer starts inside the handler. Neither measures sustained or concurrent throughput.

## Free-tier estimate

Six separately observed Gemma responses used 1,168 input and 282 output tokens. [Workers AI pricing](https://developers.cloudflare.com/workers-ai/platform/pricing/) assigns 9,091 and 27,273 neurons per million tokens respectively. That averages 3.05 neurons per generated reply, or about 3,277 new replies from 10,000 neurons per UTC day. Three such replies per chat would allow 1,092 complete chats. The list cost is about $0.0336 per 1,000 new replies, with $0 model fees inside the allowance.

The calculator assumes the entire daily allocation, the observed token mix and no retries. Local retrieval, job ranking and cache hits consume no generation quota. Longer answers and other applications sharing the account can lower capacity. [Groq](https://console.groq.com/docs/rate-limits) is a backup with separate model and organization limits. The calculation adds no Groq capacity. [Vercel Hobby](https://vercel.com/docs/pricing) invocations and active CPU time and the job portal’s own limits can constrain traffic first.

## Workers AI selection

On 30 December 2026 IST I sent two fictional requests to each of three Cloudflare models, once per model. One learner wanted to become an FDE while working. The other wanted a portfolio project. Each prompt supplied the relevant facts and requested a short reply with a follow-up question.

| Model | Working learner | Portfolio | Observation |
|---|---:|---:|---|
| Gemma 4 26B A4B | 1.66 s | 1.82 s | Stayed close to the supplied notes in both replies. |
| Qwen3.8-27B | 5.25 s | 3.74 s | Natural follow-up questions, with longer waits. |
| GPT-OSS-20B | 2.56 s | 1.05 s | Introduced tools and project examples outside the supplied notes. |

These client timings include network delay. Two examples can guide a demo choice but cannot establish a general model ranking. The deployed prompt uses clickable follow-ups and requests shorter replies. In a separate live check, six generated responses took 0.76 to 1.85 seconds at the generation stage. A repeat hit the warm cache. Price and refund questions stayed local.

Open the token count on a reply to see the model, elapsed time and token breakdown. A cached reply has no new provider usage. [Mocked tests](../tests/test_conversation.py) exercise quota errors, missing credentials, timeouts and invalid drafts. Content checks catch unsupported numbers and obvious forbidden claims but cannot prove that every generated sentence follows from the notes.

## Backup provider check

Both Groq models answered the same preset FDE roadmap question on 30 December 2026. Qwen3.8-27B answered in 0.49 seconds and GPT-OSS-120B in 0.52 seconds. Both drafts passed the app checks. A separate Vercel deployment with Cloudflare paused served a working learner’s question through Qwen in 354 ms of provider time. These are single observations. The [regression suite](../tests/test_conversation.py) simulates a Cloudflare timeout, two rejected drafts, unavailable cache and exhausted quotas. It checks that failed drafts with reported usage still count, that a cache hit makes no new calls and that private text stays out of the preset prompt.

## Ranking experiment

On 30 December 2026 IST, each fictional profile received 18 results from a single Alumnx résumé search. Each row below counts matches among the first four listings before and after reranking the exact same pool. Duplicates across profiles count separately. Only the job title, experience string and requirements are kept in the replay files.

* **Experience fit** requires at least one matching skill and experience inside the listed range. “Fresher” means zero years for this test. An unspecified range earns no credit.
* **Two skills** requires at least two supported matches, regardless of experience.
* **Both** requires an experience fit and two skills in the same listing. The learner can turn on this filter in Compare matches.

| Profile | Experience fit | Two skills | Both |
|---|---:|---:|---:|
| Applied AI | 2 → 4 | 4 → 4 | 2 → 4 |
| New graduate | 4 → 4 | 4 → 4 | 4 → 4 |
| Web development | 3 → 4 | 4 → 4 | 3 → 4 |
| Data platforms | 4 → 4 | 2 → 4 | 2 → 4 |
| **Development, out of 16** | **13 → 16** | **14 → 16** | **11 → 16** |
| Business analytics | 3 → 4 | 2 → 4 | 2 → 4 |
| Backend | 3 → 4 | 1 → 1 | 1 → 1 |
| ML research | 0 → 4 | 3 → 1 | 0 → 1 |
| Infrastructure | 1 → 3 | 1 → 1 | 1 → 1 |
| **Held out, out of 16** | **7 → 15** | **7 → 7** | **4 → 7** |
| **Combined, out of 32** | **20 → 31** | **21 → 23** | **15 → 23** |

The first formula put an ML role matching one of two requirements just ahead of a role matching two of five. That cost the new graduate a two-skill result. The revised coverage denominator has a floor of three. Rerun the original formula with the first command below. The last four profiles were collected after this change. Their results were used to add a user-controlled filter, without retuning the formula.

There is a trade-off. In ML research, favoring jobs open to a one-year applicant reduced the number with two overlapping skills. Several infrastructure listings shared only a single tool. In those cases the app flags limited overlap and provides the portal link. An applicant should read the full job description.

These metrics use the same skill dictionary and experience interpretation as the ranker. They demonstrate the behavior of that policy. They do not measure independent recruiter judgment, job quality, hiring probability or recall outside the 18 retrieved listings. A stronger external test would ask recruiters to grade shuffled pairs without seeing scores or source order.

## Reproduce

After the [local setup](../README.md#run-locally), these commands use saved metadata and require no MCP credentials.

```sh
python -m evaluation.benchmark --original
python -m evaluation.benchmark
python -m evaluation.benchmark --holdout
python -m evaluation.report
python -m pytest -q
```

The [benchmark](../evaluation/benchmark.py) prints each selected listing’s original position. Passing `--refresh` makes four read-only searches using synthetic summaries and replaces the selected fixture. Portal contents change, so retain the checked-in files to reproduce this table.

To refresh the snapshot, run `python -m evaluation.report --live https://alumnx-compass-eight.vercel.app`. This sends the scripted questions and read-only job searches, can use provider quota, and replaces the saved measurements. Inspect any failures or changed sample counts and regenerate the report using `python docs/architecture.py`.

For the optional browser check, use a machine with Chrome and run the following against a live, configured server. It uploads only the included fictional sample, simulates a skill, edits a profile, refreshes, checks the feedback split, exports counts and checks layout at 1440, 1024, 768 and 390 pixels.

```sh
python -m pip install playwright
python evaluation/browser.py https://alumnx-compass-eight.vercel.app
python evaluation/workspace.py https://alumnx-compass-eight.vercel.app
```

The workspace check also downloads the schedule, compares plans, searches history, verifies saved roles after a reload and checks that deleting the source conversation removes its bookmarks. The clipboard test runs inside a temporary browser context.

## Questions to try

| Input | Expected behavior |
|---|---|
| What are the fees and when does the course start? | Both prices including GST and the 18 January 2027 start, with section labels for both. |
| What does Standard cost? Does that guarantee a job? | ₹20,060 including GST. No guaranteed placement. |
| What are the fees and is there a refund? | Answer the fee question and mark the refund claim unverified. |
| When are Talent Hunt results announced? | Flag the conflicting dates and label the two sources. |
| What are the timings? after asking about mentorship | Decline to supply an unverified schedule. |
| Who founded Google? | Identify a gap in the Alumnx guide. |

The app uses a reviewed English knowledge base. It can still misroute unfamiliar wording. The dashboard covers chats on the current device. No shared operator account or centralized learner transcript store is deployed.
