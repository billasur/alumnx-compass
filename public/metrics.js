// Export counts and service quality only. Do not export free text, IDs, files or skills.
function rollup(ts) {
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
    cloudflareListUSD: ts.reduce((v, t) => v + (t.generation?.listUSD || 0), 0),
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
