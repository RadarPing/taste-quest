// App shell: auth screen, collapsible menu, hash routing, profile editing.
import { createStore } from "./store.js";
import { $, $$, esc, toast, avatar, closeAllModals } from "./ui.js";
import { renderFood } from "./food.js";
import { renderAchievements } from "./achievements.js";
import { renderPlayers, renderPlayer } from "./players.js";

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
    this.profile = this.profiles[this.user.uid] || this.profile;
    drawMe();
  },
  /** Post to the shared activity feed. */
  async log(type, icon, text) {
    try { await store.addActivity({ uid: this.user.uid, type, icon, text }); }
    catch (e) { console.warn("activity log failed", e); }
  },
  go(hash) { location.hash = hash; },
};

/* ---------------- Auth screen ---------------- */
let authMode = "login";
$("#mode-note").innerHTML = store.mode === "local"
  ? "🧪 <b>Local demo mode</b> — accounts live in this browser only. Add a Firebase config to go multiplayer (see README)."
  : "🌐 Online mode — your friends will see your activity.";

$$("[data-auth-tab]").forEach(btn => btn.onclick = () => {
  authMode = btn.dataset.authTab;
  $$("[data-auth-tab]").forEach(b => b.classList.toggle("active", b === btn));
  $$(".signup-only").forEach(el => el.hidden = authMode !== "signup");
  $("#auth-submit").textContent = authMode === "signup" ? "Create account" : "Log in";
  $("#auth-form [name=password]").autocomplete = authMode === "signup" ? "new-password" : "current-password";
  $("#auth-error").hidden = true;
});

$("#auth-form").onsubmit = async (e) => {
  e.preventDefault();
  const f = Object.fromEntries(new FormData(e.target));
  const btn = $("#auth-submit");
  btn.disabled = true;
  $("#auth-error").hidden = true;
  try {
    if (authMode === "signup") await store.signUp(f);
    else await store.signIn(f);
    e.target.reset();
  } catch (err) {
    $("#auth-error").textContent = friendlyAuthError(err);
    $("#auth-error").hidden = false;
  } finally { btn.disabled = false; }
};

function friendlyAuthError(err) {
  const code = err.code || "";
  if (code.includes("email-already")) return "That email already has an account. Try logging in.";
  if (code.includes("invalid-credential") || code.includes("wrong-password") || code.includes("user-not-found")) return "Email or password is wrong.";
  if (code.includes("weak-password")) return "Password needs at least 6 characters.";
  if (code.includes("invalid-email")) return "That email doesn't look right.";
  return err.message || "Something went wrong.";
}

store.onAuth(async (user) => {
  ctx.user = user;
  if (!user) {
    // B08: shut down the page that was open (Players timer, maps) and anything it left
    // on screen. navId++ also marks any render still loading as stale (B01).
    navId++;
    cleanup?.(); cleanup = null;
    closeAllModals();
    $("#view").innerHTML = "";
    $("#app").hidden = true;
    $("#auth-screen").hidden = false;
    return;
  }
  ctx.profile = await store.getProfile(user.uid);
  if (!ctx.profile) { // e.g. account made but profile write failed
    const { defaultProfile } = await import("./store.js");
    ctx.profile = { ...defaultProfile(user.uid, store.pendingName || user.email.split("@")[0]), welcomed: true };
    store.pendingName = null;
    await store.saveProfile(user.uid, ctx.profile);
    await ctx.log("join", "👋", "joined Taste Quest");
  } else if (!ctx.profile.welcomed) {
    await store.saveProfile(user.uid, { welcomed: true });
    await ctx.log("join", "👋", "joined Taste Quest");
  }
  await ctx.refreshProfiles();
  $("#auth-screen").hidden = true;
  $("#app").hidden = false;
  $("#backend-badge").textContent = store.mode === "local" ? "🧪 Local demo" : "🌐 Online";
  // B11: setting location.hash would fire hashchange and render a second time (two maps).
  // replaceState changes the URL without that event, so route() runs exactly once.
  if (!location.hash) history.replaceState(null, "", "#/food");
  route();
});

/* ---------------- Menu ---------------- */
const wide = matchMedia("(min-width: 1000px)");
function setMenu(open) {
  document.body.classList.toggle("menu-open", open);
  $("#menu-toggle").setAttribute("aria-expanded", open);
  $("#scrim").hidden = !open || wide.matches;
  try { localStorage.setItem("tq-menu", open ? "1" : "0"); } catch { /* ignore */ }
}
let saved = null;
try { saved = localStorage.getItem("tq-menu"); } catch { /* ignore */ }
setMenu(wide.matches && saved !== "0");
$("#menu-toggle").onclick = () => setMenu(!document.body.classList.contains("menu-open"));
$("#scrim").onclick = () => setMenu(false);
wide.addEventListener("change", () => setMenu(false));
$$(".nav-link").forEach(a => a.addEventListener("click", () => { if (!wide.matches) setMenu(false); }));
$("#logout-btn").onclick = () => store.signOut();
$("#me-btn").onclick = () => ctx.go("#/me");

function drawMe() { $("#me-btn").innerHTML = avatar(ctx.profile); }

