// Food Map: a little database of food places (destinations, F09) with a map view,
// a list view (the Logbook, with grouping), filters, and a visit history per place.
import { $, $$, esc, toast, openModal, confirmBox, stars, priceTag, fmtDate, today, ratingInput, priceInput, safeColor, busy, onSave, firstGraphemes, limitGraphemes, safeUrl, clickable, own, stampHTML, INK_COLOURS, swatchesHTML, pickSwatch } from "./ui.js";
import { DEFAULT_MAP_CENTER, DEFAULT_MAP_ZOOM } from "./config.js";
import { checkTracked } from "./achievements.js";
import { MAX_PHOTOS, shrinkPhoto, thumbsHTML, wireThumbs } from "./photos.js";
import { listMyPlaces, savePlace, deletePlace } from "./private.js";
import { icon } from "./icons.js";

export const CATEGORIES = {
  "Restaurant": "🍽️", "Food truck": "🚚", "Café": "☕", "Bakery": "🥐", "BBQ": "🍖",
  "Tacos": "🌮", "Pizza": "🍕", "Sushi": "🍣", "Ramen": "🍜", "Burgers": "🍔",
  "Dessert": "🍦", "Bar": "🍸", "Brewery": "🍺", "Market": "🛒", "Other": "📍",
};
// F09: labels only; the keys are stored data and stay
export const STATUSES = { visited: "✅ Been there", wishlist: "📌 Want to try", regular: "🏠 Common destination", nope: "🚫 No return ticket" };
const count = (n, one, many) => `${n} ${n === 1 ? one : many}`;
// W1: real plurals ("1 visit", "3 visits"), never "visit(s)"
const visitWord = (n) => count(n, "visit", "visits");
const PIN_COLORS = INK_COLOURS.map(([c]) => c); // D1: muted inks (names in ui.js)

/** D3: a destination's map pin: a small round stamp filled with its own colour (cream ring, darker
 *  edge), its emoji inside, and a short point at the bottom that marks the exact spot (the anchor).
 *  Used by the Food map, the add form's small map and a passport's map. Needs Leaflet (window.L). */
export function pinIcon(p) {
  return L.divIcon({ className: "pin-icon", iconSize: [28, 35], iconAnchor: [14, 35], popupAnchor: [0, -33],
    html: `<span class="place-pin" style="--pin:${safeColor(p.color)}"><span>${esc(p.emoji || own(CATEGORIES, p.category) || "📍")}</span></span>` });
}
/** D3: price, rating and category on one mono line (the visa page's meta line). */
export const metaLine = (p) => [priceTag(p.price), stars(p.rating), p.category ? `<span>${esc(p.category)}</span>` : ""]
  .filter(Boolean).join(`<span class="sep" aria-hidden="true"> · </span>`);
/** D3: address, website and phone as rows with drawn icons (details window and a friend's place). */
export function placeFields(p) {
  const q = p.lat != null ? `${p.lat},${p.lng}` : encodeURIComponent(p.address || p.name);
  const rows = [
    p.address ? `<li>${icon("map-pin")}<span>${esc(p.address)} · <a target="_blank" rel="noopener" href="https://www.google.com/maps/search/?api=1&query=${q}">Directions ↗</a></span></li>` : "",
    safeUrl(p.website) ? `<li>${icon("link")}<a target="_blank" rel="noopener" href="${esc(safeUrl(p.website))}">${esc(p.website)}</a></li>` : "",
    p.phone ? `<li>${icon("phone")}<span>${esc(p.phone)}</span></li>` : "",
  ].join("");
  return rows ? `<ul class="visa-fields">${rows}</ul>` : "";
}
export const tagChips = (tags) => (tags || []).length ? `<div class="visa-tags">${tags.map(t => `<span class="chip">#${esc(t)}</span>`).join("")}</div>` : "";

const pref = (k, d) => { try { return localStorage.getItem("tq-food-" + k) ?? d; } catch { return d; } };
const setPref = (k, v) => { try { localStorage.setItem("tq-food-" + k, v); } catch { /* ignore */ } };
const dropPref = (k) => { try { localStorage.removeItem("tq-food-" + k); } catch { /* ignore */ } };
// Q06: "food  TRUCK" and "Foodtruck" are the same category as "Food truck". Returns the
// existing spelling when the typed one matches it ignoring case and spaces: a built-in
// category first, otherwise the spelling most of Dan's other places use. Else the typed text.
const catKey = (c) => c.toLowerCase().replace(/\s+/g, "");
export function matchCategory(typed, otherPlaces) {
  const k = catKey(typed);
  if (!k) return typed;
  const builtIn = Object.keys(CATEGORIES).find(c => catKey(c) === k);
  if (builtIn) return builtIn;
  const counts = new Map();
  for (const p of otherPlaces) if (p.category && catKey(p.category) === k) counts.set(p.category, (counts.get(p.category) || 0) + 1);
  return [...counts].sort((a, b) => b[1] - a[1])[0]?.[0] ?? typed;
}

const NO_FILTERS = { qText: "", category: "", price: "", minRating: "0", status: "", tag: "", fav: false };

// Q03: the saved filters, checked against what's possible now. A value that no longer fits
// (a category or tag with no places, a damaged saved copy) falls back to "Any".
function savedFilters(places) {
  let s = {};
  try { s = JSON.parse(pref("filters", "{}")) || {}; } catch { /* damaged: ignore */ }
  const str = (v) => (typeof v === "string" ? v : "");
  const pick = (v, ok) => (ok.includes(str(v)) ? str(v) : "");
  const cats = [...Object.keys(CATEGORIES), ...places.map(p => p.category).filter(Boolean)];
  const tags = places.flatMap(p => p.tags || []);
  return {
    qText: str(s.qText).slice(0, 200),
    category: pick(s.category, cats),
    price: pick(s.price, ["0", "1", "2", "3", "4"]),
    minRating: pick(s.minRating, ["3", "4", "5"]) || "0",
    status: pick(s.status, Object.keys(STATUSES)),
    tag: pick(s.tag, tags),
    fav: s.fav === true,
  };
}

