# Evidence from the implementation

Test window, 29 December UTC / 30 December IST. This file records observed behavior.

| Check | Observed |
|---|---|
| Compare plans | ₹20,060 and ₹25,000 including GST. The difference is ₹4,940. |
| Placement promise | The answer declines to guarantee a job. |
| Refund policy | The answer identifies a knowledge gap and points to support. |
| Session continuity | An explicit rating and messages survived a browser refresh. |
| Live portal | Both read-only tools returned jobs. The first fictional profile search retrieved 18 rows. |
| First match in that run | DataBeat AI Automation Engineer. Four listed skills were supported, LangGraph was absent from the résumé, and two years fell inside the 0 to 3 range. The week 2 action opened a grounded answer. The [original listing](https://alumnx.com/jobs/7896e8d9) can change or expire. |
| Analytics | One human rating and four inferred ratings in a five-turn session, with a separate unanswered list. |
| Layout | Checked chat at 1440, 1024, 768 and 390 pixels. The mobile sidebar collapses into the menu. |
| Failure behavior | The test forces a portal error and verifies dated results, then checks the invalid-file and cross-origin guards. |

## What changed during testing

An early build counted a 128-token padded sequence for every assembled answer. Disabling padding and truncation for the output meter fixed this. The suite tests both a two-token sentence and a 175-token input. A separate test prevents generic API experience from receiving credit for LLM APIs. Deployment testing also exposed that a serverless function cannot assume the local static directory exists.

These are regression checks on known questions. They establish neither general accuracy on unseen questions nor an independent judgment of hiring relevance. The most useful next evaluation is blind comparison of the top four results with recruiter labels from several experience bands.
