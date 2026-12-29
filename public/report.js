// The in-app report and downloadable PDF use the same measurements and charts.
const num = (n) => n.toLocaleString("en-US", { maximumFractionDigits: 1 });
const pct = (v, n) => num((100 * v) / n) + "%";
const sum = (values) => values.reduce((a, b) => a + b, 0);
const median = (values) => {
  const a = [...values].sort((x, y) => x - y),
    m = Math.floor(a.length / 2);
  return (a[m] + a[a.length - 1 - m]) / 2;
};
const note = (text) => `<p class="note">${text}</p>`;
const pick = (id, label, options, active) =>
  `<select id="${id}" aria-label="${label}">${options.map(([v, t]) => `<option value="${v}" ${v === active ? "selected" : ""}>${t}</option>`).join("")}</select>`;
const row = (name, value, total, bar = "blue") =>
  `<div class="measure"><div><span>${name}</span><b>${value} / ${total} <em>${pct(value, total)}</em></b></div><div class="track"><i class="${bar}" style="width:${(100 * value) / total}%"></i></div></div>`;
function ranking(d, split = "all", metric = 2, print = false) {
  const people = d.profiles.filter((p) => split === "all" || p.group === split);
  const n = people.length * 4,
    a = sum(people.map((p) => p.before[metric])),
    b = sum(people.map((p) => p.after[metric])),
    delta = ((b - a) * 100) / n;
  const held = people.filter((p) => p.group === "holdout");
  const rule = [
    "Experience in range and at least one listed skill",
    "At least two listed skills in common",
    "Experience in range and at least two listed skills",
  ][metric];
  const cohort = pick(
    "cohort",
    "Benchmark cohort",
    [
      ["all", "All profiles"],
      ["holdout", "Held out"],
      ["development", "Development"],
    ],
    split,
  );
  return `<section class="rankPair">
 <article class="lift"><div class="cardHead"><h3>Job match quality</h3>${print ? "" : cohort}</div>
 <div class="bigStat">${delta > 0 ? "+" : ""}${num(delta)}<span> percentage points</span></div>
 <p>${rule} among the first four results.</p>
 ${row("Portal order", a, n, "baseline")}${row("Compass", b, n)}
 ${note(`${num(sum(people.map((p) => p.pool)))} job results across ${people.length} fictional profiles. The same listings were ranked twice. The check measures fit against listed requirements. We have no hiring data.`)}
 </article>
 <article class="profileChart"><div class="cardHead"><h3>Matches by profile</h3>${
   print
     ? ""
     : pick(
         "criterion",
         "Match criterion",
         [
           [2, "Both checks"],
           [0, "Experience fit"],
           [1, "Two skills"],
         ],
         metric,
       )
 }</div>
 <div class="legend"><span>Portal</span><span>Compass</span><small>Out of 4</small></div>
 ${people.map((p) => `<div class="profileRow"><span>${p.name}</span><div class="duo">${["before", "after"].map((k) => `<i style="width:${p[k][metric] * 25}%"></i>`).join("")}</div><b>${p.before[metric]} <span>→</span> ${p.after[metric]}</b></div>`).join("")}
 ${held.length ? note(`Held-out profiles · ${sum(held.map((p) => p.before[metric]))} → ${sum(held.map((p) => p.after[metric]))} of ${held.length * 4} matches.`) : note("The ranking formula was tuned on these four profiles.")}
 </article></section>`;
}
const group = (d, name) => d.checks.filter((c) => c.group === name);
function quality(d) {
  const tests = [
    ["Facts", "Fact checks"],
    ["Unsupported", "Correct refusals"],
    ["Follow-ups", "Follow-up context"],
    ["Job search", "Live job links"],
  ];
  const cases = tests.flatMap(([k]) => group(d, k));
  return `<article class="quality"><h3>Answer checks</h3><div class="scoreBlock"><strong>${cases.filter((c) => c.passed).length} / ${cases.length}</strong><p>scripted checks passed</p></div>
 ${tests
   .map(([k, label]) => {
     const rows = group(d, k);
     return row(label, rows.filter((c) => c.passed).length, rows.length);
   })
   .join("")}
 ${note("We checked expected phrases, source links, refusals and job URLs. Ten more requests tested speed and cache use. They do not count toward this score.")}</article>`;
}
function latency(d, field = "elapsed", print = false) {
  const routes = [
    [
      "Guide",
      d.checks.filter((c) =>
        ["Facts", "Unsupported", "Follow-ups"].includes(c.group),
      ),
    ],
    ["Cache", d.checks.filter((c) => c.route === "cached")],
    ["Generated", d.checks.filter((c) => c.route === "used")],
    ["Live jobs", group(d, "Job search")],
  ].filter(([, a]) => a.length);
  const peak =
    Math.ceil(Math.max(...d.checks.map((c) => c[field])) / 500) * 500;
  return `<article class="speed"><div class="cardHead"><h3>Response time</h3>${
    print
      ? ""
      : pick(
          "timing",
          "Latency measurement",
          [
            ["elapsed", "Round trip"],
            ["server", "Server only"],
          ],
          field,
        )
  }</div>
 <p><span class="medianKey">Median</span> and <span class="sampleKey">individual requests</span> · milliseconds</p>
 <div class="timings">${routes
   .map(([name, rows]) => {
     const samples = rows.map((c) => c[field]),
       mid = median(samples);
     return `<div class="timeRow"><span>${name}<small>n = ${samples.length}</small></span><div class="plotLine"><i style="width:${(mid / peak) * 100}%"></i>${samples.map((v) => `<b style="left:${(v / peak) * 100}%" title="${v} ms"></b>`).join("")}</div><strong>${num(mid)}</strong></div>`;
   })
   .join(
     "",
   )}<div class="timeAxis"><span>0</span><span>${num(peak / 2)}</span><span>${num(peak)}</span></div></div>
 ${note(`${d.checks.length} sequential requests to the deployed app. ${field === "elapsed" ? "Round trip includes the network." : "Server time excludes the network."} This sample cannot establish peak throughput.`)}</article>`;
}
function cacheCheck(d) {
  const pairs = d.checks.filter((c) => ["Career", "Repeat"].includes(c.group));
  const hits = pairs.filter((c) => c.route === "cached").length;
  const repeats = pairs.filter((c) => c.group === "Repeat");
  return `<article class="reuse"><h3>Cache use on career questions</h3>
 ${row("Answered from cache", hits, pairs.length)}
 ${note(`We asked five questions twice. The cache served ${repeats.filter((c) => c.route === "cached").length} of the five repeats and ${hits - repeats.filter((c) => c.route === "cached").length} of the first requests. Each hit used zero new provider tokens. This test deliberately repeats questions, so the hit rate may differ in daily use.`)}</article>`;
}
function audit(d) {
  return `<details class="audit"><summary>Inspect all ${d.checks.length} benchmark requests</summary>
 <div class="auditRows">${d.checks.map((c) => `<div><span>${e(c.question)}<small>${e(c.group)}${c.topic ? " · " + e(c.topic) : ""}${c.expected ? " · Expected “" + e(c.expected) + "”" : c.group === "Unsupported" ? " · Expected refusal" : ""}</small></span><b>${["Career", "Repeat"].includes(c.group) ? e(c.route) : c.passed ? "Pass" : "Miss"}</b><span>${num(c.elapsed)} ms</span></div>`).join("")}</div>
 <a href="/benchmarks.json" download>Download benchmark data ${icon("Download", 16)}</a></details>`;
}
function economics(d) {
  const mean = (i) => sum(d.gemma.map((t) => t[i])) / d.gemma.length;
  const unit = (mean(0) * d.inputRate + mean(1) * d.outputRate) / 1e6;
  const replies = Math.floor(d.neuronLimit / unit);
  const usd = (mean(0) * 0.1 + mean(1) * 0.3) / 1e6;
  return { unit, replies, usd, input: mean(0), output: mean(1) };
}
function curve(replies, turns) {
  const point = (x) => [24 + (x - 1) * 38, 155 - 128 / x];
  const pts = Array.from({ length: 10 }, (_, i) => point(i + 1));
  const path = pts.map(([x, y]) => x + "," + y).join(" ");
  const [x, y] = point(turns);
  return `<svg viewBox="0 0 394 190" class="curve" role="img" aria-label="Daily chats decrease as generated replies per chat increase. ${turns} replies allow about ${Math.floor(replies / turns)} chats.">
 <defs><linearGradient id="area" x1="0" x2="0" y1="0" y2="1"><stop stop-color="currentColor" stop-opacity=".3"/><stop offset="1" stop-color="currentColor" stop-opacity=".015"/></linearGradient></defs>
 ${[27, 91, 155].map((v) => `<path d="M24 ${v} H366" stroke="var(--line)" />`).join("")}
 <polygon points="24,155 ${path} 366,155" fill="url(#area)"/><polyline points="${path}" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linejoin="round"/>
 ${pts.map(([a, b], i) => `<circle cx="${a}" cy="${b}" r="3" fill="currentColor"/><text x="${a}" y="175" text-anchor="middle">${i + 1}</text>`).join("")}
 <path d="M${x} ${y} V155" stroke="var(--warm)" stroke-dasharray="3 4"/><circle cx="${x}" cy="${y}" r="5.5" fill="var(--warm)" stroke="var(--paper)" stroke-width="2"/>
 <text x="24" y="14">${num(replies)} chats</text><text x="366" y="121" text-anchor="end">${num(Math.floor(replies / 10))}</text></svg>`;
}
function capacity(d, turns = 3, print = false) {
  const { unit, replies, usd, input, output } = economics(d);
  return `<section class="costGrid"><article class="calculator"><h3>Daily chat capacity</h3>
 <div class="bigStat" aria-live="polite">${num(Math.floor(replies / turns))}<span> chats / day</span></div>
 <p>At ${turns} new Gemma ${turns === 1 ? "reply" : "replies"} per chat</p>
 ${curve(replies, turns)}
 <label for="turns">Generated replies per chat <b>${turns}</b></label>
 ${print ? "" : `<input id="turns" type="range" min="1" max="10" step="1" value="${turns}">`}
 ${note("Model allowance only. Cached and local answers use no neurons. Hosting limits, traffic bursts and longer answers can reduce capacity.")}</article>
 <article class="economy"><h3>Gemma inference cost</h3>
 <div class="bigStat">$0<span> estimated model fees</span></div>
 <p>Within the provider allowances</p>
 <div class="costSplit"><div><strong>List cost per 1,000 new replies</strong><b>$${(usd * 1000).toFixed(4)}</b></div>
 <div class="splitTrack"><i style="width:${((input * 0.1) / (input * 0.1 + output * 0.3)) * 100}%"></i></div>
 <div><span>Input $${((input * 0.1) / 1000).toFixed(4)}</span><span>Output $${((output * 0.3) / 1000).toFixed(4)}</span></div></div>
 <dl>${[
   ["Cloudflare daily allowance", num(d.neuronLimit) + " neurons"],
   ["Average Gemma reply", unit.toFixed(2) + " neurons"],
   ["Generated replies / day", "≈ " + num(replies)],
   ["Groq backup", "100 calls / model / day"],
 ]
   .map(([a, b]) => `<div><dt>${a}</dt><dd>${b}</dd></div>`)
   .join("")}</dl>
 ${note(`Based on ${d.gemma.length} uncached calls averaging ${num(input)} input and ${num(output)} output tokens. Groq limits are separate and can vary by account.`)}
 </article></section>`;
}