export async function renderFood(view, ctx) {
  const { store, user } = ctx;
  // Q17: my places with my private notes and amounts put back in
  let privWarned = false;
  const privFail = () => { if (!privWarned) { privWarned = true; toast("Your private notes couldn't load right now", 5000); } };
  let places = await listMyPlaces(store, user.uid, privFail);
  if (!view.isConnected) return; // B01: left this page while it loaded
  let mode = pref("mode", "map");
  const saved = savedFilters(places); // Q03
  const f = { ...saved, q: saved.qText.trim().toLowerCase(), sort: pref("sort", "recent"), group: pref("group", "none") };
  const saveFilters = () => setPref("filters", JSON.stringify(
    Object.fromEntries(Object.keys(NO_FILTERS).map(k => [k, f[k]])))); // Q03
  let map = null, layer = null, showFilters = false;
  // F04: the place a list tap should show on the map, and the card to scroll back to in List view
  let focusId = null, backToId = null;

  view.classList.add("food-page"); // D3
  view.innerHTML = `
    <div class="toolbar food-tools">
      <div class="seg-icons" role="group" aria-label="View">
        <button type="button" data-mode="map" aria-pressed="false">${icon("map")}<span class="tool-label">Map</span></button>
        <button type="button" data-mode="list" aria-pressed="false">${icon("book-open")}<span class="tool-label">Logbook</span></button>
      </div>
      <input class="grow" type="search" id="f-q" aria-label="Search destinations" placeholder="Search name, address, notes, dishes…" />
      <button type="button" class="btn tool-btn" id="f-toggle" aria-expanded="false" aria-controls="filters">${icon("sliders-horizontal")}<span class="tool-label">Filters</span> <span id="f-count" class="badge" hidden></span></button>
      <button type="button" class="btn btn-add add-fab" id="add-place" aria-label="Add a destination">${icon("plus")}<span class="tool-label">Add a destination</span></button>
    </div>
    <div class="filters" id="filters" hidden>
      <label class="field">Category<select id="f-category"></select></label>
      <label class="field">Price<select id="f-price"><option value="">Any</option><option value="1">$</option><option value="2">$$</option><option value="3">$$$</option><option value="4">$$$$</option><option value="0">Unknown</option></select></label>
      <label class="field">Min rating<select id="f-minRating"><option value="0">Any</option><option value="3">★★★+</option><option value="4">★★★★+</option><option value="5">★★★★★</option></select></label>
      <label class="field">Status<select id="f-status"><option value="">Any</option>${Object.entries(STATUSES).map(([k, v]) => `<option value="${k}">${v}</option>`).join("")}</select></label>
      <label class="field">Tag<select id="f-tag"></select></label>
      <label class="field">Sort<select id="f-sort">
        <option value="recent">Recently updated</option><option value="name">Name A–Z</option>
        <option value="rating">Highest rated</option><option value="visits">Most visited</option>
        <option value="lastVisit">Last visited</option><option value="priceLow">Cheapest</option><option value="priceHigh">Priciest</option></select></label>
      <label class="field">Group list by<select id="f-group">
        <option value="none">No grouping</option><option value="category">Category</option><option value="status">Status</option>
        <option value="price">Price</option><option value="tag">Tag</option><option value="rating">Rating</option></select></label>
      <label class="field filters-check"><input type="checkbox" id="f-fav" /> 💖 Favorites only</label>
      <button class="btn btn-sm btn-ghost" id="f-clear">Clear filters</button>
    </div>
    <div class="stat-strip" id="food-stats"></div>
    <div id="food-body"></div>`;

  /* ---------- filter controls ---------- */
  const fillSelects = () => {
    const cats = [...new Set([...Object.keys(CATEGORIES), ...places.map(p => p.category).filter(Boolean)])];
    $("#f-category").innerHTML = `<option value="">Any</option>` + cats.map(c => `<option ${c === f.category ? "selected" : ""}>${esc(c)}</option>`).join("");
    const tags = [...new Set(places.flatMap(p => p.tags || []))].sort();
    $("#f-tag").innerHTML = `<option value="">Any</option>` + tags.map(t => `<option ${t === f.tag ? "selected" : ""}>${esc(t)}</option>`).join("");
  };
  fillSelects();
  $("#f-sort").value = f.sort; $("#f-group").value = f.group;
  // Q03: show the restored filters in their controls
  for (const k of ["price", "minRating", "status"]) $("#f-" + k).value = f[k];
  $("#f-fav").checked = f.fav; $("#f-q").value = f.qText;
  for (const k of ["category", "price", "minRating", "status", "tag", "sort", "group"]) {
    $("#f-" + k).onchange = (e) => {
      f[k] = e.target.value;
      if (k === "sort" || k === "group") setPref(k, f[k]); else saveFilters();
      draw();
    };
  }
  $("#f-fav").onchange = (e) => { f.fav = e.target.checked; saveFilters(); draw(); };
  $("#f-q").oninput = (e) => { f.qText = e.target.value; f.q = f.qText.trim().toLowerCase(); saveFilters(); draw(); };
  $("#f-toggle").onclick = () => { showFilters = !showFilters; $("#filters").hidden = !showFilters; $("#f-toggle").setAttribute("aria-expanded", String(showFilters)); };
  $("#f-clear").onclick = () => {
    Object.assign(f, NO_FILTERS, { q: "" });
    dropPref("filters"); // Q03: forget the saved copy too
    $("#f-q").value = ""; $("#f-fav").checked = false;
    for (const k of ["category", "price", "minRating", "status", "tag"]) $("#f-" + k).value = f[k];
    draw();
  };
  $$("[data-mode]", view).forEach(b => b.onclick = () => { mode = b.dataset.mode; setPref("mode", mode); draw(); });
  $("#add-place").onclick = () => editPlace(null);

  /* ---------- filtering / sorting ---------- */
  const lastVisit = (p) => (p.visits || []).reduce((m, v) => v.date > m ? v.date : m, "");
  function filtered() {
    let out = places.filter(p => {
      if (f.category && p.category !== f.category) return false;
      if (f.price !== "" && String(p.price || 0) !== f.price) return false;
      if (+f.minRating && (p.rating || 0) < +f.minRating) return false;
      if (f.status && p.status !== f.status) return false;
      if (f.tag && !(p.tags || []).includes(f.tag)) return false;
      if (f.fav && !p.favorite) return false;
      if (f.q) {
        const hay = [p.name, p.address, p.notes, p.category, ...(p.tags || []), ...(p.visits || []).flatMap(v => [v.note, v.dish])].join(" ").toLowerCase();
        if (!hay.includes(f.q)) return false;
      }
      return true;
    });
    const by = {
      recent: (a, b) => (b.updatedAt || 0) - (a.updatedAt || 0),
      name: (a, b) => a.name.localeCompare(b.name),
      rating: (a, b) => (b.rating || 0) - (a.rating || 0),
      visits: (a, b) => (b.visits?.length || 0) - (a.visits?.length || 0),
      lastVisit: (a, b) => lastVisit(b).localeCompare(lastVisit(a)),
      priceLow: (a, b) => (a.price || 9) - (b.price || 9),
      priceHigh: (a, b) => (b.price || 0) - (a.price || 0),
    }[f.sort];
    return out.sort(by);
  }
  const activeFilterCount = () => ["category", "price", "status", "tag"].filter(k => f[k] !== "").length + (+f.minRating ? 1 : 0) + (f.fav ? 1 : 0);

  /* ---------- draw ---------- */
  function draw() {
    $$("[data-mode]", view).forEach(b => { b.classList.toggle("active", b.dataset.mode === mode); b.setAttribute("aria-pressed", String(b.dataset.mode === mode)); });
    view.classList.toggle("food-map-mode", mode === "map"); // D3: the map fills the screen down to the tab bar
    const n = activeFilterCount();
    $("#f-count").hidden = !n; $("#f-count").textContent = n;
    const list = filtered();
    const visits = places.reduce((s, p) => s + (p.visits?.length || 0), 0);
    const spent = places.reduce((s, p) => s + (p.visits || []).reduce((t, v) => t + (+v.spent || 0), 0), 0);
    $("#food-stats").innerHTML = `
      <div class="stat"><b>${places.length}</b><span>${places.length === 1 ? "destination" : "destinations"}</span></div>
      <div class="stat"><b>${visits}</b><span>${visits === 1 ? "visit logged" : "visits logged"}</span></div>
      <div class="stat"><b>${places.filter(p => p.status === "wishlist").length}</b><span>on wishlist</span></div>
      <div class="stat"><b>$${Math.round(spent)}</b><span>spent</span></div>`;
    const body = $("#food-body");
    if (mode === "map") drawMap(body, list);
    else { destroyMap(); drawList(body, list); }
  }

  function destroyMap() { if (map) { map.remove(); map = null; layer = null; } }

  function drawMap(body, list) {
    let fit = false;
    if (!map) {
      fit = true;
      body.innerHTML = `<div class="map-wrap"><div id="food-map"></div><div class="map-hint"><span class="hint-mouse">Click ${icon("map-pin")} Drop pin here, or right-click the map, to add a destination</span><span class="hint-touch">Tap ${icon("map-pin")} Drop pin here to add a destination</span></div><div class="map-actions"><button type="button" class="btn btn-sm" id="near-me">${icon("locate-fixed")}Near me</button><button type="button" class="btn btn-sm" id="drop-pin">${icon("map-pin")}Drop pin here</button></div></div>`;
      if (!window.L) { body.innerHTML = `<div class="empty"><div class="big">🗺️</div>Map library couldn't load (offline?). Try the Logbook.</div>`; return; }
      // D3: the credit sits bottom left, clear of the round Add button on phones
      map = L.map("food-map", { attributionControl: false }).setView(DEFAULT_MAP_CENTER, DEFAULT_MAP_ZOOM);
      L.control.attribution({ position: "bottomleft" }).addTo(map);
      L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", { maxZoom: 19, attribution: "© OpenStreetMap" }).addTo(map);
      layer = L.featureGroup().addTo(map);
      map.on("contextmenu", (e) => editPlace(null, { lat: e.latlng.lat, lng: e.latlng.lng }));
      // F06: remember where the map is looking, so a new place's form (and its name search) starts there
      map.on("moveend", () => { const c = map.getCenter(); setPref("view", JSON.stringify([c.lat, c.lng, map.getZoom()])); });
      // B19: iPhone Safari has no long-press contextmenu, so a button adds a place at the map's center
      $("#drop-pin", body).onclick = () => { if (!map) return; const c = map.getCenter(); editPlace(null, { lat: c.lat, lng: c.lng }); };
      // Q04: center the map on where Dan is (then Drop pin here adds a place there)
      $("#near-me", body).onclick = (e) => busy(e.currentTarget, async () => {
        const at = await myLocation();
        if (at && map) map.setView([at.lat, at.lng], 16, { animate: false });
      });
      setTimeout(() => $(".map-hint", body)?.remove(), 5000);
      map.on("popupopen", () => $(".map-hint", body)?.remove()); // D3: the hint would sit over the popup
      setTimeout(() => map?.invalidateSize(), 50);
    }
    layer.clearLayers();
    // D3: popups open clear of the Near me / Drop pin buttons (two rows on a 320 px phone)
    const padTop = Math.round(($(".map-actions", body)?.getBoundingClientRect().height || 44) + 20);
    const pinned = list.filter(p => p.lat != null && p.lng != null);
    let focusMarker = null, focusPlace = null, focusOpen = null, reopen = null;
    for (const p of pinned) {
      const m = L.marker([p.lat, p.lng], { icon: pinIcon(p), title: p.name }).addTo(layer); // D3
      const pop = document.createElement("div");
      pop.className = "visa-pop"; // D3: a small visa page
      pop.innerHTML = `<h3 class="visa-name">${esc(p.emoji || own(CATEGORIES, p.category) || "📍")} ${esc(p.name)}</h3>
        <div class="visa-meta">${metaLine(p)}</div>
        ${statusPick(p)}
        <div class="pop-actions">
          <button class="btn btn-sm btn-primary" data-pop="open">Open</button>
          <button class="btn btn-sm btn-blue" data-pop="visit">${icon("plus")}Log visit</button>
          <button class="btn btn-sm" data-pop="fix">${icon("pencil")}Fix details</button></div>`;
      pop.querySelector("[data-pop=open]").onclick = () => showPlace(p);
      pop.querySelector("[data-pop=visit]").onclick = () => { map?.closePopup(); showPlace(p, { logVisit: true }); }; // Q02
      pop.querySelector("[data-pop=fix]").onclick = () => { map?.closePopup(); editPlace(p); }; // F05
      wireStatus(pop, p); // F05
      // F05: the popup is taller now; keep it clear of the zoom, Near me and Drop pin buttons at the map's top
      m.bindPopup(pop, { autoPanPaddingTopLeft: [10, padTop], minWidth: 236, maxWidth: 272 });
      if (p.id === focusId) { focusMarker = m; focusPlace = p; focusOpen = pop.querySelector("[data-pop=open]"); }
      if (p.id === reopenId) reopen = { m, pop };
    }
    focusId = null;
    // B01: no zoom animation on first view; removing a map mid-animation throws in Leaflet.
    if (focusMarker) {
      // F04: a tapped list card: center on its pin at zoom 16 and open its popup
      map.setView([focusPlace.lat, focusPlace.lng], 16, { animate: false });
      focusMarker.openPopup();
      $(".map-wrap", body)?.scrollIntoView({ block: "center" });
      focusOpen?.focus({ preventScroll: true }); // the tapped card is gone; keep keyboard focus on the popup (WCAG 2.4.3)
    } else if (reopen) {
      // F05: a status change redrew the pins; open the same popup again, focus on the new status
      reopen.m.openPopup();
      reopen.pop.querySelector("[aria-pressed=true]")?.focus({ preventScroll: true });
    } else if (fit && pinned.length) map.fitBounds(layer.getBounds().pad(0.2), { maxZoom: 15, animate: false });
    const missing = list.length - pinned.length;
    $(".map-missing", body)?.remove();
    if (missing) body.insertAdjacentHTML("beforeend", `<p class="muted map-missing">📍 ${count(missing, "destination has", "destinations have")} no map location — edit ${missing === 1 ? "it" : "them"} to add one, or check the Logbook.</p>`);
  }

  // D3: a Logbook card is a visa page: the name in Fraunces, one mono meta line, the status as a rubber-ink
  // stamp at the top right, notes in italic serif, tags as mono chips, and the last visit as a dashed entry line
  function card(p) {
    const lv = lastVisit(p), n = p.visits?.length || 0;
    const stamp = stampHTML(p.status, own(STATUSES, p.status));
    return `<article class="card place-card visa" data-id="${esc(p.id)}" style="--c:${safeColor(p.color)}">
      <div class="visa-head">
        <h3 class="visa-name"><span class="visa-emoji">${esc(p.emoji || own(CATEGORIES, p.category) || "📍")}</span>${esc(p.name)}</h3>
        ${p.favorite ? `<span class="fav">💖</span>` : ""}
        ${stamp ? `<div class="visa-stamp">${stamp}</div>` : ""}
      </div>
      <div class="visa-meta">${metaLine(p)}</div>
      ${p.address ? `<div class="addr">${icon("map-pin")}<span>${esc(p.address)}</span></div>` : ""}
      ${p.notes ? `<p class="visa-note">${esc(p.notes.slice(0, 110))}${p.notes.length > 110 ? "…" : ""}</p>` : ""}
      ${tagChips(p.tags)}
      ${n ? `<div class="visa-entry"><span>${visitWord(n)} · Last visit</span> <span class="leader" aria-hidden="true"></span> <span>${fmtDate(lv)}</span></div>`
          : `<div class="visa-entry is-empty">No visits yet</div>`}
    </article>`;
  }

  function drawList(body, list) {
    if (!places.length) {
      body.innerHTML = `<div class="empty"><div class="big">🍽️</div><p>No destinations yet. Add your first one!</p><button class="btn btn-add" id="empty-add">${icon("plus")}Add a destination</button></div>`;
      $("#empty-add").onclick = () => editPlace(null);
      return;
    }
    if (!list.length) { body.innerHTML = `<div class="empty"><div class="big">🔍</div><p>Nothing matches those filters.</p></div>`; return; }
    const groups = new Map();
    const keyOf = {
      none: () => [""],
      category: p => [`${CATEGORIES[p.category] || "📍"} ${p.category || "Uncategorized"}`],
      status: p => [STATUSES[p.status] || "No status"],
      price: p => [p.price ? "$".repeat(p.price) : "Price unknown"],
      tag: p => (p.tags?.length ? p.tags.map(t => "#" + t) : ["No tags"]),
      rating: p => [p.rating ? "★".repeat(p.rating) : "Not rated"],
    }[f.group];
    for (const p of list) for (const k of keyOf(p)) { if (!groups.has(k)) groups.set(k, []); groups.get(k).push(p); }
    const keys = [...groups.keys()].sort((a, b) => f.group === "price" || f.group === "rating" ? b.localeCompare(a) : a.localeCompare(b));
    body.innerHTML = keys.map(k => `
      ${k ? `<h3 class="group-title">${esc(k)} <span class="badge count">${groups.get(k).length}</span></h3>` : ""}
      <div class="grid-cards">${groups.get(k).map(card).join("")}</div>`).join("");
    $$(".place-card", body).forEach(el => clickable(el, () => showOnMap(places.find(p => p.id === el.dataset.id)))); // B18, F04
    // F04: coming back from a list tap, scroll to the card that was tapped
    const back = backToId && $$(".place-card", body).find(el => el.dataset.id === backToId);
    backToId = null;
    if (back) { back.scrollIntoView({ block: "center" }); back.focus({ preventScroll: true }); }
  }

  // F04: a card with a pin switches to the Map (remembered, like the Map button), flies there and opens its popup;
  // a card with no pin opens its details as before
  function showOnMap(p) {
    if (!p) return;
    if (p.lat == null || p.lng == null || !window.L) { showPlace(p); return; }
    focusId = backToId = p.id;
    mode = "map"; setPref("mode", mode);
    draw();
  }

  // F05: the four statuses as one-tap buttons; the current one is pressed
  const statusPick = (p) => `<div class="status-pick" role="group" aria-label="Status">${Object.entries(STATUSES).map(([k, v]) =>
    `<button type="button" class="btn btn-sm${k === p.status ? " btn-primary" : ""}" data-status="${k}" aria-pressed="${k === p.status}">${esc(v)}</button>`).join("")}</div>`;
  // busy() disables the button while saving, which drops keyboard focus. The details view puts it back on the
  // pressed status (WCAG 2.4.3); the map popup is redrawn and drawMap focuses the new one instead.
  const wireStatus = (root, p, { refocus = false } = {}) => $$("[data-status]", root).forEach(b => b.onclick = () => busy(b, () => setStatus(p.id, b.dataset.status))
    .then(() => { if (refocus && b.isConnected) $("[aria-pressed=true]", root)?.focus({ preventScroll: true }); }));
  const markStatus = (root, status) => $$("[data-status]", root).forEach(b => {
    const on = b.dataset.status === status;
    b.setAttribute("aria-pressed", String(on)); b.classList.toggle("btn-primary", on);
  });
  let reopenId = null; // F05: the map popup to open again after a status change

  // F05: save a status at once, with Undo in the toast. No feed post (Dan): F11 handles the feed.
  async function setStatus(id, status, { undo = true } = {}) {
    try {
      const cur = places.find(x => x.id === id);
      if (!cur || cur.status === status) return;
      const old = cur.status || "wishlist";
      await savePlace(store, cur, { status }); // Q17
      if (placePopup?.id === id) placePopup.setStatus(status);
      reopenId = id;
      await reload();
      reopenId = null;
      checkTracked(ctx); // Q10: Been there may reach a goal
      if (undo) toast(`Marked ${STATUSES[status]}`, 6000, { label: "Undo", run: () => setStatus(id, old, { undo: false }) });
      else toast("Status put back ↩️");
    } catch (err) {
      reopenId = null;
      console.warn("Status not saved", err);
      toast("Couldn't save the status. Try again.");
    }
  }

  async function reload() {
    places = await listMyPlaces(store, user.uid, privFail);
    if (!view.isConnected) return; // B01
    fillSelects();
    draw();
  }

  /* ---------- place detail ---------- */
  let placePopup = null; // Q01: { id, close } of the open place popup, so Undo can refresh it

  // Q01: put a deleted visit back. Uses the latest saved copy of the place, so visits logged
  // since the delete are kept; does nothing if the visit is already there.
  async function undoVisit(placeId, visit, photos = []) {
    try {
      await reload();
      const cur = places.find(x => x.id === placeId);
      if (!cur) { toast("That destination was deleted, so the visit can't come back"); return; }
      if ((cur.visits || []).some(v => v.id === visit.id)) return;
      await savePlace(store, cur, { visits: [...(cur.visits || []), visit] }); // Q17
      for (const ph of photos) await store.addPhoto(ph); // P01: same ids, so nothing is doubled
      toast("Visit restored ↩️");
      await reload();
      if (placePopup?.id === placeId) { placePopup.close(); showPlace(places.find(x => x.id === placeId)); }
    } catch (err) {
      console.warn("Undo failed", err);
      toast("Couldn't bring the visit back. Check your connection, then log it again."); // W1: no "Please"
    }
  }

  function showPlace(p, { logVisit = false } = {}) {
    let pbody = null; // F05: so a status change can update this view in place
    const close = openModal({
      focus: logVisit ? "#visit-form [name=dish]" : undefined, // Q02: straight to the visit form
      onClose: () => { if (placePopup?.close === close) placePopup = null; },
      title: `${p.emoji || CATEGORIES[p.category] || "📍"} ${p.name}`,
      render(body, close) {
        const visits = [...(p.visits || [])].sort((a, b) => b.date.localeCompare(a.date));
        const spent = visits.reduce((s, v) => s + (+v.spent || 0), 0);
        // D3: the details window is a visa page too: mono meta line, the status picker, drawn-icon rows,
        // notes in italic serif, and the History as dashed entry lines with mono dates
        body.innerHTML = `
          <div class="visa-meta visa-meta-lg">${metaLine(p)}${p.favorite ? `<span class="sep" aria-hidden="true"> · </span><span>💖 Favorite</span>` : ""}</div>
          ${statusPick(p)}
          ${placeFields(p)}
          ${tagChips(p.tags)}
          ${p.notes ? `<h3 class="section-title">Notes</h3><p class="visa-note" style="white-space:pre-wrap">${esc(p.notes)}</p>` : ""}
          ${p.private ? `<p class="muted private-note">🔒 Only me: your notes and amounts spent here are private.</p>` : ""}
          <h3 class="section-title">History <span class="badge">${visitWord(visits.length)} · $${Math.round(spent)}</span></h3>
          <form id="visit-form" class="card" style="background:var(--paper-2);box-shadow:none">
            <div class="row">
              <label class="field">Date<input type="date" name="date" value="${today()}" required /></label>
              <label class="field">Spent ($)<input type="number" name="spent" min="0" step="0.01" placeholder="0" /></label>
            </div>
            <label class="field">What did you have?<input name="dish" placeholder="Brisket, 2 tacos al pastor…" /></label>
            <label class="field">Notes<input name="note" placeholder="Vibe, who you went with, would you go back?" /></label>
            <div class="field">Rating this visit<div id="visit-rating"></div></div>
            <div class="field">Photos <span class="muted" style="font-weight:600">(up to ${MAX_PHOTOS})</span>
              <div id="visit-photos"></div>
              <input type="file" id="photo-input" accept="image/*" multiple hidden />
              <button type="button" class="btn btn-sm" id="photo-add" style="width:fit-content">${icon("camera")}Add photo</button></div>
            <div style="display:flex;gap:8px;align-items:center">
              <button class="btn btn-blue" type="submit" id="visit-submit">${icon("plus")}Log visit</button>
              <button type="button" class="btn btn-sm btn-ghost" id="visit-cancel-edit" hidden>Cancel edit</button></div>
          </form>
          <div id="visits">${visits.map(v => `
            <div class="visit">
              <div class="when"><span class="when-text">${fmtDate(v.date)} ${v.rating ? stars(v.rating) : ""} ${v.spent ? `· $${esc(v.spent)}` : ""}</span>
                <span class="visit-tools"><button class="btn btn-sm btn-ghost" data-edit-visit="${esc(v.id)}" title="Edit visit" aria-label="Edit visit">${icon("pencil")}</button>
                <button class="btn btn-sm btn-ghost" data-del-visit="${esc(v.id)}" title="Delete visit" aria-label="Delete visit">${icon("trash-2")}</button></span></div>
              ${v.dish ? `<div><b>🍴 ${esc(v.dish)}</b></div>` : ""}
              ${v.note ? `<div class="muted">${esc(v.note)}</div>` : ""}
              <div class="visit-photos" data-vid="${esc(v.id)}"></div>
            </div>`).join("") || `<p class="muted">No visits logged yet.</p>`}
          </div>
          <div class="modal-foot">
            <button class="btn btn-danger" id="del-place">Delete</button><span class="spacer"></span>
            <button class="btn" id="edit-place">${icon("pencil")}Fix details</button>
          </div>`;
        let vr = 0;
        ratingInput($("#visit-rating", body), 0, v => vr = v);
        pbody = body; wireStatus(body, p, { refocus: true }); // F05

        // P01: this place's photos (thumbnails), loaded after the popup opens
        let placePhotos = [];
        let pending = [], kept = [], removed = []; // the visit form's photos: new, already saved, to delete
        const photoFind = (id) => [...placePhotos, ...pending].find(ph => (ph.id || ph.key) === id);
        wireThumbs(body, store, photoFind);
        const drawFormPhotos = () => {
          $("#visit-photos", body).innerHTML = thumbsHTML([...kept, ...pending], { removable: true });
          $("#photo-add", body).disabled = kept.length + pending.length >= MAX_PHOTOS;
        };
        const drawVisitPhotos = () => $$(".visit-photos", body).forEach(el => {
          el.innerHTML = thumbsHTML(placePhotos.filter(ph => ph.visitId === el.dataset.vid));
        });
        store.listPhotos({ uid: p.uid, placeId: p.id }).then(list => {
          placePhotos = list.sort((a, b) => (a.createdAt || 0) - (b.createdAt || 0));
          if (body.isConnected) drawVisitPhotos();
        }).catch(err => console.warn("Photos failed to load", err));
        $("#photo-add", body).onclick = () => $("#photo-input", body).click();
        $("#photo-input", body).onchange = (e) => busy($("#photo-add", body), async () => {
          const files = [...e.target.files];
          e.target.value = "";
          const room = MAX_PHOTOS - kept.length - pending.length;
          if (files.length > room) toast(`Up to ${MAX_PHOTOS} photos per visit`);
          for (const f of files.slice(0, Math.max(0, room))) {
            try { pending.push({ key: "new-" + Math.random().toString(36).slice(2), ...(await shrinkPhoto(f)) }); }
            catch (err) { console.warn("Photo couldn't be read", err); toast("Couldn't read that photo. Try a JPEG or PNG."); }
          }
          drawFormPhotos();
        }).finally(drawFormPhotos);
        $("#visit-photos", body).addEventListener("click", (e) => {
          const b = e.target.closest("[data-photo-del]");
          if (!b) return;
          const id = b.dataset.photoDel;
          pending = pending.filter(ph => ph.key !== id);
          const k = kept.find(ph => ph.id === id);
          if (k) { kept = kept.filter(ph => ph !== k); removed.push(k); }
          drawFormPhotos();
        });
        // Saves the form's new photos and deletes removed ones. A failure stops with a toast;
        // the visit itself is already saved.
        const savePhotos = async (visitId) => {
          try {
            for (const ph of removed) await store.removePhoto(ph.id);
            for (const ph of pending) await store.addPhoto({ uid: user.uid, placeId: p.id, visitId, thumb: ph.thumb, data: ph.data, w: ph.w, h: ph.h });
          } catch (err) {
            console.warn("Photo save failed", err);
            toast(err?.code === "local/full" ? err.message : "Couldn't save a photo. Check your connection, then edit the visit to add it again.", 5000);
          }
        };

        // Q08: ✏️ fills the visit form with that visit; saving then replaces it by its id
        let editingId = null;
        const vform = $("#visit-form", body);
        const fillVisitForm = (v) => {
          pending = []; removed = []; // P01
          kept = v ? placePhotos.filter(ph => ph.visitId === v.id) : [];
          drawFormPhotos();
          editingId = v ? v.id : null;
          vform.date.value = v ? v.date : today();
          vform.spent.value = v?.spent ? String(v.spent) : "";
          vform.dish.value = v?.dish || "";
          vform.note.value = v?.note || "";
          vr = v?.rating || 0;
          ratingInput($("#visit-rating", body), vr, x => vr = x);
          $("#visit-submit", body).innerHTML = v ? `${icon("check")}Save visit` : `${icon("plus")}Log visit`; // D3: drawn icons
          $("#visit-cancel-edit", body).hidden = !v;
        };
        $$("[data-edit-visit]", body).forEach(b => b.onclick = () => {
          const v = (p.visits || []).find(x => x.id === b.dataset.editVisit);
          if (!v) return;
          fillVisitForm(v);
          vform.scrollIntoView({ block: "center" });
          vform.dish.focus({ preventScroll: true });
        });
        $("#visit-cancel-edit", body).onclick = () => fillVisitForm(null);

        vform.onsubmit = onSave(async (e) => {
          const fd = Object.fromEntries(new FormData(e.target));
          if (editingId) { // Q08: save over the visit; no feed post, place status unchanged
            const list = p.visits || [];
            if (!list.some(v => v.id === editingId)) { toast("That visit was deleted"); fillVisitForm(null); return; }
            const changes = { date: fd.date, spent: fd.spent ? +fd.spent : 0, dish: fd.dish.trim(), note: fd.note.trim(), rating: vr };
            await savePlace(store, p, { visits: list.map(v => v.id === editingId ? { ...v, ...changes } : v) }); // Q17
            await savePhotos(editingId); // P01
            toast("Visit updated ✏️");
            close(); await reload();
            showPlace(places.find(x => x.id === p.id));
            return;
          }
          const visit = { id: Date.now().toString(36), date: fd.date, spent: fd.spent ? +fd.spent : 0, dish: fd.dish.trim(), note: fd.note.trim(), rating: vr };
          const patch = { visits: [...(p.visits || []), visit] };
          if (p.status === "wishlist" || !p.status) patch.status = "visited";
          if (!p.rating && vr) patch.rating = vr;
          await savePlace(store, p, patch); // Q17
          await ctx.log("visit", p.emoji || "🍴", `visited ${p.name}${visit.dish ? ` and had ${visit.dish}` : ""}`);
          await savePhotos(visit.id); // P01
          toast("Visit logged 🍴");
          close(); await reload();
          showPlace(places.find(x => x.id === p.id));
          if (patch.status) checkTracked(ctx); // Q10: now Been there, so it may count
        });
        $$("[data-del-visit]", body).forEach(b => b.onclick = () => busy(b, async () => {
          const gone = (p.visits || []).find(v => v.id === b.dataset.delVisit);
          // P01: its photos go too, kept in memory (full size included) so Undo can put them back
          const photos = [];
          for (const ph of placePhotos.filter(x => x.visitId === b.dataset.delVisit)) {
            const { id, uid, placeId, visitId, thumb, w, h } = ph;
            photos.push({ id, uid, placeId, visitId, thumb, w, h, data: await store.getPhotoData(id) });
          }
          await savePlace(store, p, { visits: (p.visits || []).filter(v => v.id !== b.dataset.delVisit) }); // Q17
          for (const ph of photos) await store.removePhoto(ph.id);
          const back = photos.filter(ph => ph.data);
          close(); await reload(); showPlace(places.find(x => x.id === p.id));
          if (gone) toast("Visit deleted", 5000, { label: "Undo", run: () => undoVisit(p.id, gone, back) }); // Q01
        }));
        $("#edit-place", body).onclick = () => { close(); editPlace(p); };
        $("#del-place", body).onclick = (e) => busy(e.currentTarget, async () => {
          if (!(await confirmBox(visits.length ? `Delete “${p.name}” and its ${visitWord(visits.length)}?` : `Delete “${p.name}”?`))) return; // W1
          // Q17, P01: the place, its private copy and every photo (looked up again, in case the list above is still loading)
          await deletePlace(store, user.uid, p);
          close(); toast("Deleted"); reload();
        });
      },
    });
    // F05: setStatus keeps this view (and p, which the visit form reads) in step without closing it,
    // so a half-typed visit isn't lost
    placePopup = { id: p.id, close, setStatus: (s) => { p.status = s; if (pbody) markStatus(pbody, s); } };
  }

  /* ---------- add / edit ---------- */
  // F06: where a new place's small map starts: where the Food map is (or was last) looking, else around
  // your pinned places, else the default. Not Austin for friends elsewhere.
  function startView() {
    if (map) { const c = map.getCenter(); return [[c.lat, c.lng], map.getZoom()]; }
    try {
      const v = JSON.parse(pref("view", "null"));
      if (Array.isArray(v) && v.length === 3 && v.every(Number.isFinite)) return [[v[0], v[1]], v[2]];
    } catch { /* ignore */ }
    const pinned = places.filter(x => x.lat != null && x.lng != null);
    if (pinned.length) return [[pinned.reduce((t, x) => t + x.lat, 0) / pinned.length, pinned.reduce((t, x) => t + x.lng, 0) / pinned.length], 12];
    return [DEFAULT_MAP_CENTER, DEFAULT_MAP_ZOOM];
  }

  function editPlace(existing, at) {
    const p = existing ? structuredClone(existing) : {
      name: "", category: "Restaurant", emoji: "", color: PIN_COLORS[Math.floor(Math.random() * PIN_COLORS.length)],
      address: "", lat: at?.lat ?? null, lng: at?.lng ?? null, price: 0, rating: 0, status: "wishlist",
      tags: [], notes: "", favorite: false, website: "", phone: "", visits: [],
    };
    let pickMap = null;
    let isDirty = () => false; // Q09: set once the form is drawn
    openModal({
      title: existing ? "Edit destination" : "Add a destination",
      onClose: () => pickMap?.remove(),
      isDirty: () => isDirty(), // Q09
      render(body, close) {
        body.innerHTML = `
          <form id="place-form">
            <div class="field"><label for="pe-name">Name</label>
              <div style="display:flex;gap:6px"><input id="pe-name" name="name" required maxlength="80" pattern=".*\\S.*" title="Can't be blank" value="${esc(p.name)}" placeholder="Joe's Tacos" />
              <button type="button" class="btn btn-sm" id="name-find">${icon("search")}Find address</button></div>
            </div>
            <div id="name-results" aria-live="polite"></div>
            <div class="row">
              <label class="field">Category<input name="category" list="cat-list" value="${esc(p.category)}" />
                <datalist id="cat-list">${Object.keys(CATEGORIES).map(c => `<option value="${esc(c)}">`).join("")}</datalist></label>
              <label class="field">Status<select name="status">${Object.entries(STATUSES).map(([k, v]) => `<option value="${k}" ${k === p.status ? "selected" : ""}>${v}</option>`).join("")}</select></label>
            </div>
            <div class="row">
              <div class="field">Price<div id="pe-price"></div></div>
              <div class="field">Your rating<div id="pe-rating"></div></div>
            </div>
            <label class="field">Address
              <div style="display:flex;gap:6px"><input name="address" value="${esc(p.address)}" placeholder="123 Main St, Austin TX" />
              <button type="button" class="btn btn-sm" id="geo">${icon("search")}Find</button></div>
            </label>
            <div id="geo-results"></div>
            <div class="field">Map pin <span class="muted" style="font-weight:600">— tap the map to drop / move it</span>
              <span style="display:flex;gap:6px;justify-content:flex-end">
                <button type="button" class="btn btn-sm btn-ghost" id="pin-clear" ${p.lat == null ? "hidden" : ""}>${icon("x")}Clear pin</button>
                <button type="button" class="btn btn-sm" id="pin-near">${icon("locate-fixed")}Near me</button></span>
              <div id="pick-map" class="pick-map"></div>
            </div>
            <div class="row">
              <label class="field">Pin emoji<input name="emoji" value="${esc(p.emoji)}" placeholder="${esc(CATEGORIES[p.category] || "📍")}" /></label>
              <div class="field">Pin color<div class="swatches" style="margin:0">${swatchesHTML(p.color)}</div></div>
            </div>
            <label class="field">Tags <span class="muted" style="font-weight:600">(comma separated — they become your lists)</span><input name="tags" value="${esc((p.tags || []).join(", "))}" placeholder="date night, cheap eats, patio" /></label>
            <div class="row">
              <label class="field">Website<input name="website" type="text" inputmode="url" autocomplete="url" value="${esc(p.website || "")}" placeholder="https://" /></label>
              <label class="field">Phone<input name="phone" value="${esc(p.phone || "")}" /></label>
            </div>
            <label class="field">Notes<textarea name="notes" maxlength="2000" placeholder="Must-order dishes, parking tips, secret menu…">${esc(p.notes)}</textarea></label>
            <label class="field" style="display:flex;flex-direction:row;gap:.5rem;align-items:center"><input type="checkbox" name="favorite" ${p.favorite ? "checked" : ""} /> 💖 Favorite</label>
            <label class="field" style="display:flex;flex-direction:row;gap:.5rem;align-items:center"><input type="checkbox" name="private" ${p.private ? "checked" : ""} /> 🔒 Only me: keep my notes and amounts spent private</label>
            <div class="modal-foot"><button type="button" class="btn" data-cancel>Cancel</button><button class="btn btn-primary" type="submit">${existing ? "Save" : "Add"}</button></div>
          </form>`;
        priceInput($("#pe-price", body), p.price, v => p.price = v);
        ratingInput($("#pe-rating", body), p.rating, v => p.rating = v);
        // D3: the small map's pin is the same stamp as on the Food map, and follows the colour and emoji fields
        let marker = null;
        const pinNow = () => pinIcon({ color: p.color, emoji: firstGraphemes($("[name=emoji]", body).value, 1), category: $("[name=category]", body).value.trim() });
        const refreshPin = () => marker?.setIcon(pinNow());
        $$("[data-col]", body).forEach(b => b.onclick = () => { p.color = b.dataset.col; pickSwatch($$("[data-col]", body), b); refreshPin(); });
        $("[name=category]", body).oninput = (e) => { $("[name=emoji]", body).placeholder = own(CATEGORIES, e.target.value) || "📍"; refreshPin(); };
        $("[name=emoji]", body).addEventListener("input", refreshPin);
        $("[data-cancel]", body).onclick = close;

        // mini map for picking a location
        const setPin = (lat, lng, pan) => {
          p.lat = lat; p.lng = lng;
          $("#pin-clear", body).hidden = false; // Q05
          if (!pickMap) return;
          if (marker) marker.setLatLng([lat, lng]); else marker = L.marker([lat, lng], { icon: pinNow() }).addTo(pickMap);
          if (pan) pickMap.setView([lat, lng], 16);
        };
        if (window.L) {
          const [c0, z0] = p.lat != null ? [[p.lat, p.lng], 15] : startView(); // F06
          pickMap = L.map($("#pick-map", body)).setView(c0, Math.min(z0, 15));
          L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", { maxZoom: 19, attribution: "© OpenStreetMap" }).addTo(pickMap);
          if (p.lat != null) setPin(p.lat, p.lng);
          pickMap.on("click", async (e) => {
            setPin(e.latlng.lat, e.latlng.lng);
            const addr = $("[name=address]", body);
            if (!addr.value.trim()) addr.value = await reverseGeocode(e.latlng.lat, e.latlng.lng) || "";
          });
          setTimeout(() => pickMap?.invalidateSize(), 120);
          if (at && !p.address) reverseGeocode(at.lat, at.lng).then(a => {
            if (!a || $("[name=address]", body).value) return;
            const untouched = !isDirty();
            $("[name=address]", body).value = a;
            if (untouched) markClean(); // Q09: an address filled in for Dan isn't his change
          });
        } else $("#pick-map", body).outerHTML = `<p class="muted">Map unavailable offline.</p>`;

        // Q05: take the place off the map (saved as lat/lng null; the address stays)
        $("#pin-clear", body).onclick = () => {
          p.lat = null; p.lng = null;
          marker?.remove(); marker = null;
          $("#pin-clear", body).hidden = true;
        };

        // Q04: put the pin where Dan is; fill the address if it's empty
        $("#pin-near", body).onclick = (e) => busy(e.currentTarget, async () => {
          const at = await myLocation();
          if (!at || !body.isConnected) return;
          setPin(at.lat, at.lng, true);
          const addr = $("[name=address]", body);
          if (!addr.value.trim()) addr.value = await reverseGeocode(at.lat, at.lng) || "";
        });

        // F06: the area to search: what the small map shows (zoom it out to widen), as Nominatim's viewbox
        const searchBox = () => {
          if (pickMap) { const b = pickMap.getBounds(); return [b.getWest(), b.getNorth(), b.getEast(), b.getSouth()]; }
          const [[lat, lng]] = p.lat != null ? [[p.lat, p.lng]] : startView();
          return [lng - 0.1, lat + 0.1, lng + 0.1, lat - 0.1];
        };
        // F06: one search per tap, at most one a second (Nominatim's limit); the same search again reuses its results
        let lastKey = "", lastResults = [], lastAt = 0;
        const search = async (btn, q, bounded) => {
          const box = searchBox();
          const key = JSON.stringify([q.toLowerCase(), bounded, box.map(n => n.toFixed(3))]);
          if (key === lastKey) return lastResults;
          const label = btn.innerHTML; // D3: keeps the drawn icon
          btn.disabled = true; btn.textContent = "Searching…";
          try {
            const wait = lastAt + 1000 - Date.now();
            if (wait > 0) await new Promise(r => setTimeout(r, wait));
            lastAt = Date.now();
            const results = await geocode(q, box, bounded);
            if (results) { lastKey = key; lastResults = results; } // a failed search can be tried again
            return results;
          } finally {
            btn.innerHTML = label;
            setTimeout(() => { btn.disabled = false; }, Math.max(0, lastAt + 1000 - Date.now()));
          }
        };

        // F06: find a place by its name inside the small map's area; picking one fills name, address and pin
        $("#name-find", body).onclick = async (e) => {
          const btn = e.currentTarget;
          if (btn.disabled) return;
          const q = $("[name=name]", body).value.trim();
          if (!q) return toast("Type the destination's name first");
          const out = $("#name-results", body);
          const results = await search(btn, q, true);
          if (!body.isConnected) return;
          if (!results) {
            out.innerHTML = `<p class="muted">${NO_SEARCH}</p>`;
            return;
          }
          if (!results.length) {
            out.innerHTML = `<p class="muted">Nothing called “${esc(q)}” in this map area. Zoom the small map out, or tap it to drop the pin.</p>`;
            return;
          }
          out.innerHTML = results.map((r, i) => `<button type="button" class="btn btn-sm btn-ghost geo-pick" data-n="${i}"><b>📍 ${esc(placeName(r))}</b><span class="muted">${esc(shortAddress(r))}</span></button>`).join("");
          $$("[data-n]", out).forEach(b => b.onclick = () => {
            const r = results[+b.dataset.n];
            $("[name=name]", body).value = placeName(r);
            $("[name=address]", body).value = shortAddress(r);
            setPin(+r.lat, +r.lon, true);
            out.innerHTML = "";
            $("[name=name]", body).focus(); // the picked button is gone; keep keyboard focus in the form (WCAG 2.4.3)
          });
          $("[data-n]", out).focus(); // the search button was disabled, which dropped focus: go to the first match
        };

        $("#geo", body).onclick = async (e) => {
          const btn = e.currentTarget;
          if (btn.disabled) return;
          const q = $("[name=address]", body).value.trim() || $("[name=name]", body).value.trim();
          if (!q) return toast("Type an address or name first");
          const out = $("#geo-results", body);
          const results = await search(btn, q, false); // F06: prefers the map's area, not limited to it
          if (!body.isConnected) return;
          if (!results) { out.innerHTML = `<p class="muted">${NO_SEARCH}</p>`; return; }
          if (!results.length) { out.innerHTML = `<p class="muted">No matches. Tap the map instead.</p>`; return; }
          out.innerHTML = results.map((r, i) => `<button type="button" class="btn btn-sm btn-ghost" style="white-space:normal;text-align:left;margin:0 0 6px" data-i="${i}">📍 ${esc(r.display_name)}</button>`).join("");
          $$("[data-i]", out).forEach(b => b.onclick = () => {
            const r = results[+b.dataset.i];
            $("[name=address]", body).value = r.display_name.split(",").slice(0, 4).join(",");
            setPin(+r.lat, +r.lon, true);
            out.innerHTML = "";
          });
        };

        limitGraphemes($("[name=emoji]", body), 1); // B14
        // Q09: what the form looked like when it opened; any difference counts as a change
        const snap = () => JSON.stringify([[...new FormData($("#place-form", body))], p.color, p.price, p.rating, p.lat, p.lng]);
        let clean = snap();
        const markClean = () => { clean = snap(); };
        isDirty = () => body.isConnected && snap() !== clean;

        $("#place-form", body).onsubmit = onSave(async (e) => {
          const fd = new FormData(e.target);
          if (!fd.get("name").trim()) { toast("Give the destination a name first"); return; } // B15
          const data = {
            uid: user.uid,
            name: fd.get("name").trim(), category: matchCategory(fd.get("category").trim().replace(/\s+/g, " "), places.filter(x => x.id !== existing?.id)) || "Other", status: fd.get("status"), // Q06
            address: fd.get("address").trim(), emoji: firstGraphemes(fd.get("emoji"), 1), color: p.color,
            lat: p.lat, lng: p.lng, price: p.price, rating: p.rating,
            tags: fd.get("tags").split(",").map(t => t.trim().toLowerCase()).filter(Boolean),
            website: safeUrl(fd.get("website")), phone: fd.get("phone").trim(), // B17
            notes: fd.get("notes").trim(), favorite: fd.get("favorite") === "on",
            private: fd.get("private") === "on", // Q17
          };
          if (fd.get("website").trim() && !data.website) toast("Website left out: use a normal web address like example.com"); // B17
          if (existing) {
            await savePlace(store, existing, data); // Q17
            toast("Saved ✨");
          } else {
            data.visits = [];
            await savePlace(store, null, data); // Q17
            const verb = data.status === "wishlist" ? "added to their wishlist:" : "added a destination:"; // W1: was "logged a new spot:"
            await ctx.log("place", data.emoji || CATEGORIES[data.category] || "📍", `${verb} ${data.name}`);
            toast("Destination added 🎉");
          }
          close(); reload();
          checkTracked(ctx); // Q10: a status, tag or category change may reach a goal
        });
      },
    });
  }

  draw();
  // F07: the Wishlist's "Show on map" asked for this place: show it like a list tap (F04),
  // clearing the filters first if they hide it
  let showId = null;
  try { showId = sessionStorage.getItem("tq-food-show"); sessionStorage.removeItem("tq-food-show"); } catch { /* ignore */ }
  const wanted = showId && places.find(p => p.id === showId);
  if (wanted && wanted.lat != null && wanted.lng != null) {
    if (!filtered().some(p => p.id === wanted.id)) $("#f-clear").onclick();
    showOnMap(wanted);
    // the router focuses the page once this returns; put focus back on the popup's Open (WCAG 2.4.3)
    setTimeout(() => { if (view.isConnected) $(".leaflet-popup [data-pop=open]", view)?.focus({ preventScroll: true }); }, 0);
  }
  return () => destroyMap();
}

