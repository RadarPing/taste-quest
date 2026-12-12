// Celebration effects for completed trips (achievements in the code).
// Canvas particles (confetti, fireworks, emoji rain, starburst, sparkles)
// + CSS animations on the "Trip complete" card (F09).
import { esc, safeColor } from "./ui.js";

export const ANIMATIONS = {
  confetti:  { label: "🎉 Confetti",      particles: "confetti" },
  fireworks: { label: "🎆 Fireworks",     particles: "fireworks" },
  emojiRain: { label: "🌧️ Emoji rain",    particles: "emoji" },
  starburst: { label: "✨ Star burst",     particles: "stars" },
  spin:      { label: "🌀 Patch spin",    particles: "stars", cls: "anim-spin" }, // W1: was "Trophy spin"
  rainbow:   { label: "🌈 Rainbow",       particles: "confetti", cls: "anim-rainbow" },
  shake:     { label: "⚡ Shake & glow",  particles: "stars", cls: "anim-shake" },
  levelup:   { label: "🚀 Takeoff",       particles: "fireworks", cls: "anim-levelup" }, // F09: label only; the key stays
};

export const SHAPES = ["circle", "square", "hexagon", "shield", "star", "diamond"];

/** HTML for an achievement icon. */
export function iconHTML(icon = {}, size = "", locked = false) {
  const i = { emoji: "🏆", shape: "circle", bg1: "#ff4f8b", bg2: "#ffc93c", border: "#ffffff", shine: true, ...icon };
  return `<span class="ach-icon ${esc(i.shape)} ${size} ${locked ? "locked" : ""} ${i.shine && !locked ? "shine" : ""}"
    style="--bg1:${safeColor(i.bg1)};--bg2:${safeColor(i.bg2, "#ffc93c")};--bd:${safeColor(i.border, "#ffffff")}">${esc(i.emoji)}</span>`;
}

/* ---------------- particles ---------------- */
const canvas = document.getElementById("fx-canvas");
const g = canvas.getContext("2d");
let parts = [];
let running = false;
const COLORS = ["#ff4f8b", "#ff8a3d", "#ffc93c", "#2ec4a0", "#3d8bff", "#8b5cf6"];
const rnd = (a, b) => a + Math.random() * (b - a);
const pick = (arr) => arr[Math.floor(Math.random() * arr.length)];

function resize() {
  const dpr = window.devicePixelRatio || 1;
  canvas.width = innerWidth * dpr; canvas.height = innerHeight * dpr;
  g.setTransform(dpr, 0, 0, dpr, 0, 0);
}
addEventListener("resize", resize); resize();

function loop() {
  g.clearRect(0, 0, innerWidth, innerHeight);
  parts = parts.filter(p => p.life > 0);
  for (const p of parts) {
    p.vy += p.gravity; p.vx *= p.drag; p.vy *= p.drag;
    p.x += p.vx; p.y += p.vy; p.rot += p.vr; p.life--;
    g.save();
    g.globalAlpha = Math.min(1, p.life / 30);
    g.translate(p.x, p.y); g.rotate(p.rot);
    if (p.kind === "rect") { g.fillStyle = p.color; g.fillRect(-p.size / 2, -p.size / 4, p.size, p.size / 2); }
    else if (p.kind === "dot") { g.fillStyle = p.color; g.beginPath(); g.arc(0, 0, p.size, 0, 7); g.fill(); }
    else if (p.kind === "star") { g.fillStyle = p.color; star(p.size); }
    else if (p.kind === "emoji") { g.font = `${p.size}px serif`; g.textAlign = "center"; g.fillText(p.emoji, 0, 0); }
    g.restore();
    if (p.burst && p.life === p.burstAt) { explode(p.x, p.y, p.color); p.life = 0; }
  }
  if (parts.length) requestAnimationFrame(loop);
  else { running = false; g.clearRect(0, 0, innerWidth, innerHeight); }
}
function star(r) {
  g.beginPath();
  for (let i = 0; i < 10; i++) {
    const a = (i * Math.PI) / 5, rr = i % 2 ? r * .45 : r;
    g.lineTo(Math.cos(a) * rr, Math.sin(a) * rr);
  }
  g.closePath(); g.fill();
}
const add = (p) => parts.push({ vx: 0, vy: 0, gravity: .15, drag: .99, rot: 0, vr: 0, life: 120, size: 8, color: pick(COLORS), kind: "rect", ...p });
function start() { if (!running) { running = true; requestAnimationFrame(loop); } }
function explode(x, y, color) {
  for (let i = 0; i < 46; i++) {
    const a = (i / 46) * Math.PI * 2, s = rnd(2, 6);
    add({ x, y, vx: Math.cos(a) * s, vy: Math.sin(a) * s, kind: "dot", size: rnd(1.5, 3), color, gravity: .05, drag: .97, life: rnd(50, 80) });
  }
}

