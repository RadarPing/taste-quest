// App shell: auth screen, the menu (D2: phone tab bar / desktop sidebar), hash routing, profile editing.
import { createStore } from "./store.js";
import { $, $$, esc, toast, avatar, closeAllModals, confirmBox, onSave, busy, friendlyAuthError, firstGraphemes, limitGraphemes, own, swatchesHTML, pickSwatch } from "./ui.js";
import { renderFood } from "./food.js";
import { renderAchievements, setDueBadge } from "./achievements.js";
import { renderPlayers, renderPlayer } from "./players.js";
import { renderWishlist } from "./wishlist.js";
import { icon, sealSVG } from "./icons.js";

const store = await createStore();

/** Shared context handed to every section. */
const ctx = {
  store,
  user: null,
  profile: null,
  profiles: {},
  async refreshProfiles() {
    const list = await store.listProfiles();
    this.profiles = Object.fromEntries(list.map(p => [p.id, p]));
    this.profile = own(this.profiles, this.user.uid) || this.profile; // B16
    drawMe();
  },
  /** Post to the shared activity feed. */
  async log(type, icon, text) {
    try { await store.addActivity({ uid: this.user.uid, type, icon, text }); }
    catch (e) { console.warn("activity log failed", e); }
  },
  go(hash) { location.hash = hash; },
  /** D2: the top bar's title, and (UX5) the browser tab's: "<screen> · My Town". */
  setTitle(text) {
    $("#page-title").textContent = text || "My Town";
    document.title = text ? `${text} · My Town` : "My Town";
  },
  // D2: on phones, Log out and the demo/online badge sit at the foot of your own passport
  signOut() { return store.signOut(); },
  modeLabel: store.mode === "local" ? "🧪 Local demo" : "🌐 Online",
};

// D2: the drawn seal (top bar, sidebar, sign-in cover) and the menu's line icons
$$("[data-seal]").forEach(el => { el.innerHTML = sealSVG(); });
$$("[data-icon]").forEach(el => el.insertAdjacentHTML("afterbegin", icon(el.dataset.icon)));

/* ---------------- Auth screen ---------------- */
let authMode = "login";
$("#mode-note").innerHTML = store.mode === "local"
  ? "🧪 <b>Demo mode:</b> accounts live in this browser only." // W1: no developer talk on screen
  : "🌐 Online mode — your friends will see your activity.";

$$("[data-auth-tab]").forEach(btn => btn.onclick = () => {
  authMode = btn.dataset.authTab;
  $$("[data-auth-tab]").forEach(b => b.classList.toggle("active", b === btn));
  $$(".signup-only").forEach(el => el.hidden = authMode !== "signup");
  $$(".login-only").forEach(el => el.hidden = authMode !== "login"); // Q14
  clearAuthMsgs();
  $("#auth-submit").textContent = authMode === "signup" ? "Create account" : "Log in";
  $("#auth-form [name=password]").autocomplete = authMode === "signup" ? "new-password" : "current-password";
});

// UX2: #auth-error (role=alert) and #auth-info (role=status) never leave the DOM, so screen
// readers announce them; "hidden" means empty text (CSS :empty hides the box).
function clearAuthMsgs() { $("#auth-error").textContent = ""; $("#auth-info").textContent = ""; }

$("#auth-form").onsubmit = onSave(async (e) => {
  const f = Object.fromEntries(new FormData(e.target));
  clearAuthMsgs(); // before the await, so a repeated identical error is re-announced
  try {
    if (authMode === "signup") await store.signUp(f);
    else await store.signIn(f);
    e.target.reset();
  } catch (err) {
    $("#auth-error").textContent = friendlyAuthError(err);
  }
});

// Q14: "Forgot password?" emails a reset link to the address typed above. Firebase doesn't
// say whether an account exists (and neither do we), so success reads the same for any address.
const authMsg = (sel, text) => {
  clearAuthMsgs();
  $(sel).textContent = text;
};
$("#forgot-pw").onclick = (e) => busy(e.currentTarget, async () => {
  const input = $("#auth-form [name=email]");
  const email = input.value.trim();
  if (!email || !input.checkValidity()) { authMsg("#auth-error", "Type your email above first, then tap “Forgot password?”."); input.focus(); return; }
  if (store.mode === "local") { authMsg("#auth-info", "🧪 Password reset only works in online mode. In this demo, accounts live in this browser only."); return; }
  try {
    await store.resetPassword(email);
    authMsg("#auth-info", `📧 If there's an account for ${email}, a reset link is on its way. Check your spam folder too.`);
  } catch (err) {
    if (String(err?.code || "").includes("user-not-found")) authMsg("#auth-info", `📧 If there's an account for ${email}, a reset link is on its way. Check your spam folder too.`);
    else authMsg("#auth-error", friendlyAuthError(err));
  }
});

