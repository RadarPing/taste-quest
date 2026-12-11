// Q17: "Only me" places. Their notes and each visit's amount spent and note are kept in
// private/{uid}/places/{placeId}, which only the owner can read (firestore.rules). The
// shared place document keeps them blank, so other players never receive them.

/** What other players may see: the patch with the private fields blanked. */
export function stripPrivate(patch) {
  const out = { ...patch };
  delete out.private;
  if ("notes" in out) out.notes = "";
  if ("visits" in out) out.visits = (out.visits || []).map(v => ({ ...v, spent: 0, note: "" }));
  return out;
}

/** The private document for a place: { notes, visits: { visitId: { spent, note } } }. */
export function privatePart(place) {
  const visits = {};
  for (const v of place.visits || []) {
    if (+v.spent || v.note) visits[v.id] = { spent: +v.spent || 0, note: v.note || "" };
  }
  return { notes: place.notes || "", visits };
}

/** My places with my private fields put back, marked private: true. */
export function mergePrivate(places, priv) {
  return places.map(p => {
    const pr = priv[p.id];
    if (!pr) return p;
    return {
      ...p, private: true, notes: pr.notes || "",
      visits: (p.visits || []).map(v => pr.visits?.[v.id] ? { ...v, ...pr.visits[v.id] } : v),
    };
  });
}

/** My places, with private fields merged in. If they can't load, the shared copies are
 *  returned and onFail is told (so the page still opens). */
export async function listMyPlaces(store, uid, onFail) {
  const [places, priv] = await Promise.all([
    store.list("places", uid),
    store.listPrivate(uid).catch(e => { console.warn("Private notes failed to load", e); onFail?.(e); return null; }),
  ]);
  return priv ? mergePrivate(places, priv) : places;
}

/** Save a change to one of my places. `cur` is the place as I see it (merged), or null for
 *  a new place (then `patch` is the whole place). Returns the place id.
 *  Private: the private copy is written first, so a failure never loses anything; then the
 *  shared copy, with notes and every visit's spent and note blanked.
 *  Not private (any more): the shared copy gets everything back, then the private copy goes. */
export async function savePlace(store, cur, patch) {
  const full = { ...(cur || {}), ...patch };
  const isPrivate = !!full.private;
  if (!cur) {
    const data = { ...patch };
    delete data.private;
    const id = await store.add("places", isPrivate ? stripPrivate(data) : data);
    if (isPrivate) await store.setPrivate(id, privatePart(full));
    return id;
  }
  if (isPrivate) {
    await store.setPrivate(cur.id, privatePart(full));
    await store.update("places", cur.id, stripPrivate({ ...patch, notes: full.notes || "", visits: full.visits || [] }));
  } else {
    const pub = { ...patch };
    delete pub.private;
    if (cur.private) { pub.notes = full.notes || ""; pub.visits = full.visits || []; }
    await store.update("places", cur.id, pub);
    if (cur.private) await store.setPrivate(cur.id, null);
  }
  return cur.id;
}

/** Delete one of my places for good: the shared copy, its Q17 private copy, and every photo
 *  of it (P01). Used by the details view's Delete and the Wishlist's Remove (F07). */
export async function deletePlace(store, uid, p) {
  await store.remove("places", p.id);
  if (p.private) await store.setPrivate(p.id, null).catch(e => console.warn("Private notes not removed", e)); // Q17
  for (const ph of await store.listPhotos({ uid, placeId: p.id })) await store.removePhoto(ph.id);
}
