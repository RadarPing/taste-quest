// Trips (was Achievements; F09): a to-do list where each item has a custom-designed patch
// and a celebration animation when the trip is complete. Code names still say achievement.
import { $, $$, esc, toast, openModal, confirmBox, fmtDate, fmtStamp, today, localDate, onSave, firstGraphemes, limitGraphemes, swatchesHTML, pickSwatch } from "./ui.js";
import { ANIMATIONS, SHAPES, iconHTML, celebrate, particles } from "./fx.js";
import { icon } from "./icons.js";

const EMOJIS = ["🏆", "🥇", "⭐", "🔥", "💎", "👑", "🎯", "🚀", "🌮", "🍕", "🍣", "🍜", "🍔", "🌶️", "🍩", "🧁", "☕", "🍺", "🥑", "🍳", "🗺️", "🚶", "🏃", "💪", "📚", "🎨", "🎸", "🌱", "🧠", "❤️", "🐉", "🦄"];
// D4: the patch designer offers the ink palette (INK_COLOURS in ui.js) for From and To, and the inks
// plus cream for the border; any other colour comes from the custom picker. Saved colours are never remapped.
const CREAM = ["#fbf6ea", "Cream"];
const creamSwatch = (current) => {
  const on = CREAM[0] === String(current || "").toLowerCase();
  return `<button type="button" class="swatch${on ? " on" : ""}" data-col="${CREAM[0]}" style="background:${CREAM[0]}" aria-label="${CREAM[1]}" aria-pressed="${on}"></button>`;
};
const NEW_PATCH = { emoji: "🏆", shape: "circle", bg1: "#1d2b4f", bg2: "#2d6e73", border: CREAM[0], shine: true }; // D4: ink navy to teal, cream edge
// W1 (Dan, 2026-12-11): food and travel categories. A trip saved with an older one (Adventure,
// Health…) keeps it: the filter and the editor also offer every category the trips already use.
const CATS = ["Food", "Drinks & coffee", "Explore", "With friends", "Cook at home", "Other"];
// W1 (Dan, 2026-12-11): the starter trips in travel words
// D4: patch colours from the ink palette (Rust, Ochre, Stamp red, Teal, Ink navy, Plum)
const TEMPLATES = [
  { title: "Taco Trail", description: "Try 10 different taco destinations.", category: "Food", points: 50, steps: [], icon: { emoji: "🌮", shape: "hexagon", bg1: "#a3542a", bg2: "#b8862b" }, animation: "emojiRain" },
  { title: "Hot Route", description: "Finish the hottest thing on a menu.", category: "Food", points: 25, icon: { emoji: "🌶️", shape: "shield", bg1: "#c8432f", bg2: "#a3542a" }, animation: "shake" },
  { title: "Early Departure", description: "Log 5 breakfast destinations.", category: "Food", points: 20, icon: { emoji: "🍳", shape: "circle", bg1: "#b8862b", bg2: "#c8432f" }, animation: "confetti" },
  { title: "Neighbourhood Hop", description: "Eat in 3 neighbourhoods in one week.", category: "Explore", points: 30, steps: ["Neighbourhood 1", "Neighbourhood 2", "Neighbourhood 3"], icon: { emoji: "🗺️", shape: "diamond", bg1: "#2d6e73", bg2: "#1d2b4f" }, animation: "fireworks" },
  { title: "Home Port", description: "Cook a dish you've only had at a restaurant.", category: "Cook at home", points: 25, icon: { emoji: "🧑‍🍳", shape: "star", bg1: "#6d3b5e", bg2: "#c8432f" }, animation: "starburst" },
];

// Q11: a step is { id, text, done }. Old data has plain strings, or objects with no id;
// those get ids from their position ("s0", "s1"…) whenever they're read, which stay the same
// until the achievement is saved again (then they're stored with the step).
export function withStepIds(steps) {
  return (Array.isArray(steps) ? steps : []).map((s, i) => {
    const o = typeof s === "string" ? { text: s, done: false } : { ...s };
    return { ...o, id: typeof o.id === "string" && o.id ? o.id : `s${i}`, text: String(o.text ?? ""), done: o.done === true };
  });
}
const newStepId = () => "s" + Date.now().toString(36) + Math.random().toString(36).slice(2, 6);
const migrate = (list) => list.map(a => ({ ...a, steps: withStepIds(a.steps) }));

