// Preserve the reviewed answer in history. Only enhance recognized single-topic replies.
function programContent(t) {
  if (t.status !== "ok" || !t.links.length || t.answer.includes("\n"))
    return "<p>" + e(t.answer) + "</p>";
  if (t.topic === "fees") {
    const parts = t.answer.match(
      /^Standard costs (₹[0-9,]+) and Placement Support costs (₹[0-9,]+), both including GST\. (.+)$/,
    );
    if (parts) {
      const plans = ["Standard", "Placement Support"];
      return (
        '<p>Accelerator fees including GST</p><div class="plans">' +
        plans
          .map((name, i) =>
            btn(
              "ask",
              name + " details",
              "<span>" +
                name +
                "</span><b>" +
                e(parts[i + 1]) +
                "</b>" +
                icon("ArrowUpRight", 16),
              'data-q="What does the ' + name + ' plan include?"',
            ),
          )
          .join("") +
        "</div><p>" +
        e(parts[3]) +
        "</p>"
      );
    }
  }
  if (
    t.topic === "schedule" &&
    t.answer.includes("18 January to 26 February 2027")
  ) {
    return (
      "<p>" +
      e(t.answer) +
      "</p>" +
      btn(
        "calendar",
        "Download class calendar",
        icon("CalendarDays", 17) + "Download class calendar",
        'class="bridge"',
      )
    );
  }
  if (t.topic === "curriculum") {
    return (
      "<p>" +
      e(t.answer) +
      '</p><div class="weeks">' +
      Array.from({ length: 6 }, (_, i) =>
        btn(
          "ask",
          "Week " + (i + 1),
          "Week " + (i + 1),
          'data-q="What is taught in week ' + (i + 1) + '?"',
        ),
      ).join("") +
      "</div>"
    );
  }
  return "<p>" + e(t.answer) + "</p>";
}
// KB §3.1, January 2027 cohort. Use UTC to keep Indian class times across time zones.
function classCalendar() {
  const stamp =
    new Date().toISOString().replace(/[-:]/g, "").split(".")[0] + "Z";
  const events = [
    [
      "weekdays",
      "Live class",
      "20270118",
      "1530",
      "1630",
      "FREQ=WEEKLY;BYDAY=MO,TU,WE,TH,FR;COUNT=30",
    ],
    [
      "saturdays",
      "Orchard project",
      "20270123",
      "0530",
      "1030",
      "FREQ=WEEKLY;BYDAY=SA;COUNT=6",
    ],
  ];
  const lines = [
    "BEGIN:VCALENDAR",
    "VERSION:2.0",
    "PRODID:-//Compass//Alumnx Accelerator//EN",
    "CALSCALE:GREGORIAN",
  ];
  for (const [id, name, day, start, end, rule] of events)
    lines.push(
      "BEGIN:VEVENT",
      "UID:accelerator-" + id + "-202701@alumnx-compass-eight.vercel.app",
      "DTSTAMP:" + stamp,
      "SUMMARY:Alumnx AI FDE Accelerator · " + name,
      "DTSTART:" + day + "T" + start + "00Z",
      "DTEND:" + day + "T" + end + "00Z",
      "RRULE:" + rule,
      "END:VEVENT",
    );
  lines.push("END:VCALENDAR", "");
  const el = document.createElement("a"),
    url = URL.createObjectURL(
      new Blob([lines.join("\r\n")], { type: "text/calendar;charset=utf-8" }),
    );
  el.href = url;
  el.download = "alumnx-accelerator-jan-2027.ics";
  el.click();
  setTimeout(() => URL.revokeObjectURL(url), 5000);
}