/* ---------- Q04: where am I? ---------- */
// Resolves to { lat, lng }, or null after showing a toast that says why (no permission,
// no signal, too slow, or no location support). Never hangs: gives up after 10 s.
function myLocation() {
  if (!navigator.geolocation) { toast("This browser can't share your location"); return Promise.resolve(null); }
  return new Promise((resolve) => {
    navigator.geolocation.getCurrentPosition(
      (pos) => resolve({ lat: pos.coords.latitude, lng: pos.coords.longitude }),
      (err) => {
        toast(err.code === 1 ? "Location is blocked. Allow it for this site in your browser settings to use Near me."
          : err.code === 3 ? "Finding your location took too long. Try again."
          : "Couldn't find your location right now.");
        resolve(null);
      },
      { enableHighAccuracy: true, timeout: 10000, maximumAge: 60000 });
  });
}

/* ---------- OpenStreetMap Nominatim geocoding (free, be gentle) ---------- */
const NO_SEARCH = "Couldn't reach the address search. Check your connection, or tap the small map to drop the pin.";
// box: [west, north, east, south]. F06: bounded limits results to the box; otherwise the box is only preferred.
// Returns up to 5 matches, or null when the search couldn't run.
async function geocode(q, box, bounded = false) {
  const vb = box ? `&viewbox=${box.map(n => n.toFixed(5)).join(",")}${bounded ? "&bounded=1" : ""}` : "";
  try {
    const r = await fetch(`https://nominatim.openstreetmap.org/search?format=jsonv2&addressdetails=1&limit=5&q=${encodeURIComponent(q)}${vb}`, { headers: { "Accept-Language": "en" } });
    if (!r.ok) return null;
    const j = await r.json();
    return Array.isArray(j) ? j.slice(0, 5) : null;
  } catch { return null; } // F06: null = the search couldn't run (offline, server error), not "no matches"
}
// F06: a match's own name, and a short address ("900 E 11th St, Austin, Texas") instead of the long display name
function placeName(r) { return (r.name || String(r.display_name || "").split(",")[0]).trim().slice(0, 80); }
function shortAddress(r) {
  const a = r.address || {};
  const street = [a.house_number, a.road].filter(Boolean).join(" ");
  const town = a.city || a.town || a.village || a.hamlet || a.suburb;
  const short = [street, town, a.state].filter(Boolean).join(", ");
  if (short) return short;
  const parts = String(r.display_name || "").split(",").map(x => x.trim());
  return (r.name && parts[0] === r.name ? parts.slice(1) : parts).slice(0, 4).join(", ");
}
async function reverseGeocode(lat, lng) {
  try {
    const r = await fetch(`https://nominatim.openstreetmap.org/reverse?format=json&lat=${lat}&lon=${lng}`, { headers: { "Accept-Language": "en" } });
    if (!r.ok) return "";
    const j = await r.json();
    return (j.display_name || "").split(",").slice(0, 4).join(",");
  } catch { return ""; }
}