export function particles(kind, emoji = "🏆") {
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  const W = innerWidth, H = innerHeight;
  if (kind === "confetti") {
    for (let i = 0; i < 160; i++) {
      const left = i % 2 === 0;
      add({ x: left ? 0 : W, y: H * .7, vx: (left ? 1 : -1) * rnd(4, 13), vy: rnd(-16, -8), vr: rnd(-.3, .3), size: rnd(7, 13), life: rnd(120, 200), drag: .985 });
    }
  } else if (kind === "fireworks") {
    for (let i = 0; i < 6; i++) {
      add({ x: rnd(W * .15, W * .85), y: H, vx: rnd(-1.5, 1.5), vy: rnd(-14, -10) + i * .6, kind: "dot", size: 3, gravity: .2, drag: 1, life: 120, burst: true, burstAt: 120 - (40 + i * 6), color: pick(COLORS) });
    }
  } else if (kind === "emoji") {
    for (let i = 0; i < 60; i++) add({ x: rnd(0, W), y: rnd(-H * .6, -20), vy: rnd(2, 5), kind: "emoji", emoji, size: rnd(22, 42), gravity: .06, vr: rnd(-.05, .05), life: 220 });
  } else if (kind === "stars") {
    for (let i = 0; i < 90; i++) {
      const a = rnd(0, Math.PI * 2), s = rnd(3, 11);
      add({ x: W / 2, y: H / 2, vx: Math.cos(a) * s, vy: Math.sin(a) * s, kind: "star", size: rnd(5, 11), color: pick(["#ffc93c", "#fff3a0", "#ff8a3d", "#ff4f8b"]), gravity: .08, drag: .96, vr: rnd(-.2, .2), life: rnd(70, 120) });
    }
  }
  start();
}

/* ---------------- sound ---------------- */
let actx = null;
export function chime() {
  try {
    actx ||= new (window.AudioContext || window.webkitAudioContext)();
    const notes = [523.25, 659.25, 783.99, 1046.5];
    notes.forEach((f, i) => {
      const o = actx.createOscillator(), v = actx.createGain();
      o.type = "triangle"; o.frequency.value = f;
      const t = actx.currentTime + i * .09;
      v.gain.setValueAtTime(0, t); v.gain.linearRampToValueAtTime(.18, t + .02); v.gain.exponentialRampToValueAtTime(.001, t + .5);
      o.connect(v).connect(actx.destination); o.start(t); o.stop(t + .55);
    });
  } catch { /* audio not available */ }
}

/** Full "trip complete" moment. F09: no points on the card. */
export function celebrate(ach) {
  const a = ANIMATIONS[ach.animation] || ANIMATIONS.confetti;
  const el = document.createElement("div");
  el.className = `unlock ${a.cls || ""}`;
  el.innerHTML = `<div class="unlock-card">
      <small>✈️ Trip complete</small>
      ${iconHTML(ach.icon, "lg")}
      <h2>${esc(ach.title)}</h2>
    </div>`;
  document.body.append(el);
  particles(a.particles, ach.icon?.emoji);
  if (ach.sound !== false) chime();
  setTimeout(() => el.classList.add("out"), 2600);
  setTimeout(() => el.remove(), 3050);
}
