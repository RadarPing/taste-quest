// F07: ✈️ Wishlist: every destination marked 📌 Want to try, newest first, with where it came
// from and one-tap Show on map, Been there (with Undo) and Remove.
import { $, $$, esc, toast, confirmBox, busy, own } from "./ui.js";
import { CATEGORIES } from "./food.js";
import { checkTracked } from "./achievements.js";
import { listMyPlaces, savePlace, deletePlace } from "./private.js";

// A short address: the first two parts ("900 E 11th St, Austin")
const shortAddr = (a) => String(a || "").split(",").map(s => s.trim()).filter(Boolean).slice(0, 2).join(", ");
const pinned = (p) => typeof p.lat === "number" && typeof p.lng === "number";

export async function renderWishlist(view, ctx) {
  const { store, user } = ctx;
  let privWarned = false;
  const privFail = () => { if (!privWarned) { privWarned = true; toast("Your private notes couldn't load right now", 5000); } };
  let places = await listMyPlaces(store, user.uid, privFail);
  if (!view.isConnected) return null; // B01: left this page while it loaded

  const reload = async () => {
    places = await listMyPlaces(store, user.uid, privFail);
    return view.isConnected;
  };

  function row(p) {
    const addr = shortAddr(p.address);
    const fromName = p.fromUid ? (own(ctx.profiles, p.fromUid)?.name || p.fromName || "a friend") : "";
    return `<article class="card wish-row" data-id="${esc(p.id)}">
      <h3><span>${esc(p.emoji || CATEGORIES[p.category] || "📍")}</span> ${esc(p.name)}</h3>
      <div class="meta"><span class="chip">${esc(p.category || "")}</span>${addr ? ` <span class="muted">📍 ${esc(addr)}</span>` : ""}</div>
      <div class="wish-from muted">${p.fromUid
        ? `From <a href="#/player/${encodeURIComponent(p.fromUid)}">${esc(fromName)}</a>`
        : "Added by you"}</div>
      <div class="wish-actions">
        ${pinned(p) ? `<button type="button" class="btn btn-sm" data-act="map">🗺️ Show on map</button>` : `<span class="muted">No map pin yet</span>`}
        <button type="button" class="btn btn-sm btn-blue" data-act="been">✅ Been there</button>
        <button type="button" class="btn btn-sm btn-ghost" data-act="remove">🗑️ Remove</button>
      </div>
    </article>`;
  }

  // WCAG 2.4.3: after a row leaves, focus the next row's first button, else the previous row's,
  // else the count line. `index` is where the removed row was.
  function focusAfter(index) {
    const rows = $$(".wish-row", view);
    const target = rows[index] || rows[index - 1];
    const el = target ? $("button", target) : ($("#wish-count", view) || $(".empty a", view));
    el?.focus();
  }

  function draw() {
    const list = places.filter(p => p.status === "wishlist")
      .sort((a, b) => (+b.createdAt || 0) - (+a.createdAt || 0));
    if (!list.length) {
      view.innerHTML = `<div class="empty"><div class="big">✈️</div><p>Your Wishlist is empty. Mark a destination <b>Want to try</b> on the Food Map, or copy one from a friend's Passport.</p><a class="btn btn-primary" href="#/food">🗺️ Go to the Food Map</a></div>`;
      return;
    }
    view.innerHTML = `<p class="muted" id="wish-count" tabindex="-1">${list.length} ${list.length === 1 ? "destination" : "destinations"} you want to try</p>
      <div class="wish-list">${list.map(row).join("")}</div>`;
    $$(".wish-row", view).forEach(el => {
      const p = list.find(x => x.id === el.dataset.id);
      $("[data-act=map]", el)?.addEventListener("click", () => showOnMap(p));
      $("[data-act=been]", el).onclick = (e) => been(e.currentTarget, p);
      $("[data-act=remove]", el).onclick = (e) => remove(e.currentTarget, p);
    });
  }

  const indexOf = (p) => $$(".wish-row", view).findIndex(el => el.dataset.id === p.id);

  function showOnMap(p) {
    try { sessionStorage.setItem("tq-food-show", p.id); } catch { /* ignore */ }
    ctx.go("#/food");
  }

  function been(btn, p) {
    return busy(btn, async () => {
      const at = indexOf(p);
      await savePlace(store, p, { status: "visited" });
      checkTracked(ctx); // Q10: a status change may reach a goal
      if (!(await reload())) return;
      draw(); focusAfter(at);
      toast("Marked ✅ Been there", 6000, { label: "Undo", run: () => undo(p.id) });
    }).catch(err => { console.warn("Been there failed", err); toast("Couldn't save that. Check your connection and tap Been there again."); });
  }

  async function undo(id) {
    try {
      const cur = places.find(x => x.id === id);
      if (!cur) return;
      await savePlace(store, cur, { status: "wishlist" });
      checkTracked(ctx);
      if (!(await reload())) return;
      draw();
      const back = $$(".wish-row", view).find(el => el.dataset.id === id);
      (back ? $("button", back) : null)?.focus();
      toast("Put back on your Wishlist ↩️");
    } catch (err) { console.warn("Undo failed", err); toast("Couldn't put it back. Mark it Want to try on the Food Map."); }
  }

  function remove(btn, p) {
    return busy(btn, async () => {
      if (!(await confirmBox(`Remove “${p.name}” from your Wishlist?`, "Remove"))) { if (btn.isConnected) setTimeout(() => btn.focus(), 0); return; }
      const at = indexOf(p);
      await deletePlace(store, user.uid, p);
      if (!(await reload())) return;
      draw(); focusAfter(at);
      toast("Removed from your Wishlist");
    }).catch(err => { console.warn("Remove failed", err); toast("Couldn't remove it. Check your connection and tap Remove again."); });
  }

  draw();
  return null;
}
