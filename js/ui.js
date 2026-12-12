// Small UI helpers shared by every section.

export const esc = (s = "") => String(s)
  .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
  .replace(/"/g, "&quot;").replace(/'/g, "&#39;");

export const $ = (sel, root = document) => root.querySelector(sel);
export const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];

// Q01: optional `action` = { label, run } adds a button (e.g. Undo). It runs at most once and
// closes the toast; after `ms` the toast and its button are gone.
export function toast(msg, ms = 2600, action) {
  const el = document.createElement("div");
  el.className = "toast";
  el.textContent = msg;
  if (action) {
    el.classList.add("has-action");
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "toast-action";
    btn.textContent = action.label;
    btn.onclick = () => { if (!el.isConnected) return; el.remove(); action.run(); };
    el.append(btn);
  }
  $("#toast-root").append(el);
  setTimeout(() => el.remove(), ms);
  return el;
}

// B04: run a save once per tap. The button is disabled before the first await, so a
// second tap (or Enter) while saving does nothing; it is re-enabled even if the save fails.
export async function busy(btn, fn) {
  if (!btn || btn.disabled) return;
  btn.disabled = true;
  try { return await fn(); }
  finally { btn.disabled = false; }
}
// B18: make a non-button element (card, row, avatar) work like a button from the keyboard:
// Tab reaches it, Enter or Space runs fn, and screen readers call it a button. The look is unchanged.
export function clickable(el, fn, label) {
  el.tabIndex = 0;
  el.setAttribute("role", "button");
  if (label) el.setAttribute("aria-label", label);
  el.onclick = fn;
  el.onkeydown = (e) => {
    if (e.target !== el || e.repeat || (e.key !== "Enter" && e.key !== " ")) return;
    e.preventDefault(); // Space would otherwise scroll the page
    fn(e);
  };
}
const submitBtn = (form) => form.querySelector("[type=submit]") || form.querySelector("button:not([type])");
// B04: onsubmit handler wrapper: preventDefault, then busy() on the form's submit button.
export const onSave = (fn) => (e) => { e.preventDefault(); return busy(submitBtn(e.target), () => fn(e)); };

