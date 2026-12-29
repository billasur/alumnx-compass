// These interactions only use the results already returned for this turn.
function matchTools(t, i) {
  const index =
    t.action === "compare"
      ? active.turns
          .slice(0, i)
          .findLastIndex((x) => x.jobs.length && x.matchProfile)
      : i;
  const row = active.turns[index];
  if (!row?.matchProfile && !t.profile) return "";
  const attr = ' data-i="' + index + '"';
  return (
    '<div class="matchTools">' +
    (row.jobs.length && row.jobs[0].breakdown
      ? btn(
          "compare",
          "Compare matches",
          icon("ChartNoAxesCombined", 17) + "Compare matches",
          attr,
        )
      : "") +
    btn(
      "profile",
      "Edit profile",
      icon("SlidersHorizontal", 16) + "Edit profile",
      attr,
    ) +
    "</div>"
  );
}
function jobList(t, i) {
  let visible = t.shown || 4;
  return (
    matchTools(t, i) +
    t.jobs
      .slice(0, visible)
      .map((j) =>
        jobCard(j, !!(t.matchProfile || t.profile || j.matched.length)),
      )
      .join("") +
    (t.jobs.length > visible
      ? btn(
          "nextJobs",
          "Show more jobs",
          "Show " +
            Math.min(t.jobs.length - visible, 4) +
            " more jobs" +
            icon("ChevronRight", 15),
          'class="line moreJobs" data-i="' + i + '"',
        )
      : "")
  );
}
function compareMatches(t) {
  const gaps = new Map();
  for (const j of t.jobs)
    for (const g of j.gaps) {
      const k = g.toLowerCase(),
        old = gaps.get(k) || { label: g, n: 0 };
      gaps.set(k, { ...old, n: old.n + 1 });
    }
  const options = [...gaps.entries()].sort((a, b) => b[1].n - a[1].n);
  dialog(
    "Compare matches",
    '<p class="dim compact">Ranked by documented skills and experience. Points are a sorting aid, not hiring odds.</p>' +
      (options.length
        ? '<label class="field">What if I learn a skill?<select id="simulate"><option value="">Current résumé</option>' +
          options
            .map(
              ([k, g]) =>
                '<option value="' +
                e(k) +
                '">' +
                e(g.label) +
                " · " +
                g.n +
                " role" +
                (g.n === 1 ? "" : "s") +
                "</option>",
            )
            .join("") +
          "</select></label>"
        : "") +
      '<label class="narrow"><input type="checkbox" id="strong">In range with at least two matching skills</label><div id="comparison"></div>',
  );
  const show = () => {
    const skill = $("#simulate")?.value || "";
    const rows = t.jobs
      .map((j, i) => {
        const delta =
          skill && j.gaps.some((g) => g.toLowerCase() === skill)
            ? j.oneMore
            : 0;
        return { ...j, original: i + 1, delta, score: j.points + delta };
      })
      .filter(
        (j) =>
          !$("#strong").checked ||
          (j.breakdown.experience === 20 &&
            j.matched.length + Number(j.delta > 0) >= 2),
      )
      .sort((a, b) => b.score - a.score || a.portalRank - b.portalRank);
    if (!rows.length) {
      $("#comparison").innerHTML =
        '<p class="insight">No roles meet both requirements. Clear the filter to review partial matches.</p>';
      return;
    }
    const top = rows[0];
    const lead =
      rows.length < 2
        ? ""
        : top.score === rows[1].score
          ? "The leading roles tie, so the portal order decides."
          : "The lead is " +
            (top.score - rows[1].score) +
            " points over the next match.";
    const bridge =
      skill &&
      rows.find((j) => j.bridge?.skill.toLowerCase() === skill)?.bridge;
    $("#comparison").innerHTML =
      (skill
        ? '<p class="insight">Scenario only · ' +
          rows.filter((j) => j.delta).length +
          " of " +
          rows.length +
          " scores improve. Your saved profile stays unchanged.</p>"
        : "") +
      (bridge
        ? btn(
            "ask",
            "View syllabus",
            icon("BookOpen", 16) + e(bridge.skill) + " · Week " + bridge.week,
            'data-q="What is taught in week ' +
              bridge.week +
              '?" class="bridge"',
          )
        : "") +
      '<p class="compact">' +
      rows.length +
      " of " +
      t.jobs.length +
      " roles shown. " +
      lead +
      "</p>" +
      rows
        .map((j, i) => {
          const b = j.breakdown;
          return (
            '<section class="compareRow"><div class="compareTop"><b>' +
            (i + 1) +
            ". " +
            e(j.title) +
            "</b><strong>" +
            j.score +
            " pts</strong></div><small>" +
            e(j.company) +
            " · " +
            (t.source === "saved" ? "Saved" : "Portal") +
            " #" +
            j.portalRank +
            (skill ? " · Previously #" + j.original : "") +
            '</small><div class="gauge"><span style="width:' +
            Math.min(100, Math.max(0, j.score)) +
            '%"></span></div>' +
            '<div class="compact">' +
            (j.matched.length + (j.delta ? 1 : 0)) +
            " of " +
            j.requires.length +
            " listed skills · " +
            e(j.check) +
            "</div>" +
            "<small>Coverage " +
            b.coverage +
            " · Depth " +
            b.depth +
            " · Experience " +
            b.experience +
            (j.delta ? " · Scenario +" + j.delta : "") +
            "</small>" +
            link(j.url, "View job") +
            "</section>"
          );
        })
        .join("") +
      '<p class="dim compact">Matched share earns up to 60 points. For sparse listings we divide by at least three requirements. Each supported skill adds 5 more, up to 20. Experience earns 20 in range, 0 if unknown, −35 below or −20 above. A tie keeps the original order.</p>';
  };
  $("#strong").onchange = show;
  if ($("#simulate")) $("#simulate").onchange = show;
  show();
}
async function editProfile(t) {
  const profile = t.matchProfile || t.profile;
  let options;
  try {
    const r = await fetch("/api/profile-options");
    if (!r.ok) throw Error();
    options = await r.json();
  } catch {
    return dialog("Profile unavailable", "Please retry in a moment.");
  }
  const selected = new Set(profile.skills);
  dialog(
    "Review profile",
    '<p class="dim compact">Correct the details for a new Alumnx search. Earlier matches will stay in this chat.</p><div class="profileFields"><label class="field">Years of experience<input id="years" type="number" min="0" max="80" step="0.01" placeholder="Unknown" value="' +
      e(profile.years ?? "") +
      '"></label><label class="field">Qualification<select id="degree"><option value="">Unknown</option>' +
      options.degrees
        .map(
          (d) =>
            "<option " +
            (d === profile.degree ? "selected" : "") +
            ">" +
            e(d) +
            "</option>",
        )
        .join("") +
      '</select></label></div><label class="field">Skills<select id="addSkill"></select></label><div id="selectedSkills"></div><p id="validation" role="status" class="dim compact"></p><button class="primary" id="rematch">Update and match again</button>',
  );
  function redraw() {
    $("#selectedSkills").innerHTML = [...selected]
      .map(
        (s) =>
          '<button type="button" aria-label="Remove ' +
          e(s) +
          '">' +
          e(s) +
          icon("X", 14) +
          "</button>",
      )
      .join("");
    $("#addSkill").innerHTML =
      '<option value="">Add a skill</option>' +
      options.skills
        .filter((s) => !selected.has(s))
        .map((s) => "<option>" + e(s) + "</option>")
        .join("");
    $("#selectedSkills")
      .querySelectorAll("button")
      .forEach(
        (b) =>
          (b.onclick = () => {
            selected.delete(b.textContent);
            redraw();
          }),
      );
    $("#addSkill").disabled = selected.size >= 28;
    $("#validation").textContent = selected.size
      ? selected.size +
        " of 28 skills selected. Remove any you can’t demonstrate."
      : "Select at least one skill.";
    $("#rematch").disabled = !selected.size;
  }
  $("#addSkill").onchange = (ev) => {
    if (ev.target.value) selected.add(ev.target.value);
    redraw();
  };
  $("#rematch").onclick = () => {
    if (!$("#years").reportValidity() || !selected.size || busy) return;
    const candidate = {
      skills: [...selected],
      degree: $("#degree").value || null,
      years: $("#years").value === "" ? null : Number($("#years").value),
    };
    $("#modal").close();
    ask("Match my profile", null, candidate);
  };
  redraw();
}