/* ---------------- Router ---------------- */
let cleanup = null;
// B01: each navigation gets a number; a render that finishes after a newer one started is stale.
let navId = 0;
async function route() {
  if (!ctx.user) return;
  const nav = ++navId;
  const [, section = "food", arg] = location.hash.split("/");
  $$(".nav-link").forEach(a => a.classList.toggle("active", a.dataset.route === section || (section === "player" && a.dataset.route === "players")));
  closeAllModals();
  cleanup?.(); cleanup = null;
  const view = $("#view");
  view.innerHTML = "";
  // B01: each visit renders into its own box. Leaving the page detaches the box, so a
  // render that finishes late writes into a box nobody sees instead of the new page.
  // Pages check page.isConnected after each await.
  const page = document.createElement("div");
  page.className = "page";
  view.append(page);
  const titles = { food: "🗺️ Food Map & Diary", achievements: "🏆 Achievements", players: "👥 Players", player: "👤 Player", me: "🙂 My Profile" };
  $("#page-title").textContent = titles[section] || "Taste Quest";
  let done = null;
  try {
    if (section === "food") done = await renderFood(page, ctx);
    else if (section === "achievements") done = await renderAchievements(page, ctx);
    else if (section === "players") done = await renderPlayers(page, ctx);
    else if (section === "player") done = await renderPlayer(page, ctx, arg);
    else if (section === "me") renderMe(page);
    else ctx.go("#/food");
  } catch (e) {
    if (nav !== navId) return; // a page we already left failed: nobody is looking at it
    console.error(e);
    page.innerHTML = `<div class="empty"><div class="big">😵</div><p>Something broke loading this page.</p><pre class="muted">${esc(e.message)}</pre></div>`;
  }
  if (nav !== navId) { done?.(); return; } // stale: stop its timers/maps, leave #view alone
  cleanup = done;
  view.focus({ preventScroll: true });
}
window.addEventListener("hashchange", route);

/* ---------------- My profile ---------------- */
const AVATARS = ["🐻", "🐼", "🦄", "🐸", "🐯", "🐧", "🦁", "🐨", "🐵", "🦖", "🦊", "🐙", "🐝", "🦉", "🐳", "👽", "🤖", "🍕", "🌮", "🍣", "🧁", "🍩", "🔥", "⭐"];
const COLORS = ["#ff4f8b", "#ff8a3d", "#ffc93c", "#2ec4a0", "#3d8bff", "#8b5cf6", "#e5484d", "#14b8a6"];

function renderMe(view) {
  const p = { ...ctx.profile };
  view.innerHTML = `
    <div class="card" style="max-width:640px;margin:0 auto">
      <div class="profile-head">
        <span id="me-preview">${avatar(p, "lg")}</span>
        <div><h2 id="me-name">${esc(p.name)}</h2><span class="muted">${esc(ctx.user.email)}</span></div>
      </div>
      <form id="me-form">
        <label class="field">Display name <input name="name" maxlength="30" value="${esc(p.name)}" required /></label>
        <label class="field">Bio <textarea name="bio" maxlength="160" placeholder="Favorite food? Hot takes?">${esc(p.bio || "")}</textarea></label>
        <div class="field">Avatar
          <div class="emoji-grid">${AVATARS.map(a => `<button type="button" data-av="${a}" class="${a === p.avatar ? "on" : ""}">${a}</button>`).join("")}</div>
          <input name="avatarCustom" maxlength="4" placeholder="…or type/paste any emoji" />
        </div>
        <div class="field">Color
          <div class="swatches">${COLORS.map(c => `<button type="button" class="swatch ${c === p.color ? "on" : ""}" data-col="${c}" style="background:${c}" aria-label="${c}"></button>`).join("")}
          <input type="color" name="color" value="${esc(p.color)}" style="width:52px" /></div>
        </div>
        <div class="modal-foot">
          <a class="btn" href="#/player/${esc(ctx.user.uid)}">View my public page</a>
          <button class="btn btn-primary" type="submit">Save profile</button>
        </div>
      </form>
    </div>`;
  const preview = () => { $("#me-preview").innerHTML = avatar(p, "lg"); };
  $$("[data-av]", view).forEach(b => b.onclick = () => {
    p.avatar = b.dataset.av;
    $$("[data-av]", view).forEach(x => x.classList.toggle("on", x === b)); preview();
  });
  $("[name=avatarCustom]", view).oninput = (e) => { if (e.target.value.trim()) { p.avatar = e.target.value.trim(); preview(); } };
  $$("[data-col]", view).forEach(b => b.onclick = () => {
    p.color = b.dataset.col; $("[name=color]", view).value = p.color;
    $$("[data-col]", view).forEach(x => x.classList.toggle("on", x === b)); preview();
  });
  $("[name=color]", view).oninput = (e) => { p.color = e.target.value; preview(); };
  $("#me-form").onsubmit = async (e) => {
    e.preventDefault();
    const f = new FormData(e.target);
    const data = { name: f.get("name").trim(), bio: f.get("bio").trim(), avatar: p.avatar, color: p.color };
    await store.saveProfile(ctx.user.uid, data);
    ctx.profile = { ...ctx.profile, ...data };
    await ctx.refreshProfiles();
    $("#me-name").textContent = data.name;
    toast("Profile saved ✨");
  };
}

// expose for debugging in the console
window.tq = ctx;
