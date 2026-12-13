import { hasseRinks } from "./arenaCoordinates";

function formatICSDate(dateStr) {
  const d = new Date(dateStr.replace(" ", "T"));
  const pad = (n) => String(n).padStart(2, "0");
  return `${d.getFullYear()}${pad(d.getMonth() + 1)}${pad(d.getDate())}T${pad(d.getHours())}${pad(d.getMinutes())}00`;
}

function escapeText(text) {
  return text.replace(/[\\,;]/g, "\\$&").replace(/\r\n?|\n/g, "\\n");
}

function calendarAddress({ name, address = {} }) {
  const { street, city, state, zip_code } = address || {};
  const region = [state, zip_code].filter(Boolean).join(" ");
  return [street || name, city, region]
    .filter(Boolean)
    .map(part => part.trim().replace(/,+$/, ""))
    .join(", ");
}

export function rinkMapUrl(rink, apple) {
  const point = rink.coords.join(",");
  return apple
    ? "https://maps.apple.com/?ll=" + point + "&q=" + encodeURIComponent(rink.name)
    : "https://www.google.com/maps/search/?api=1&query=" + point;
}

export function buildICS(event) {
  const start = formatICSDate(event.start_time);
  const end = formatICSDate(event.end_time);
  const location = calendarAddress(event.arena);
  const rink = hasseRinks[event.arena.name];
  const description = [
    rink?.note,
    event.notes,
    event.cost?.cost != null ? `Cost: $${event.cost.cost}` : null,
  ]
    .filter(Boolean)
    .join("\n");

  const lines = [
    "BEGIN:VCALENDAR",
    "VERSION:2.0",
    "PRODID:-//HockeyEvents//EN",
    "BEGIN:VEVENT",
    `DTSTART:${start}`,
    `DTEND:${end}`,
    `SUMMARY:${escapeText(event.event_type)} - ${escapeText(event.arena.name)}`,
    `LOCATION:${escapeText(location)}`,
  ];
  if (rink) {
    lines.push("GEO:" + rink.coords.join(";"));
    // A leading space continues the same iCalendar property on the next line.
    lines.push("X-APPLE-STRUCTURED-LOCATION;VALUE=URI;");
    lines.push(' X-TITLE="' + rink.name + '":geo:' + rink.coords.join(","));
  }
  if (description) lines.push(`DESCRIPTION:${escapeText(description)}`);
  lines.push("END:VEVENT", "END:VCALENDAR");

  return lines.join("\r\n") + "\r\n";
}

export function downloadICS(event) {
  const blob = new Blob([buildICS(event)], { type: "text/calendar" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `${event.event_type.replace(/\s+/g, "_")}_${event.arena.name.replace(/\s+/g, "_")}.ics`;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);
}

export function googleCalendarUrl(event) {
  const start = formatICSDate(event.start_time);
  const end = formatICSDate(event.end_time);
  const rink = hasseRinks[event.arena.name];
  const location = event.arena.address?.street
    ? [rink?.name || event.arena.name, calendarAddress(event.arena)].join(", ")
    : calendarAddress(event.arena);
  const details = [
    rink?.note,
    rink && rinkMapUrl(rink, false),
    event.notes,
    event.cost?.cost != null ? `Cost: $${event.cost.cost}` : null,
  ]
    .filter(Boolean)
    .join("\n");

  const params = new URLSearchParams({
    action: "TEMPLATE",
    text: `${event.event_type} - ${event.arena.name}`,
    dates: `${start}/${end}`,
    location,
    details,
  });
  return `https://calendar.google.com/calendar/render?${params}`;
}
