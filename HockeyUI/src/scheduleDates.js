// Providers return Minnesota wall times. Use UTC only for calendar arithmetic
// so the browser's time zone and daylight-saving shifts cannot move a date.
const localDate = new Intl.DateTimeFormat("sv-SE", {
  timeZone: "America/Chicago", year: "numeric", month: "2-digit", day: "2-digit",
});
const label = new Intl.DateTimeFormat("en-US", {
  timeZone: "UTC", weekday: "short", month: "short", day: "numeric",
});

export function minnesotaToday(now = new Date()) {
  return localDate.format(now);
}

export function scheduleWeek(today) {
  const date = new Date(today + "T00:00:00Z");
  return Array.from({ length: 7 }, () => {
    const value = date.toISOString().slice(0, 10);
    const day = { value, label: label.format(date), weekend: [0, 6].includes(date.getUTCDay()) };
    date.setUTCDate(date.getUTCDate() + 1);
    return day;
  });
}

export function selectedDays(week, filter) {
  if (filter === "weekend") return week.filter((day) => day.weekend);
  if (filter === "today") return week.slice(0, 1);
  if (filter === "tomorrow") return week.slice(1, 2);
  return filter ? week.filter((day) => day.value === filter) : week;
}
