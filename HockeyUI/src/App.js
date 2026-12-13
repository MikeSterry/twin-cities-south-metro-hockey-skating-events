import { useEffect, useMemo, useState } from "react";
import EventList from "./EventList";
import { Footer } from "./Footer";
import { minnesotaToday, scheduleWeek, selectedDays } from "./scheduleDates";
import MapView from "./MapView";

const API_URL = process.env.REACT_APP_API_URL || "/api/get_events";

const shortcuts = [
  ["", "All 7 days"], ["today", "Today"], ["tomorrow", "Tomorrow"], ["weekend", "Weekend"],
];

function getInitialTheme() {
  const saved = localStorage.getItem("theme");
  if (saved === "dark" || saved === "light") return saved;
  return window.matchMedia("(prefers-color-scheme: dark)").matches
    ? "dark"
    : "light";
}

function getInitialFilters() {
  const params = new URLSearchParams(window.location.search);
  return {
    city: params.get("city") || "",
    date: params.get("date") || "",
    type: params.get("type") || "",
    sort: params.get("sort") || "time",
  };
}

function App() {
  const initial = getInitialFilters();
  const [today, setToday] = useState(() => minnesotaToday());
  const week = useMemo(() => scheduleWeek(today), [today]);
  const [events, setEvents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [filterCity, setFilterCity] = useState(initial.city);
  const [filterDate, setFilterDate] = useState(initial.date);
  const [filterType, setFilterType] = useState(initial.type);
  const [sortBy, setSortBy] = useState(initial.sort);
  const [viewMode, setViewMode] = useState("list");
  const [theme, setTheme] = useState(getInitialTheme);

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
    localStorage.setItem("theme", theme);
  }, [theme]);

  function toggleTheme() {
    setTheme((prev) => (prev === "dark" ? "light" : "dark"));
  }

  // Sync filter state to URL
  useEffect(() => {
    const params = new URLSearchParams();
    if (filterCity) params.set("city", filterCity);
    if (filterDate) params.set("date", filterDate);
    if (filterType) params.set("type", filterType);
    if (sortBy && sortBy !== "time") params.set("sort", sortBy);
    const qs = params.toString();
    const url = window.location.pathname + (qs ? `?${qs}` : "");
    window.history.replaceState(null, "", url);
  }, [filterCity, filterDate, filterType, sortBy]);

  useEffect(() => {
    const timer = setInterval(() => setToday(minnesotaToday()), 60000);
    return () => clearInterval(timer);
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    setError(null);
    fetch(API_URL, { signal: controller.signal })
      .then((res) => {
        if (!res.ok) throw new Error("Could not load schedule");
        return res.json();
      })
      .then((data) => {
        setEvents(data);
        setLoading(false);
      })
      .catch((err) => {
        if (err.name === "AbortError") return;
        setError("Failed to load events");
        setLoading(false);
      });
    return () => controller.abort();
  }, [today]);

  const cities = useMemo(
    () =>
      [...new Set(events.map((e) => e.arena.address.city))].sort(),
    [events]
  );

  const isShortcut = shortcuts.some(([value]) => value === filterDate);
  const outsideWeek = !isShortcut && !week.some((day) => day.value === filterDate);

  const filteredEvents = useMemo(() => {
    const dates = new Set(selectedDays(week, filterDate).map((day) => day.value));
    const filtered = events.filter((e) => {
      if (filterCity && e.arena.address.city !== filterCity) return false;
      if (!dates.has(e.start_time.slice(0, 10))) return false;
      if (filterType && e.event_type !== filterType) return false;
      return true;
    });
    if (sortBy === "cost-asc") {
      return [...filtered].sort(
        (a, b) => (a.cost?.cost ?? Infinity) - (b.cost?.cost ?? Infinity)
      );
    }
    if (sortBy === "cost-desc") {
      return [...filtered].sort(
        (a, b) => (b.cost?.cost ?? -1) - (a.cost?.cost ?? -1)
      );
    }
    return filtered;
  }, [events, week, filterCity, filterDate, filterType, sortBy]);

  const hasActiveFilter = filterCity || filterDate || filterType || sortBy !== "time";

  function clearFilters() {
    setFilterCity("");
    setFilterDate("");
    setFilterType("");
    setSortBy("time");
  }

  if (loading)
    return (
      <div className="container">
        <div className="state-message">
          <p className="loading-dots">Loading events…</p>
        </div>
      </div>
    );

  if (error)
    return (
      <div className="container">
        <div className="state-message state-message--error">
          <p>{error}</p>
        </div>
      </div>
    );

  return (
    <div>
      <div className="container">
        <div className="hero">
          <img
            className="hero-banner"
            src="images/banner.jpg"
            alt="Hockey goalie guarding the net"
          />
          <button
            className="theme-toggle"
            onClick={toggleTheme}
            aria-label={`Switch to ${theme === "dark" ? "light" : "dark"} mode`}
          >
            {theme === "dark" ? "\u2600\uFE0F" : "\uD83C\uDF19"}
          </button>
          <div className="hero-overlay">
            <h1 className="hero-title">
              Twin Cities South Metro: Upcoming Hockey &amp; Skating Events
            </h1>
          </div>
        </div>
        <section className="schedule-days" aria-label="Schedule dates">
          <div className="date-shortcuts" role="group" aria-label="Quick dates">
            {shortcuts.map(([value, label]) => (
              <button
                key={label}
                className="date-choice"
                aria-pressed={filterDate === value}
                onClick={() => setFilterDate(value)}
              >
                {label}
              </button>
            ))}
          </div>
          <select
            id="filter-date"
            aria-label="Choose a date in the next seven days"
            className="filter-select"
            value={filterDate}
            onChange={(e) => setFilterDate(e.target.value)}
          >
            {shortcuts.map(([value, label]) => (
              <option key={label} value={value}>
                {value ? label : week[0].label + " – " + week[6].label}
              </option>
            ))}
            {outsideWeek && <option value={filterDate}>Outside this week</option>}
            <optgroup label="Choose a date">
              {week.map((day) => (
                <option key={day.value} value={day.value}>{day.label}</option>
              ))}
            </optgroup>
          </select>
          <span className="schedule-zone">Central time</span>
        </section>
        <div className="filter-bar">
          <div className="filter-group">
            <label className="filter-label" htmlFor="filter-city">City</label>
            <select
              id="filter-city"
              className="filter-select"
              value={filterCity}
              onChange={(e) => setFilterCity(e.target.value)}
            >
              <option value="">All Cities</option>
              {cities.map((city) => (
                <option key={city} value={city}>{city}</option>
              ))}
            </select>
          </div>

          <div className="filter-group">
            <span className="filter-label">Event Type</span>
            <div className="filter-chips">
              {["", "Open Skate", "Stick and Puck"].map((type) => (
                <button
                  key={type}
                  className={`filter-chip${filterType === type ? " filter-chip--active" : ""}`}
                  onClick={() => setFilterType(type)}
                >
                  {type || "All"}
                </button>
              ))}
            </div>
          </div>

          <div className="filter-group">
            <label className="filter-label" htmlFor="filter-sort">Sort</label>
            <select
              id="filter-sort"
              className="filter-select"
              value={sortBy}
              onChange={(e) => setSortBy(e.target.value)}
            >
              <option value="time">Time</option>
              <option value="cost-asc">Cost: Low to High</option>
              <option value="cost-desc">Cost: High to Low</option>
            </select>
          </div>

          <div className="filter-summary">
            <span aria-live="polite">
              Showing {filteredEvents.length} of {events.length} events
            </span>
            {hasActiveFilter && (
              <button className="filter-clear" onClick={clearFilters}>
                Clear filters
              </button>
            )}
            <div className="view-toggle">
              <button
                className={`view-toggle-btn${viewMode === "list" ? " view-toggle-btn--active" : ""}`}
                onClick={() => setViewMode("list")}
                aria-label="List view"
              >
                ☰
              </button>
              <button
                className={`view-toggle-btn${viewMode === "map" ? " view-toggle-btn--active" : ""}`}
                onClick={() => setViewMode("map")}
                aria-label="Map view"
              >
                🗺
              </button>
            </div>
          </div>
        </div>

        {filteredEvents.length === 0 ? (
          <div className="state-message" role="status">
            <p>{outsideWeek ? "That date is outside the next seven days." : "No sessions match these filters."}</p>
            {hasActiveFilter && (
              <button className="filter-clear" onClick={clearFilters}>Show all seven days</button>
            )}
          </div>
        ) : viewMode === "map" ? (
          <MapView events={filteredEvents} />
        ) : (
          <EventList events={filteredEvents} />
        )}
      </div>
      <Footer />
    </div>
  );
}

export default App;
