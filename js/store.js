// Data layer with one interface and two backends:
//   LocalStore    – localStorage, works offline / with zero setup (demo)
//   FirebaseStore – Firebase Auth + Firestore, real multiplayer
// Collections: profiles, places, achievements, activity (+ reactions, Q15), photos + photoData (P01),
// private/{uid}/places (Q17)

import { FIREBASE_CONFIG } from "./config.js";
import { localDate } from "./ui.js";

const uid = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 9);

/** B03: longest feed post, in UTF-16 units (what JS .length counts). Cut on whole
 *  characters so an emoji is never split in half. */
export const FEED_TEXT_MAX = 200;
export function clipFeedText(text = "") {
  text = String(text);
  if (text.length <= FEED_TEXT_MAX) return text;
  let out = "";
  const parts = typeof Intl.Segmenter === "function"
    ? [...new Intl.Segmenter().segment(text)].map(s => s.segment)
    : [...text];
  for (const ch of parts) {
    if (out.length + ch.length > FEED_TEXT_MAX - 1) break;
    out += ch;
  }
  return out + "…";
}

/** B03: Firestore returns server timestamps as Timestamp objects; the app works in
 *  milliseconds (timeAgo, sorting), so convert every top-level Timestamp field. */
export function fromDoc(data, id) {
  const out = { ...data };
  for (const [k, v] of Object.entries(out)) {
    if (v && typeof v.toMillis === "function") out[k] = v.toMillis();
  }
  if (id !== undefined) out.id = id;
  return out;
}

/* ------------------------------------------------------------ */
/* Local demo backend                                            */
/* ------------------------------------------------------------ */
class LocalStore {
  mode = "local";
  #key = "tq-db-v1";
  #sessKey = "tq-session";
  #listeners = [];