store.onAuth(async (user) => {
  ctx.user = user;
  if (!user) {
    // B08: shut down the page that was open (Players timer, maps) and anything it left
    // on screen. navId++ also marks any render still loading as stale (B01).
    navId++;
    cleanup?.(); cleanup = null;
    ctx.leaveGuard = null; // Q09
    setDueBadge([]); // Q13: nothing to show when logged out
    closeAllModals();
    $("#view").innerHTML = "";
    $("#app").hidden = true;
    $("#auth-screen").hidden = false;
    document.title = "My Town"; // UX5
    return;
  }
  ctx.profile = await store.getProfile(user.uid);
  if (!ctx.profile) { // e.g. account made but profile write failed
    const { defaultProfile } = await import("./store.js");
    ctx.profile = { ...defaultProfile(user.uid, store.pendingName || user.email.split("@")[0]), welcomed: true };
    store.pendingName = null;
    await store.saveProfile(user.uid, ctx.profile);
    await ctx.log("join", "👋", "joined My Town");
  } else if (!ctx.profile.welcomed) {
    await store.saveProfile(user.uid, { welcomed: true });
    await ctx.log("join", "👋", "joined My Town");
  }
  await ctx.refreshProfiles();
  $("#auth-screen").hidden = true;
  $("#app").hidden = false;
  $("#backend-badge").textContent = ctx.modeLabel;
  $(".nav-link[data-route=me]").setAttribute("href", myPage()); // your public page
  refreshDueBadge(); // Q13
  // B11: setting location.hash would fire hashchange and render a second time (two maps).
  // replaceState changes the URL without that event, so route() runs exactly once.
  if (!location.hash) history.replaceState(null, "", "#/food");
  route();
});

/* ---------------- Menu ---------------- */
// D2: under 768 px the nav is a bottom tab bar (CSS only). From 768 px it's a sidebar that is
// always shown; the button at its top collapses it to an icon rail. The choice is remembered
// ("tq-menu": "0" = collapsed, "1" = open); it starts open.
function setCollapsed(collapsed, remember = true) {
  document.body.classList.toggle("menu-collapsed", collapsed);
  const btn = $("#menu-collapse");
  btn.setAttribute("aria-expanded", String(!collapsed));
  btn.setAttribute("aria-label", collapsed ? "Expand menu" : "Collapse menu");
  btn.innerHTML = icon(collapsed ? "panel-left-open" : "panel-left-close");
  if (remember) try { localStorage.setItem("tq-menu", collapsed ? "0" : "1"); } catch { /* ignore */ }
}
let saved = null;
try { saved = localStorage.getItem("tq-menu"); } catch { /* ignore */ }
setCollapsed(saved === "0", false);
$("#menu-collapse").onclick = () => setCollapsed(!document.body.classList.contains("menu-collapsed"));
$("#logout-btn").onclick = () => ctx.signOut();
// Dan (2026-12-10): My Profile and the avatar button open your public page; its
// "✏️ Edit passport" button (and "#/me") is where editing happens
const myPage = () => `#/player/${ctx.user?.uid || ""}`;
// F09: a passport page's title: "My Passport" for yours, "{Name}'s Passport" for a friend's
function passportTitle(id) {
  if (id && id === ctx.user?.uid) return "My Passport"; // D2: no emoji in titles
  const name = own(ctx.profiles, id)?.name;
  return name ? `${name}'s Passport` : "Passport";
}
ctx.passportTitle = passportTitle;
$("#me-btn").onclick = () => ctx.go(ctx.user ? myPage() : "#/me");

// Q13: the menu's "due soon" number. The Achievements page updates it as it changes; this
// covers login and coming back to the app later (the date may have moved on).
async function refreshDueBadge() {
  const uid = ctx.user?.uid;
  if (!uid) return;
  try {
    const items = await store.list("achievements", uid);
    if (ctx.user?.uid === uid) setDueBadge(items);
  } catch (e) { console.warn("Due-soon count failed", e); }
}
document.addEventListener("visibilitychange", () => { if (document.visibilityState === "visible") refreshDueBadge(); });

function drawMe() { $("#me-btn").innerHTML = avatar(ctx.profile); }

