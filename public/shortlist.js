// A saved job belongs to the chat it came from. No second copy of the résumé.
const stagesForRole = ["Saved", "Applied", "Interviewing", "Offer", "Closed"];
let filterStage = "All",
  toastTimer;
function notifyUser(message) {
  const el = $("#notice");
  el.textContent = message;
  el.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => (el.hidden = true), 3200);
}
function savedJobs() {
  return chats
    .flatMap((c) =>
      c.turns.flatMap((t) =>
        t.jobs.filter((j) => j.savedAt).map((j) => ({ j, c, t })),
      ),
    )
    .sort((a, b) => b.j.savedAt - a.j.savedAt);
}
function bookmarkLabel(job, saved) {
  return (saved ? "Remove from saved jobs" : "Save job") + " · " + job.title;
}
function saveButton(j) {
  const saved = savedJobs().some((entry) => entry.j.url === j.url);
  return btn(
    "bookmark",
    bookmarkLabel(j, saved),
    icon(saved ? "BookmarkCheck" : "Bookmark", 19),
    'class="bookmark" aria-pressed="' + saved + '" data-url="' + e(j.url) + '"',
  );
}
function toggleJob(button) {
  const url = button.dataset.url;
  const saved = savedJobs().find((x) => x.j.url === url);
  if (saved) {
    delete saved.j.savedAt;
    delete saved.j.stage;
    notifyUser("Removed from saved jobs");
  } else {
    const index = Number(button.closest("[data-turn]").dataset.turn);
    const job = active.turns[index].jobs.find((j) => j.url === url);
    job.savedAt = Date.now();
    job.stage = "Saved";
    notifyUser("Job saved");
  }
  save();
  if (view === "saved") {
    render(false);
    return;
  }
  document.querySelectorAll(".bookmark").forEach((b) => {
    if (b.dataset.url !== url) return;
    const job = active.turns[
      Number(b.closest("[data-turn]").dataset.turn)
    ].jobs.find((j) => j.url === url);
    // Keep keyboard focus on the original control as its state changes.
    b.setAttribute("aria-pressed", String(!saved));
    b.title = bookmarkLabel(job, !saved);
    b.setAttribute("aria-label", b.title);
    b.innerHTML = icon(saved ? "Bookmark" : "BookmarkCheck", 19);
    if (!saved && b === button) b.firstElementChild.classList.add("marked");
  });
  countSaved();
}
function countSaved() {
  const n = savedJobs().length;
  $("#savedCount").hidden = !n;
  $("#savedCount").textContent = n;
}
function gapSummary(entries) {
  const matches = entries.filter(({ t }) => t.matchProfile || t.profile);
  if (!matches.length) return "";
  const gaps = new Map();
  for (const { j } of matches)
    for (const skill of new Set(j.gaps)) {
      const key = skill.toLowerCase();
      const item = gaps.get(key) || { name: skill, n: 0 };
      item.n++;
      if (j.bridge?.skill.toLowerCase() === key) item.week = j.bridge.week;
      gaps.set(key, item);
    }
  const ranked = [...gaps.values()]
    .sort((a, b) => b.n - a.n || Number(!!b.week) - Number(!!a.week))
    .slice(0, 5);
  if (!ranked.length) return "";
  return (
    '<article class="gaps"><h3>Skills to review</h3><small>Listed in your saved jobs but missing from the résumé used for each match.</small>' +
    ranked
      .map(
        ({ n, name, week }) =>
          '<div class="gapRow"><strong>' +
          e(name) +
          '</strong><span class="meterLine"><i style="width:' +
          (n / matches.length) * 100 +
          '%"></i></span><small>' +
          n +
          " / " +
          matches.length +
          "</small>" +
          (week
            ? btn(
                "study",
                "Study " + name + " in week " + week,
                icon("BookOpen", 15) + "Week " + week,
                'class="bridge" data-q="What is taught in week ' + week + '?"',
              )
            : "") +
          "</div>",
      )
      .join("") +
    "</article>"
  );
}
function shortlist() {
  const entries = savedJobs(),
    container = $("#saved");
  if (!entries.length) {
    container.innerHTML =
      '<div class="empty">' +
      icon("Bookmark", 35) +
      "<h1>Saved jobs</h1><p>Use the bookmark on a job to keep it here.</p>" +
      btn(
        "searchJobs",
        "Find jobs",
        "Find jobs " + icon("ArrowRight", 17),
        'class="primary"',
      ) +
      "</div>";
    return;
  }
  if (!entries.some(({ j }) => j.stage === filterStage)) filterStage = "All";
  const group = entries.filter(
    ({ j }) => filterStage === "All" || filterStage === j.stage,
  );
  const options = (list, value) =>
    list
      .map(
        (stage) =>
          "<option " +
          (stage === value ? "selected" : "") +
          ">" +
          stage +
          "</option>",
      )
      .join("");
  container.innerHTML =
    '<section class="panel savedPanel"><div class="dashhead"><h1>Saved jobs</h1>' +
    btn(
      "copyList",
      "Copy checklist",
      icon("Copy", 17) + "Copy checklist",
      'class="mutedBtn"',
    ) +
    "</div>" +
    '<div class="savedGrid"><div><div class="savedTools"><strong>' +
    group.length +
    " " +
    (group.length === 1 ? "role" : "roles") +
    '</strong><select id="stageFilter" aria-label="Filter by application stage">' +
    options(["All", ...stagesForRole], filterStage) +
    "</select></div>" +
    btn(
      "jumpInsights",
      "Skills and progress",
      icon("ChartNoAxesCombined", 17) + "Skills and progress",
      'class="jumpInsights"',
    ) +
    group
      .map(
        ({ j, t, c }, idx) =>
          '<article class="savedRole">' +
          jobCard(j, !!(t.matchProfile || t.profile), true) +
          '<div class="roleTools"><select aria-label="Application stage for ' +
          e(j.title) +
          '" data-stage="' +
          idx +
          '">' +
          options(stagesForRole, j.stage) +
          "</select>" +
          btn(
            "source",
            "Open original chat",
            "Open chat" + icon("ArrowUpRight", 16),
            'data-id="' + c.id + '" data-turn="' + c.turns.indexOf(t) + '"',
          ) +
          "</div></article>",
      )
      .join("") +
    "</div>" +
    '<div id="savedInsights">' +
    gapSummary(group) +
    '<article class="savedHelp"><h3>Application tracker</h3>' +
    bars(
      group.map(({ j }) => j.stage),
      stagesForRole.filter((s) => group.some(({ j }) => j.stage === s)),
    ) +
    "<small>For your records only. Apply through the original listing.</small></article></div></div></section>";
  $(".jumpInsights").onclick = () =>
    $("#savedInsights").scrollIntoView({ block: "start" });
  $("#stageFilter").onchange = (ev) => {
    filterStage = ev.target.value;
    shortlist();
  };
  container.querySelectorAll("[data-stage]").forEach(
    (s) =>
      (s.onchange = () => {
        group[s.dataset.stage].j.stage = s.value;
        save();
        shortlist();
        notifyUser("Application stage saved");
      }),
  );
  container.querySelector("[data-do=copyList]").onclick = async () => {
    const checklist = group
      .map(
        ({ j, t }) =>
          j.stage +
          " · " +
          j.title +
          " — " +
          j.company +
          "\n" +
          j.url +
          ((t.profile || t.matchProfile) && j.gaps.length
            ? "\nSkills to review: " + j.gaps.join(", ")
            : ""),
      )
      .join("\n\n");
    try {
      await navigator.clipboard.writeText(checklist);
      notifyUser("Checklist copied");
    } catch {
      dialog(
        "Copy checklist",
        '<textarea class="checklist" readonly>' + e(checklist) + "</textarea>",
      );
      $(".checklist").select();
    }
  };
}
