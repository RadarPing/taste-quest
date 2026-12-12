// P02: someone's place, read-only: everything about it and its full visit history with
// photos, but no edit, delete or log-visit controls. On a friend's place, "📌 Want to try"
// copies it into your own diary.
import { esc, openModal, toast, stars, priceTag, fmtDate, safeUrl, safeColor, busy, own } from "./ui.js";
import { CATEGORIES, STATUSES, matchCategory } from "./food.js";
import { thumbsHTML, wireThumbs } from "./photos.js";

const key = (s) => String(s || "").toLowerCase().replace(/\s+/g, " ").trim();

/** True if `mine` already has this place: same name and same address (or neither has one). */
export function alreadyHave(mine, p) {
  return mine.some(m => key(m.name) === key(p.name) && key(m.address) === key(p.address));
}

/** The copy saved by "Want to try": where it is and what it is, none of the friend's own
 *  ratings, notes, tags or visits. F07: plus who it came from (fromUid, fromName). */
export function wishlistCopy(p, uid, mine, ownerName) {
  const price = Math.round(+p.price) || 0;
  return {
    uid, name: String(p.name || "").trim().slice(0, 80) || "Destination", // W1: was "Place"
    category: matchCategory(p.category || "", mine) || "Other", // Q06
    emoji: [...String(p.emoji || "")].slice(0, 2).join(""), color: safeColor(p.color),
    address: p.address || "", lat: typeof p.lat === "number" ? p.lat : null, lng: typeof p.lng === "number" ? p.lng : null,
    price: Math.min(4, Math.max(0, price)), rating: 0, status: "wishlist",
    website: safeUrl(p.website) ? p.website : "", phone: p.phone || "",
    tags: [], notes: "", favorite: false, visits: [],
    fromUid: p.uid, fromName: [...String(ownerName || "").trim()].slice(0, 30).join("").trim(), // F07
  };
}

export function showPlaceReadOnly(ctx, p) {
  const { store, user } = ctx;
  const mineToo = p.uid === user.uid;
  const owner = own(ctx.profiles, p.uid);
  let photos = [];
  openModal({
    title: `${p.emoji || CATEGORIES[p.category] || "📍"} ${p.name}`,
    render(body) {
      const visits = [...(p.visits || [])].sort((a, b) => String(b.date).localeCompare(String(a.date)));
      const spent = visits.reduce((s, v) => s + (+v.spent || 0), 0);
      const q = p.lat != null ? `${p.lat},${p.lng}` : encodeURIComponent(p.address || p.name);
      body.innerHTML = `
        <p class="muted" style="margin-top:0">${mineToo ? "Your destination, as friends see it." : `From ${esc(owner?.name || "a traveller")}'s Logbook.`}</p>
        <div class="meta" style="display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin-bottom:8px">
          ${priceTag(p.price)} ${stars(p.rating)} <span class="chip">${esc(p.category || "")}</span>
          <span class="chip">${esc(own(STATUSES, p.status) || "")}</span> ${p.favorite ? `<span class="chip">💖 Favorite</span>` : ""}
        </div>
        ${p.address ? `<p>📍 ${esc(p.address)} · <a target="_blank" rel="noopener" href="https://www.google.com/maps/search/?api=1&query=${q}">Directions ↗</a></p>` : ""}
        ${safeUrl(p.website) ? `<p>🔗 <a target="_blank" rel="noopener" href="${esc(safeUrl(p.website))}">${esc(p.website)}</a></p>` : ""}
        ${p.phone ? `<p>📞 ${esc(p.phone)}</p>` : ""}
        ${(p.tags || []).length ? `<p>${p.tags.map(t => `<span class="chip">#${esc(t)}</span>`).join(" ")}</p>` : ""}
        ${p.notes ? `<h3 class="section-title">📝 Notes</h3><p style="white-space:pre-wrap">${esc(p.notes)}</p>` : ""}
        <h3 class="section-title">📖 History <span class="badge">${visits.length} ${visits.length === 1 ? "visit" : "visits"} · $${Math.round(spent)}</span></h3>
        <div id="ro-visits">${visits.map(v => `
          <div class="visit">
            <div class="when">${fmtDate(v.date)} ${v.rating ? stars(v.rating) : ""} ${v.spent ? `· $${esc(v.spent)}` : ""}</div>
            ${v.dish ? `<div><b>🍴 ${esc(v.dish)}</b></div>` : ""}
            ${v.note ? `<div class="muted">${esc(v.note)}</div>` : ""}
            <div class="visit-photos" data-vid="${esc(v.id)}"></div>
          </div>`).join("") || `<p class="muted">No visits logged yet.</p>`}</div>
        ${mineToo ? "" : `<div class="modal-foot"><span class="spacer"></span>
          <button class="btn btn-primary" id="want-try">📌 Want to try</button></div>`}`;

      wireThumbs(body, store, (id) => photos.find(ph => ph.id === id));
      store.listPhotos({ uid: p.uid, placeId: p.id }).then(list => {
        photos = list.sort((a, b) => (a.createdAt || 0) - (b.createdAt || 0));
        if (!body.isConnected) return;
        body.querySelectorAll(".visit-photos").forEach(el => {
          el.innerHTML = thumbsHTML(photos.filter(ph => ph.visitId === el.dataset.vid));
        });
      }).catch(err => console.warn("Photos failed to load", err));

      const want = body.querySelector("#want-try");
      if (!want) return;
      const markHave = () => { want.textContent = "✓ In your Logbook"; want.disabled = true; want.dataset.have = "1"; };
      store.list("places", user.uid).then(mine => { if (alreadyHave(mine, p)) markHave(); }).catch(() => {});
      // busy() re-enables the button when it finishes, so "In your Logbook" is set after it
      want.onclick = () => busy(want, async () => {
        const mine = await store.list("places", user.uid);
        if (alreadyHave(mine, p)) { toast("Already in your Logbook"); return true; }
        const copy = wishlistCopy(p, user.uid, mine, owner?.name);
        await store.add("places", copy);
        await ctx.log("place", copy.emoji || CATEGORIES[copy.category] || "📍", `added to their wishlist: ${copy.name}`);
        toast("Added to your Wishlist 📌");
        return true;
      }).then(ok => { if (ok) markHave(); })
        .catch(err => { console.warn("Want to try failed", err); toast("Couldn't add it. Check your connection, then tap Want to try again."); });
    },
  });
}
