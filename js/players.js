// Multiplayer: shared activity feed, leaderboard, and read-only player pages.
import { $, $$, esc, timeAgo, avatar, stars, priceTag, fmtDate, safeColor, own, clickable } from "./ui.js";
import { iconHTML } from "./fx.js";
import { thumbsHTML, wireThumbs } from "./photos.js";
import { CATEGORIES, STATUSES } from "./food.js";
import { DEFAULT_MAP_CENTER, DEFAULT_MAP_ZOOM } from "./config.js";

async function statsFor(store) {
  const [places, achs] = await Promise.all([store.listAll("places"), store.listAll("achievements")]);
  const s = {};
  const get = (id) => (s[id] ||= { places: 0, visits: 0, unlocked: 0, points: 0 });
  for (const p of places) { const x = get(p.uid); x.places++; x.visits += p.visits?.length || 0; }
  for (const a of achs) if (a.done) { const x = get(a.uid); x.unlocked++; x.points += +a.points || 0; }
  return s;
}

export async function renderPlayers(view, ctx) {
  const { store } = ctx;
  let filter = "all";
  view.innerHTML = `
    <div class="players-layout">
      <section>
        <div class="toolbar">
          <h2 style="margin:0;flex:1">📣 Recent activity</h2>
          <button class="btn btn-sm" id="refresh">🔄 Refresh</button>
        </div>
        <div class="seg" style="margin-bottom:12px;flex-wrap:wrap">
          <button data-f="all">All</button><button data-f="place">📍 Places</button>
          <button data-f="visit">🍴 Visits</button><button data-f="achievement">🏆 Unlocks</button><button data-f="goal">🎯 Goals</button>
        </div>
        <ul class="feed" id="feed"><li class="muted">Loading…</li></ul>
      </section>
      <section class="card">
        <h2>🏅 Leaderboard</h2>
        <p class="muted" style="margin-top:-.3rem;font-size:.85rem">Ranked by achievement points, then places logged.</p>
        <div id="board">Loading…</div>
      </section>
    </div>`;

  let acts = [];
  const drawFeed = () => {
    $$("[data-f]", view).forEach(b => b.classList.toggle("active", b.dataset.f === filter));
    const list = acts.filter(a => filter === "all" || a.type === filter);
    $("#feed").innerHTML = list.length ? list.map(a => {
      const p = own(ctx.profiles, a.uid) || { name: "Someone", avatar: "❓", color: "#999" }; // B16
      return `<li>
        <span class="avatar-btn" data-player="${esc(a.uid)}" data-label="${esc(p.name)}" style="cursor:pointer">${avatar(p, "sm")}</span>
        <div class="txt"><b data-player="${esc(a.uid)}">${esc(p.name)}</b> ${esc(a.text)}</div>
        <span class="ico">${esc(a.icon || "")}</span>
        <span class="time">${timeAgo(a.at)}</span></li>`;
    }).join("") : `<li class="muted">Nothing here yet.</li>`;
    // B18: avatar and name are keyboard buttons; the avatar has no text, so it gets a label
    $$("#feed [data-player]", view).forEach(el => clickable(el, () => ctx.go(`#/player/${el.dataset.player}`),
      el.dataset.label ? `Open ${el.dataset.label}'s page` : undefined));
  };
  $$("[data-f]", view).forEach(b => b.onclick = () => { filter = b.dataset.f; drawFeed(); });

  async function load() {
    await ctx.refreshProfiles();
    if (!view.isConnected) return; // B01: page was left; don't write into the next one
    const [a, stats] = await Promise.all([store.listActivity(60), statsFor(store)]);
    if (!view.isConnected) return;
    acts = a;
    drawFeed();
    const players = Object.values(ctx.profiles).map(p => ({ p, s: stats[p.id] || { places: 0, visits: 0, unlocked: 0, points: 0 } }))
      .sort((x, y) => y.s.points - x.s.points || y.s.places - x.s.places);
    const medal = ["🥇", "🥈", "🥉"];
    $("#board").innerHTML = players.map(({ p, s }, i) => `
      <div class="player-row" data-player="${esc(p.id)}">
        <span class="rank">${medal[i] || i + 1}</span>${avatar(p)}
        <span class="nm">${esc(p.name)}${p.id === ctx.user.uid ? " (you)" : ""}${p.demo ? ` <span class="badge">demo</span>` : ""}
          <small>${s.places} places · ${s.visits} visits · ${s.unlocked} unlocked</small></span>
        <b>${s.points} pts</b>
      </div>`).join("");
    $$("#board [data-player]", view).forEach(el => clickable(el, () => ctx.go(`#/player/${el.dataset.player}`))); // B18
  }
  $("#refresh").onclick = load;
  await load();
  const timer = setInterval(() => load().catch(e => console.warn("Feed refresh failed", e)), 30000);
  return () => clearInterval(timer);
}

