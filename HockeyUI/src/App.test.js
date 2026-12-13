import { act } from "react";
import { createRoot } from "react-dom/client";
import App from "./App";

jest.mock("react-leaflet", () => ({
  MapContainer: ({ children }) => <div data-testid="map">{children}</div>,
  TileLayer: () => null,
  Marker: ({ children }) => <div data-testid="marker">{children}</div>,
  Popup: ({ children }) => <div>{children}</div>,
}));

test("the week, URL, city, map and empty state use the same results", async () => {
  global.IS_REACT_ACT_ENVIRONMENT = true;
  jest.useFakeTimers();
  jest.setSystemTime(new Date("2026-12-31T15:00:00Z"));
  window.matchMedia = () => ({ matches: false });
  window.history.replaceState(null, "", "/?date=tomorrow");
  const session = (date, name, city) => ({
    start_time: date + " 15:00", end_time: date + " 16:00",
    event_type: "Open Skate", arena: { name, address: { city } }, cost: { cost: 0 },
  });
  global.fetch = jest.fn().mockResolvedValue({ ok: true, json: async () => [
    session("2026-12-31", "TRIA Rink", "St. Paul"),
    session("2027-01-01", "Harding Arena", "St. Paul"),
    session("2027-01-02", "Hasse Arena", "Lakeville"),
    session("2027-01-02", "Allina Health Pavilion Rink at Hasse Arena", "Lakeville"),
  ] });
  const node = document.createElement("div");
  document.body.appendChild(node);
  const root = createRoot(node);
  const click = (selector) => act(() => node.querySelector(selector).click());
  const choose = (selector, value) => act(() => {
    const select = node.querySelector(selector);
    select.value = value;
    select.dispatchEvent(new Event("change", { bubbles: true }));
  });
  try {
    await act(async () => root.render(<App />));
    expect(node.textContent).toContain("Harding Arena");
    expect(node.querySelectorAll("#filter-date optgroup option")).toHaveLength(7);
    click(".date-choice:last-child");
    expect(window.location.search).toContain("date=weekend");
    expect(node.querySelectorAll(".event-card")).toHaveLength(2);
    click('[aria-label="Map view"]');
    expect(node.querySelectorAll('[data-testid="marker"]')).toHaveLength(2);
    expect(node.textContent).toContain("Allina Health Pavilion");
    choose("#filter-city", "St. Paul");
    expect(node.textContent).toContain("No sessions match");
    choose("#filter-date", "2026-12-31");
    expect(node.textContent).toContain("TRIA Rink");
    expect(window.location.search).toContain("date=2026-12-31");
    click(".filter-clear");
    expect(window.location.search).toBe("");
    expect(node.querySelectorAll('[data-testid="marker"]')).toHaveLength(4);
  } finally {
    act(() => root.unmount());
    node.remove();
    jest.useRealTimers();
    delete global.fetch;
    delete global.IS_REACT_ACT_ENVIRONMENT;
  }
});