const line = (name, title, body) =>
  `<div class="flowNode"><i>${icon(name, 21)}</i><div><h3>${title}</h3><p>${body}</p></div></div>`;
const fork = (reverse = false) =>
  `<svg viewBox="0 0 900 38" preserveAspectRatio="none" aria-hidden="true" class="fork ${reverse ? "merge" : ""}"><path d="M450 0V19 M150 38V25Q150 19 156 19H744Q750 19 750 25V38 M450 19V38" fill="none" stroke="currentColor" stroke-width="1.7"/>${[150, 450, 750].map((x) => `<circle cx="${x}" cy="19" r="3" fill="currentColor"/>`).join("")}</svg>`;
function flow() {
  return `<article class="flow"><div class="flowTop">
 ${line("MessageCircle", "Learner’s browser", "Send a question or résumé. Keep history, bookmarks and ratings on this device.")}
 <div class="down">↓</div>
 ${line("Route", "FastAPI · MiniLM router", "Validate input, resolve the topic and estimate sentiment. Choose one read-only route.")}</div>
 ${fork()}
 <div class="lanes">
 <section>${line("BookOpen", "Program facts", "Search 61 reviewed answers with rules and semantic similarity.")}
 <div class="down">↓</div>${line("ShieldCheck", "Grounding", "Keep prices and policies fixed. Cite the guide or flag missing information.")}</section>
 <section>${line("Sparkles", "Career guidance", "Turn a supported request into a preset question and public guide excerpts.")}
 <div class="down">↓</div>${line("Activity", "Cache & models", "Check the six-hour cache, then try Gemma 4. Validate each draft before display.")}</section>
 <section>${line("FileText", "Résumé or keyword", "Extract supported skills, degree and experience. Discard the document.")}
 <div class="down">↓</div>${line("BriefcaseBusiness", "Alumnx Jobs MCP", "Search by profile or keyword. Rank by skills and experience. Preserve the job links.")}</section></div>
 ${fork(true)}
 <div class="flowTop">${line("ChartNoAxesCombined", "Reply & measure", "Display sources and next steps. Record stage tokens, latency and feedback in the browser.")}</div></article>`;
}
function fallback() {
  return `<article class="fallback"><h3>When a model is unavailable</h3><div class="pathway">
 ${[
   ["Vercel", "Validated cache"],
   ["Cloudflare", "Gemma 4 26B"],
   ["Groq", "Qwen3.8 27B"],
   ["Groq", "GPT-OSS 120B"],
   ["Local", "Reviewed answer"],
 ]
   .map(
     ([provider, name]) =>
       `<div><small>${provider}</small><strong>${name}</strong></div>`,
   )
   .join("<span>→</span>")}</div>
 ${note("On a timeout, quota error or rejected draft, try the next route. Provider timeouts are 4.5 s, 2.5 s and 2.5 s. Back off after service errors.")}</article>`;
}
function boundaries() {
  return `<div class="privacyPair"><section><h3>${icon("ShieldCheck", 19)} Data boundaries</h3><p>No raw chat or résumé goes to Cloudflare or Groq. Only preset questions and reviewed excerpts leave the router for generation.</p></section>
 <section><h3>${icon("BriefcaseBusiness", 19)} Read-only jobs</h3><p>Alumnx receives a search term or a structured profile. Compass cannot post jobs or apply for you. Outages show dated saved listings. Empty live searches stay empty.</p></section></div>`;
}
const howFree =
  () => `<article class="economy freeNotes"><h3>How the free tier works</h3><div class="explainGrid">
 <section><b>Local answers</b><p>MiniLM runs on the server. Fees, dates, policies and job ranking use no paid model calls.</p></section>
 <section><b>Six-hour cache</b><p>Reuse validated answers across Vercel instances. Cache hits use no provider tokens.</p></section>
 <section><b>Quota limits</b><p>Cloudflare resets at 00:00 UTC. When Groq is also unavailable, the reviewed guide still works.</p></section></div>
 ${note("Vercel Hobby includes 1 million function invocations and 4 active CPU hours per month, shared across projects. Hosting and portal limits apply independently.")}</article>`;
