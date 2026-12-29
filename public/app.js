const $ = (s) => document.querySelector(s),
  escapeHTML = (s) =>
    String(s ?? "").replace(
      /[&<>"']/g,
      (x) =>
        ({
          "&": "&amp;",
          "<": "&lt;",
          ">": "&gt;",
          '"': "&quot;",
          "'": "&#39;",
        })[x],
    );
const e = escapeHTML,
  storeKey = "compass.v1",
  ratings = ["Happy", "Neutral", "Not happy"];
function icon(name, size = 20) {
  const paths = window.icons[name]
    .map(
      ([tag, attrs]) =>
        "<" +
        tag +
        " " +
        Object.entries(attrs)
          .map(([k, v]) => k + '="' + v + '"')
          .join(" ") +
        "/>",
    )
    .join("");
  return (
    '<svg aria-hidden="true" width="' +
    size +
    '" height="' +
    size +
    '" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">' +
    paths +
    "</svg>"
  );
}
document
  .querySelectorAll("[data-icon]")
  .forEach((x) => (x.innerHTML = icon(x.dataset.icon)));
function btn(action, label, inside, extra = "") {
  return (
    '<button data-do="' +
    action +
    '" title="' +
    e(label) +
    '" aria-label="' +
    e(label) +
    '" ' +
    extra +
    ">" +
    inside +
    "</button>"
  );
}
const link = (url, label) =>
  '<a target="_blank" rel="noopener noreferrer" href="' +
  e(url) +
  '">' +
  e(label) +
  icon("ArrowUpRight", 15) +
  "</a>";
const fresh = () => ({
  id: crypto.randomUUID(),
  turns: [],
  created: Date.now(),
});
let chats = JSON.parse(localStorage.getItem(storeKey) || "[]"),
  active =
    chats.find((c) => c.id === localStorage.getItem("current")) ||
    chats[0] ||
    fresh(),
  busy = false,
  view = "chats",
  scope = "all",
  pending = null;
if (!chats.length) chats = [active];
const time = (stamp) =>
  new Date(stamp).toLocaleTimeString("en-US", {
    hour: "numeric",
    minute: "2-digit",
  });
const title = (c) => c.turns[0]?.q || "New conversation";
const day = (t) =>
  new Date().toDateString() === new Date(t).toDateString()
    ? "Today"
    : new Date(t).toLocaleDateString("en-GB", {
        day: "numeric",
        month: "short",
        year: "numeric",
      });
const total = (turns, field) =>
  turns.flatMap((t) => t.stages).reduce((a, s) => a + s[field], 0);
const tokens = (turns) => total(turns, "input") + total(turns, "output");
const format = (n) => n.toLocaleString("en");
const userProfile = () => active.turns.findLast((t) => t.profile)?.profile;
function save() {
  try {
    localStorage.setItem(storeKey, JSON.stringify(chats));
    localStorage.setItem("current", active.id);
  } catch {
    dialog(
      "Storage full",
      "Delete an older conversation to keep saving on this device.",
    );
  }
}
function theme(mode) {
  document.documentElement.dataset.theme = mode;
  $("#theme").innerHTML = icon(mode === "dark" ? "Sun" : "Moon", 19);
}
theme(document.documentElement.dataset.theme);
function motionControl() {
  syncMotion();
  const b = $("#motion"),
    still = root.classList.contains("still");
  b.hidden = reduced.matches || Boolean(navigator.connection?.saveData);
  b.title = still ? "Play animations" : "Pause animations";
  b.setAttribute("aria-label", b.title);
  b.innerHTML = icon(still ? "Play" : "Pause", 17);
}
motionControl();
reduced.addEventListener("change", motionControl);
navigator.connection?.addEventListener("change", motionControl);
function visibility() {
  root.classList.toggle("asleep", document.hidden);
}
visibility();
document.addEventListener("visibilitychange", visibility);
function showHistory(open) {
  $("#side").hidden = !open;
  document.body.classList.toggle("menu", open);
  $('header [data-do="menu"]').setAttribute("aria-expanded", String(open));
  $("#shade").hidden = !open;
  if (open) $("#filter").focus();
}
function historyList() {
  const filter = $("#filter").value.toLowerCase();
  $("#history").innerHTML =
    chats
      .filter((c) => c.turns.length)
      .filter(
        (c) =>
          !filter ||
          c.turns.some((t) =>
            (t.q + " " + t.answer).toLowerCase().includes(filter),
          ),
      )
      .map((c) => {
        const last = c.turns.at(-1);
        return btn(
          "open",
          title(c),
          '<span class="historyicon">' +
            icon(
              last?.jobs?.length ? "BriefcaseBusiness" : "MessageCircle",
              19,
            ) +
            "</span><span><b>" +
            e(title(c)) +
            "</b><small>" +
            e(last?.answer || "Start a new chat") +
            "</small></span>",
          'class="entry ' +
            (view === "chats" && active.id === c.id ? "selected" : "") +
            '" data-id="' +
            c.id +
            '"',
        );
      })
      .join("") ||
    '<p class="dim">' +
      (filter ? "No matching chats" : "Your conversations will appear here.") +
      "</p>";
}
$("#filter").oninput = historyList;
function jobCard(j, isMatch, saved = false) {
  return (
    '<div class="job">' +
    saveButton(j) +
    "<h3>" +
    e(j.title) +
    '</h3><div class="dim">' +
    e([j.company, j.location, j.mode, j.exp].filter(Boolean).join(" · ")) +
    "</div>" +
    (j.matched.length
      ? '<p class="fit">' +
        icon("Check", 16) +
        " " +
        (j.matched.length === 1 ? "One skill in common · " : "") +
        e(j.matched.join(", ")) +
        "</p>"
      : "") +
    (isMatch && j.gaps.length
      ? "<p><b>Not on résumé</b> · " + e(j.gaps.join(", ")) + "</p>"
      : "") +
    (j.check !== "Experience unverified" ? "<p>" + e(j.check) + "</p>" : "") +
    (j.bridge
      ? btn(
          saved ? "study" : "ask",
          "View syllabus",
          icon("BookOpen", 16) + e(j.bridge.skill) + " · Week " + j.bridge.week,
          'data-q="What is taught in week ' +
            j.bridge.week +
            '?" class="bridge"',
        )
      : "") +
    link(j.url, "View job") +
    "</div>"
  );
}
function turn(t, i) {
  return (
    '<div class="mine">' +
    (t.profile ? icon("FileText", 17) : "") +
    e(t.q) +
    "<time>" +
    time(t.at) +
    icon("CheckCheck", 16) +
    "</time></div>" +
    '<article class="reply" data-turn="' +
    i +
    '">' +
    programContent(t) +
    jobList(t, i) +
    '<div class="links">' +
    t.links.map((l) => link(l.url, l.title)).join("") +
    "</div>" +
    '<div class="end">' +
    btn(
      "trace",
      "Usage details",
      icon("Activity", 15) + format(tokens([t])) + " tokens",
      'data-i="' + i + '"',
    ) +
    "<time>" +
    time(t.at) +
    "</time></div></article>" +
    '<div class="rate">' +
    ratings
      .map((r, j) =>
        btn(
          "rate",
          r,
          icon(["Smile", "Meh", "Frown"][j], 18) +
            (r === t.rating ? " " + r : ""),
          'aria-pressed="' +
            (r === t.rating) +
            '" data-i="' +
            i +
            '" data-r="' +
            r +
            '"',
        ),
      )
      .join("") +
    "</div>"
  );
}
function render(scroll = true, entering = null) {
  if (view !== "analytics" && Object.hasOwn(sections, location.hash.slice(1)))
    history.replaceState(null, "", location.pathname + location.search);
  const on = view === "chats",
    ts = active.turns;
  const start = on && !ts.length && pending?.id !== active.id;
  $("main").className = on ? (start ? "start" : "talk") : view;
  $("#analysis").hidden = view !== "analytics";
  $("#saved").hidden = view !== "saved";
  $(".identity strong").textContent =
    ts[0]?.q || pending?.q || "Alumnx Compass";
  $(".identity small").textContent = ts.length
    ? ts.length +
      " " +
      (ts.length === 1 ? "reply" : "replies") +
      " · This browser"
    : "Alumnx Compass";
  $("#q").placeholder = start
    ? "Ask about a program or find a job…"
    : "Type a message…";
  document.querySelectorAll("nav button").forEach((b) => {
    b.classList.toggle("selected", b.dataset.do === view);
    if (b.dataset.do === view) b.setAttribute("aria-current", "page");
    else b.removeAttribute("aria-current");
  });
  $("#actions").innerHTML =
    btn(
      "usage",
      "Conversation usage",
      icon("Activity", 18) + "<span>" + format(tokens(ts)) + " tokens</span>",
      'class="meter"',
    ) + btn("more", "Chat options", icon("EllipsisVertical"));
  historyList();
  countSaved();
  if (view === "saved") return shortlist();
  if (view === "analytics") return dashboard();
  if (start) {
    $("#messages").innerHTML = "";
    return;
  }
  let date = active.created;
  const dateTag = (t) => '<div class="day">' + day(t) + "</div>";
  $("#messages").innerHTML =
    dateTag(date) +
    ts
      .map((t, i) => {
        const x = day(date) !== day(t.at) ? dateTag(t.at) : "";
        date = t.at;
        return x + turn(t, i);
      })
      .join("") +
    (pending?.id === active.id
      ? '<div class="mine">' +
        e(pending.q) +
        '</div><article class="loading">' +
        e(pending.label) +
        "<span>•••</span></article>"
      : ts.length
        ? '<div class="suggest">' +
          ts
            .at(-1)
            .suggestions.map((q) =>
              btn("ask", q, e(q), 'data-q="' + e(q) + '"'),
            )
            .join("") +
          "</div>"
        : "");
  if (entering) $("#messages").querySelector(entering)?.classList.add("arrive");
  if (scroll) {
    const thread = $("#thread");
    thread.scrollTop = thread.scrollHeight;
    if (ts.at(-1)?.jobs.length && !pending) {
      const mine = [...thread.querySelectorAll(".mine")].at(-1);
      if (mine)
        thread.scrollTop +=
          mine.getBoundingClientRect().top -
          thread.getBoundingClientRect().top -
          14;
    }
  }
}
function dialog(name, body) {
  $("#inside").innerHTML =
    '<div class="dialogtitle"><h2>' +
    e(name) +
    "</h2>" +
    btn("close", "Close", icon("X")) +
    "</div>" +
    body;
  if (!$("#modal").open) $("#modal").showModal();
  $("#modal").scrollTop = 0;
}
function stats(ts) {
  const cost = ts.reduce((sum, t) => sum + (t.cost || 0), 0);
  let a = total(ts, "input"),
    b = total(ts, "output");
  return (
    '<div class="stats">' +
    [
      [ts.length, "Questions"],
      [format(a), "Input tokens"],
      [format(b), "Output tokens"],
      ["$" + (cost ? cost.toFixed(6) : "0"), "Est. API cost"],
    ]
      .map(([v, l]) => "<div><b>" + v + "</b><small>" + l + "</small></div>")
      .join("") +
    "</div>"
  );
}
function usage(ts, summary = true) {
  const sums = {};
  const listPrice = ts.reduce(
    (sum, t) => sum + (t.generation?.listUSD || 0),
    0,
  );
  ts.flatMap((t) => t.stages).forEach((s) => {
    const row = (sums[s.name] ??= { input: 0, output: 0 });
    row.input += s.input;
    row.output += s.output;
  });
  return (
    (summary ? stats(ts) : "") +
    '<div class="table"><div><b>Stage</b><b>Input</b><b>Output</b></div>' +
    Object.entries(sums)
      .map(
        ([k, v]) =>
          "<div><span>" +
          e(k) +
          "</span><span>" +
          format(v.input) +
          "</span><span>" +
          format(v.output) +
          "</span></div>",
      )
      .join("") +
    '</div><p class="dim">' +
    (listPrice
      ? "Provider counts include discarded drafts. Estimated cost before free allowances is $" +
        listPrice.toFixed(6) +
        ". "
      : "") +
    "MiniLM counts input tokens locally. Other output counts estimate reply length. Hosting is excluded.</p>"
  );
}
function bars(items, keys) {
  const max = Math.max(1, items.length);
  return keys
    .map((k, i) => {
      let n = items.filter((x) => x === k).length;
      return (
        '<div class="bar"><div>' +
        e(k) +
        "<b>" +
        n +
        '</b></div><div><span style="width:' +
        (100 * n) / max +
        "%;background:var(--c" +
        (keys === ratings ? i : 0) +
        ')"></span></div></div>'
      );
    })
    .join("");
}
let section = "";
const sections = {
  personal: "My chats",
  benchmarks: "Benchmarks",
  architecture: "Architecture",
};
function openSection(name) {
  view = "analytics";
  section = name;
  showHistory(false);
  scope = "all";
  render();
  $("#analysis").scrollTop = 0;
}
function dashboard() {
  let group = chats.filter((c) => c.turns.length),
    current = group.find((c) => c.id === scope),
    ts = (current ? [current] : group).flatMap((c) => c.turns);
  if (!section) section = ts.length ? "personal" : "benchmarks";
  history.replaceState(null, "", "#" + section);
  $("#analysis").innerHTML = `<section class="panel insights">
    <div class="insightTop"><div class="insightTitle"><h1>Analytics</h1>
    <a class="downloadPdf" href="/compass-architecture.pdf" download>${icon("Download", 17)}<span>Download </span>PDF</a></div>
    <div class="subNav" role="group" aria-label="Analytics section">${Object.entries(
      sections,
    )
      .map(
        ([id, label]) =>
          `<button data-do="${id}" ${section === id ? 'aria-current="page"' : ""}>${label}</button>`,
      )
      .join("")}</div></div>
    <div id="reportBody" class="reportBody"></div></section>`;
  const body = $("#reportBody");
  if (section !== "personal") {
    body.innerHTML = '<p role="status">Loading report…</p>';
    import("/report.js")
      .then((m) => m.show(body, section))
      .catch(() => {
        body.innerHTML =
          "<p>Couldn’t load the report. Try again or download the PDF above.</p>";
      });
    return;
  }
  if (!ts.length) {
    body.innerHTML =
      '<div class="empty">' +
      icon("ChartNoAxesCombined", 35) +
      "<h1>Chat analytics</h1><p>Ask a question to see usage and feedback here.</p>" +
      btn(
        "chats",
        "Start a chat",
        "Start a chat " + icon("ArrowRight", 17),
        'class="primary"',
      ) +
      "</div>";
    return;
  }
  const categories = ts.map((t) => t.category),
    human = ts.map((t) => t.rating).filter(Boolean),
    auto = ts.filter((t) => !t.rating).map((t) => t.mood);
  body.innerHTML =
    '<div class="dashhead"><h2>Chat activity</h2><select id="scope" aria-label="Conversation filter"><option value="all">All chats</option>' +
    group
      .map(
        (c) =>
          '<option value="' +
          c.id +
          '" ' +
          (scope === c.id ? "selected" : "") +
          ">" +
          e(title(c).slice(0, 42)) +
          "</option>",
      )
      .join("") +
    "</select></div>" +
    stats(ts) +
    '<div class="plots"><article><h3>Question types</h3>' +
    bars(categories, [...new Set(categories)]) +
    "</article><article><h3>Human provided</h3><small>" +
    human.length +
    (human.length === 1 ? " explicit rating" : " explicit ratings") +
    "</small>" +
    bars(human, ratings) +
    "</article><article><h3>AI evaluated</h3><small>" +
    auto.length +
    (auto.length === 1 ? " unrated turn" : " unrated turns") +
    "</small>" +
    bars(auto, ratings) +
    "</article></div>" +
    '<div class="benchPair activityPair">' +
    performancePanel(ts) +
    modelPanel(ts) +
    "</div>" +
    replyTimeline(ts) +
    "<article><h3>Conversations</h3>" +
    group
      .filter((c) => !current || current === c)
      .map((c) =>
        btn(
          "inspect",
          title(c),
          "<span>" +
            e(title(c)) +
            "<small>" +
            c.turns.length +
            (c.turns.length === 1 ? " question · " : " questions · ") +
            format(tokens(c.turns)) +
            " tokens · Last sentiment " +
            e(c.turns.at(-1).rating || c.turns.at(-1).mood) +
            " (" +
            (c.turns.at(-1).rating ? "human" : "AI") +
            ")</small></span>" +
            icon("ChevronRight"),
          'class="line" data-id="' + c.id + '"',
        ),
      )
      .join("") +
    "</article>" +
    "<article><h3>Unanswered questions</h3>" +
    (ts
      .filter((t) => ["unanswered", "partial"].includes(t.status))
      .map((t) => "<p>" + e(t.q) + "</p>")
      .join("") || '<p class="dim">No knowledge gaps recorded.</p>') +
    "</article><article><h3>Usage by stage</h3>" +
    usage(ts, false) +
    "</article>";
  bindTimeline(ts);
  if ($("#export")) $("#export").onclick = () => exportMetrics(ts);
  $("#scope").onchange = (ev) => {
    scope = ev.target.value;
    dashboard();
  };
}
async function ask(q, file = null, edited = null) {
  if (busy || (!q && !file)) return;
  const c = active,
    ts = c.turns,
    last = ts.at(-1),
    fd = new FormData();
  fd.set("q", q);
  fd.set("topic", last?.topic || "");
  fd.set("last", ts.findLast((t) => t.search !== undefined)?.search || "");
  fd.set("previous", last?.q || "");
  if (file) fd.set("file", file);
  else if (edited) {
    fd.set("profile", JSON.stringify(edited));
    fd.set("edit", "1");
  } else if (
    userProfile() &&
    /job|match|hiring|role|opportunit|resume|résumé|opening|vacanc|internship/i.test(
      q + " " + (last?.topic || ""),
    )
  )
    fd.set("profile", JSON.stringify(userProfile()));
  const at = Date.now();
  busy = true;
  pending = {
    id: c.id,
    q,
    label: file
      ? "Reading résumé and matching jobs"
      : /jobs|only|roles/i.test(q)
        ? "Searching Alumnx Jobs"
        : "Checking the knowledge base",
  };
  $("#q").value = "";
  $("#q").style.height = "";
  $("#send").disabled = true;
  render(true, ".mine:has(+ .loading)");
  let received = false;
  try {
    const r = await fetch("/api/chat", {
      method: "POST",
      headers: { "X-Compass": "1" },
      body: fd,
      signal: AbortSignal.timeout(40000),
    });
    const result = await r.json();
    if (!r.ok) throw Error(result.detail);
    ts.push({ ...result, q, at });
    received = true;
    chats = [c, ...chats.filter((x) => x !== c)];
    save();
  } catch (err) {
    if (!file) $("#q").value = q;
    dialog(
      "Couldn’t send",
      e(
        err.message.startsWith("Use ") || err.message.startsWith("Please")
          ? err.message
          : "Check your connection and try again.",
      ),
    );
  } finally {
    pending = null;
    busy = false;
    $("#send").disabled = false;
    render(true, received && c === active ? ".reply:last-of-type" : null);
  }
}
function openChat(c) {
  active = c;
  view = "chats";
  $("#filter").value = "";
  $("#q").value = "";
  save();
  render();
}
document.addEventListener("click", async (ev) => {
  const b = ev.target.closest("[data-do]");
  if (!b) return;
  const { do: action, id, q, i, r } = b.dataset,
    c = chats.find((x) => x.id === id),
    t = active.turns[i];
  if (Object.hasOwn(sections, action)) return openSection(action);
  if (action === "menu") return showHistory($("#side").hidden);
  if (action === "close" && !$("#modal").open) return showHistory(false);
  if (
    action === "open" ||
    action === "new" ||
    action === "analytics" ||
    action === "saved" ||
    action === "chats"
  )
    showHistory(false);
  if (action === "calendar") return classCalendar();
  if (action === "bookmark") return toggleJob(b);
  if (action === "source") {
    openChat(c);
    document
      .querySelector('.reply[data-turn="' + b.dataset.turn + '"]')
      ?.scrollIntoView({ block: "start" });
    return;
  }
  if (action === "study") {
    view = "chats";
    return ask(q);
  }
  if (action === "searchJobs") {
    view = "chats";
    return ask("Find AI Engineer jobs");
  }
  $("#modal").close();
  if (action === "close") return;
  if (action === "nextJobs") {
    t.shown = (t.shown || 4) + 4;
    const old = $("#thread").scrollTop;
    render(false);
    $("#thread").scrollTop = old;
    return;
  }
  if (action === "compare") return compareMatches(t);
  if (action === "profile") return editProfile(t);
  if (action === "motion") {
    localStorage.setItem(
      "compass.motion",
      root.classList.contains("still") ? "on" : "off",
    );
    return motionControl();
  }
  if (action === "theme") {
    const m =
      document.documentElement.dataset.theme === "dark" ? "light" : "dark";
    localStorage.setItem("compass.appearance", m);
    theme(m);
    return;
  }
  if (action === "new") {
    if (!active.turns.length && !busy) return openChat(active);
    const a = fresh();
    chats.unshift(a);
    return openChat(a);
  }
  if (action === "open") return openChat(c);
  if (["chats", "analytics", "saved"].includes(action)) {
    if (action === "analytics") return openSection("");
    view = action;
    scope = "all";
    return render();
  }
  if (action === "ask" && q !== "Upload résumé") return ask(q);
  if (action === "upload" || q === "Upload résumé")
    return dialog(
      "Match your résumé",
      '<p>Use your own résumé or try the fictional sample. We discard the file after reading it and send only your skills, experience and degree to Alumnx Jobs.</p><p class="dim">PDF (up to 10 pages) or Word (.docx) · 3 MB max</p>' +
        btn(
          "choose",
          "Choose file",
          icon("Paperclip") + " Choose file",
          'class="primary"',
        ) +
        btn(
          "demo",
          "Use sample résumé",
          icon("FileText") + " Use sample résumé",
          'class="line"',
        ) +
        link("/sample.pdf", "Preview sample PDF"),
    );
  if (action === "choose") return $("#file").click();
  if (action === "demo" || action === "sample") {
    const f = await fetch("/sample.pdf").catch(() => null);
    if (!f?.ok)
      return dialog("Sample unavailable", "Please attach a PDF or DOCX.");
    view = "chats";
    return ask(
      "Match the sample résumé",
      new File([await f.blob()], "sample.pdf", { type: "application/pdf" }),
    );
  }
  if (action === "rate") {
    t.rating = t.rating === r ? null : r;
    save();
    return render(false);
  }
  if (action === "usage")
    return dialog("Conversation usage", usage(active.turns));
  if (action === "trace")
    return dialog(
      "Response details",
      "<p>" +
        e(t.category) +
        " · " +
        t.ms +
        " ms</p>" +
        (t.tool ? "<p>Alumnx MCP · " + e(t.tool) + "</p>" : "") +
        (t.inferenceMs != null
          ? "<small>MiniLM " +
            t.inferenceMs +
            " ms" +
            (t.portalMs != null
              ? " · Portal " + t.portalMs + " ms · " + t.total + " listings"
              : "") +
            "</small>"
          : "") +
        generationDetails(t.generation) +
        "<p>AI evaluated · " +
        e(t.mood) +
        "</p>" +
        (t.rating ? "<p>Human provided · " + e(t.rating) + "</p>" : "") +
        usage([t]),
    );
  if (action === "inspect")
    return dialog(
      "Conversation details",
      btn(
        "open",
        "Open chat",
        "Open chat " + icon("ArrowUpRight"),
        'class="primary" data-id="' + id + '"',
      ) +
        c.turns
          .map(
            (x) =>
              "<p><b>" +
              e(x.q) +
              "</b><small>" +
              e(x.category) +
              " · " +
              (x.rating ? "Human provided" : "AI evaluated") +
              " · " +
              e(x.rating || x.mood) +
              " · " +
              tokens([x]) +
              " tokens</small></p>",
          )
          .join("") +
        usage(c.turns),
    );
  if (action === "more")
    return dialog(
      "Chat options",
      btn(
        "usage",
        "Conversation usage",
        icon("Activity") + " Conversation usage",
        'class="line"',
      ) +
        btn(
          "analytics",
          "Analytics",
          icon("ChartNoAxesCombined") + " Analytics",
          'class="line"',
        ) +
        btn(
          "privacy",
          "Privacy",
          icon("ShieldCheck") + " Privacy",
          'class="line"',
        ) +
        btn(
          "delete",
          "Delete chat",
          icon("Trash2") + " Delete chat",
          'class="line danger"',
        ),
    );
  if (action === "privacy")
    return dialog(
      "Your data",
      "<p>Your chats and feedback stay in this browser. Deleting a chat removes its history and any jobs you saved from it.</p><p>Compass processes messages on the server. Cloudflare and our backup provider, Groq, receive only preset questions and selected guide excerpts. Neither receives your raw chat or résumé. Alumnx Jobs receives a short search query or structured résumé summary. Compass does not retain the uploaded document.</p>",
    );
  if (action === "delete" && busy)
    return dialog(
      "Still working",
      "Wait for the current response before deleting this chat.",
    );
  if (action === "delete" && !busy)
    return dialog(
      "Delete this chat?",
      "<p>This removes the conversation, extracted profile, feedback and jobs saved from it.</p>" +
        btn(
          "confirm",
          "Delete permanently",
          "Delete permanently",
          'class="primary danger"',
        ),
    );
  if (action === "confirm") {
    chats = chats.filter((c) => c !== active);
    if (!chats.length) chats = [fresh()];
    openChat(chats[0]);
  }
});
function attach(f) {
  if (!f) return;
  if (!/\.(pdf|docx)$/i.test(f.name))
    return dialog("Unsupported file", "Choose a PDF or Word (.docx) file.");
  if (f.size > 3000000)
    return dialog("File too large", "Choose a file up to 3 MB.");
  view = "chats";
  ask("Match my résumé · " + f.name.split(".").pop().toUpperCase(), f);
}
$("#file").onchange = (ev) => {
  const f = ev.target.files[0];
  ev.target.value = "";
  attach(f);
};
function confirmFile(f) {
  if (!f || busy) return;
  dialog(
    "Match this résumé?",
    '<p>Use only your own résumé or a fictional sample. Alumnx Jobs receives your skills, degree and experience. We discard the file.</p><button id="attachNow" class="primary">Match résumé</button>',
  );
  $("#attachNow").onclick = () => {
    $("#modal").close();
    attach(f);
  };
}
document.addEventListener("dragover", (ev) => {
  if (ev.dataTransfer.types.includes("Files")) {
    ev.preventDefault();
    $("#dropHint").hidden = false;
  }
});
document.addEventListener("dragleave", (ev) => {
  if (!ev.relatedTarget) $("#dropHint").hidden = true;
});
document.addEventListener("drop", (ev) => {
  ev.preventDefault();
  $("#dropHint").hidden = true;
  confirmFile(ev.dataTransfer.files[0]);
});
$("#q").onpaste = (ev) => {
  const file = ev.clipboardData.files[0];
  if (file) {
    ev.preventDefault();
    confirmFile(file);
  }
};
$("#compose").onsubmit = (ev) => {
  ev.preventDefault();
  if (!$("#q").value.trim()) return $("#q").focus();
  ask($("#q").value.trim());
};
$("#q").onkeydown = (ev) => {
  if (ev.key === "Enter" && !ev.shiftKey && !ev.isComposing) {
    ev.preventDefault();
    $("#compose").requestSubmit();
  }
};
$("#q").oninput = (ev) => {
  ev.target.style.height = "auto";
  ev.target.style.height = Math.min(120, ev.target.scrollHeight) + "px";
};
document.onkeydown = (ev) => {
  if (ev.key === "Escape" && !$("#modal").open) showHistory(false);
  if ((ev.ctrlKey || ev.metaKey) && ev.key === "k" && !$("#modal").open) {
    ev.preventDefault();
    showHistory($("#side").hidden);
  }
};
$("#modal").onclick = (ev) => {
  if (ev.target === $("#modal")) $("#modal").close();
};
function routeReport() {
  const hash = location.hash.slice(1);
  if (Object.hasOwn(sections, hash)) return openSection(hash);
  render();
}
window.addEventListener("hashchange", routeReport);
routeReport();