// Q10: an achievement can count places from the food diary:
// a.track = { by: "tag" | "category", value, goal }. Places marked Been there or Regular
// spot count; tags and categories match ignoring case and spaces (like Q06).
const COUNTED = ["visited", "regular"];
const norm = (v) => String(v ?? "").toLowerCase().replace(/\s+/g, "");
export const clampGoal = (v) => Math.min(500, Math.max(1, Math.round(+v) || 1));
export const isTracked = (a) => !!(a?.track && norm(a.track.value) && (a.track.by === "tag" || a.track.by === "category"));
export function trackCount(track, places) {
  const want = norm(track?.value);
  if (!want) return 0;
  return places.filter(p => COUNTED.includes(p.status) &&
    (track.by === "category" ? norm(p.category) === want : (p.tags || []).some(t => norm(t) === want))).length;
}
const trackLabel = (t) => t.by === "category" ? `in ${t.value}` : `tagged #${t.value}`;

// Unlock: used by ✓, the last step, and the automatic check. B07: only the first unlock posts.
async function unlock(ctx, a) {
  const steps = withStepIds(a.steps).map(s => ({ ...s, done: true }));
  const first = !a.firstUnlockedAt;
  await ctx.store.update("achievements", a.id, { done: true, doneAt: Date.now(), steps, firstUnlockedAt: a.firstUnlockedAt || Date.now() });
  celebrate(a);
  if (first) await ctx.log("achievement", a.icon?.emoji || "🏆", `completed the trip “${a.title}” ✈️`); // F09: no points
}

// Q10: unlock every tracked achievement whose goal is reached. Runs one at a time (a second
// call waits for the first), reads fresh data each time, so nothing unlocks twice.
// Resolves to the ids it unlocked.
let checking = Promise.resolve([]);
export function checkTracked(ctx) {
  checking = checking.then(async () => {
    if (!ctx.user) return [];
    const uid = ctx.user.uid;
    const [achs, places] = await Promise.all([ctx.store.list("achievements", uid), ctx.store.list("places", uid)]);
    const unlocked = [];
    for (const a of migrate(achs)) {
      if (a.done || !isTracked(a) || trackCount(a.track, places) < clampGoal(a.track.goal)) continue;
      if (ctx.user?.uid !== uid) break; // logged out meanwhile
      await unlock(ctx, a);
      unlocked.push(a.id);
    }
    return unlocked;
  }).catch((e) => { console.warn("Automatic achievement check failed", e); return []; });
  return checking;
}

// Q12: tab and sort are remembered in this browser, like the food page's view and sort
// Q13: "due soon" = not unlocked and due within the next 3 days, or already overdue (local dates, B05)
export function dueSoon(a, now = new Date()) {
  const limit = new Date(now); limit.setDate(limit.getDate() + 3);
  return !a.done && typeof a.dueDate === "string" && /^\d{4}-\d{2}-\d{2}$/.test(a.dueDate) && a.dueDate <= localDate(limit);
}
// Q13: the number on the Achievements menu link
export function setDueBadge(items) {
  const el = document.getElementById("due-badge");
  if (!el) return;
  const n = (items || []).filter(a => dueSoon(a)).length;
  el.textContent = n > 99 ? "99+" : String(n);
  el.hidden = !n;
  el.title = n ? `${n} landing soon` : ""; // F09
}

// F09: no points sort; a saved "points" sort isn't in the list, so the tab's default is used
const TABS = ["active", "done", "all", "soon"], SORTS = ["created", "due", "title", "unlocked"];
// B20/Q13: each tab's own sort when none is picked: Completed date on Complete, soonest first on Landing soon
const tabSort = (tab) => (tab === "done" ? "unlocked" : tab === "soon" ? "due" : "created");
const achPref = (k, ok) => { try { const v = localStorage.getItem("tq-ach-" + k); return ok.includes(v) ? v : null; } catch { return null; } };
const setAchPref = (k, v) => { try { localStorage.setItem("tq-ach-" + k, v); } catch { /* ignore */ } };