export async function renderPlayer(view, ctx, id) {
  const { store } = ctx;
  await ctx.refreshProfiles();
  if (!view.isConnected) return; // B01
  const p = own(ctx.profiles, id); // B16: id comes from the URL
  if (!p) { view.innerHTML = `<div class="empty"><div class="big">🤷</div><p>Player not found.</p><a class="btn" href="#/players">Back</a></div>`; return; }
  // B12: ask for this player's posts directly; the old "newest 100 of everyone" missed them.
  const [places, achs, mine] = await Promise.all([store.list("places", id), store.list("achievements", id), store.listActivityFor(id, 15)]);
  if (!view.isConnected) return; // B01
  const unlocked = achs.filter(a => a.done).sort((a, b) => (b.doneAt || 0) - (a.doneAt || 0));
  const goals = achs.filter(a => !a.done);
  const pts = unlocked.reduce((s, a) => s + (+a.points || 0), 0);
  const visits = places.reduce((s, x) => s + (x.visits?.length || 0), 0);
  const isMe = id === ctx.user.uid;
  const topPlaces = [...places].sort((a, b) => (!!b.favorite - !!a.favorite) || (b.rating || 0) - (a.rating || 0));

  view.innerHTML = `
    <a href="#/players" class="btn btn-sm btn-ghost" style="margin-bottom:10px">← All players</a>
    <div class="card profile-head">
      ${avatar(p, "lg")}
      <div style="flex:1;min-width:180px">
        <h2>${esc(p.name)}</h2>
        ${p.bio ? `<p style="margin:.2rem 0">${esc(p.bio)}</p>` : ""}
        <span class="muted" style="font-size:.85rem">Joined ${new Date(p.joinedAt || Date.now()).toLocaleDateString()}</span>
      </div>
      ${isMe ? `<a class="btn" href="#/me">✏️ Edit profile</a>` : ""}
    </div>
    <div class="stats">
      <div class="stat"><b>Lv ${Math.floor(pts / 100) + 1}</b><span>${pts} pts</span></div>
      <div class="stat"><b>${unlocked.length}</b><span>unlocked</span></div>
      <div class="stat"><b>${places.length}</b><span>places</span></div>
      <div class="stat"><b>${visits}</b><span>visits</span></div>
    </div>

    <h3 class="section-title">🏆 Trophy case</h3>
    ${unlocked.length ? `<div class="card trophy-case">${unlocked.map(a => `<div class="trophy" title="${esc(a.description || "")}">${iconHTML(a.icon)}<span>${esc(a.title)}</span></div>`).join("")}</div>` : `<p class="muted">No trophies yet.</p>`}

    ${goals.length ? `<h3 class="section-title">🎯 Working on</h3>
      <div class="card trophy-case">${goals.map(a => `<div class="trophy" title="${esc(a.description || "")}">${iconHTML(a.icon, "", true)}<span>${esc(a.title)}</span></div>`).join("")}</div>` : ""}

    <h3 class="section-title">🗺️ Food map</h3>
    <div class="card" style="padding:8px"><div id="player-map"></div></div>
    <div class="grid-cards" style="margin-top:14px">${topPlaces.map(x => `
      <article class="card place-card" style="--c:${safeColor(x.color)};cursor:default">
        ${x.favorite ? `<span class="fav">💖</span>` : ""}
        <h3><span>${esc(x.emoji || CATEGORIES[x.category] || "📍")}</span>${esc(x.name)}</h3>
        <div class="meta">${priceTag(x.price)} ${stars(x.rating)} <span class="chip">${esc(STATUSES[x.status] || "")}</span></div>
        ${x.address ? `<div class="addr">📍 ${esc(x.address)}</div>` : ""}
        ${x.notes ? `<div class="muted" style="font-size:.9rem">${esc(x.notes)}</div>` : ""}
        ${(x.visits || []).slice(-2).reverse().map(v => `<div class="visit"><div class="when">${fmtDate(v.date)} ${v.rating ? stars(v.rating) : ""}</div>${v.dish ? `🍴 ${esc(v.dish)}` : ""} ${v.note ? `<span class="muted">${esc(v.note)}</span>` : ""}<div class="visit-photos" data-pid="${esc(x.id)}" data-vid="${esc(v.id)}"></div></div>`).join("")}
      </article>`).join("") || `<p class="muted">No places logged yet.</p>`}</div>

    <h3 class="section-title">📣 Recent activity</h3>
    <ul class="feed">${mine.map(a => `<li><span class="ico">${esc(a.icon || "")}</span><div class="txt">${esc(a.text)}</div><span class="time">${timeAgo(a.at)}</span></li>`).join("") || `<li class="muted">No activity yet.</li>`}</ul>`;

  // P01: thumbnails on the recent visits shown above; tap one for the full photo
  let photos = [];
  wireThumbs(view, ctx.store, (pid) => photos.find(ph => ph.id === pid));
  ctx.store.listPhotos({ uid: id }).then(list => {
    photos = list.sort((a, b) => (a.createdAt || 0) - (b.createdAt || 0));
    if (!view.isConnected) return; // B01
    $$(".visit-photos", view).forEach(el => {
      el.innerHTML = thumbsHTML(photos.filter(ph => ph.placeId === el.dataset.pid && ph.visitId === el.dataset.vid));
    });
  }).catch(err => console.warn("Photos failed to load", err));

  let map = null;
  if (window.L) {
    map = L.map($("#player-map", view)).setView(DEFAULT_MAP_CENTER, DEFAULT_MAP_ZOOM);
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", { maxZoom: 19, attribution: "© OpenStreetMap" }).addTo(map);
    const grp = L.featureGroup().addTo(map);
    for (const x of places.filter(x => x.lat != null)) {
      L.marker([x.lat, x.lng], { icon: L.divIcon({ className: "", iconSize: [36, 36], iconAnchor: [18, 36], popupAnchor: [0, -34],
        html: `<div class="place-pin" style="background:${safeColor(x.color)}"><span>${esc(x.emoji || CATEGORIES[x.category] || "📍")}</span></div>` }) })
        .bindPopup(`<b>${esc(x.name)}</b><br>${priceTag(x.price)} ${stars(x.rating)}`).addTo(grp);
    }
    // B01: no zoom animation on first view; removing a map mid-animation throws in Leaflet.
    if (grp.getLayers().length) map.fitBounds(grp.getBounds().pad(0.25), { maxZoom: 15, animate: false });
    setTimeout(() => map?.invalidateSize(), 60);
  }
  // map = null also stops the delayed invalidateSize() above from touching a removed map.
  return () => { map?.remove(); map = null; };
}