const refs = () => `<div class="references">
 <a href="https://developers.cloudflare.com/workers-ai/platform/pricing/" target="_blank" rel="noopener">Cloudflare pricing ↗</a>
 <a href="https://console.groq.com/docs/rate-limits" target="_blank" rel="noopener">Groq limits ↗</a>
 <a href="https://vercel.com/docs/pricing" target="_blank" rel="noopener">Vercel allowances ↗</a>
 <a href="https://github.com/billasur/alumnx-compass/blob/main/docs/evaluation.md" target="_blank" rel="noopener">Methodology ↗</a></div>`;
const stamp = (d) =>
  new Date(d.date + "T12:00:00Z").toLocaleDateString("en-GB", {
    day: "numeric",
    month: "short",
    year: "numeric",
    timeZone: "UTC",
  });
function chapter(title, sub) {
  return `<div class="chapter"><h2>${title}</h2><small>${sub}</small></div>`;
}
let data;
async function read() {
  if (!data) {
    const r = await fetch("/benchmarks.json");
    if (!r.ok) throw Error("Benchmark snapshot unavailable");
    data = await r.json();
  }
  return data;
}
export async function show(el, section) {
  const d = await read();
  if (!el.isConnected) return;
  if (section === "architecture") {
    el.innerHTML =
      chapter("How Compass answers", "Agent architecture & data flow") +
      flow() +
      fallback() +
      boundaries() +
      refs();
    return;
  }
  el.innerHTML =
    chapter("Ranking impact", `Replay · 8 profiles · 144 job results`) +
    ranking(d) +
    chapter("Technical benchmarks", `Production snapshot · ${stamp(d)} UTC`) +
    `<section class="benchPair">${quality(d)}${latency(d)}</section>` +
    audit(d) +
    chapter("Cost & capacity", "Free plan · estimate") +
    capacity(d) +
    cacheCheck(d) +
    howFree() +
    refs();
  el.onchange = (ev) => {
    if (["criterion", "cohort"].includes(ev.target.id)) {
      const id = ev.target.id;
      el.querySelector(".rankPair").outerHTML = ranking(
        d,
        $("#cohort").value,
        Number($("#criterion").value),
      );
      document.getElementById(id).focus({ preventScroll: true });
    }
    if (ev.target.id === "timing") {
      el.querySelector(".speed").outerHTML = latency(d, ev.target.value);
      $("#timing").focus({ preventScroll: true });
    }
  };
  el.oninput = (ev) => {
    if (ev.target.id !== "turns") return;
    const t = Number(ev.target.value),
      replies = economics(d).replies,
      card = el.querySelector(".calculator");
    card.querySelector(".bigStat").innerHTML =
      num(Math.floor(replies / t)) + "<span> chats / day</span>";
    card.querySelector("p").textContent =
      "At " + t + " new Gemma " + (t === 1 ? "reply" : "replies") + " per chat";
    card.querySelector("label b").textContent = t;
    card.querySelector(".curve").outerHTML = curve(replies, t);
  };
}
export async function printReport() {
  const d = await read(),
    stats = economics(d);
  const page = (i, title, sub, body) => `<section class="sheet">
 <div class="reportCover"><div><img src="/mark.svg" width="30" height="30" alt="">Alumnx Compass</div><h1>${title}</h1><p>${sub}</p></div>
 <div class="sheetBody">${body}</div><footer>Alumnx Compass · AI FDE Talent Hunt <a href="https://alumnx-compass-eight.vercel.app/#benchmarks">Open interactive report ↗</a><span>0${i} / 03</span></footer></section>`;
  return (
    page(
      1,
      "Agent architecture",
      "From a learner’s question to a cited answer or a ranked shortlist.",
      flow() + fallback() + boundaries(),
    ) +
    page(
      2,
      "Impact & quality",
      `${stamp(d)} UTC · Saved job results and a separate run against the deployed app.`,
      ranking(d, "all", 2, true) +
        chapter(
          "Technical benchmarks",
          "36 requests · sequential, one client",
        ) +
        `<section class="benchPair">${quality(d)}${latency(d, "elapsed", true)}</section>
 <div class="footnote"><b>Reading the results</b><p>Each profile has 18 job listings. We score the first four in each ordering. We tested four held-out profiles after fixing the ranking formula. ML research gained one match on both checks, while the number meeting the skills check alone fell from three to one.</p></div>` +
        refs(),
    ) +
    page(
      3,
      "Cost & capacity",
      "Free-tier estimates based on measured token usage. Actual traffic limits depend on hosting and usage.",
      capacity(d, 3, true) +
        howFree() +
        `<article class="math"><h3>Reproduce the estimate</h3><p>Average tokens per new reply × neurons per token</p>
 <div class="mathLine"><b>${num(stats.input)} input</b> × 0.009091 <span>+</span> <b>${num(stats.output)} output</b> × 0.027273 <span>≈</span> <b>${stats.unit.toFixed(2)} neurons</b></div>
 ${note("Divide 10,000 by the unrounded average, then divide by generated replies per chat. This assumes Compass has the full Cloudflare allowance. It excludes retries, unrelated account traffic and Groq capacity.")}
 <p>Gemma list rates are $0.10 per million input tokens and $0.30 per million output tokens. Groq is a backup. Its account limits apply separately.</p></article>` +
        refs(),
    )
  );
}
