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
  const calls = ts.flatMap(attempts);
  const cf = calls.filter((a) => a.provider === "Cloudflare");
  const neurons = cf.reduce(
    (sum, a) => sum + ((a.input || 0) * 9091 + (a.output || 0) * 27273) / 1e6,
    0,
  );
  const groq = calls.filter((a) => a.provider === "Groq");
  const hits = ts.filter((t) => t.generation?.status === "cached").length;
  return (
    '<article><h3>Model usage</h3><div class="service">' +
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
    "</div><small>Selected chats · " +
    today.flatMap(attempts).length +
    " calls since 00:00 UTC in this browser. Account usage may be higher.</small></article>"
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
    medianMs: ordered.length
      ? (ordered[Math.floor((ordered.length - 1) / 2)] +
          ordered[Math.floor(ordered.length / 2)]) /
        2
      : null,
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
  const timed = ts.filter((t) => Number.isFinite(t.ms)).length;
  const r = rollup(ts),
    live = r.portal.live || 0,
    saved = r.portal.saved || 0,
    miss = (r.outcomes.unanswered || 0) + (r.outcomes.partial || 0);
  return (
    '<article><div class="compareTop"><h3>Service quality</h3><button id="export" title="Download aggregate metrics without messages" aria-label="Export metrics">' +
    icon("Download", 17) +
    'Export</button></div><div class="service">' +
    [
      [r.medianMs == null ? "—" : r.medianMs + " ms", "Median response"],
      [r.p95Ms == null ? "—" : r.p95Ms + " ms", "P95 response"],
      [live + saved ? live + " / " + (live + saved) : "—", "Live job searches"],
      [miss, "Knowledge gaps"],
    ]
      .map(([v, l]) => "<div><b>" + e(v) + "</b><small>" + l + "</small></div>")
      .join("") +
    "</div><small>Server time across " +
    timed +
    (timed === 1 ? " timed reply · " : " timed replies · ") +
    saved +
    " saved searches used during outages · " +
    (r.outcomes.empty || 0) +
    " empty searches" +
    (timed < 20 ? " · Small sample for P95" : "") +
    "</small></article>"
  );
}
function replyTimeline(ts) {
  const recent = ts
    .filter((t) => Number.isFinite(t.ms))
    .sort((a, b) => a.at - b.at)
    .slice(-24);
  if (!recent.length) return "";
  const peak = Math.max(1, ...recent.map((t) => t.ms));
  const price = ts.reduce((v, t) => v + (t.generation?.listUSD || 0), 0);
  return `<article class="timeline"><div class="cardHead"><h3>Response history</h3><small>Last ${recent.length} · server time</small></div>
 <div class="traceBars">${recent.map((t, i) => `<button data-at="${i}" title="${e(time(t.at))} · ${format(t.ms)} ms" aria-label="Reply ${i + 1}, ${format(t.ms)} milliseconds"><i style="height:${Math.max(3, (t.ms / peak) * 100)}%"></i></button>`).join("")}</div>
 <div class="readTime" aria-live="polite"></div><small>Estimated list cost before allowances · $${price.toFixed(6)} across selected chats</small></article>`;
}
function bindTimeline(ts) {
  const node = $(".traceBars");
  if (!node) return;
  const recent = ts
    .filter((t) => Number.isFinite(t.ms))
    .sort((a, b) => a.at - b.at)
    .slice(-24);
  function preview(button) {
    node
      .querySelector("[aria-pressed=true]")
      ?.setAttribute("aria-pressed", "false");
    button.setAttribute("aria-pressed", "true");
    const t = recent[Number(button.dataset.at)];
    $(".readTime").textContent = [
      day(t.at),
      time(t.at),
      t.category,
      format(t.ms) + " ms",
      format(tokens([t])) + " tokens",
    ].join(" · ");
  }
  for (const b of node.children) {
    b.onfocus = b.onclick = b.onmouseenter = () => preview(b);
  }
  preview(node.lastElementChild);
  node.scrollLeft = node.scrollWidth;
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