export async function renderAchievements(view, ctx) {
  const { store, user } = ctx;
  let [items, places] = await Promise.all([store.list("achievements", user.uid), store.list("places", user.uid)]);
  items = migrate(items); // Q11
  setDueBadge(items); // Q13
  if (!view.isConnected) return; // B01: left this page while it loaded
  // B20: sort is null until Dan picks one; then the tab's default is used (Unlocked date on Unlocked, Newest elsewhere)
  // Q12: a saved sort is one Dan picked; with none, B20's per-tab default still applies
  const f = { tab: achPref("tab", TABS) || "active", cat: "", q: "", sort: achPref("sort", SORTS) };
  const sortKey = () => f.sort || tabSort(f.tab); // Q13: soonest first
  let showFilters = false;

  // D4: a slim boarding-pass strip (trips complete, a dotted route with a plane at the progress point),
  // then the controls. Phones (under 768 px): one row of tabs, then search and a Filters icon button that
  // opens a ruled panel with Category and Sort; New trip floats as the round stamp-red button, like the
  // Food Map's Add. From 768 px everything sits inline and New trip has its words.
  view.classList.add("trips-page");
  view.innerHTML = `
    <div class="trip-pass">
      <h2 id="trips-done"></h2>
      <div class="trip-route" aria-hidden="true"><div id="bar" style="width:0">${icon("plane")}</div></div>
    </div>
    <div class="toolbar trip-tools">
      <div class="seg trip-tabs">
        <button type="button" data-tab="active">In progress</button>
        <button type="button" data-tab="done">Complete</button>
        <button type="button" data-tab="soon">Landing soon</button>
        <button type="button" data-tab="all">All</button>
      </div>
      <input type="search" class="grow" id="a-q" aria-label="Search trips" placeholder="Search trips…" />
      <button type="button" class="btn tool-btn trip-filter-btn" id="a-filters" aria-label="Filters" aria-expanded="false" aria-controls="a-filters-panel">${icon("sliders-horizontal")}<span id="a-fcount" class="badge" hidden></span></button>
      <div class="trip-filters" id="a-filters-panel">
        <label class="field"><span class="tf-label">Category</span><select id="a-cat"></select></label>
        <label class="field"><span class="tf-label">Sort</span><select id="a-sort">
          <option value="created">Newest</option><option value="due">Landing time</option>
          <option value="title">A–Z</option><option value="unlocked">Completed date</option>
        </select></label>
      </div>
      <button type="button" class="btn btn-add add-fab" id="a-new" aria-label="New trip">${icon("plus")}<span class="tool-label">New trip</span></button>
    </div>
    <div id="a-list"></div>`;

  $$("[data-tab]", view).forEach(b => b.onclick = () => { f.tab = b.dataset.tab; setAchPref("tab", f.tab); draw(); });
  $("#a-filters").onclick = () => {
    showFilters = !showFilters;
    $("#a-filters-panel").classList.toggle("is-open", showFilters);
    $("#a-filters").setAttribute("aria-expanded", String(showFilters));
  };
  // Q10: places may have changed since the last check (another device, old data)
  checkTracked(ctx).then(ids => { if (ids.length && view.isConnected) reload(); });
  $("#a-q").oninput = (e) => { f.q = e.target.value.toLowerCase(); draw(); };
  $("#a-cat").onchange = (e) => { f.cat = e.target.value; draw(); };
  $("#a-sort").onchange = (e) => { f.sort = e.target.value; setAchPref("sort", f.sort); draw(); };
  $("#a-new").onclick = () => edit(null);

  function draw() {
    $$("[data-tab]", view).forEach(b => { b.classList.toggle("active", b.dataset.tab === f.tab); b.setAttribute("aria-pressed", String(b.dataset.tab === f.tab)); });
    $("#a-sort").value = sortKey(); // B20: the menu shows the sort actually in use
    // D4: the Filters button counts a category, or a sort that isn't the tab's own
    const nf = (f.cat ? 1 : 0) + (sortKey() !== tabSort(f.tab) ? 1 : 0);
    $("#a-fcount").hidden = !nf; $("#a-fcount").textContent = nf;
    const cats = [...new Set([...CATS, ...items.map(i => i.category).filter(Boolean)])];
    $("#a-cat").innerHTML = `<option value="">All categories</option>` + cats.map(c => `<option ${c === f.cat ? "selected" : ""}>${esc(c)}</option>`).join("");

    // F09: trips complete out of all trips; no levels or points
    const done = items.filter(i => i.done).length;
    // D4: mono "TRIPS COMPLETE 1 / 3" on the boarding-pass strip
    $("#trips-done").innerHTML = items.length
      ? `<span class="tp-label">Trips complete</span> <span class="tp-count">${done} / ${items.length}</span>`
      : `<span class="tp-label">No trips planned yet</span>`;
    $("#bar").style.width = `${items.length ? (done / items.length) * 100 : 0}%`;

    let list = items.filter(i =>
      (f.tab === "all" || (f.tab === "soon" ? dueSoon(i) : f.tab === "done" ? i.done : !i.done)) &&
      (!f.cat || i.category === f.cat) &&
      (!f.q || `${i.title} ${i.description}`.toLowerCase().includes(f.q)));
    const newest = (a, b) => (b.createdAt || 0) - (a.createdAt || 0);
    const by = {
      created: newest,
      due: (a, b) => (a.dueDate || "9999").localeCompare(b.dueDate || "9999"),
      title: (a, b) => a.title.localeCompare(b.title),
      unlocked: (a, b) => (b.doneAt || 0) - (a.doneAt || 0) || newest(a, b), // B20: locked ones go last
    }[sortKey()];
    list.sort(by); // B20: no second sort on the Unlocked tab, so Dan's choice sticks

    const host = $("#a-list");
    if (!items.length) {
      host.innerHTML = `<div class="empty"><div class="big">🧳</div><p>No trips yet. Plan one, or grab a starter:</p>
        <div style="display:flex;gap:8px;flex-wrap:wrap;justify-content:center">${TEMPLATES.map((t, i) => `<button class="btn btn-sm" data-tpl="${i}">${t.icon.emoji} ${esc(t.title)}</button>`).join("")}</div></div>`;
      $$("[data-tpl]", host).forEach(b => b.onclick = () => edit(null, TEMPLATES[+b.dataset.tpl]));
      return;
    }
    if (!list.length) {
      host.innerHTML = `<div class="empty"><div class="big">${f.tab === "done" ? "🔒" : "🎉"}</div><p>${f.tab === "done" ? "No trips complete yet. Pick one and go!" : f.tab === "active" ? "All caught up! Every trip is complete." : f.tab === "soon" ? "Nothing landing in the next 3 days." : "No matches."}</p></div>`;
      return;
    }
    host.innerHTML = `<div class="grid-cards">${list.map(card).join("")}</div>`;
    $$("[data-check]", host).forEach(b => b.onclick = () => once(b.dataset.check, () => toggleDone(items.find(i => i.id === b.dataset.check))));
    $$("[data-edit]", host).forEach(b => b.onclick = () => edit(items.find(i => i.id === b.dataset.edit)));
    $$("[data-replay]", host).forEach(b => b.onclick = () => celebrate(items.find(i => i.id === b.dataset.replay)));
    $$("[data-del]", host).forEach(b => b.onclick = async () => {
      const a = items.find(i => i.id === b.dataset.del);
      if (!(await confirmBox(`Delete “${a.title}”?`))) return;
      await store.remove("achievements", a.id); await reload(); toast("Deleted");
    });
    $$("[data-step]", host).forEach(cb => cb.onchange = () => once(cb.dataset.step, () => toggleStep(cb.dataset.step, cb.dataset.sid, cb.checked)));
  }

  // D4: a trip card is an itinerary page: the patch on the left, the title in Fraunces, the description
  // in italic serif, the category as a mono chip, the landing time as a mono line (red ink with LATE once
  // it's past), legs as a dotted route of circles (the real checkboxes), a tracked trip's progress as a
  // row of dots (or a dotted bar past 12), and a TRIP COMPLETE stamp with its date once it's done.
  function card(a) {
    const tracked = isTracked(a); // Q10: progress comes from the places list, not steps
    const goal = tracked ? clampGoal(a.track.goal) : 0;
    const have = tracked ? trackCount(a.track, places) : 0;
    const steps = tracked ? [] : (a.steps || []);
    const overdue = !a.done && a.dueDate && a.dueDate < today();
    const doneOn = a.done ? fmtStamp(a.doneAt) : "";
    const pct = goal ? Math.min(1, have / goal) * 100 : 0;
    return `<article class="card ach-card ${a.done ? "done" : ""}">
      ${iconHTML(a.icon, "", !a.done)}
      <div class="ach-body">
        <h3>${esc(a.title)}</h3>
        ${a.description ? `<p class="desc">${esc(a.description)}</p>` : ""}
        <div class="meta">
          ${a.category ? `<span class="chip">${esc(a.category)}</span>` : ""}
          ${a.done ? `<span class="stamp stamp-complete"><span>Trip complete</span>${doneOn ? ` <span class="stamp-date">${doneOn}</span>` : ""}</span>`
                   : a.dueDate ? `<span class="trip-lands${overdue ? " is-late" : ""}">Lands ${fmtDate(a.dueDate)}${overdue ? " · Late" : ""}</span>` : ""}
        </div>
        ${tracked ? `
          ${goal <= 12
            ? `<div class="trip-dots" aria-hidden="true">${Array.from({ length: goal }, (_, i) => `<span class="${i < have ? "on" : ""}"></span>`).join("")}</div>`
            : `<div class="trip-bar" aria-hidden="true"><span class="trip-bar-done" style="width:${pct}%"></span><span class="trip-bar-mark" style="left:${pct}%"></span></div>`}
          <div class="track-line">${Math.min(have, goal)} / ${goal} ${goal === 1 ? "destination" : "destinations"} ${esc(trackLabel(a.track))}</div>` : ""}
        ${steps.length ? `
          <ol class="steps">${steps.map(s => `<li class="${s.done ? "ok" : ""}"><label><input type="checkbox" data-step="${esc(a.id)}" data-sid="${esc(s.id)}" ${s.done ? "checked" : ""} ${a.done ? "disabled" : ""} /><span>${esc(s.text)}</span></label></li>`).join("")}</ol>` : ""}
        <div class="ach-actions">
          <button type="button" class="btn btn-sm btn-ghost" data-edit="${esc(a.id)}">${icon("pencil")}Edit</button>
          ${a.done ? `<button type="button" class="btn btn-sm btn-ghost" data-replay="${esc(a.id)}">${icon("refresh-cw")}Replay</button>` : ""}
          <button type="button" class="btn btn-sm btn-ghost trip-del" data-del="${esc(a.id)}" aria-label="Delete trip" title="Delete trip">${icon("trash-2")}</button>
        </div>
      </div>
      ${tracked // Q10: tracked ones complete by themselves; ✓ only shows the state
        ? `<button class="check" disabled title="Completes by itself from your Logbook" aria-label="${a.done ? "Trip complete" : "Completes by itself"}">✓</button>`
        : `<button class="check" data-check="${esc(a.id)}" title="${a.done ? "Mark as not done" : "Complete!"}" aria-label="${a.done ? "Mark as not done" : "Complete"}">✓</button>`}
    </article>`;
  }

  // B06: one save at a time per achievement. A second click on ✓ (or a step box) while
  // that achievement is still saving is ignored, so it can't unlock or celebrate twice.
  // The cards are redrawn from saved data afterwards, so an ignored click leaves no trace.
  const saving = new Set();
  async function once(id, fn) {
    if (saving.has(id)) return;
    saving.add(id);
    try { await fn(); } finally { saving.delete(id); }
  }

  // B07: whole number 0–1000, the same range the S01 rules allow.
  const clampPoints = (v) => Math.min(1000, Math.max(0, Math.round(+v || 0)));

  async function toggleDone(a) {
    if (a.done) {
      // B07: remember that it was unlocked once. Achievements completed before B07 have
      // no firstUnlockedAt, so their doneAt stands in for it.
      await store.update("achievements", a.id, { done: false, doneAt: null, firstUnlockedAt: a.firstUnlockedAt || a.doneAt || Date.now() });
      toast("Back in progress ↩️");
    } else {
      await unlock(ctx, a);
    }
    await reload();
  }

  async function toggleStep(id, sid, checked) {
    const a = items.find(x => x.id === id);
    if (!a || !a.steps.some(s => s.id === sid)) return reload(); // Q11: changed elsewhere meanwhile
    const steps = a.steps.map(s => s.id === sid ? { ...s, done: checked } : s); // Q11: by id
    if (steps.every(s => s.done)) {
      await store.update("achievements", id, { steps });
      a.steps = steps;
      return toggleDone(a);
    }
    await store.update("achievements", id, { steps });
    await reload();
  }

  async function reload() {
    const [a, pl] = await Promise.all([store.list("achievements", user.uid), store.list("places", user.uid)]);
    items = migrate(a); places = pl; // Q11, Q10
    setDueBadge(items); // Q13
    if (view.isConnected) draw(); // B01
  }

  /* ---------------- editor with icon designer ---------------- */
  function edit(existing, template) {
    const base = existing || template || {};
    const a = {
      title: "", description: "", category: "Food", dueDate: "", animation: "confetti", sound: true,
      ...structuredClone(base),
      icon: { ...NEW_PATCH, ...(base.icon || {}) }, // D4: a starter's own colours, or the ink defaults
    };
    const startSteps = withStepIds(a.steps); // Q11: templates have plain strings
    const tracked0 = isTracked(a); // Q10
    const stepRow = (s) => `<div class="step-row" data-sid="${esc(s.id)}">
      <input name="step" maxlength="120" value="${esc(s.text)}" placeholder="A leg" aria-label="Leg" />
      <button type="button" class="btn btn-sm btn-ghost" data-step-del aria-label="Remove leg">✕</button></div>`;

    let isDirty = () => false; // Q09: set once the form is drawn
    openModal({
      title: existing ? "Edit trip" : "New trip",
      isDirty: () => isDirty(),
      render(body, close) {
        body.innerHTML = `
          <form id="ach-form">
            <label class="field">Title<input name="title" required maxlength="60" pattern=".*\\S.*" title="Can't be blank" value="${esc(a.title)}" placeholder="Eat at 5 food trucks" /></label>
            <label class="field">Description<input name="description" maxlength="160" value="${esc(a.description)}" placeholder="What does it take to complete?" /></label>
            <div class="row">
              <label class="field">Category<input name="category" list="ach-cats" value="${esc(a.category)}" /><datalist id="ach-cats">${[...new Set([...CATS, a.category, ...items.map(i => i.category)].filter(Boolean))].map(c => `<option value="${esc(c)}">`).join("")}</datalist></label>
              <label class="field">Landing time<input name="dueDate" type="date" value="${esc(a.dueDate || "")}" /></label>
            </div>
            <div class="field track-box">
              <label style="display:flex;flex-direction:row;gap:.5rem;align-items:center"><input type="checkbox" name="trackOn" ${tracked0 ? "checked" : ""} /> 🔄 Track automatically from my Logbook</label>
              <div id="track-fields" ${tracked0 ? "" : "hidden"}>
                <div class="row">
                  <label class="field">Count destinations by<select name="trackBy">
                    <option value="tag" ${a.track?.by !== "category" ? "selected" : ""}>Tag</option>
                    <option value="category" ${a.track?.by === "category" ? "selected" : ""}>Category</option></select></label>
                  <label class="field">Which one<input name="trackValue" list="track-list" maxlength="40" value="${esc(a.track?.value || "")}" placeholder="patio, Tacos…" /><datalist id="track-list"></datalist></label>
                  <label class="field">Goal<input name="trackGoal" type="number" min="1" max="500" value="${esc(a.track?.goal || 5)}" /></label>
                </div>
                <p class="muted" style="font-size:.85rem;margin:.2rem 0 0">Counts destinations marked ✅ Been there or 🏠 Common destination. It completes by itself when the goal is reached.</p>
              </div>
            </div>
            <div class="field" id="steps-field" ${tracked0 ? "hidden" : ""}>Legs <span class="muted" style="font-weight:600">(optional — finishing all of them completes the trip)</span>
              <div id="step-list">${(existing ? startSteps : startSteps.map(s => ({ ...s, id: newStepId(), done: false }))).map(stepRow).join("")}</div>
              <button type="button" class="btn btn-sm" id="step-add" style="align-self:flex-start">＋ Add a leg</button></div>

            <h3 class="section-title">🎨 Design the patch</h3>
            <div class="icon-designer">
              <div class="icon-preview"><div id="ip"></div><button type="button" class="btn btn-sm" id="try">▶ Preview</button></div>
              <div>
                <div class="field">Emoji
                  <div class="emoji-grid" id="ed-emoji">${EMOJIS.map(e => `<button type="button" data-e="${e}">${e}</button>`).join("")}</div>
                  <input id="ed-custom" placeholder="…or type/paste any emoji or 1–2 letters" />
                </div>
                <div class="field">Shape<div class="shape-grid" id="ed-shape">${SHAPES.map(s => `<button type="button" data-s="${s}" title="${s}">${iconHTML({ shape: s, emoji: "", shine: false, bg1: "#1d2b4f", bg2: "#2d6e73" })}</button>`).join("")}</div></div>
                <div class="field">Colors
                  ${[["bg1", "From", "ed-bg1"], ["bg2", "To", "ed-bg2"], ["border", "Border", "ed-bd"]].map(([part, label, id]) => `
                  <div class="patch-colours" role="group" aria-labelledby="${id}-name">
                    <span class="patch-colours-name" id="${id}-name">${label}</span>
                    <div class="swatches" data-part="${part}">${swatchesHTML(a.icon[part])}${part === "border" ? creamSwatch(a.icon[part]) : ""}
                      <input type="color" id="${id}" class="swatch-custom" aria-label="${label}: custom colour" title="Custom colour" /></div>
                  </div>`).join("")}
                </div>
                <label class="field" style="display:flex;flex-direction:row;gap:.5rem;align-items:center"><input type="checkbox" id="ed-shine" /> ✨ Shiny</label>
              </div>
            </div>

            <h3 class="section-title">🎬 Completion animation</h3>
            <div class="anim-grid" id="ed-anim">${Object.entries(ANIMATIONS).map(([k, v]) => `<button type="button" data-an="${k}">${v.label}</button>`).join("")}</div>
            <label class="field" style="display:flex;flex-direction:row;gap:.5rem;align-items:center"><input type="checkbox" id="ed-sound" ${a.sound !== false ? "checked" : ""} /> 🔔 Play a chime</label>

            <div class="modal-foot"><button type="button" class="btn" data-cancel>Cancel</button><button class="btn btn-primary" type="submit">${existing ? "Save" : "Create"}</button></div>
          </form>`;

        const paint = () => {
          $("#ip", body).innerHTML = iconHTML(a.icon, "lg");
          $$("[data-e]", body).forEach(b => b.classList.toggle("on", b.dataset.e === a.icon.emoji));
          $$("[data-s]", body).forEach(b => b.classList.toggle("on", b.dataset.s === a.icon.shape));
          // D4: in each colour row the matching swatch is chosen; a colour no swatch has shows as the custom one
          $$("[data-part]", body).forEach(row => {
            const cur = String(a.icon[row.dataset.part] || "").toLowerCase();
            const hit = $$("[data-col]", row).find(x => x.dataset.col.toLowerCase() === cur) || null;
            pickSwatch($$("[data-col]", row), hit);
            $(".swatch-custom", row).classList.toggle("on", !hit);
          });
          $$("[data-an]", body).forEach(b => b.classList.toggle("on", b.dataset.an === a.animation));
          $("#ed-bg1", body).value = a.icon.bg1; $("#ed-bg2", body).value = a.icon.bg2; $("#ed-bd", body).value = a.icon.border;
          $("#ed-shine", body).checked = !!a.icon.shine;
        };
        $$("[data-e]", body).forEach(b => b.onclick = () => { a.icon.emoji = b.dataset.e; paint(); });
        // B14: up to two whole emoji or letters.
        limitGraphemes($("#ed-custom", body), 2);
        $("#ed-custom", body).addEventListener("input", (e) => { const v = firstGraphemes(e.target.value, 2); if (v) { a.icon.emoji = v; paint(); } });
        $$("[data-s]", body).forEach(b => b.onclick = () => { a.icon.shape = b.dataset.s; paint(); });
        $$("[data-part] [data-col]", body).forEach(b => b.onclick = () => { a.icon[b.closest("[data-part]").dataset.part] = b.dataset.col; paint(); });
        $("#ed-bg1", body).oninput = (e) => { a.icon.bg1 = e.target.value; paint(); };
        $("#ed-bg2", body).oninput = (e) => { a.icon.bg2 = e.target.value; paint(); };
        $("#ed-bd", body).oninput = (e) => { a.icon.border = e.target.value; paint(); };
        $("#ed-shine", body).onchange = (e) => { a.icon.shine = e.target.checked; paint(); };
        $("#ed-sound", body).onchange = (e) => { a.sound = e.target.checked; };
        $$("[data-an]", body).forEach(b => b.onclick = () => {
          a.animation = b.dataset.an; paint();
          particles(ANIMATIONS[a.animation].particles, a.icon.emoji);
        });
        $("#try", body).onclick = () => celebrate({ ...a, title: $("[name=title]", body).value || "Your trip" });
        $("[data-cancel]", body).onclick = close;
        paint();

        // Q09: form fields plus the icon designer's state, compared with how it opened
        // Q11: one input per step, each row carrying its step's id
        const stepList = $("#step-list", body);
        const addStep = () => {
          stepList.insertAdjacentHTML("beforeend", stepRow({ id: newStepId(), text: "" }));
          stepList.lastElementChild.querySelector("input").focus();
        };
        $("#step-add", body).onclick = addStep;
        stepList.addEventListener("click", (e) => { if (e.target.closest("[data-step-del]")) e.target.closest(".step-row").remove(); });
        stepList.addEventListener("keydown", (e) => { // Enter in a step adds the next one instead of saving
          if (e.key === "Enter" && e.target.name === "step") { e.preventDefault(); addStep(); }
        });

        // Q10: tracking on hides the steps (progress comes from places); the list offers
        // Dan's own tags or categories
        const fillTrackList = () => {
          const by = $("[name=trackBy]", body).value;
          const opts = by === "category" ? places.map(p => p.category) : places.flatMap(p => p.tags || []);
          $("#track-list", body).innerHTML = [...new Set(opts.filter(Boolean))].sort().map(v => `<option value="${esc(v)}">`).join("");
        };
        fillTrackList();
        $("[name=trackBy]", body).onchange = fillTrackList;
        $("[name=trackOn]", body).onchange = (e) => {
          $("#track-fields", body).hidden = !e.target.checked;
          $("#steps-field", body).hidden = e.target.checked;
        };

        const snap = () => JSON.stringify([[...new FormData($("#ach-form", body))], $$(".step-row", stepList).map(r => r.dataset.sid), a.icon, a.animation, a.sound]);
        const clean = snap();
        isDirty = () => body.isConnected && snap() !== clean;

        $("#ach-form", body).onsubmit = onSave(async (e) => {
          const fd = new FormData(e.target);
          if (!fd.get("title").trim()) { toast("Give the trip a title first"); return; } // B15
          // Q11: each row keeps its step's id, so a reworded step keeps its tick and a new
          // step with an old step's words doesn't inherit one
          const oldSteps = existing ? withStepIds(existing.steps) : [];
          const steps = $$(".step-row", stepList)
            .map(r => ({ id: r.dataset.sid, text: r.querySelector("input").value.trim() }))
            .filter(s => s.text)
            .map(s => ({ ...s, done: oldSteps.find(o => o.id === s.id)?.done || false }));
          // Q10: the automatic rule, or null
          let track = null;
          if (fd.get("trackOn") === "on") {
            const value = fd.get("trackValue").trim().replace(/\s+/g, " ");
            if (!value) { toast("Pick a tag or category to count"); return; }
            track = { by: fd.get("trackBy") === "category" ? "category" : "tag", value, goal: clampGoal(fd.get("trackGoal")) };
          }
          const data = {
            uid: user.uid, track,
            title: fd.get("title").trim(), description: fd.get("description").trim(),
            // F09: points are off the screen. An edit keeps the saved number (S01 rules: whole number
            // 0–1000, so an out-of-range old value is clamped); a new trip saves 0.
            category: fd.get("category").trim(), points: existing ? clampPoints(existing.points) : 0, dueDate: fd.get("dueDate"),
            steps, icon: a.icon, animation: a.animation, sound: a.sound,
          };
          if (existing) { await store.update("achievements", existing.id, data); toast("Saved ✨"); }
          else {
            await store.add("achievements", { ...data, done: false, doneAt: null });
            await ctx.log("goal", a.icon.emoji, `planned a new trip: “${data.title}”`); // F09
            toast("Trip planned 🧳");
          }
          close();
          if (track) await checkTracked(ctx); // Q10: the goal may already be reached
          reload();
        });
      },
    });
  }

  draw();
}
