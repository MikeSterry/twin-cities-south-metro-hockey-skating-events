import { MapContainer, TileLayer, Marker, Popup } from "react-leaflet";
import L from "leaflet";
import { arenaCoordinates } from "./arenaCoordinates";

// Fix Leaflet's default icon path issue with CRA/webpack
delete L.Icon.Default.prototype._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl:
    "https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon-2x.png",
  iconUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png",
  shadowUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png",
});

function formatTime(value) {
  return new Date(value.replace(" ", "T")).toLocaleString(undefined, {
    weekday: "short",
    hour: "numeric",
    minute: "2-digit",
  });
}

function groupEventsByArena(events) {
  const groups = new Map();
  events.forEach((event) => {
    const name = event.arena.name;
    const coords = arenaCoordinates[name];
    if (!coords) return;
    const key = coords.join(",");
    if (!groups.has(key)) {
      groups.set(key, { key, city: event.arena.address.city, coords, names: new Set(), events: [] });
    }
    const group = groups.get(key);
    group.names.add(name);
    group.events.push(event);
  });
  return [...groups.values()];
}

export default function MapView({ events }) {
  const arenas = groupEventsByArena(events);
  if (!arenas.length) return <p role="status">No map locations available. Try the list view.</p>;

  return (
    <div className="map-container">
      <MapContainer
        key={arenas.map((arena) => arena.key).sort().join(";")}
        bounds={arenas.map((arena) => arena.coords)}
        boundsOptions={{ padding: [30, 30], maxZoom: 14 }}
        style={{ height: "100%", width: "100%" }}
      >
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />
        {arenas.map((arena) => (
          <Marker key={arena.key} position={arena.coords}>
            <Popup maxHeight={260}>
              <p className="map-popup-title">{[...arena.names].join(" / ")}</p>
              <p className="map-popup-city">{arena.city}</p>
              <ul className="map-popup-events">
                {arena.events.map((event, i) => (
                  <li key={i} className="map-popup-event">
                    {arena.names.size > 1 && <div>{event.arena.name}</div>}
                    <span
                      className={`map-popup-badge ${
                        event.event_type === "Open Skate"
                          ? "map-popup-badge--skate"
                          : "map-popup-badge--puck"
                      }`}
                    >
                      {event.event_type}
                    </span>
                    {formatTime(event.start_time)} –{" "}
                    {formatTime(event.end_time)}
                    {event.cost?.cost != null && ` · $${event.cost.cost}`}
                  </li>
                ))}
              </ul>
            </Popup>
          </Marker>
        ))}
      </MapContainer>
    </div>
  );
}