// Q19: saves made with no signal are kept on this phone and sync later (store.js settle)
let queuedNote = 0;
window.addEventListener("tq-sync", e => {
  const { state } = e.detail || {};
  if (state === "queued" && Date.now() - queuedNote > 30000) {
    queuedNote = Date.now();
    toast("📶 Saved on this device. It'll sync when you're back online.", 5000);
  } else if (state === "failed") {
    toast("⚠️ A change you made offline couldn't be saved. Check it, then make the change again.", 8000); // W1: no "Please"
  }
});

/* ---------------- Router ---------------- */
let cleanup = null;
// B01: each navigation gets a number; a render that finishes after a newer one started is stale.
let navId = 0;
// Q09: see onHashChange below
let shownHash = "", shownStep = 0; // the page on screen and its history entry number
let asking = false, redo = null;   // the question is open; how to finish the step if Discard
async function route() {
  if (!ctx.user) return;
  const nav = ++navId;
  const [, section = "food", arg] = location.hash.split("/");
  const mine = section === "player" && arg === ctx.user.uid; // your own public page counts as My Profile
  $$(".nav-link").forEach(a => {
    const on = a.dataset.route === section || (section === "player" && a.dataset.route === (mine ? "me" : "players"));
    a.classList.toggle("active", on);
    if (on) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current"); // D2
  });
  closeAllModals();
  cleanup?.(); cleanup = null;
  ctx.leaveGuard = null; // Q09: the new page sets its own, if it has a form to protect
  // Q09: number each history entry (newer = bigger) so a cancelled step can be undone
  if (history.state?.step == null) history.replaceState({ ...history.state, step: Date.now() }, "");
  shownHash = location.hash; shownStep = history.state.step;
  const view = $("#view");
  view.innerHTML = "";
  // B01: each visit renders into its own box. Leaving the page detaches the box, so a
  // render that finishes late writes into a box nobody sees instead of the new page.
  // Pages check page.isConnected after each await.
  const page = document.createElement("div");
  page.className = "page";
  view.append(page);
  // Q18: a loader until the page draws itself (it replaces it). It fades in after a moment,
  // so a quick page never flashes it; the router clears any left after an error.
  // F10: the loader is a plane flying a dotted route between two pins, captioned "Boarding…".
  page.innerHTML = `<div class="skeleton loader-plane" role="status">
    <div class="loader-route"><svg viewBox="0 0 240 100" aria-hidden="true">
      <path d="M20,80 Q120,-10 220,80"/><circle cx="20" cy="80" r="6"/><circle cx="220" cy="80" r="6"/>
    </svg><span class="loader-jet" aria-hidden="true">✈️</span></div>
    <p class="loader-cap">Boarding…</p></div>`;
  // F09: the travel words (docs/BRIEF.md word list); D2: plain words, no emoji; UX5: the tab title too
  const titles = { food: "Food Map", wishlist: "Wishlist", achievements: "Trips", players: "Travellers", player: passportTitle(arg), me: "Edit passport" };
  ctx.setTitle(own(titles, section) || "");
  let done = null;
  try {
    if (section === "food") done = await renderFood(page, ctx);
    else if (section === "wishlist") done = await renderWishlist(page, ctx); // F07
    else if (section === "achievements") done = await renderAchievements(page, ctx);
    else if (section === "players") done = await renderPlayers(page, ctx);
    else if (section === "player") done = await renderPlayer(page, ctx, arg);
    else if (section === "me") renderMe(page);
    else ctx.go("#/food");
  } catch (e) {
    if (nav !== navId) return; // a page we already left failed: nobody is looking at it
    console.error(e);
    page.innerHTML = `<div class="empty"><div class="big">😵</div><p>This page didn't load. Reload, or go back and try again.</p><pre class="muted">${esc(e.message)}</pre></div>`;
  }
  if (nav !== navId) { done?.(); return; } // stale: stop its timers/maps, leave #view alone
  page.querySelector(":scope > .skeleton")?.remove(); // Q18: never left up
  cleanup = done;
  view.focus({ preventScroll: true });
}
// Q09: a page with a form sets ctx.leaveGuard = () => true while it has unsaved changes.
// Leaving it (menu link, ctx.go, the back or forward button) then asks "Discard changes?".
// While asking, the history step is undone (so nothing re-renders and the typing is kept);
// Discard takes the same step again, so the history list ends up as if nobody had asked.
function onHashChange() {
  if (location.hash === shownHash) return; // the undo below landing back on this page
  if (ctx.user && ctx.leaveGuard?.()) {
    const step = history.state?.step;
    const forward = step == null || step > shownStep; // a new entry (link, go) or the forward button
    if (forward) history.back(); else history.forward();
    if (asking) return;
    asking = true;
    redo = forward ? () => history.forward() : () => history.back();
    confirmBox("Discard changes?", "Discard").then((discard) => {
      asking = false;
      if (!discard) return;
      ctx.leaveGuard = null;
      redo();
    });
    return;
  }
  route();
}
window.addEventListener("hashchange", onHashChange);
// Q09: closing or reloading the tab gets the browser's own "Leave site?" question.
window.addEventListener("beforeunload", (e) => {
  if (ctx.user && ctx.leaveGuard?.()) { e.preventDefault(); e.returnValue = ""; }
});

