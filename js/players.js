// Travellers (F09; was Players): the Departures board (shared feed), a list of travellers (F08: no
// leaderboard), and read-only passport pages.
import { $, $$, esc, timeAgo, avatar, stars, priceTag, fmtDate, fmtStamp, safeColor, own, clickable, openModal, toast, busy, stampHTML } from "./ui.js";
import { iconHTML } from "./fx.js";
import { thumbsHTML, wireThumbs } from "./photos.js";
import { CATEGORIES, STATUSES } from "./food.js";
import { showPlaceReadOnly } from "./placeview.js";
import { DEFAULT_MAP_CENTER, DEFAULT_MAP_ZOOM } from "./config.js";

// F09: saved posts keep their words; old wording is shown in the travel words instead.
const OLD_POSTS = [
  [/^unlocked “(.*)”(?: \(\+-?\d+ pts\))?$/s, (m) => `completed the trip “${m[1]}” ✈️`],
  [/^set a new goal: “(.*)”$/s, (m) => `planned a new trip: “${m[1]}”`],
  [/^joined Taste Quest$/, () => "joined My Town"],
  [/^logged a new spot: (.*)$/s, (m) => `added a destination: ${m[1]}`], // W1
];
/** The text to show for a feed post, with retired words (points, unlocked…) reworded. */
export function postText(text) {
  const s = String(text ?? "");
  for (const [re, fn] of OLD_POSTS) { const m = s.match(re); if (m) return fn(m); }
  return s;
}
const plural = (n, one, many) => (n === 1 ? one : many);

