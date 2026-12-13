import { minnesotaToday, scheduleWeek, selectedDays } from "./scheduleDates";

test("uses Minnesota midnight rather than UTC", () => {
  expect(minnesotaToday(new Date("2027-01-01T05:59:00Z"))).toBe("2026-12-31");
  expect(minnesotaToday(new Date("2027-01-01T06:00:00Z"))).toBe("2027-01-01");
});

test("seven dates cross New Year and include both weekend days", () => {
  const week = scheduleWeek("2026-12-31");
  expect(selectedDays(week, "")).toHaveLength(7);
  expect(selectedDays(week, "today")[0].value).toBe("2026-12-31");
  expect(selectedDays(week, "tomorrow")[0].value).toBe("2027-01-01");
  expect(selectedDays(week, "weekend").map((d) => d.value)).toEqual(["2027-01-02", "2027-01-03"]);
  expect(selectedDays(week, "2027-01-06")).toEqual([week[6]]);
  expect(selectedDays(week, "2027-01-07")).toEqual([]);
});

test("daylight saving transitions never duplicate or omit a day", () => {
  for (const first of ["2027-03-13", "2027-11-06"]) {
    const week = scheduleWeek(first);
    expect(new Set(week.map((d) => d.value)).size).toBe(7);
    expect(week[1].label).toMatch(/^Sun/);
    expect(week[6].label).toMatch(/^Fri/);
  }
});
