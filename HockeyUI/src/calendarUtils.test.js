import { buildICS } from "./calendarUtils";

const event = {
  event_type: "Open Skate",
  start_time: "2026-12-13 14:25",
  end_time: "2026-12-13 16:25",
  arena: {
    name: "Allina Health Pavilion Rink at Hasse Arena",
    address: { street: "8525 215th St W", city: "Lakeville", state: "MN", zip_code: "55044" },
  },
};

test("Hasse Pavilion exports a single address and keeps the rink in the title", () => {
  const lines = buildICS(event).split("\r\n");
  expect(lines).toContain("SUMMARY:Open Skate - Allina Health Pavilion Rink at Hasse Arena");
  expect(lines).toContain("LOCATION:8525 215th St W\\, Lakeville\\, MN 55044");
  expect(lines).toContain("DTSTART:20261213T142500");
});

test("escapes calendar text and falls back to the venue for missing streets", () => {
  const ics = buildICS({
    ...event, arena: { name: "Arena, West", address: { city: "Lakeville" } },
    notes: "Door A; B\\C\r\nGate 2", cost: { cost: 10 },
  });
  expect(ics).toContain("LOCATION:Arena\\, West\\, Lakeville\r\n");
  expect(ics).toContain("DESCRIPTION:Door A\\; B\\\\C\\nGate 2\\nCost: $10\r\n");
});