export async function renderPlayers(view, ctx) {
  const { store } = ctx;
  let filter = "all";
  view.innerHTML = `
    <div class="players-layout">
      <section>
        <div class="toolbar">
          <h2 style="margin:0;flex:1">🛫 Departures board</h2>
          <button class="btn btn-sm" id="refresh">🔄 Refresh</button>
        </div>
        <div class="seg" style="margin-bottom:12px;flex-wrap:wrap">
          <button data-f="all">All</button><button data-f="place">📍 Destinations</button>
          <button data-f="visit">🍴 Visits</button><button data-f="achievement">✈️ Trips</button><button data-f="goal">🧳 Planned</button>
        </div>
        <ul class="feed" id="feed"><li class="muted">Boarding…</li></ul>
      </section>
      <section class="card">
        <h2>🧳 Find a traveller</h2>
        <input type="search" id="player-q" placeholder="Find a traveller by name…" aria-label="Find a traveller by name" style="width:100%;margin-bottom:8px" />
        <div id="travellers">Boarding…</div>
        <p class="muted" id="player-none" hidden>No traveller by that name.</p>
      </section>
    </div>`;

  let acts = [];
  // Q15: { postId: [uid, ...] }, or null when reactions couldn't load (then no 🔥 buttons)
  let rx = null;
  const fireBtn = a => {
    if (!rx) return "";
    const who = rx[a.id] || [], mine = who.includes(ctx.user.uid);
    return `<button type="button" class="react-btn${mine ? " on" : ""}" data-react="${esc(a.id)}" aria-pressed="${mine}"
      aria-label="🔥 ${mine ? "Remove your" : "Give a"} fire (${who.length})">🔥${who.length ? ` <span>${who.length}</span>` : ""}</button>`;
  };
  const drawFeed = () => {
    $$("[data-f]", view).forEach(b => b.classList.toggle("active", b.dataset.f === filter));
    const list = acts.filter(a => filter === "all" || a.type === filter);
    $("#feed").innerHTML = list.length ? list.map(a => {
      const p = own(ctx.profiles, a.uid) || { name: "Someone", avatar: "❓", color: "#999" }; // B16
      return `<li>
        <span class="avatar-btn" data-player="${esc(a.uid)}" data-label="${esc(p.name)}" style="cursor:pointer">${avatar(p, "sm")}</span>
        <div class="txt"><b data-player="${esc(a.uid)}">${esc(p.name)}</b> ${esc(postText(a.text))}</div>
        <span class="ico">${esc(a.icon || "")}</span>
        ${fireBtn(a)}
        <span class="time">${timeAgo(a.at)}</span></li>`;
    }).join("") : `<li class="muted">Nothing here yet.</li>`;
    // B18: avatar and name are keyboard buttons; the avatar has no text, so it gets a label
    $$("#feed [data-player]", view).forEach(el => clickable(el, () => ctx.go(`#/player/${el.dataset.player}`),
      el.dataset.label ? `Open ${el.dataset.label}'s passport` : undefined));
    $$("#feed [data-react]", view).forEach(b => b.onclick = () => toggleFire(b.dataset.react));
  };
  // Q15: the count changes at once; if saving fails it goes back and says so
  const pending = new Set();
  async function toggleFire(id) {
    if (pending.has(id) || !rx) return;
    pending.add(id);
    const me = ctx.user.uid, before = rx[id] || [], on = !before.includes(me);
    rx[id] = on ? [...before, me] : before.filter(u => u !== me);
    drawFeed();
    try { await store.react(id, on); }
    catch (e) {
      console.warn("Reaction failed", e);
      if (rx) rx[id] = before;
      if (view.isConnected) { drawFeed(); toast("Couldn't save your 🔥. Try again."); }
    } finally { pending.delete(id); }
    if (view.isConnected) $(`#feed [data-react="${CSS.escape(id)}"]`, view)?.focus();
  }
  $$("[data-f]", view).forEach(b => b.onclick = () => { filter = b.dataset.f; drawFeed(); });

  // Q16: online, the feed is live (a Firestore listener); in demo mode it's polled every 30 s.
  // F08: the traveller list comes from the profiles only (no one's places are read); it is
  // redrawn with the page and with 🔄 Refresh only.
  let feedRun = 0;
  async function showFeed(list, all) {
    const run = ++feedRun;
    // Q15: a reaction problem (e.g. rules not published yet) mustn't hide the feed. A live
    // update only fetches 🔥 for posts it hasn't seen; Refresh (all) fetches every post's.
    const need = all || !rx ? list.map(x => x.id) : list.map(x => x.id).filter(id => !(id in rx));
    const r = need.length ? await store.listReactions(need).catch(e => { console.warn("Reactions failed to load", e); return null; }) : {};
    if (!view.isConnected || run !== feedRun) return; // B01; a newer update already drew
    acts = list;
    rx = r === null ? null : { ...(all ? {} : rx || {}), ...r };
    for (const id of pending) if (rx && !(id in rx)) rx[id] = [];
    drawFeed();
  }
  async function loadFeed(all) {
    const a = await store.listActivity(60);
    if (!view.isConnected) return;
    await showFeed(a, all);
  }
  async function load() { // first load and 🔄 Refresh
    await ctx.refreshProfiles();
    if (!view.isConnected) return; // B01: page was left; don't write into the next one
    drawTravellers();
    await loadFeed(true); // Refresh online: fresh 🔥 counts too
  }
  // F08: you first, then everyone else A–Z. No ranks, points or counts.
  function drawTravellers() {
    const me = ctx.user.uid;
    const people = Object.values(ctx.profiles).sort((x, y) => (y.id === me) - (x.id === me)
      || String(x.name || "").localeCompare(String(y.name || ""), undefined, { sensitivity: "base" }));
    $("#travellers", view).innerHTML = people.map(p => `
      <div class="player-row" data-player="${esc(p.id)}" data-name="${esc(String(p.name || "").toLowerCase())}">
        ${avatar(p)}
        <span class="nm">${esc(p.name)}${p.id === me ? " (you)" : ""}${p.demo ? ` <span class="badge">demo</span>` : ""}</span>
      </div>`).join("");
    $$("#travellers [data-player]", view).forEach(el => clickable(el, () => ctx.go(`#/player/${el.dataset.player}`))); // B18
    findPlayers();
  }
  // P02: the search box hides rows whose name doesn't match
  function findPlayers() {
    const q = $("#player-q", view).value.trim().toLowerCase();
    let shown = 0;
    $$("#travellers [data-player]", view).forEach(el => {
      const hit = !q || (el.dataset.name || "").includes(q);
      el.hidden = !hit; if (hit) shown++;
    });
    $("#player-none", view).hidden = !q || shown > 0;
  }
  $("#player-q", view).oninput = findPlayers;
  let timer = null, live = false;
  const poll = () => { timer ||= setInterval(() => loadFeed(true).catch(e => console.warn("Feed refresh failed", e)), 30000); };
  // Q16: online, the feed updates by itself; if the listener fails, fall back to polling
  const unwatch = store.watchActivity(60,
    list => { if (view.isConnected) showFeed(list).catch(e => console.warn("Feed update failed", e)); },
    err => { console.warn("Live feed stopped; checking every 30 s instead", err); live = false; if (view.isConnected) { loadFeed(true).catch(() => {}); poll(); } });
  live = !!unwatch;
  $("#refresh").onclick = () => busy($("#refresh"), load).catch(e => { console.warn("Refresh failed", e); toast("Couldn't refresh. Try again."); });
  const done = () => { unwatch?.(); clearInterval(timer); timer = null; };
  try { if (live) { await ctx.refreshProfiles(); if (view.isConnected) drawTravellers(); } else await load(); }
  catch (e) { done(); throw e; }
  if (!live) poll();
  return done;
}