  constructor() {
    this.db = this.#load();
    if (!this.db.seeded) this.#seed();
    // B10: another tab saved; pick up its data so reads here aren't stale.
    addEventListener("storage", (e) => { if (e.key === this.#key) this.#refresh(); });
  }
  // B10: re-read what's in localStorage now. Every write calls this right before it
  // changes its one document, so the save keeps whatever other tabs added meanwhile.
  #refresh() {
    const fresh = this.#load();
    if (fresh.seeded) this.db = fresh;
  }
  #load() {
    try {
      const raw = JSON.parse(localStorage.getItem(this.#key));
      if (raw && raw.profiles) return raw;
    } catch { /* fall through */ }
    return { users: {}, profiles: {}, places: {}, achievements: {}, activity: {} };
  }
  #save() {
    try { localStorage.setItem(this.#key, JSON.stringify(this.db)); }
    catch (e) { console.warn("Could not save", e); }
  }
  async #hash(pw, salt) {
    const data = new TextEncoder().encode(salt + ":" + pw);
    const buf = await crypto.subtle.digest("SHA-256", data);
    return [...new Uint8Array(buf)].map(b => b.toString(16).padStart(2, "0")).join("");
  }
  #emit() {
    const u = this.currentUser();
    this.#listeners.forEach(cb => cb(u));
  }

  currentUser() {
    let id = null;
    try { id = localStorage.getItem(this.#sessKey); } catch { /* ignore */ }
    if (!id || !this.db.users[id]) return null;
    return { uid: id, email: this.db.users[id].email };
  }
  onAuth(cb) {
    this.#listeners.push(cb);
    queueMicrotask(() => cb(this.currentUser()));
  }
  async signUp({ email, password, name }) {
    email = email.trim().toLowerCase();
    if (Object.values(this.db.users).some(u => u.email === email)) throw new Error("That email already has an account. Log in instead.");
    const id = uid();
    const salt = uid();
    const pw = await this.#hash(password, salt);
    this.#refresh(); // B10
    this.db.users[id] = { email, salt, pw };
    this.db.profiles[id] = defaultProfile(id, name || email.split("@")[0]);
    this.#save();
    localStorage.setItem(this.#sessKey, id);
    this.#emit();
  }
  async signIn({ email, password }) {
    email = email.trim().toLowerCase();
    const entry = Object.entries(this.db.users).find(([, u]) => u.email === email);
    if (!entry) throw new Error("No account with that email here. Check it, or sign up.");
    const [id, u] = entry;
    if ((await this.#hash(password, u.salt)) !== u.pw) throw new Error("Wrong password. Check it and try again.");
    localStorage.setItem(this.#sessKey, id);
    this.#emit();
  }
  // Q14: demo accounts have no email behind them, so there's nothing to send
  async resetPassword() {
    throw new Error("Password reset only works in online mode. In this demo, accounts live in this browser only.");
  }
  async signOut() {
    localStorage.removeItem(this.#sessKey);
    this.#emit();
  }

  async getProfile(id) { return this.db.profiles[id] || null; }
  async saveProfile(id, data) {
    this.#refresh(); // B10
    this.db.profiles[id] = { ...this.db.profiles[id], ...data, id };
    this.#save();
  }
  async listProfiles() { return Object.values(this.db.profiles); }

  async list(col, ownerId) {
    return Object.values(this.db[col]).filter(d => d.uid === ownerId);
  }
  async listAll(col) { return Object.values(this.db[col]); }
  async add(col, data) {
    const id = uid();
    this.#refresh(); // B10
    this.db[col][id] = { ...data, id, createdAt: Date.now(), updatedAt: Date.now() };
    this.#save();
    return id;
  }
  async update(col, id, patch) {
    this.#refresh(); // B10
    this.db[col][id] = { ...this.db[col][id], ...patch, id, updatedAt: Date.now() };
    this.#save();
  }
  async remove(col, id) {
    this.#refresh(); // B10
    delete this.db[col][id];
    this.#save();
  }
  // P01: photos. `photos/{id}` holds the details and a small thumbnail; `photoData/{id}`
  // (same id) holds the full-size picture, loaded only when someone opens it.
  #col(name) { return (this.db[name] ||= {}); }
  async listPhotos(match) {
    return Object.values(this.#col("photos")).filter(ph => Object.entries(match).every(([k, v]) => ph[k] === v));
  }
  async getPhotoData(id) { return this.#col("photoData")[id]?.data || null; }
  async addPhoto({ id, data, ...meta }) {
    id ||= uid();
    this.#refresh(); // B10
    this.#col("photos")[id] = { ...meta, id, createdAt: Date.now() };
    this.#col("photoData")[id] = { uid: meta.uid, data };
    try { localStorage.setItem(this.#key, JSON.stringify(this.db)); }
    catch (e) { // demo storage is only ~5 MB: undo, and say so
      delete this.db.photos[id]; delete this.db.photoData[id];
      const err = new Error("The demo's storage in this browser is full, so the photo wasn't saved. Photos have room to spare in online mode.");
      err.code = "local/full";
      throw err;
    }
    return id;
  }
  async removePhoto(id) {
    this.#refresh(); // B10
    delete this.#col("photos")[id]; delete this.#col("photoData")[id];
    this.#save();
  }

  async listActivity(limit = 50) {
    return Object.values(this.db.activity).sort((a, b) => b.at - a.at).slice(0, limit);
  }
  // B12: one player's newest posts, however many newer posts other players have made.
  async listActivityFor(uid, limit = 15) {
    return Object.values(this.db.activity).filter(a => a.uid === uid).sort((a, b) => b.at - a.at).slice(0, limit);
  }
  // Q17: my private notes and amounts, { placeId: { notes, visits } }. Like the online rules,
  // only the owner gets them.
  async listPrivate(ownerId) {
    if (ownerId !== this.currentUser()?.uid) return {};
    return { ...(this.#col("private")[ownerId] || {}) };
  }
  async setPrivate(placeId, data) { // null removes it
    const me = this.currentUser()?.uid;
    if (!me) throw new Error("Log in first.");
    this.#refresh(); // B10
    const mine = (this.#col("private")[me] ||= {});
    if (data) mine[placeId] = data; else delete mine[placeId];
    this.#save();
  }
  // Q16: demo mode has no live updates; returning null tells the page to poll instead.
  watchActivity() { return null; }
  // Q15: 🔥 reactions. { postId: [uid, ...] } for the posts asked about.
  async listReactions(ids) {
    const all = this.#col("reactions");
    return Object.fromEntries(ids.map(id => [id, Object.keys(all[id] || {})]));
  }
  // Q15: add (on = true) or take back my own 🔥 on a post
  async react(postId, on) {
    const me = this.currentUser()?.uid;
    if (!me) throw new Error("Log in first.");
    this.#refresh(); // B10
    const all = this.#col("reactions");
    if (on) (all[postId] ||= {})[me] = { uid: me, at: Date.now() };
    else if (all[postId]) { delete all[postId][me]; if (!Object.keys(all[postId]).length) delete all[postId]; }
    this.#save();
  }
  async addActivity(entry) {
    const id = uid();
    this.#refresh(); // B10
    // One browser, so the local clock is fine here (B03).
    this.db.activity[id] = { ...entry, text: clipFeedText(entry.text), id, at: Date.now() };
    this.#save();
  }

  // A couple of pretend friends so the multiplayer board isn't empty in demo mode.
  #seed() {
    const now = Date.now(), H = 3600e3, D = 24 * H;
    const friends = [
      { id: "demo-maya", name: "Maya", avatar: "🦊", color: "#ff8a3d", bio: "Taco truck cartographer." },
      { id: "demo-leo", name: "Leo", avatar: "🐙", color: "#3d8bff", bio: "Will drive 40 minutes for ramen." },
    ];
    for (const f of friends) this.db.profiles[f.id] = { ...defaultProfile(f.id, f.name), ...f, demo: true };
    const P = (o) => { const id = uid(); this.db.places[id] = { id, createdAt: now - 5 * D, updatedAt: now, visits: [], tags: [], favorite: false, status: "visited", ...o }; return id; };
    P({ uid: "demo-maya", name: "Veracruz All Natural", category: "Food truck", emoji: "🌮", color: "#ff8a3d", address: "E Cesar Chavez St, Austin, TX", lat: 30.2585, lng: -97.7262, price: 1, rating: 5, tags: ["tacos", "breakfast"], favorite: true, notes: "Migas taco. That's it. That's the note.", visits: [{ id: uid(), date: localDate(new Date(now - 2 * D)), rating: 5, spent: 12, note: "Migas x2" }] });
    P({ uid: "demo-maya", name: "Franklin Barbecue", category: "BBQ", emoji: "🍖", color: "#e5484d", address: "900 E 11th St, Austin, TX", lat: 30.2701, lng: -97.7313, price: 3, rating: 0, status: "wishlist", tags: ["bbq", "line"], notes: "Bring a chair. Get there at 7." });
    P({ uid: "demo-leo", name: "Ramen Tatsu-Ya", category: "Restaurant", emoji: "🍜", color: "#8b5cf6", address: "N Lamar Blvd, Austin, TX", lat: 30.3329, lng: -97.7213, price: 2, rating: 4, tags: ["ramen", "date night"], notes: "Tonkotsu original + bomb.", visits: [{ id: uid(), date: localDate(new Date(now - 6 * D)), rating: 4, spent: 22, note: "Ol' Skool bowl" }] });
    const A = (o) => { const id = uid(); this.db.achievements[id] = { id, createdAt: now - 7 * D, updatedAt: now, steps: [], category: "Food", points: 10, icon: { emoji: "🏆", shape: "circle", bg1: "#ff4f8b", bg2: "#ffc93c", border: "#ffffff", shine: true }, animation: "confetti", done: false, ...o }; return id; };
    A({ uid: "demo-maya", title: "Taco Trail", description: "Try 10 different taco trucks.", points: 50, done: true, doneAt: now - 3 * H, icon: { emoji: "🌮", shape: "hexagon", bg1: "#ff8a3d", bg2: "#ffc93c", border: "#fff", shine: true } });
    A({ uid: "demo-leo", title: "Hot Route", description: "Finish a 10-pepper spicy bowl.", points: 30, icon: { emoji: "🌶️", shape: "shield", bg1: "#e5484d", bg2: "#ff8a3d", border: "#fff", shine: true }, animation: "fireworks" });
    const act = (o) => { const id = uid(); this.db.activity[id] = { id, ...o }; };
    act({ uid: "demo-maya", type: "achievement", icon: "🌮", text: "completed the trip “Taco Trail” ✈️", at: now - 3 * H }); // F09 words; W1: Taco Trail
    act({ uid: "demo-leo", type: "visit", icon: "🍜", text: "visited Ramen Tatsu-Ya", at: now - 6 * D });
    act({ uid: "demo-maya", type: "place", icon: "🍖", text: "added Franklin Barbecue to their wishlist", at: now - 5 * D });
    this.db.seeded = true;
    this.#save();
  }
}

/* ------------------------------------------------------------ */
/* Firebase backend                                              */
/* ------------------------------------------------------------ */
const FB = "https://www.gstatic.com/firebasejs/10.12.2/";

/** Q19: Firestore with its offline cache on (kept in this browser, shared by its tabs), so
 *  the app opens from the cache and works with no signal. Falls back to the normal (memory)
 *  cache if the browser refuses. */
export function openFirestore(F, app) {
  try {
    return F.initializeFirestore(app, { localCache: F.persistentLocalCache({ tabManager: F.persistentMultipleTabManager() }) });
  } catch (e) {
    console.warn("Offline cache unavailable; continuing without it", e);
    return F.getFirestore(app);
  }
}

/** Q19: how long a save waits for the server before the app carries on. */
export const SYNC_WAIT = 4000;
/** Q19: a Firestore write only settles once the server has it, which never happens with no
 *  signal. Wait up to `wait` ms: a quick success or failure behaves as before. After that the
 *  write is already kept on this device and syncs by itself later; the page carries on, and
 *  a "tq-sync" event says so ("queued"), or later that it failed ("failed"). */
export function settle(write, wait = SYNC_WAIT) {
  let timer;
  const LATE = {}; // a marker only the timeout returns
  const late = new Promise(ok => { timer = setTimeout(() => ok(LATE), wait); });
  return Promise.race([write.finally(() => clearTimeout(timer)), late]).then(r => {
    if (r !== LATE) return r;
    window.dispatchEvent(new CustomEvent("tq-sync", { detail: { state: "queued" } }));
    write.then(
      () => window.dispatchEvent(new CustomEvent("tq-sync", { detail: { state: "synced" } })),
      e => { console.warn("A change saved offline couldn't sync", e); window.dispatchEvent(new CustomEvent("tq-sync", { detail: { state: "failed", error: e } })); });
    return undefined;
  });
}

class FirebaseStore {
  mode = "firebase";
  async init(config) {
    const app = await import(FB + "firebase-app.js");
    this.A = await import(FB + "firebase-auth.js");
    this.F = await import(FB + "firebase-firestore.js");
    this.app = app.initializeApp(config);
    this.auth = this.A.getAuth(this.app);
    this.db = openFirestore(this.F, this.app); // Q19
    return this;
  }
  currentUser() {
    const u = this.auth.currentUser;
    return u ? { uid: u.uid, email: u.email } : null;
  }
  onAuth(cb) {
    this.A.onAuthStateChanged(this.auth, u => cb(u ? { uid: u.uid, email: u.email } : null));
  }
  async signUp({ email, password, name }) {
    // The auth listener fires before this function returns and creates the
    // profile itself (see app.js), so hand it the chosen name instead of
    // racing it with a second profile write.
    this.pendingName = (name || "").trim() || null;
    await this.A.createUserWithEmailAndPassword(this.auth, email.trim(), password);
  }
  async signIn({ email, password }) {
    await this.A.signInWithEmailAndPassword(this.auth, email.trim(), password);
  }
  async signOut() { await this.A.signOut(this.auth); }
  // Q14: Firebase emails a link to its own reset page
  async resetPassword(email) { await this.A.sendPasswordResetEmail(this.auth, email.trim()); }

  async getProfile(id) {
    const s = await this.F.getDoc(this.F.doc(this.db, "profiles", id));
    return s.exists() ? fromDoc(s.data(), id) : null;
  }
  async saveProfile(id, data) {
    await settle(this.F.setDoc(this.F.doc(this.db, "profiles", id), { ...data, id }, { merge: true })); // Q19
  }
  async listProfiles() { return this.listAll("profiles"); }

  async list(col, ownerId) {
    const { collection, query, where, getDocs } = this.F;
    const snap = await getDocs(query(collection(this.db, col), where("uid", "==", ownerId)));
    return snap.docs.map(d => fromDoc(d.data(), d.id));
  }
  async listAll(col) {
    const snap = await this.F.getDocs(this.F.collection(this.db, col));
    return snap.docs.map(d => fromDoc(d.data(), d.id));
  }
  async add(col, data) {
    // B03: the server sets the time, so a wrong (or faked) device clock can't skew sorting.
    const now = this.F.serverTimestamp();
    // Q19: the id is made here, so it's known even while the save waits for signal
    const ref = this.F.doc(this.F.collection(this.db, col));
    await settle(this.F.setDoc(ref, { ...data, createdAt: now, updatedAt: now }));
    return ref.id;
  }
  async update(col, id, patch) {
    await settle(this.F.updateDoc(this.F.doc(this.db, col, id), { ...patch, updatedAt: this.F.serverTimestamp() })); // Q19
  }
  async remove(col, id) { await settle(this.F.deleteDoc(this.F.doc(this.db, col, id))); } // Q19
  // P01: see LocalStore. Both documents are written (and deleted) together in one batch.
  async listPhotos(match) {
    const { collection, query, where, getDocs } = this.F;
    const snap = await getDocs(query(collection(this.db, "photos"), ...Object.entries(match).map(([k, v]) => where(k, "==", v))));
    return snap.docs.map(d => fromDoc(d.data(), d.id));
  }
  async getPhotoData(id) {
    const s = await this.F.getDoc(this.F.doc(this.db, "photoData", id));
    return s.exists() ? s.data().data : null;
  }
  async addPhoto({ id, data, ...meta }) {
    const { doc, collection, writeBatch, serverTimestamp } = this.F;
    const ref = id ? doc(this.db, "photos", id) : doc(collection(this.db, "photos"));
    const b = writeBatch(this.db);
    b.set(ref, { ...meta, createdAt: serverTimestamp() });
    b.set(doc(this.db, "photoData", ref.id), { uid: meta.uid, data });
    await settle(b.commit()); // Q19
    return ref.id;
  }
  async removePhoto(id) {
    const b = this.F.writeBatch(this.db);
    b.delete(this.F.doc(this.db, "photos", id));
    b.delete(this.F.doc(this.db, "photoData", id));
    await settle(b.commit()); // Q19
  }
  // B12: needs a composite index (uid ascending, at descending). The first run logs a
  // Firestore error whose link creates it in one click.
  async listActivityFor(uid, max = 15) {
    const { collection, query, where, orderBy, limit, getDocs } = this.F;
    const snap = await getDocs(query(collection(this.db, "activity"), where("uid", "==", uid), orderBy("at", "desc"), limit(max)));
    return snap.docs.map(d => fromDoc(d.data(), d.id));
  }
  // Q17: private/{uid}/places/{placeId}; the rules let only that uid read or write them.
  async listPrivate(ownerId) {
    if (ownerId !== this.currentUser()?.uid) return {};
    const snap = await this.F.getDocs(this.F.collection(this.db, "private", ownerId, "places"));
    return Object.fromEntries(snap.docs.map(d => [d.id, d.data()]));
  }
  async setPrivate(placeId, data) {
    const me = this.currentUser()?.uid;
    if (!me) throw new Error("Log in first.");
    const ref = this.F.doc(this.db, "private", me, "places", placeId);
    await settle(data ? this.F.setDoc(ref, data) : this.F.deleteDoc(ref)); // Q19
  }
  // Q15: reactions live in activity/{post}/reactions/{uid}; the doc id is the reacting
  // user, so each player can only have one 🔥 per post and only write their own (rules).
  // One small read per post shown, so no extra index is needed.
  async listReactions(ids) {
    const { collection, getDocs } = this.F;
    const lists = await Promise.all(ids.map(id =>
      getDocs(collection(this.db, "activity", id, "reactions")).then(s => s.docs.map(d => d.id))));
    return Object.fromEntries(ids.map((id, i) => [id, lists[i]]));
  }
  async react(postId, on) {
    const me = this.currentUser()?.uid;
    if (!me) throw new Error("Log in first.");
    const ref = this.F.doc(this.db, "activity", postId, "reactions", me);
    await settle(on ? this.F.setDoc(ref, { uid: me, at: this.F.serverTimestamp() }) : this.F.deleteDoc(ref)); // Q19
  }
  // Q16: the newest `max` posts, live. onChange(list) runs now and on every change;
  // onError(err) if the listener stops (it doesn't restart itself). Returns unsubscribe.
  watchActivity(max, onChange, onError) {
    const { collection, query, orderBy, limit, onSnapshot } = this.F;
    return onSnapshot(query(collection(this.db, "activity"), orderBy("at", "desc"), limit(max)),
      // A post of mine that's still saving has no server time yet: use the estimate, not null
      snap => onChange(snap.docs.map(d => fromDoc(d.data({ serverTimestamps: "estimate" }), d.id))),
      err => onError?.(err));
  }
  async listActivity(max = 50) {
    const { collection, query, orderBy, limit, getDocs } = this.F;
    const snap = await getDocs(query(collection(this.db, "activity"), orderBy("at", "desc"), limit(max)));
    return snap.docs.map(d => fromDoc(d.data(), d.id));
  }
  async addActivity(entry) {
    // B03: `at` is set by the server, so a post can't be dated in the future and pin itself
    // to the top of the feed. The S01 rules require at == request.time.
    await settle(this.F.setDoc(this.F.doc(this.F.collection(this.db, "activity")), // Q19
      { ...entry, text: clipFeedText(entry.text), at: this.F.serverTimestamp() }));
  }
}

export function defaultProfile(id, name) {
  const avatars = ["🐻", "🐼", "🦄", "🐸", "🐯", "🐧", "🦁", "🐨", "🐵", "🦖"];
  const colors = ["#c8432f", "#1d2b4f", "#2f6d4f", "#b8862b", "#2d6e73", "#6d3b5e", "#a3542a", "#5b6475"]; // D1: the ink palette (INK_COLOURS in ui.js)
  return {
    id,
    // S01: the rules allow 1–30 characters; an email's first part can be longer.
    name: [...String(name || "Traveller")].slice(0, 30).join("").trim() || "Traveller", // W1: was "Player"
    avatar: avatars[Math.floor(Math.random() * avatars.length)],
    color: colors[Math.floor(Math.random() * colors.length)],
    bio: "",
    joinedAt: Date.now(),
  };
}

export async function createStore() {
  if (FIREBASE_CONFIG) {
    try { return await new FirebaseStore().init(FIREBASE_CONFIG); }
    catch (e) { console.error("Firebase failed to load, falling back to local demo mode", e); }
  }
  return new LocalStore();
}
