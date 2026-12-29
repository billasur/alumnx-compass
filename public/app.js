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
const motif = [
  "Send",
  "BookOpen",
  "Sparkles",
  "GraduationCap",
  "CloudSun",
  "Lightbulb",
  "Flag",
  "MessageCircle",
  "Coffee",
  "BriefcaseBusiness",
  "Compass",
  "CodeXml",
  "Rocket",
  "Mountain",
  "Stars",
  "Globe",
  "Heart",
  "NotebookPen",
  "Shapes",
  "Route",
];
const strokes = motif
  .map(
    (m, i) =>
      '<g transform="translate(' +
      ((i % 5) * 70 + 10 + (Math.floor(i / 5) % 2) * 30) +
      " " +
      (Math.floor(i / 5) * 64 + 11) +
      ") rotate(" +
      (((i * 19) % 45) - 22) +
      ' 12 12)">' +
      icon(m, 23 + (i % 3) * 3) +
      '<circle cx="39" cy="37" r="1.7" fill="currentColor"/></g>',
  )
  .join("");
const wallpaper =
  '<svg xmlns="http://www.w3.org/2000/svg" width="350" height="256" color="#276c5c" opacity=".072">' +
  strokes +
  "</svg>";
document.documentElement.style.setProperty(
  "--wall",
  'url("data:image/svg+xml,' + encodeURIComponent(wallpaper) + '")',
);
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
theme(
  localStorage.getItem("theme") ||
    (matchMedia("(prefers-color-scheme:dark)").matches ? "dark" : "light"),
);
function historyList() {
  const filter = $("#filter").value.toLowerCase();
  $("#history").innerHTML =
    chats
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
      .join("") || '<p class="dim">No matching chats</p>';
}
$("#filter").oninput = historyList;
function welcome() {
  return (
    '<article class="welcome"><img src="/trail.svg" alt="A winding path through green hills to a summit flag"><div><h1>Hi, I’m Compass</h1><p>I can help you explore Alumnx programs and find jobs that fit your skills.</p></div>' +
    [
      ["GraduationCap", "Explore programs", "Explore programs"],
      ["BriefcaseBusiness", "Find jobs", "Find AI Engineer jobs"],
      ["FileText", "Match my résumé", "Upload résumé"],
    ]
      .map(([i, l, q]) =>
        btn(
          "ask",
          l,
          icon(i, 21) + l + icon("ChevronRight", 17),
          'data-q="' + q + '"',
        ),
      )
      .join("") +
    "</article>"
  );
}
function jobCard(j, isMatch) {
  return (
    '<div class="job"><h3>' +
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
          "ask",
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
    '<article class="reply"><p>' +
    e(t.answer) +
    "</p>" +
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
function render(scroll = true) {
  const on = view === "chats",
    ts = active.turns;
  $("main").classList.toggle("analytics", !on);
  $("#analysis").hidden = on;
  $("header strong").textContent = on ? "Alumnx Compass" : "Analytics";
  $("header small").textContent = on
    ? "AI career assistant"
    : "Conversations on this device";
  document
    .querySelectorAll("nav button")
    .forEach((b) => b.classList.toggle("selected", b.dataset.do === view));
  $("#actions").innerHTML = on
    ? btn(
        "usage",
        "Conversation usage",
        icon("Activity", 18) + "<span>" + format(tokens(ts)) + " tokens</span>",
        'class="meter"',
      ) + btn("more", "Chat options", icon("EllipsisVertical"))
    : btn("chats", "Back to chat", icon("ArrowLeft") + " Chat");
  historyList();
  if (!on) return dashboard();
  let date = active.created;
  const dateTag = (t) => '<div class="day">' + day(t) + "</div>";
  $("#messages").innerHTML =
    dateTag(date) +
    (ts.length ? "" : welcome()) +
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
  let a = total(ts, "input"),
    b = total(ts, "output");
  return (
    '<div class="stats">' +
    [
      [ts.length, "Questions"],
      [format(a), "Input tokens"],
      [format(b), "Output tokens"],
      ["$0.00", "Model cost"],
    ]
      .map(([v, l]) => "<div><b>" + v + "</b><small>" + l + "</small></div>")
      .join("") +
    "</div>"
  );
}
function usage(ts) {
  const sums = {};
  ts.flatMap((t) => t.stages).forEach((s) => {
    const row = (sums[s.name] ??= { input: 0, output: 0 });
    row.input += s.input;
    row.output += s.output;
  });
  return (
    stats(ts) +
    '<div class="table"><div><b>Stage</b><b>Input</b><b>Output</b></div>' +
    Object.entries(sums)
      .map(
        ([k, v]) =>
          "<div><span>" +
          e(k) +
          "</span><span>" +
          v.input +
          "</span><span>" +
          v.output +
          "</span></div>",
      )
      .join("") +
    '</div><p class="dim">MiniLM counts input tokens for each inference. Output counts measure the assembled reply. Local inference has no per-token fee. Hosting costs are excluded.</p>'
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
        (i % 3) +
        ')"></span></div></div>'
      );
    })
    .join("");
}
function dashboard() {
  let group = chats.filter((c) => c.turns.length),
    current = group.find((c) => c.id === scope),
    ts = (current ? [current] : group).flatMap((c) => c.turns);
  const categories = ts.map((t) => t.category),
    human = ts.map((t) => t.rating).filter(Boolean),
    auto = ts.filter((t) => !t.rating).map((t) => t.mood);
  $("#analysis").innerHTML =
    '<section class="panel"><div class="dashhead"><h1>Overview</h1><select id="scope" aria-label="Conversation filter"><option value="all">All chats</option>' +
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
    (!ts.length
      ? "<p>Ask a question to start tracking usage and feedback.</p>"
      : "") +
    stats(ts) +
    '<div class="plots"><article><h3>Question types</h3>' +
    bars(categories, [...new Set(categories)]) +
    "</article><article><h3>Human provided</h3><small>" +
    human.length +
    " explicit ratings</small>" +
    bars(human, ratings) +
    "</article><article><h3>AI evaluated</h3><small>" +
    auto.length +
    " unrated turns</small>" +
    bars(auto, ratings) +
    "</article></div>" +
    performancePanel(ts) +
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
            " questions · " +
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
    usage(ts) +
    "</article></section>";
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
  render();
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
    render();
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
  if (action === "menu") return document.body.classList.add("menu");
  document.body.classList.remove("menu");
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
  if (action === "theme") {
    const m =
      document.documentElement.dataset.theme === "dark" ? "light" : "dark";
    localStorage.setItem("theme", m);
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
  if (["chats", "analytics"].includes(action)) {
    view = action;
    scope = "all";
    return render();
  }
  if (action === "ask" && q !== "Upload résumé") return ask(q);
  if (action === "upload" || action === "sample" || q === "Upload résumé")
    return dialog(
      "Match your résumé",
      '<p>Use your own résumé or the fictional sample. Only skills, experience and qualifications go to Alumnx Jobs. The uploaded file is discarded after parsing.</p><p class="dim">PDF or Word (.docx) · Up to 3 MB · 10 pages</p>' +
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
  if (action === "demo") {
    const f = await fetch("/sample.pdf");
    if (!f.ok)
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
          ? "<small>Model " +
            t.inferenceMs +
            " ms" +
            (t.portalMs != null
              ? " · Portal " + t.portalMs + " ms · " + t.total + " listings"
              : "") +
            "</small>"
          : "") +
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
      "<p>Chats, extracted profile details and feedback stay in this browser. Delete a chat to clear its history and analytics. Avoid using shared devices.</p><p>Messages are processed on the server. Only a short job query or structured résumé summary is sent to Alumnx Jobs. Compass does not retain the uploaded document.</p>",
    );
  if (action === "delete" && busy)
    return dialog(
      "Still working",
      "Wait for the current response before deleting this chat.",
    );
  if (action === "delete" && !busy)
    return dialog(
      "Delete this chat?",
      "<p>This removes its history, profile and feedback from this browser.</p>" +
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
$("#file").onchange = (ev) => {
  const f = ev.target.files[0];
  ev.target.value = "";
  if (!f) return;
  if (f.size > 3000000)
    return dialog("File too large", "Choose a file up to 3 MB.");
  view = "chats";
  ask("Match my résumé · " + f.name.split(".").pop().toUpperCase(), f);
};
$("#compose").onsubmit = (ev) => {
  ev.preventDefault();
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
  if (ev.key === "Escape") document.body.classList.remove("menu");
};
$("#modal").onclick = (ev) => {
  if (ev.target === $("#modal")) $("#modal").close();
};
render();
