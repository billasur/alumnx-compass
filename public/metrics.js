// Export counts and service quality only. Do not export free text, IDs, files or skills.
function attempts(t) {
  const g = t.generation;
  if (!g || g.status === "cached" || g.status === "cooldown") return [];
  // Chats saved before the Groq rollout only carried a single provider.
  return (
    g.attempts ?? [
      {
        ...g,
        provider: "Cloudflare",
        ...t.stages.find((s) => s.name === g.model),
      },
    ]
  );
}
function generationDetails(g) {
  if (!g) return "";
  const status = {
    cached: "Cached answer",
    cooldown: "Models paused · reviewed answer",
    fallback: "Reviewed answer",
    used: g.provider || "Cloudflare",
  };
  const heading = [g.model, status[g.status], g.ms ? Number(g.ms) + " ms" : ""]
    .filter(Boolean)
    .map(e)
    .join(" · ");
  const reason = {
    limited: "rate limit",
    unavailable: "unavailable",
    rejected: "draft rejected",
  };
  return (
    "<p>" +
    heading +
    "</p>" +
    (g.attempts || [])
      .filter((a) => a.status !== "used")
      .map(
        (a) =>
          "<small>" +
          e(a.model) +
          " · " +
          e(reason[a.status] || "skipped") +
          "</small><br>",
      )
      .join("")
  );
}
function modelPanel(ts) {
  const day = Math.floor(Date.now() / 86400000);
  const today = ts.filter((t) => Math.floor(t.at / 86400000) === day);
  const calls = today.flatMap(attempts);
  const cf = calls.filter((a) => a.provider === "Cloudflare");
  const neurons = cf.reduce(
    (sum, a) => sum + ((a.input || 0) * 9091 + (a.output || 0) * 27273) / 1e6,
    0,
  );
  const groq = calls.filter((a) => a.provider === "Groq");
  const hits = today.filter((t) => t.generation?.status === "cached").length;
  return (
    '<article><h3>Model usage today</h3><div class="service">' +
    [
      [neurons.toFixed(1), "Est. Cloudflare neurons"],
      [
        groq.filter((a) => a.model === "Qwen3.8 27B").length,
        "Groq · Qwen calls",
      ],
      [
        groq.filter((a) => a.model === "GPT-OSS 120B").length,
        "Groq · GPT-OSS calls",
      ],
      [hits, "Cached replies"],
    ]
      .map(
        ([n, label]) =>
          "<div><b>" + n + "</b><small>" + label + "</small></div>",
      )
      .join("") +
    "</div><small>Selected chats in this browser since 00:00 UTC. Account usage may be higher.</small></article>"
  );
}
function rollup(ts) {
  const calls = ts.flatMap(attempts);
  const listPrice = (provider) =>
    calls
      .filter((a) => a.provider === provider)
      .reduce((v, a) => v + (a.listUSD || 0), 0);
  const ordered = ts
    .map((t) => t.ms)
    .filter(Number.isFinite)
    .sort((a, b) => a - b);
  const quantile = (p) => ordered[Math.ceil(p * ordered.length) - 1] ?? null;
  const countBy = (values) =>
    Object.fromEntries(
      [...new Set(values)].map((k) => [
        k,
        values.filter((x) => x === k).length,
      ]),
    );
  return {
    turns: ts.length,
    categories: countBy(ts.map((t) => t.category)),
    outcomes: countBy(ts.map((t) => t.status)),
    human: countBy(ts.filter((t) => t.rating).map((t) => t.rating)),
    inferred: countBy(ts.filter((t) => !t.rating).map((t) => t.mood)),
    medianMs: quantile(0.5),
    p95Ms: quantile(0.95),
    portal: countBy(ts.filter((t) => t.source).map((t) => t.source)),
    inputTokens: total(ts, "input"),
    replyTokens: total(ts, "output"),
    generation: countBy(
      ts.filter((t) => t.generation).map((t) => t.generation.status),
    ),
    cloudflareListUSD: listPrice("Cloudflare"),
    groqListUSD: listPrice("Groq"),
    modelCalls: countBy(calls.map((a) => a.model)),
    modelCostUSD: ts.reduce((v, t) => v + (t.cost || 0), 0),
  };
}
function performancePanel(ts) {
  if (!ts.length) return "";
  const r = rollup(ts),
    live = r.portal.live || 0,
    saved = r.portal.saved || 0,
    miss = (r.outcomes.unanswered || 0) + (r.outcomes.partial || 0);
  return (
    '<article><div class="compareTop"><h3>Service quality</h3><button id="export" title="Download aggregate metrics without messages" aria-label="Export metrics">' +
    icon("Download", 17) +
    'Export</button></div><div class="service">' +
    [
      [r.medianMs + " ms", "Median response"],
      [r.p95Ms + " ms", "95th percentile"],
      [live + saved ? live + " / " + (live + saved) : "—", "Live job searches"],
      [miss, "Knowledge gaps"],
    ]
      .map(([v, l]) => "<div><b>" + e(v) + "</b><small>" + l + "</small></div>")
      .join("") +
    "</div><small>Server time across " +
    ts.length +
    " responses · " +
    saved +
    " saved searches used during outages · " +
    (r.outcomes.empty || 0) +
    " empty searches</small></article>"
  );
}
function exportMetrics(ts) {
  const url = URL.createObjectURL(
    new Blob([JSON.stringify(rollup(ts), null, 2)], {
      type: "application/json",
    }),
  );
  const a = document.createElement("a");
  a.href = url;
  a.download = "compass-metrics.json";
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
