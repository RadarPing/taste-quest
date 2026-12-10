// P01: photos on visits. Pictures are shrunk in the browser before saving: phone photos
// are 3–10 MB, and Firestore allows 1 MiB a document. Redrawing on a canvas also drops the
// photo's EXIF data, such as where it was taken.
import { $, esc, openModal, toast } from "./ui.js";

export const MAX_PHOTOS = 3;           // per visit
export const FULL_MAX = 700_000;       // characters of data URL; the rules allow 900,000
export const THUMB_MAX = 60_000;       // the rules' cap for a thumbnail

async function decode(file) {
  // createImageBitmap turns a phone photo the right way up (EXIF orientation)
  if (typeof createImageBitmap === "function") {
    try { return await createImageBitmap(file, { imageOrientation: "from-image" }); } catch { /* try <img> */ }
  }
  const url = URL.createObjectURL(file);
  try {
    const img = new Image();
    img.src = url;
    await img.decode();
    return img;
  } finally { URL.revokeObjectURL(url); }
}

function draw(src, maxSide, quality) {
  const w0 = src.width, h0 = src.height;
  const k = Math.min(1, maxSide / Math.max(w0, h0));
  const w = Math.max(1, Math.round(w0 * k)), h = Math.max(1, Math.round(h0 * k));
  const c = document.createElement("canvas");
  c.width = w; c.height = h;
  const g = c.getContext("2d");
  g.fillStyle = "#fff"; g.fillRect(0, 0, w, h); // a transparent PNG gets white, not black
  g.drawImage(src, 0, 0, w, h);
  return { data: c.toDataURL("image/jpeg", quality), w, h };
}

// Smaller and smaller until it fits under `max` characters.
function fit(src, side, max) {
  for (let s = side; s >= 200; s = Math.round(s * 0.75)) {
    for (const q of [0.8, 0.65, 0.5]) {
      const out = draw(src, s, q);
      if (out.data.length <= max) return out;
    }
  }
  return null;
}

/** File → { data, thumb, w, h } (JPEG data URLs), or throws if it can't be read. */
export async function shrinkPhoto(file) {
  const src = await decode(file);
  try {
    const full = fit(src, 1280, FULL_MAX);
    const thumb = fit(src, 320, THUMB_MAX);
    if (!full || !thumb) throw new Error("too big");
    return { data: full.data, thumb: thumb.data, w: full.w, h: full.h };
  } finally { src.close?.(); }
}

/** Thumbnails for a visit's photos. Each is a button that opens the photo full size. */
export function thumbsHTML(photos, { removable = false } = {}) {
  if (!photos.length) return "";
  return `<div class="photo-strip">${photos.map(ph => `
    <span class="photo-thumb">
      <button type="button" class="photo-open" data-photo="${esc(ph.id || ph.key)}" aria-label="Open photo">
        <img src="${esc(ph.thumb)}" alt="Visit photo" loading="lazy" /></button>
      ${removable ? `<button type="button" class="photo-del" data-photo-del="${esc(ph.id || ph.key)}" aria-label="Remove photo">✕</button>` : ""}
    </span>`).join("")}</div>`;
}

/** Full-size view in a popup. `photo` is saved ({id}) or not yet saved ({data}). */
export function openPhoto(store, photo) {
  openModal({
    title: "📷 Photo",
    render(body) {
      body.innerHTML = `<div class="photo-full"><img alt="Visit photo" src="${esc(photo.data || photo.thumb)}" /></div>`;
      if (photo.data) return;
      store.getPhotoData(photo.id).then(data => {
        const img = $(".photo-full img", body);
        if (data && img) img.src = data;
        else if (img && !data) toast("Couldn't load the full photo");
      }).catch((e) => { console.warn("Photo failed to load", e); toast("Couldn't load the full photo"); });
    },
  });
}

/** Clicks on thumbnails inside `root` open them, looking the photo up with `find(id)`. */
export function wireThumbs(root, store, find) {
  root.addEventListener("click", (e) => {
    const b = e.target.closest("[data-photo]");
    if (!b || !root.contains(b)) return;
    const ph = find(b.dataset.photo);
    if (ph) openPhoto(store, ph);
  });
}