// B09: open popups, oldest first (a stack). One shared Escape listener closes only the
// top one, so Escape on "Are you sure?" leaves the popup underneath open.
const modalStack = [];
document.addEventListener("keydown", (e) => {
  if (e.key !== "Escape" || !modalStack.length) return;
  const top = modalStack[modalStack.length - 1];
  (top.request || top)(); // Q09: a popup with unsaved changes asks first
});
/** Close every open modal (used when navigating to another section). */
// B13: plain-English login/sign-up errors. UX1: each one names the next step. Lives here (not app.js) so tests can call it.
const AUTH_ERRORS = [
  [["email-already"], "That email already has an account. Log in instead."],
  [["invalid-credential", "wrong-password", "user-not-found"], "Email or password is wrong. Check both, or use Forgot password."],
  [["weak-password"], "Use a password with at least 6 characters."],
  [["invalid-email"], "Enter an email like name@example.com."],
  [["operation-not-allowed"], "Sign-ups are turned off right now. Try again later."],
  [["too-many-requests"], "Too many tries. Wait a few minutes, then try again."],
  [["network-request-failed"], "Can't reach the server. Check your connection, then try again."],
  [["user-disabled"], "This account has been turned off. Ask the site owner for help."],
];
export function friendlyAuthError(err) {
  const code = String(err?.code || "");
  for (const [parts, msg] of AUTH_ERRORS) if (parts.some(p => code.includes(p))) return msg;
  // Demo mode throws plain, already-friendly messages with no code. Anything from Firebase
  // we don't know gets a generic line (with the short code, to help with support), never
  // the raw "Firebase: Error (...)" text.
  if (!code && err?.message && !/firebase/i.test(err.message)) return err.message;
  const short = code.replace(/^auth\//, "");
  return `That didn't work${short ? ` (${short})` : ""}. Try again in a minute.`;
}

// B14: keep the first `n` whole emoji/letters ("graphemes"), so 🧑‍🍳 or 🏳️‍🌈 is never cut
// into pieces the way maxlength cuts UTF-16 units. A grapheme can be very long (stacked
// accents), so anything over 16 code points (the S01 avatar limit) is dropped.
export function firstGraphemes(v, n = 1) {
  const s = String(v ?? "").trim();
  const parts = typeof Intl.Segmenter === "function"
    ? [...new Intl.Segmenter().segment(s)].map(x => x.segment)
    : [...s];
  const out = parts.slice(0, n).join("");
  return [...out].length <= 16 ? out : "";
}
/** B14: on every edit, trim an emoji input to `n` graphemes in place. */
export function limitGraphemes(input, n = 1) {
  input.addEventListener("input", () => {
    const v = firstGraphemes(input.value, n);
    if (v !== input.value.trim()) input.value = v;
  });
}

// B16: look up a key only if the object really has it. A plain `obj[id]` also finds
// built-in names like "constructor" or "__proto__", e.g. from a URL like #/player/constructor.
export const own = (obj, key) => (obj && Object.hasOwn(obj, key) ? obj[key] : undefined);

// B17: a website link that is safe to save and to put in href: http(s) only.
// "example.com" becomes "https://example.com/". Anything else (javascript:, data:, junk)
// gives "". The real check is the protocol whitelist after parsing.
export function safeUrl(v) {
  let s = String(v ?? "").trim();
  if (!s) return "";
  if (!s.includes("://")) s = "https://" + s;
  try {
    const u = new URL(s);
    return u.protocol === "http:" || u.protocol === "https:" ? u.href : "";
  } catch { return ""; }
}

export function closeAllModals() { [...modalStack].reverse().forEach(c => c()); }

/** Opens a modal. `render(body, close)` fills it. Returns close().
 *  `focus` (optional, Q02): a selector to focus and scroll into view instead of the first field.
 *  `isDirty` (optional, Q09): when it returns true, Escape, a backdrop click or ✕ ask
 *  "Discard changes?" first. close() itself (after a save, Cancel, navigation) never asks. */
export function openModal({ title, render, onClose, focus, isDirty }) {
  const back = document.createElement("div");
  back.className = "modal-back";
  back.innerHTML = `
    <div class="modal" role="dialog" aria-modal="true" aria-label="${esc(title)}">
      <div class="modal-head"><h2>${esc(title)}</h2><button class="close-x" aria-label="Close">✕</button></div>
      <div class="modal-body"></div>
    </div>`;
  const close = () => {
    const i = modalStack.indexOf(close);
    if (i < 0) return; // already closed
    modalStack.splice(i, 1);
    back.remove();
    onClose?.();
  };
  let asking = false;
  const requestClose = async () => {
    if (isDirty?.()) {
      if (asking) return;
      asking = true;
      const discard = await confirmBox("Discard changes?", "Discard");
      asking = false;
      if (!discard) return;
    }
    close();
  };
  close.request = requestClose;
  back.addEventListener("mousedown", (e) => { if (e.target === back) requestClose(); });
  $(".close-x", back).onclick = requestClose;
  modalStack.push(close);
  $("#modal-root").append(back);
  render($(".modal-body", back), close);
  setTimeout(() => {
    const el = (focus && $(focus, back)) || $("input, select, textarea", back);
    el?.focus({ preventScroll: true });
    if (focus && el) el.scrollIntoView({ block: "center" });
  }, 50);
  return close;
}

export function confirmBox(message, okLabel = "Delete") {
  return new Promise((resolve) => {
    let answered = false;
    openModal({
      title: "Are you sure?",
      onClose: () => { if (!answered) resolve(false); },
      render(body, close) {
        body.innerHTML = `<p>${esc(message)}</p>
          <div class="modal-foot"><button class="btn" data-no>Cancel</button><button class="btn btn-danger" data-yes>${esc(okLabel)}</button></div>`;
        $("[data-no]", body).onclick = () => { answered = true; resolve(false); close(); };
        $("[data-yes]", body).onclick = () => { answered = true; resolve(true); close(); };
      },
    });
  });
}

export function timeAgo(t) {
  const s = Math.round((Date.now() - t) / 1000);
  if (s < 60) return "just now";
  const m = Math.round(s / 60); if (m < 60) return `${m}m ago`;
  const h = Math.round(m / 60); if (h < 24) return `${h}h ago`;
  const d = Math.round(h / 24); if (d < 30) return `${d}d ago`;
  return fmtStamp(t); // W1: "Dec 11, 2026", never 12/11/2026
}

export const fmtDate = (iso) => iso ? new Date(iso + "T12:00:00").toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" }) : "";
/** W1: a saved time (ms) as the same month-name date as fmtDate, in the viewer's own time zone. */
export const fmtStamp = (ms) => (ms ? fmtDate(localDate(new Date(ms))) : "");
/** YYYY-MM-DD in the viewer's LOCAL time zone (toISOString would give the UTC date,
 *  which in Austin rolls over to "tomorrow" at 6 pm). */
export const localDate = (d = new Date()) =>
  `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
export const today = () => localDate();

// W1: nothing at all when not rated (was a lower-case "unrated")
export const stars = (n = 0) => n ? `<span class="stars" title="${n} / 5">${"★".repeat(n)}${"☆".repeat(5 - n)}</span>` : "";
export const priceTag = (n = 0) => n
  ? `<span class="price" title="Price ${n} of 4">${"$".repeat(n)}<span class="off">${"$".repeat(4 - n)}</span></span>`
  : `<span class="muted">$?</span>`;

/** B02: only a #rrggbb color may reach a style="" attribute. esc() doesn't stop ";",
 *  so a color like "red;background-image:url(…)" could make every viewer fetch a URL. */
export const safeColor = (c, fallback = "#ff4f8b") => /^#[0-9a-f]{6}$/i.test(c || "") ? c : fallback;

export const avatar = (p, size = "") =>
  `<span class="avatar ${size}" style="--c:${safeColor(p?.color, "#cccccc")}">${esc(p?.avatar || "🙂")}</span>`;

/** D1: a rubber-ink status stamp (`.stamp.stamp-<key>`; styles in css/styles.css "Stamps").
 *  `label` is the status's text from STATUSES; its leading emoji is dropped, since a stamp
 *  is ink and words. An unknown or empty status gives "" (never an empty chip). */
export function stampHTML(key, label, { large = false } = {}) {
  if (!label || !/^[a-z]+$/.test(key || "")) return "";
  const words = String(label).replace(/^[^\p{L}\p{N}]+/u, "").trim();
  return words ? `<span class="stamp stamp-${key}${large ? " stamp-lg" : ""}">${esc(words)}</span>` : "";
}

/** D1: the colours a pin or avatar picker offers: muted inks that suit the paper.
 *  Saved colours outside this list are kept as they are (never remapped). */
export const INK_COLOURS = [
  ["#c8432f", "Stamp red"], ["#1d2b4f", "Ink navy"], ["#2f6d4f", "Stamp green"], ["#b8862b", "Ochre"],
  ["#2d6e73", "Teal"], ["#6d3b5e", "Plum"], ["#a3542a", "Rust"], ["#5b6475", "Slate"],
];
/** D1: one named swatch button per ink colour; `current` (a saved colour) is marked chosen. */
export const swatchesHTML = (current) => INK_COLOURS.map(([c, name]) => {
  const on = c.toLowerCase() === String(current || "").toLowerCase();
  return `<button type="button" class="swatch${on ? " on" : ""}" data-col="${c}" style="background:${c}" aria-label="${name}" aria-pressed="${on}"></button>`;
}).join("");
/** D1: mark the chosen swatch (class and aria-pressed) among `buttons`. */
export const pickSwatch = (buttons, chosen) => buttons.forEach(x => {
  x.classList.toggle("on", x === chosen);
  x.setAttribute("aria-pressed", String(x === chosen));
});

/** Clickable star rating input. Calls onChange(n). */
export function ratingInput(el, value, onChange) {
  const draw = () => {
    el.innerHTML = [1, 2, 3, 4, 5].map(i => `<button type="button" data-v="${i}" class="${i <= value ? "on" : ""}" aria-label="${i} stars">★</button>`).join("");
  };
  el.classList.add("rating-input");
  el.onclick = (e) => {
    const v = +e.target.dataset.v; if (!v) return;
    value = value === v ? 0 : v; draw(); onChange(value);
  };
  draw();
}

export function priceInput(el, value, onChange) {
  const draw = () => {
    el.innerHTML = [1, 2, 3, 4].map(i => `<button type="button" data-v="${i}" class="${i === value ? "on" : ""}">${"$".repeat(i)}</button>`).join("");
  };
  el.classList.add("price-input");
  el.onclick = (e) => {
    const v = +e.target.dataset.v; if (!v) return;
    value = value === v ? 0 : v; draw(); onChange(value);
  };
  draw();
}
