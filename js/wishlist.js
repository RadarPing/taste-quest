// F07: ✈️ Wishlist: every destination marked 📌 Want to try, newest first, with where it came
// from and one-tap Show on map, Been there (with Undo) and Remove.
import { $, $$, esc, toast, confirmBox, busy, own, stampHTML } from "./ui.js";
import { CATEGORIES, STATUSES } from "./food.js";
import { icon } from "./icons.js";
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

  // D4: a Wishlist row is a visa page, like a Logbook card: the name in Fraunces, one mono meta line
  // (category, then the short address), a red Want to try stamp at the top right, the source line in
  // mono small caps, and the actions with drawn icons.
  function row(p) {
    const addr = shortAddr(p.address);
    const fromName = p.fromUid ? (own(ctx.profiles, p.fromUid)?.name || p.fromName || "a friend") : "";
    const meta = [p.category ? `<span>${esc(p.category)}</span>` : "",
      addr ? `<span class="wish-addr">${icon("map-pin")}${esc(addr)}</span>` : ""].filter(Boolean).join(`<span class="sep" aria-hidden="true"> · </span>`);
    return `<article class="card wish-row visa" data-id="${esc(p.id)}">
      <div class="visa-head">
        <h3 class="visa-name"><span class="visa-emoji">${esc(p.emoji || CATEGORIES[p.category] || "📍")}</span> ${esc(p.name)}</h3>
        <div class="visa-stamp">${stampHTML("wishlist", STATUSES.wishlist)}</div>
      </div>
      ${meta ? `<div class="visa-meta">${meta}</div>` : ""}
      <div class="wish-from">${p.fromUid
        ? `From <a href="#/player/${encodeURIComponent(p.fromUid)}">${esc(fromName)}</a>`
        : "Added by you"}</div>
      <div class="wish-actions">
        ${pinned(p) ? `<button type="button" class="btn btn-sm" data-act="map">${icon("map")}Show on map</button>` : `<span class="wish-nopin">No map pin yet</span>`}
        <button type="button" class="btn btn-sm btn-blue" data-act="been">${icon("check")}Been there</button>
        <button type="button" class="btn btn-sm btn-ghost" data-act="remove">${icon("trash-2")}Remove</button>
      </div>
    </article>`;
  }

  // D4: Been there first presses a green Been there stamp onto the row (scales from 1.4 to 1 with a
  // slight turn, about 250 ms), then the row leaves. Purely visual: the save starts at once. With
  // reduced motion the stamp just appears and there is no wait. Resolves when the row may leave.
  const reduceMotion = () => matchMedia("(prefers-reduced-motion: reduce)").matches;
  function pressStamp(rowEl) {
    if (!rowEl) return { done: Promise.resolve(), undo() {} };
    const still = reduceMotion();
    const el = document.createElement("div");
    el.className = `wish-press${still ? "" : " is-pressing"}`;
    el.setAttribute("aria-hidden", "true"); // the toast says it
    el.innerHTML = stampHTML("visited", STATUSES.visited, { large: true });
    rowEl.append(el);
    return { done: new Promise(r => setTimeout(r, still ? 0 : 280)), undo: () => el.remove() };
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
      view.innerHTML = `<div class="empty"><div class="big">✈️</div><p>Your Wishlist is empty. Mark a destination <b>Want to try</b> on the Food Map, or copy one from a friend's Passport.</p><a class="btn btn-primary" href="#/food">${icon("map")}Go to the Food Map</a></div>`;
      return;
    }
    view.innerHTML = `<p class="wish-count" id="wish-count" tabindex="-1">${list.length} ${list.length === 1 ? "destination" : "destinations"} you want to try</p>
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
    if (!btn || btn.disabled) return; // B04: a second tap while saving does nothing (and presses no second stamp)
    const press = pressStamp(btn.closest(".wish-row")); // D4: visual only; the save below starts now
    return busy(btn, async () => {
      const at = indexOf(p);
      await savePlace(store, p, { status: "visited" });
      checkTracked(ctx); // Q10: a status change may reach a goal
      if (!(await reload())) return;
      await press.done; // D4: let the stamp land before the row leaves
      if (!view.isConnected) return;
      draw(); focusAfter(at);
      toast("Marked ✅ Been there", 6000, { label: "Undo", run: () => undo(p.id) });
    }).catch(err => { press.undo(); console.warn("Been there failed", err); toast("Couldn't save that. Check your connection and tap Been there again."); });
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