/* ---------------- My passport (F09; was My profile) ---------------- */
const AVATARS = ["🐻", "🐼", "🦄", "🐸", "🐯", "🐧", "🦁", "🐨", "🐵", "🦖", "🦊", "🐙", "🐝", "🦉", "🐳", "👽", "🤖", "🍕", "🌮", "🍣", "🧁", "🍩", "🔥", "⭐"];

function renderMe(view) {
  const p = { ...ctx.profile };
  view.innerHTML = `
    <div class="card" style="max-width:640px;margin:0 auto">
      <div class="profile-head">
        <span id="me-preview">${avatar(p, "lg")}</span>
        <div><h2 id="me-name">${esc(p.name)}</h2></div><!-- W1: no raw email on screen -->
      </div>
      <form id="me-form">
        <label class="field">Display name <input name="name" maxlength="30" value="${esc(p.name)}" required pattern=".*\\S.*" title="Can't be blank" /></label>
        <label class="field">Bio <textarea name="bio" maxlength="160" placeholder="Favorite food? Hot takes?">${esc(p.bio || "")}</textarea></label>
        <div class="field">Avatar
          <div class="emoji-grid">${AVATARS.map(a => `<button type="button" data-av="${a}" class="${a === p.avatar ? "on" : ""}">${a}</button>`).join("")}</div>
          <input name="avatarCustom" placeholder="…or type/paste any emoji" />
        </div>
        <div class="field">Color
          <div class="swatches">${swatchesHTML(p.color)}
          <input type="color" name="color" value="${esc(p.color)}" style="width:52px" /></div>
        </div>
        <div class="modal-foot">
          <a class="btn" href="#/player/${esc(ctx.user.uid)}">View my passport</a>
          <button class="btn btn-primary" type="submit">Save</button>
        </div>
      </form>
    </div>`;
  const preview = () => { $("#me-preview").innerHTML = avatar(p, "lg"); };
  $$("[data-av]", view).forEach(b => b.onclick = () => {
    p.avatar = b.dataset.av;
    $$("[data-av]", view).forEach(x => x.classList.toggle("on", x === b)); preview();
  });
  // B14: one whole emoji, however many code points it's made of.
  limitGraphemes($("[name=avatarCustom]", view), 1);
  $("[name=avatarCustom]", view).addEventListener("input", (e) => { const v = firstGraphemes(e.target.value, 1); if (v) { p.avatar = v; preview(); } });
  $$("[data-col]", view).forEach(b => b.onclick = () => {
    p.color = b.dataset.col; $("[name=color]", view).value = p.color;
    pickSwatch($$("[data-col]", view), b); preview();
  });
  $("[name=color]", view).oninput = (e) => { p.color = e.target.value; preview(); };
  // Q09: unsaved changes = the form, avatar or color differ from when the page opened (or was last saved)
  const form = $("#me-form", view);
  const snap = () => JSON.stringify([[...new FormData(form)], p.avatar, p.color]);
  let clean = snap();
  ctx.leaveGuard = () => form.isConnected && snap() !== clean;
  form.onsubmit = onSave(async (e) => {
    const f = new FormData(e.target);
    const data = { name: f.get("name").trim(), bio: f.get("bio").trim(), avatar: p.avatar, color: p.color };
    if (!data.name) { toast("Your display name can't be blank"); return; } // B15
    await store.saveProfile(ctx.user.uid, data);
    ctx.profile = { ...ctx.profile, ...data };
    await ctx.refreshProfiles();
    $("#me-name").textContent = data.name;
    clean = snap(); // Q09: saved, so nothing to lose now
    toast("Passport saved ✨");
  });
}

// expose for debugging in the console
window.tq = ctx;