export async function renderPlayer(view, ctx, id) {
  const { store } = ctx;
  await ctx.refreshProfiles();
  if (!view.isConnected) return; // B01
  const p = own(ctx.profiles, id); // B16: id comes from the URL
  if (!p) { view.innerHTML = `<div class="empty"><div class="big">🤷</div><p>Traveller not found.</p><a class="btn" href="#/players">Back</a></div>`; return; }
  if (ctx.passportTitle) ctx.setTitle(ctx.passportTitle(id)); // F09: the name may have just loaded (D2/UX5: and the tab title)
  // B12: ask for this player's posts directly; the old "newest 100 of everyone" missed them.
  // The activity list needs its own Firestore index (B12). If it fails, show the rest of the
  // page with a note rather than "Something broke" for the whole page.
  const activity = store.listActivityFor(id, 15).catch(err => { console.warn("Player activity failed to load", err); return null; });
  const [places, achs, mine] = await Promise.all([store.list("places", id), store.list("achievements", id), activity]);
  if (!view.isConnected) return; // B01
  const unlocked = achs.filter(a => a.done).sort((a, b) => (b.doneAt || 0) - (a.doneAt || 0));
  const goals = achs.filter(a => !a.done);
  const visits = places.reduce((s, x) => s + (x.visits?.length || 0), 0);
  const isMe = id === ctx.user.uid;

  view.innerHTML = `
    <a href="#/players" class="btn btn-sm btn-ghost" style="margin-bottom:10px">← All travellers</a>
    <div class="card profile-head">
      ${avatar(p, "lg")}
      <div style="flex:1;min-width:180px">
        <h2>${esc(p.name)}</h2>
        ${p.bio ? `<p style="margin:.2rem 0">${esc(p.bio)}</p>` : ""}
        <span class="muted" style="font-size:.85rem">Joined ${fmtStamp(p.joinedAt || Date.now())}</span>
      </div>
      ${isMe ? `<a class="btn" href="#/me">✏️ Edit passport</a>` : ""}
    </div>
    <div class="stats">
      <div class="stat"><b>${unlocked.length}</b><span>${plural(unlocked.length, "trip complete", "trips complete")}</span></div>
      <div class="stat"><b>${places.length}</b><span>${plural(places.length, "destination", "destinations")}</span></div>
      <div class="stat"><b>${visits}</b><span>${plural(visits, "visit", "visits")}</span></div>
    </div>

    <h3 class="section-title">🎒 Souvenirs</h3>
    ${unlocked.length ? `<div class="card trophy-case">${unlocked.map(a => `<div class="trophy" data-ach="${esc(a.id)}" title="${esc(a.description || "")}">${iconHTML(a.icon)}<span>${esc(a.title)}</span></div>`).join("")}</div>` : `<p class="muted">No patches yet.</p>`}

    ${goals.length ? `<h3 class="section-title">🎯 Working on</h3>
      <div class="card trophy-case">${goals.map(a => `<div class="trophy" data-ach="${esc(a.id)}" title="${esc(a.description || "")}">${iconHTML(a.icon, "", true)}<span>${esc(a.title)}</span></div>`).join("")}</div>` : ""}

    <h3 class="section-title">🗺️ Food map</h3>
    <div class="card" style="padding:8px"><div id="player-map"></div></div>
    <h3 class="section-title">📍 Destinations <span class="badge" id="pp-count">${places.length}</span></h3>
    ${places.length ? `<div class="toolbar" id="pp-tools">
      <input class="grow" type="search" id="pp-q" placeholder="Search name, address, tags, dishes…" aria-label="Search destinations" />
      <select id="pp-cat" aria-label="Category"><option value="">All categories</option>${[...new Set(places.map(x => x.category).filter(Boolean))].sort().map(c => `<option>${esc(c)}</option>`).join("")}</select>
      <select id="pp-status" aria-label="Status"><option value="">Any status</option>${Object.entries(STATUSES).map(([k, v]) => `<option value="${k}">${esc(v)}</option>`).join("")}</select>
      <select id="pp-sort" aria-label="Sort"><option value="top">Favorites, then top rated</option><option value="recent">Recently visited</option><option value="visits">Most visits</option><option value="az">A–Z</option></select>
    </div>` : ""}
    <div class="grid-cards" id="pp-places"></div>

    <h3 class="section-title">🛫 Recent departures</h3>
    <ul class="feed" id="pp-activity">${mine === null ? `<li class="muted">Recent departures couldn't load right now.</li>`
      : mine.map(a => `<li><span class="ico">${esc(a.icon || "")}</span><div class="txt">${esc(postText(a.text))}</div><span class="time">${timeAgo(a.at)}</span></li>`).join("") || `<li class="muted">No departures yet.</li>`}</ul>
    ${isMe ? `<footer class="passport-foot"><span class="badge">${esc(ctx.modeLabel || "")}</span>
      <button class="btn btn-ghost btn-sm" type="button" data-signout>Log out</button></footer>` : ""}`;
  // D2: on phones the menu is a tab bar with no room for Log out, so it sits at the foot of your
  // own passport (CSS hides this row from 768 px, where the sidebar has it)
  const out = $("[data-signout]", view);
  if (out) out.onclick = () => ctx.signOut();

  // P01: thumbnails on the recent visits shown on the cards; tap one for the full photo
  let photos = [];
  wireThumbs(view, ctx.store, (pid) => photos.find(ph => ph.id === pid));
  const fillPhotos = () => $$("#pp-places .visit-photos", view).forEach(el => {
    el.innerHTML = thumbsHTML(photos.filter(ph => ph.placeId === el.dataset.pid && ph.visitId === el.dataset.vid));
  });

  // P02: their places, searchable and sortable (not saved, so Dan's own food filters are untouched);
  // a card opens the place read-only with its full history
  const lastVisit = (x) => (x.visits || []).reduce((m, v) => (v.date > m ? v.date : m), "");
  const haystack = (x) => [x.name, x.address, x.category, x.notes, ...(x.tags || []), ...(x.visits || []).flatMap(v => [v.dish, v.note])]
    .filter(Boolean).join(" ").toLowerCase();
  const SORTS = {
    top: (a, b) => (!!b.favorite - !!a.favorite) || (b.rating || 0) - (a.rating || 0),
    recent: (a, b) => lastVisit(b).localeCompare(lastVisit(a)),
    visits: (a, b) => (b.visits?.length || 0) - (a.visits?.length || 0),
    az: (a, b) => String(a.name).localeCompare(String(b.name)),
  };
  function drawPlaces() {
    const v = (sel) => $(sel, view)?.value || "";
    const q = v("#pp-q").trim().toLowerCase();
    const list = places.filter(x => (!q || haystack(x).includes(q)) && (!v("#pp-cat") || x.category === v("#pp-cat"))
      && (!v("#pp-status") || x.status === v("#pp-status"))).sort(own(SORTS, v("#pp-sort")) || SORTS.top);
    $("#pp-count", view).textContent = list.length === places.length ? places.length : `${list.length} of ${places.length}`;
    $("#pp-places", view).innerHTML = list.map(x => `
      <article class="card place-card" data-pp="${esc(x.id)}" style="--c:${safeColor(x.color)}">
        ${x.favorite ? `<span class="fav">💖</span>` : ""}
        <h3><span>${esc(x.emoji || own(CATEGORIES, x.category) || "📍")}</span>${esc(x.name)}</h3>
        <div class="meta">${priceTag(x.price)} ${stars(x.rating)} ${stampHTML(x.status, own(STATUSES, x.status))}</div>
        ${x.address ? `<div class="addr">📍 ${esc(x.address)}</div>` : ""}
        ${x.notes ? `<div class="muted" style="font-size:.9rem">${esc(x.notes)}</div>` : ""}
        ${(x.visits || []).slice(-2).reverse().map(v => `<div class="visit"><div class="when">${fmtDate(v.date)} ${v.rating ? stars(v.rating) : ""}</div>${v.dish ? `🍴 ${esc(v.dish)}` : ""} ${v.note ? `<span class="muted">${esc(v.note)}</span>` : ""}<div class="visit-photos" data-pid="${esc(x.id)}" data-vid="${esc(v.id)}"></div></div>`).join("")}
      </article>`).join("") || `<p class="muted">${places.length ? "No destinations match." : "No destinations logged yet."}</p>`;
    $$("#pp-places [data-pp]", view).forEach(el => clickable(el, (e) => {
      if (e?.target?.closest?.("[data-photo]")) return; // a photo opens itself
      const x = places.find(y => y.id === el.dataset.pp);
      if (x) showPlaceReadOnly(ctx, x);
    }, `Open ${places.find(y => y.id === el.dataset.pp)?.name || "destination"}`));
    fillPhotos();
  }
  ["#pp-q", "#pp-cat", "#pp-status", "#pp-sort"].forEach(sel => { const el = $(sel, view); if (el) el.oninput = el.onchange = drawPlaces; });
  drawPlaces();

  ctx.store.listPhotos({ uid: id }).then(list => {
    photos = list.sort((a, b) => (a.createdAt || 0) - (b.createdAt || 0));
    if (view.isConnected) fillPhotos(); // B01
  }).catch(err => console.warn("Photos failed to load", err));

  // P02: a patch (was trophy) shows what it's for
  $$("[data-ach]", view).forEach(el => clickable(el, () => {
    const a = achs.find(x => x.id === el.dataset.ach);
    if (!a) return;
    openModal({
      title: a.title,
      render(body) {
        body.innerHTML = `<div class="trophy-detail" style="display:flex;gap:14px;align-items:center">
            ${iconHTML(a.icon, "", !a.done)}
            <div><p style="margin:0">${a.description ? esc(a.description) : `<span class="muted">No description.</span>`}</p>
              <p class="muted" style="margin:.4rem 0 0">${a.done ? `✈️ Trip complete ${fmtStamp(a.doneAt)}` : "Not complete yet"}</p></div></div>`;
      },
    });
  }, `About ${achs.find(x => x.id === el.dataset.ach)?.title || "patch"}`));

  let map = null;
  if (window.L) {
    map = L.map($("#player-map", view)).setView(DEFAULT_MAP_CENTER, DEFAULT_MAP_ZOOM);
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", { maxZoom: 19, attribution: "© OpenStreetMap" }).addTo(map);
    const grp = L.featureGroup().addTo(map);
    for (const x of places.filter(x => x.lat != null)) {
      L.marker([x.lat, x.lng], { icon: L.divIcon({ className: "", iconSize: [36, 36], iconAnchor: [18, 36], popupAnchor: [0, -34],
        html: `<div class="place-pin" style="background:${safeColor(x.color)}"><span>${esc(x.emoji || CATEGORIES[x.category] || "📍")}</span></div>` }) })
        .bindPopup(() => { // P02: Open shows the place read-only
          const div = document.createElement("div");
          div.innerHTML = `<b>${esc(x.name)}</b><br>${priceTag(x.price)} ${stars(x.rating)}<br><button class="btn btn-sm" data-pop-open style="margin-top:6px">Open</button>`;
          div.querySelector("[data-pop-open]").onclick = () => { map?.closePopup(); showPlaceReadOnly(ctx, x); };
          return div;
        }).addTo(grp);
    }
    // B01: no zoom animation on first view; removing a map mid-animation throws in Leaflet.
    if (grp.getLayers().length) map.fitBounds(grp.getBounds().pad(0.25), { maxZoom: 15, animate: false });
    setTimeout(() => map?.invalidateSize(), 60);
  }
  // map = null also stops the delayed invalidateSize() above from touching a removed map.
  return () => { map?.remove(); map = null; };
}
