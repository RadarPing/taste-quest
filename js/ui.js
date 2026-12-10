// Small UI helpers shared by every section.

export const esc = (s = "") => String(s)
  .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
  .replace(/"/g, "&quot;").replace(/'/g, "&#39;");

export const $ = (sel, root = document) => root.querySelector(sel);
export const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];

export function toast(msg, ms = 2600) {
  const el = document.createElement("div");
  el.className = "toast";
  el.textContent = msg;
  $("#toast-root").append(el);
  setTimeout(() => el.remove(), ms);
}

// B04: run a save once per tap. The button is disabled before the first await, so a
// second tap (or Enter) while saving does nothing; it is re-enabled even if the save fails.
export async function busy(btn, fn) {
  if (!btn || btn.disabled) return;
  btn.disabled = true;
  try { return await fn(); }
  finally { btn.disabled = false; }
}
const submitBtn = (form) => form.querySelector("[type=submit]") || form.querySelector("button:not([type])");
// B04: onsubmit handler wrapper: preventDefault, then busy() on the form's submit button.
export const onSave = (fn) => (e) => { e.preventDefault(); return busy(submitBtn(e.target), () => fn(e)); };

// B09: open popups, oldest first (a stack). One shared Escape listener closes only the
// top one, so Escape on "Are you sure?" leaves the popup underneath open.
const modalStack = [];
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && modalStack.length) modalStack[modalStack.length - 1]();
});
/** Close every open modal (used when navigating to another section). */
export function closeAllModals() { [...modalStack].reverse().forEach(c => c()); }

/** Opens a modal. `render(body, close)` fills it. Returns close(). */
export function openModal({ title, render, onClose }) {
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
  back.addEventListener("mousedown", (e) => { if (e.target === back) close(); });
  $(".close-x", back).onclick = close;
  modalStack.push(close);
  $("#modal-root").append(back);
  render($(".modal-body", back), close);
  setTimeout(() => $("input, select, textarea", back)?.focus({ preventScroll: true }), 50);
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
  return new Date(t).toLocaleDateString();
}

export const fmtDate = (iso) => iso ? new Date(iso + "T12:00:00").toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" }) : "";
/** YYYY-MM-DD in the viewer's LOCAL time zone (toISOString would give the UTC date,
 *  which in Austin rolls over to "tomorrow" at 6 pm). */
export const localDate = (d = new Date()) =>
  `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
export const today = () => localDate();

export const stars = (n = 0) => n ? `<span class="stars" title="${n} / 5">${"★".repeat(n)}${"☆".repeat(5 - n)}</span>` : `<span class="muted">unrated</span>`;
export const priceTag = (n = 0) => n
  ? `<span class="price" title="Price level ${n}">${"$".repeat(n)}<span class="off">${"$".repeat(4 - n)}</span></span>`
  : `<span class="muted">$?</span>`;

/** B02: only a #rrggbb color may reach a style="" attribute. esc() doesn't stop ";",
 *  so a color like "red;background-image:url(…)" could make every viewer fetch a URL. */
export const safeColor = (c, fallback = "#ff4f8b") => /^#[0-9a-f]{6}$/i.test(c || "") ? c : fallback;

export const avatar = (p, size = "") =>
  `<span class="avatar ${size}" style="--c:${safeColor(p?.color, "#cccccc")}">${esc(p?.avatar || "🙂")}</span>`;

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
