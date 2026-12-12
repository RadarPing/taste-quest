"""Taste Quest browser test suite (Playwright, Python).

Run from the repo root:
    python tests/run_tests.py            # every check
    python tests/run_tests.py B04 SMOKE  # only checks whose name starts with one of these

One-time setup (TASKS.md T00):
    pip install playwright
    python -m playwright install chromium
    npm i --prefix tests            (installs Leaflet 1.9.4 into tests/node_modules)

How it works
- Copies the site into a throwaway temp folder and, in that copy only, sets
  FIREBASE_CONFIG = null (demo mode / LocalStore) and points Leaflet at a local copy.
  The real site files are never modified.
- Serves the copy on a random localhost port and drives Playwright's own Chromium.
- Every request that isn't to that local server is blocked (fonts, map tiles) or
  stubbed (Nominatim returns no results), so the suite runs offline.
- Each check is named after the TASKS.md task it verifies and PASSES WHEN THE BUG
  IS FIXED. Prints PASS/FAIL per check; exits 1 if anything fails.
- A screenshot of each failing check goes to tests/screenshots/ (git-ignored).
"""
from __future__ import annotations

import functools
import http.server
import json
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path

try:
    from playwright.sync_api import sync_playwright, Page, BrowserContext
except ImportError:
    print("Playwright isn't installed. Run:\n  pip install playwright\n  python -m playwright install chromium")
    sys.exit(1)

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

TESTS = Path(__file__).resolve().parent
ROOT = TESTS.parent
SHOTS = TESTS / "screenshots"
LEAFLET = TESTS / "node_modules" / "leaflet" / "dist"
SKIP = {".git", ".claude", "tests", "node_modules", "docs", "tools"}

# --------------------------------------------------------------------------- #
# Build the throwaway demo copy and serve it
# --------------------------------------------------------------------------- #

def ensure_leaflet() -> None:
    if LEAFLET.joinpath("leaflet.js").exists():
        return
    print("Installing Leaflet 1.9.4 into tests/node_modules (one time)…")
    subprocess.run("npm i --no-audit --no-fund", cwd=TESTS, shell=True, check=True)


def build_site(dest: Path) -> None:
    for item in ROOT.iterdir():
        if item.name in SKIP or item.name.startswith(".git"):
            continue
        target = dest / item.name
        if item.is_dir():
            shutil.copytree(item, target)
        else:
            shutil.copy2(item, target)

    cfg = dest / "js" / "config.js"
    text = cfg.read_text(encoding="utf-8")
    # ^ anchors to a real line start, so the commented-out example ("// export const …") is left alone.
    text, n = re.subn(r"^export const FIREBASE_CONFIG\s*=\s*(\{.*?\}|null)\s*;",
                      "export const FIREBASE_CONFIG = null;", text, count=1, flags=re.S | re.M)
    live = re.findall(r"^export const FIREBASE_CONFIG\s*=\s*(.*)$", text, flags=re.M)
    if n != 1 or live != ["null;"]:
        raise SystemExit("Couldn't set FIREBASE_CONFIG = null in the test copy of js/config.js")
    cfg.write_text(text, encoding="utf-8")

    shutil.copytree(LEAFLET, dest / "vendor" / "leaflet")
    html = dest / "index.html"
    page = html.read_text(encoding="utf-8")
    page = re.sub(r"https://unpkg\.com/leaflet@[\d.]+/dist/", "vendor/leaflet/", page)
    html.write_text(page, encoding="utf-8")


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):  # keep the PASS/FAIL output readable
        pass

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


def serve(folder: Path):
    handler = functools.partial(QuietHandler, directory=str(folder))
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, f"http://127.0.0.1:{httpd.server_address[1]}/"


# --------------------------------------------------------------------------- #
# Harness: fresh browser context per check, helpers for common steps
# --------------------------------------------------------------------------- #

IGNORED_CONSOLE = ("Failed to load resource", "net::ERR_FAILED", "ERR_BLOCKED")

# Records setInterval timers that are still active (B08).
TRACK_INTERVALS = """
(() => {
  const active = new Set();
  const si = window.setInterval, ci = window.clearInterval;
  window.setInterval = function (...a) { const id = si.apply(this, a); active.add(id); return id; };
  window.clearInterval = function (id) { active.delete(id); return ci.call(this, id); };
  window.__activeIntervals = () => active.size;
})();
"""

# Counts L.map() calls (B11). Leaflet sets window.L once it has finished defining L.map.
COUNT_MAPS = """
(() => {
  window.__mapCalls = 0;
  let real;
  Object.defineProperty(window, 'L', {
    configurable: true,
    get() { return real; },
    set(v) {
      real = v;
      const orig = v.map;
      v.map = function (...a) { window.__mapCalls++; return orig.apply(this, a); };
    },
  });
})();
"""


class Harness:
    def __init__(self, browser, base: str):
        self.browser = browser
        self.base = base
        self.contexts: list[BrowserContext] = []
        self.errors: list[str] = []
        self.requests: list[str] = []

    # -- setup ----------------------------------------------------------------
    def context(self, **opts) -> BrowserContext:
        opts.setdefault("viewport", {"width": 1280, "height": 860})
        ctx = self.browser.new_context(**opts)
        ctx.set_default_timeout(6000)
        ctx.route("**/*", self._route)
        ctx.add_init_script(TRACK_INTERVALS)
        ctx.add_init_script(COUNT_MAPS)
        self.contexts.append(ctx)
        return ctx

    def page(self, ctx: BrowserContext | None = None, **opts) -> Page:
        ctx = ctx or self.context(**opts)
        p = ctx.new_page()
        p.on("console", lambda m: m.type == "error" and not any(s in m.text for s in IGNORED_CONSOLE)
             and self.errors.append(f"console: {m.text}"))
        p.on("pageerror", lambda e: self.errors.append(f"pageerror: {e}"))
        p.on("request", lambda r: self.requests.append(r.url))
        return p

    def _route(self, route):
        url = route.request.url
        if url.startswith(self.base):
            return route.continue_()
        if "nominatim.openstreetmap.org" in url:
            return route.fulfill(status=200, content_type="application/json", body="[]")
        return route.abort()

    def close(self):
        for c in self.contexts:
            try:
                c.close()
            except Exception:
                pass

    # -- common steps -----------------------------------------------------------
    def open(self, p: Page, hash_: str = "") -> None:
        p.goto(self.base + hash_)

    def signup(self, p: Page, name: str = "Tester", email: str | None = None) -> None:
        email = email or f"{name.lower()}-{time.time_ns()}@example.test"
        if not p.url.startswith(self.base):
            self.open(p)
        p.click("[data-auth-tab=signup]")
        p.fill("#auth-form [name=name]", name)
        p.fill("#auth-form [name=email]", email)
        p.fill("#auth-form [name=password]", "testpass123")
        p.click("#auth-submit")
        wait_ready(p)


def wait_ready(p: Page) -> None:
    p.wait_for_function("() => window.tq && window.tq.user && !document.querySelector('#app').hidden")
    p.wait_for_function("() => document.querySelector('#view').children.length > 0")


def go(p: Page, hash_: str) -> None:
    p.evaluate("h => { location.hash = h; }", hash_)
    p.wait_for_function("h => location.hash === h", arg=hash_)
    p.wait_for_function("() => document.querySelector('#view').children.length > 0")
    p.wait_for_timeout(150)


def slow_store(p: Page, method: str, ms: int) -> None:
    """Make one store method slow, to widen race windows the way a real network does."""
    p.evaluate("""([m, ms]) => {
        const s = tq.store, orig = s[m].bind(s);
        s[m] = async (...a) => { await new Promise(r => setTimeout(r, ms)); return orig(...a); };
    }""", [method, ms])


def add_place(p: Page, name: str, **extra) -> str:
    pid = p.evaluate("""async ([name, extra]) => tq.store.add('places', Object.assign({
        uid: tq.user.uid, name, category: 'Restaurant', status: 'wishlist', price: 2, rating: 0,
        tags: [], notes: '', favorite: false, color: '#ff4f8b', emoji: '', visits: [],
        lat: 30.2672, lng: -97.7431, address: '1 Test St' }, extra))""", [name, extra])
    return pid


def add_achievement(p: Page, title: str, **extra) -> str:
    return p.evaluate("""async ([title, extra]) => tq.store.add('achievements', Object.assign({
        uid: tq.user.uid, title, description: '', category: 'Food', points: 10, dueDate: '',
        steps: [], animation: 'confetti', sound: false, done: false, doneAt: null,
        icon: { emoji: '🏆', shape: 'circle', bg1: '#ff4f8b', bg2: '#ffc93c', border: '#ffffff', shine: true } }, extra))""",
                      [title, extra])


def list_mode(p: Page) -> None:
    p.evaluate("localStorage.setItem('tq-food-mode', 'list')")


def reload(p: Page) -> None:
    p.reload()
    wait_ready(p)


def my_places(p: Page) -> list[dict]:
    return p.evaluate("Object.values(tq.store.db.places).filter(x => x.uid === tq.user.uid)")


def my_achievements(p: Page) -> list[dict]:
    return p.evaluate("Object.values(tq.store.db.achievements).filter(x => x.uid === tq.user.uid)")


def my_activity(p: Page, type_: str) -> list[dict]:
    return p.evaluate("t => Object.values(tq.store.db.activity).filter(a => a.uid === tq.user.uid && a.type === t)", type_)


def my_profile(p: Page) -> dict:
    return p.evaluate("tq.store.db.profiles[tq.user.uid]")


def open_place(p: Page, name: str) -> None:
    # F04: a card with a pin shows it on the map first; its popup's Open shows the details.
    # After that the Food page stays on the Map, so go back to the List to find the card.
    if p.locator("[data-mode=list]:not(.active)").count():
        p.click("[data-mode=list]")
    p.click(f".place-card:has-text({json.dumps(name)})")
    p.wait_for_selector("#visit-form, .leaflet-popup [data-pop=open]")
    if not p.locator("#visit-form").count():
        p.click(".leaflet-popup [data-pop=open]")
    p.wait_for_selector("#visit-form")


def open_add_place(p: Page) -> None:
    p.click("#add-place")
    p.wait_for_selector("#place-form")


def modals(p: Page) -> int:
    return p.locator(".modal-back").count()


def check(cond: bool, msg: str) -> None:
    if not cond:
        raise AssertionError(msg)


# --------------------------------------------------------------------------- #
# Checks. Each passes when its bug is fixed.
# --------------------------------------------------------------------------- #

CHECKS: list[tuple[str, callable]] = []


def test(name: str):
    def deco(fn):
        CHECKS.append((name, fn))
        return fn
    return deco


# ---- Smoke: core flows keep working ---------------------------------------- #

@test("SMOKE test copy runs in demo mode (no Firebase)")
def _(h: Harness):
    p = h.page()
    h.open(p)
    p.wait_for_selector("#mode-note:has-text('Demo mode')")  # W1: was 'Local demo mode'
    p.wait_for_timeout(300)
    fb = [u for u in h.requests if "firebase" in u]
    check(not fb, f"Firebase was requested: {fb[:1]}")


@test("SMOKE signup lands on the Food page with a map")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    check(p.evaluate("location.hash") == "#/food", "not on #/food after signup")
    p.wait_for_selector("#food-map .leaflet-container, #food-map.leaflet-container")
    check(my_profile(p)["name"] == "Tester", "display name from the signup form wasn't saved")


@test("SMOKE add a place with the form and see it in the list")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    list_mode(p); reload(p)
    open_add_place(p)
    p.fill("#place-form [name=name]", "Smoke Tacos")
    p.click("#place-form button[type=submit]")
    p.wait_for_selector(".place-card:has-text('Smoke Tacos')")
    check(len(my_places(p)) == 1, f"expected 1 saved place, found {len(my_places(p))}")


@test("SMOKE log a visit")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    add_place(p, "Visit Spot"); list_mode(p); reload(p)
    open_place(p, "Visit Spot")
    p.fill("#visit-form [name=dish]", "Brisket")
    p.click("#visit-form button[type=submit]")
    p.wait_for_selector(".visit:has-text('Brisket')")
    pl = my_places(p)[0]
    check(len(pl["visits"]) == 1 and pl["status"] == "visited", f"visit not saved correctly: {pl}")
    check(len(my_activity(p, "visit")) == 1, "visit wasn't posted to the feed")


@test("SMOKE complete an achievement")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    add_achievement(p, "Smoke Goal", points=40)
    go(p, "#/achievements"); reload(p)
    p.click(".check")
    p.wait_for_selector(".unlock")
    p.wait_for_function("() => document.querySelector('#trips-done').textContent === 'Trips complete 1 / 1'")  # F09: was the points total; D4: the boarding-pass strip (was "✈️ 1 of 1 trip complete")
    check(my_achievements(p)[0]["done"] is True, "achievement not saved as done")


@test("SMOKE profile saves")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    go(p, "#/me")
    p.fill("#me-form [name=name]", "Renamed")
    p.fill("#me-form [name=bio]", "hello")
    p.click("#me-form button[type=submit]")
    p.wait_for_function("() => tq.store.db.profiles[tq.user.uid].name === 'Renamed'")


@test("SMOKE players feed shows everyone, newest first")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    go(p, "#/players")
    p.wait_for_selector("#feed li:has-text('Maya')")
    p.wait_for_selector("#travellers .player-row:has-text('Leo')")
    times = p.evaluate("Object.values(tq.store.db.activity).sort((a,b)=>b.at-a.at).map(a=>a.text)")
    shown = p.locator("#feed .txt").all_inner_texts()
    check(len(shown) == len(times), f"feed shows {len(shown)} posts, store has {len(times)}")
    check(all(t in s for t, s in zip(times, shown)), "feed isn't sorted newest first")


@test("SMOKE every page renders without console errors")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    before = len(h.errors)
    for hash_, sel in [("#/achievements", "#a-list"), ("#/players", "#travellers .player-row"),
                       ("#/player/demo-maya", ".trophy-case"), ("#/me", "#me-form"), ("#/food", "#food-map")]:
        go(p, hash_)
        p.wait_for_selector(sel)
        p.wait_for_timeout(700)  # let each page settle; fast clicking is B01's check
    check(not p.locator("text=This page didn't load").count(), "a page showed the error card")  # W1 wording
    check(len(h.errors) == before, f"console errors: {h.errors[before:]}")


# ---- Phase 1 ----------------------------------------------------------------- #

ATTACK = "red;background-image:url(https://attacker.example/x)"


@test("B02 a player's color can't make viewers request a URL")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    # Another player whose profile, place and badge colors all try to inject CSS.
    p.evaluate("""async (bad) => {
        const s = tq.store;
        await s.saveProfile('evil', { id: 'evil', name: 'Mallory', avatar: '😈', color: bad, bio: '', joinedAt: Date.now() });
        await s.add('places', { uid: 'evil', name: 'Trap Diner', category: 'Restaurant', status: 'visited',
            color: bad, emoji: '🍔', lat: 30.27, lng: -97.74, price: 1, rating: 3, tags: [], visits: [], notes: '' });
        await s.add('achievements', { uid: 'evil', title: 'Trap Badge', points: 5, done: true, doneAt: Date.now(), steps: [],
            icon: { emoji: '💀', shape: 'circle', bg1: bad, bg2: bad, border: bad, shine: true } });
        await s.addActivity({ uid: 'evil', type: 'place', icon: '🍔', text: 'added Trap Diner' });
    }""", ATTACK)
    reload(p)
    go(p, "#/players")
    p.wait_for_selector("#travellers .player-row:has-text('Mallory')")
    go(p, "#/player/evil")
    p.wait_for_selector(".trophy-case .ach-icon")
    p.wait_for_selector("#player-map .place-pin")
    p.wait_for_timeout(500)
    hits = [u for u in h.requests if "attacker.example" in u]
    check(not hits, f"browser requested {hits[:1]}")
    # and normal colors still come through
    ok = p.evaluate("getComputedStyle(document.querySelector('.profile-head .avatar')).getPropertyValue('--c').trim()")
    check(ok.startswith("#"), f"avatar fell back to an unexpected value {ok!r}")

@test("B03 demo feed shows a new post at the top")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    p.evaluate("tq.log('place', '🧪', 'posted the newest thing')")
    go(p, "#/players")
    p.wait_for_selector("#feed li")
    first = p.locator("#feed .txt").first.inner_text()
    check("posted the newest thing" in first, f"top of feed is {first!r}")
    ats = p.evaluate("Object.values(tq.store.db.activity).map(a => a.at)")
    check(all(isinstance(t, (int, float)) for t in ats), "a feed time isn't a number")


@test("B03 feed text is capped at 200 characters without splitting emoji")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    long = "visited " + "🌮" * 150 + " and more"          # 300+ UTF-16 units
    p.evaluate("t => tq.log('visit', '🌮', t)", long)
    text = my_activity(p, "visit")[0]["text"]
    check(len(text.encode("utf-16-le")) // 2 <= 200, f"stored text is {len(text.encode('utf-16-le')) // 2} UTF-16 units")
    check(text.endswith("…"), "cut text should end with …")
    check(not re.search(r"[\ud800-\udfff]", text), "an emoji was split in half")
    short = "visited Short Spot"
    p.evaluate("t => tq.log('visit', '🍴', t)", short)
    check(any(a["text"] == short for a in my_activity(p, "visit")), "a short post was changed")


@test("B03 Firestore timestamps read back as milliseconds")
def _(h: Harness):
    p = h.page()
    h.open(p)
    out = p.evaluate("""async () => {
        const { fromDoc } = await import('./js/store.js');
        const ts = ms => ({ toMillis: () => ms });
        return fromDoc({ at: ts(1765400000000), createdAt: ts(5), updatedAt: 7, text: 'hi' }, 'abc');
    }""")
    check(out == {"at": 1765400000000, "createdAt": 5, "updatedAt": 7, "text": "hi", "id": "abc"}, f"got {out}")


HEX = re.compile(r"^#[0-9a-fA-F]{6}$")
PROFILE_KEYS = {"id", "name", "avatar", "color", "bio", "joinedAt", "welcomed"}
ACTIVITY_KEYS = {"uid", "type", "icon", "text", "at"}
ACTIVITY_TYPES = {"join", "place", "visit", "goal", "achievement"}
PHOTO_KEYS = {"uid", "placeId", "visitId", "thumb", "w", "h", "createdAt"}
JPEG = re.compile(r"data:image/jpeg;base64,[A-Za-z0-9+/=]+")


def rule_violations(db: dict) -> list[str]:
    """Python mirror of the field checks in firestore.rules (S01). Rules count characters
    (code points), like Python's len(). Returns one line per document that would be denied."""
    def strlen(v, lo, hi): return isinstance(v, str) and lo <= len(v) <= hi
    def intin(v, lo, hi): return isinstance(v, int) and not isinstance(v, bool) and lo <= v <= hi
    bad = []
    for pid, d in db["profiles"].items():
        if not (set(d) <= PROFILE_KEYS and d.get("id") == pid and strlen(d.get("name"), 1, 30)
                and strlen(d.get("bio", ""), 0, 160) and HEX.match(d.get("color") or "")
                and strlen(d.get("avatar", ""), 0, 16)):
            bad.append(f"profile {pid}: {d}")
    for d in db["places"].values():
        if not (strlen(d.get("name"), 1, 80) and strlen(d.get("notes", ""), 0, 2000)
                and HEX.match(d.get("color") or "") and intin(d.get("price", 0), 0, 4)
                and intin(d.get("rating", 0), 0, 5)
                and isinstance(d.get("visits", []), list) and len(d.get("visits", [])) <= 500):
            bad.append(f"place {d.get('name')!r}: price={d.get('price')!r} rating={d.get('rating')!r} "
                       f"color={d.get('color')!r} notes={len(d.get('notes') or '')} chars")
    for d in db["achievements"].values():
        if not (strlen(d.get("title"), 1, 60) and intin(d.get("points", 0), 0, 1000)):
            bad.append(f"achievement {d.get('title')!r}: points={d.get('points')!r}")
    for d in db["activity"].values():
        keys = set(d) - {"id"}  # LocalStore adds id; Firestore keeps it as the document name
        if not (keys <= ACTIVITY_KEYS and d.get("type") in ACTIVITY_TYPES and strlen(d.get("text"), 0, 200)):
            bad.append(f"activity {d.get('type')!r}: keys={sorted(keys)} text={len(d.get('text') or '')} chars")
    # P01: photos (details + thumbnail) and photoData (full size)
    jpeg = lambda v, n: isinstance(v, str) and len(v) <= n and JPEG.fullmatch(v) is not None
    for d in db.get("photos", {}).values():
        keys = set(d) - {"id"}
        if not (keys <= PHOTO_KEYS and strlen(d.get("placeId"), 1, 64) and strlen(d.get("visitId"), 1, 64)
                and jpeg(d.get("thumb"), 60000) and intin(d.get("w"), 1, 4096) and intin(d.get("h"), 1, 4096)):
            bad.append(f"photo {d.get('id')}: keys={sorted(keys)} thumb={len(d.get('thumb') or '')} chars w={d.get('w')} h={d.get('h')}")
    for pid, d in db.get("photoData", {}).items():
        if not (set(d) <= {"uid", "data"} and jpeg(d.get("data"), 900000)):
            bad.append(f"photoData {pid}: keys={sorted(d)} data={len(d.get('data') or '')} chars")
    # Q17: private/{uid}/places/{placeId}: {notes, visits: map}
    for owner, docs in db.get("private", {}).items():
        for pid, d in docs.items():
            if not (set(d) <= {"notes", "visits"} and strlen(d.get("notes", ""), 0, 2000)
                    and isinstance(d.get("visits", {}), dict) and len(d.get("visits", {})) <= 500):
                bad.append(f"private {owner}/{pid}: keys={sorted(d)}")
    # Q15: activity/{post}/reactions/{uid}: {uid, at}, doc id = the reacting player, post exists
    for post, who in db.get("reactions", {}).items():
        for rid, d in who.items():
            if not (post in db["activity"] and set(d) <= {"uid", "at"} and d.get("uid") == rid):
                bad.append(f"reaction on {post} by {rid}: keys={sorted(d)} post exists={post in db['activity']}")
    return bad


@test("S01 long email with no display name gets a name the rules accept")
def _(h: Harness):
    p = h.page()
    h.open(p)
    p.click("[data-auth-tab=signup]")
    p.fill("#auth-form [name=email]", "a" * 50 + "@example.test")
    p.fill("#auth-form [name=password]", "testpass123")
    p.click("#auth-submit")
    wait_ready(p)
    n = my_profile(p)["name"]
    check(1 <= len(n) <= 30, f"default name is {len(n)} characters")


@test("S01 everything the app writes fits the new rules")
def _(h: Harness):
    p = h.page()
    h.signup(p, "Rules")
    list_mode(p); reload(p)
    # place with every field filled, and notes longer than the 2000-char limit
    open_add_place(p)
    p.fill("#place-form [name=name]", "N" * 80)
    p.fill("#place-form [name=category]", "Ramen")
    p.fill("#place-form [name=tags]", "late night, cheap")
    p.fill("#place-form [name=website]", "https://example.test")
    p.fill("#place-form [name=phone]", "512-555-0100")
    p.click("#pe-price button[data-v='4']")
    p.click("#pe-rating button[data-v='5']")
    p.click("#place-form [name=notes]")
    p.keyboard.insert_text("x" * 2100)
    p.click("#place-form [name=favorite]")
    p.click("#place-form button[type=submit]")
    p.wait_for_selector(".place-card")
    open_place(p, "N" * 20)
    p.fill("#visit-form [name=dish]", "Tonkotsu")
    p.fill("#visit-form [name=spent]", "18.5")
    p.click("#visit-rating button[data-v='4']")
    p.click("#visit-form button[type=submit]")
    p.wait_for_selector(".visit:has-text('Tonkotsu')")
    p.keyboard.press("Escape")
    # achievement from the form, with steps, then completed
    go(p, "#/achievements")
    p.click("#a-new")
    p.fill("#ach-form [name=title]", "T" * 60)  # F09: no Points field; a new trip saves points 0
    p.click("#step-add"); p.keyboard.type("one"); p.keyboard.press("Enter"); p.keyboard.type("two")  # Q11 step rows
    p.click("#ach-form button[type=submit]")
    p.wait_for_selector(".ach-card")
    p.click(".check")
    p.wait_for_function("() => Object.values(tq.store.db.achievements).some(a => a.done && a.uid === tq.user.uid)")
    # profile edit with the longest allowed values
    go(p, "#/me")
    p.fill("#me-form [name=name]", "P" * 30)
    p.fill("#me-form [name=bio]", "b" * 160)
    p.click("#me-form [data-av='🦊']")
    p.click("#me-form button[type=submit]")
    p.wait_for_function("() => tq.store.db.profiles[tq.user.uid].name.length === 30")
    # Only what this user wrote: the demo players (Maya, Leo) are LocalStore seed data
    # and never reach Firestore.
    db = p.evaluate("""(() => {
        const me = tq.user.uid, db = tq.store.db, mine = o => Object.fromEntries(Object.entries(o).filter(([, d]) => d.uid === me));
        return { profiles: { [me]: db.profiles[me] }, places: mine(db.places), achievements: mine(db.achievements), activity: mine(db.activity) };
    })()""")
    check(len(db["places"]) == 1 and len(db["achievements"]) == 1 and len(db["activity"]) >= 4,
          f"precondition: expected the flow's writes, got {[len(v) for v in db.values()]}")
    bad = rule_violations(db)
    check(not bad, f"{len(bad)} write(s) the rules would deny: {bad[:3]}")
    notes = my_places(p)[0]["notes"]
    check(len(notes) <= 2000, f"notes saved with {len(notes)} characters")


@test("B07 complete, re-lock, complete again posts one unlock")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    add_achievement(p, "Once Only")
    go(p, "#/achievements"); reload(p)
    p.click(".check")                                   # complete
    p.wait_for_function("() => Object.values(tq.store.db.achievements).some(a => a.title==='Once Only' && a.done)")
    p.click("[data-tab=done]")
    p.click(".ach-card:has-text('Once Only') .check")   # re-lock
    p.wait_for_function("() => Object.values(tq.store.db.achievements).some(a => a.title==='Once Only' && !a.done)")
    p.click("[data-tab=active]")
    p.click(".ach-card:has-text('Once Only') .check")   # complete again
    p.wait_for_function("() => Object.values(tq.store.db.achievements).some(a => a.title==='Once Only' && a.done)")
    p.wait_for_timeout(300)
    n = len(my_activity(p, "achievement"))
    check(n == 1, f"expected 1 unlock post, found {n}")


@test("B07 an achievement unlocked before B07 doesn't post again after re-lock")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    add_achievement(p, "Old Unlock", done=True, doneAt=1)     # no firstUnlockedAt, like old data
    go(p, "#/achievements"); reload(p)
    p.click("[data-tab=done]")
    p.click(".ach-card:has-text('Old Unlock') .check")      # re-lock
    p.wait_for_function("() => Object.values(tq.store.db.achievements).some(a => a.title==='Old Unlock' && !a.done)")
    p.click("[data-tab=active]")
    p.click(".ach-card:has-text('Old Unlock') .check")      # complete again
    p.wait_for_function("() => Object.values(tq.store.db.achievements).some(a => a.title==='Old Unlock' && a.done)")
    p.wait_for_timeout(300)
    n = len(my_activity(p, "achievement"))
    check(n == 0, f"expected no new unlock post, found {n}")


@test("B07 points are saved as a whole number 0–1000 even if the stored value is out of range")
def _(h: Harness):
    # F09: points are off the screen (no form field). Saving an edit keeps the stored number,
    # clamped to what the S01 rules allow; a new trip saves 0.
    p = h.page()
    h.signup(p)
    for title, stored, want in [("Too Many", 5000, 1000), ("Fraction", 12.6, 13), ("Negative", -5, 0)]:
        add_achievement(p, title, points=stored)
    go(p, "#/achievements"); reload(p)
    for title, stored, want in [("Too Many", 5000, 1000), ("Fraction", 12.6, 13), ("Negative", -5, 0)]:
        p.click(f".ach-card:has-text('{title}') [data-edit]"); p.wait_for_selector("#ach-form")
        check(p.locator("#ach-form [name=points]").count() == 0, "the editor still has a Points field")
        p.click("#ach-form button[type=submit]")
        p.wait_for_selector("#ach-form", state="detached")
        p.wait_for_function("t => Object.values(tq.store.db.achievements).find(a => a.title === t).updatedAt > Date.now() - 5000", arg=title)
        got = next(a["points"] for a in my_achievements(p) if a["title"] == title)
        check(got == want, f"stored {stored}, saved {got!r} (expected {want})")
    p.click("#a-new"); p.fill("#ach-form [name=title]", "Fresh Trip"); p.click("#ach-form button[type=submit]")
    p.wait_for_selector(".ach-card:has-text('Fresh Trip')")
    check(next(a["points"] for a in my_achievements(p) if a["title"] == "Fresh Trip") == 0, "a new trip didn't save points 0")


# ---- Phase 2 ----------------------------------------------------------------- #

@test("B01 leaving a slow page doesn't overwrite the next page")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    slow_store(p, "listActivity", 1200)
    p.evaluate("location.hash = '#/players'")
    p.wait_for_timeout(250)
    p.evaluate("location.hash = '#/achievements'")
    p.wait_for_selector("#a-list")
    p.wait_for_timeout(1800)                             # let the slow Players load finish
    check(p.locator("#a-list").count() == 1, "Achievements page was replaced")
    check(p.locator("text=This page didn't load").count() == 0, "error card replaced the Achievements page")  # W1 wording


@test("B01 clicking quickly between all four pages ten times: no errors, right page")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    add_place(p, "Click Spot"); add_achievement(p, "Click Goal")
    for m, ms in [("list", 120), ("listActivity", 180), ("listAll", 90)]:
        slow_store(p, m, ms)
    before = len(h.errors)
    order = ["achievements", "players", "me", "food"]
    for _round in range(10):
        for r in order:
            p.click(f".nav-link[data-route={r}]")
            p.wait_for_timeout(35)
    p.click(".nav-link[data-route=achievements]")       # end on a page that loads slowly
    p.wait_for_selector("#a-list .ach-card:has-text('Click Goal')")
    p.wait_for_timeout(1500)                             # let every stale render finish
    check(len(h.errors) == before, f"console errors: {h.errors[before:][:2]}")
    check(p.locator("#view > .page").count() == 1, f"{p.locator('#view > .page').count()} page boxes in #view")
    check(p.locator("#a-list").count() == 1 and p.locator("#feed, #food-map, #me-form").count() == 0,
          "another page's content leaked into Achievements")
    check(p.locator("text=This page didn't load").count() == 0, "error card shown")  # W1 wording
    check(p.evaluate("window.__activeIntervals()") == 0, "a Players timer kept running after leaving")


@test("B01 leaving a player page right away doesn't throw (map cleanup)")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    before = len(h.errors)
    for _i in range(5):
        p.evaluate("location.hash = '#/player/demo-maya'")
        p.wait_for_selector("#player-map .leaflet-container, #player-map.leaflet-container")
        p.evaluate("location.hash = '#/me'")
        p.wait_for_selector("#me-form")
    p.wait_for_timeout(400)
    check(len(h.errors) == before, f"console errors: {h.errors[before:][:2]}")


@test("B11 first login renders the Food page once")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    p.wait_for_timeout(800)
    n = p.evaluate("window.__mapCalls")
    check(n == 1, f"L.map was called {n} times on first login")


@test("B08 Players page stops polling after logout")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    go(p, "#/players")
    p.wait_for_selector("#travellers .player-row")
    check(p.evaluate("window.__activeIntervals()") >= 1, "precondition: Players page should be polling")
    p.evaluate("tq.store.signOut()")
    p.wait_for_selector("#auth-screen:not([hidden])")
    p.wait_for_timeout(200)
    n = p.evaluate("window.__activeIntervals()")
    check(n == 0, f"{n} timer(s) still running after logout")


@test("B08 log out with a popup open, log in as someone else: no leftovers")
def _(h: Harness):
    p = h.page()
    h.signup(p, "Alpha")
    add_place(p, "Alpha Diner"); list_mode(p); reload(p)
    open_place(p, "Alpha Diner")                         # leave a popup open
    p.evaluate("tq.store.signOut()")
    p.wait_for_selector("#auth-screen:not([hidden])")
    check(modals(p) == 0, f"{modals(p)} popup(s) still open on the login screen")
    check(p.locator("#view").inner_html().strip() == "", "the old page is still in #view behind the login screen")
    h.signup(p, "Bravo")                                 # map mode is saved from Alpha's run (F04)
    p.wait_for_selector(".place-card, #view .empty, #food-map")
    check(p.locator(".place-card:has-text('Alpha Diner')").count() == 0, "Alpha's place shows for Bravo")
    check(modals(p) == 0, "a popup from Alpha's session is open")
    check(p.locator("#view > .page").count() == 1, f"{p.locator('#view > .page').count()} page boxes in #view")
    check(p.evaluate("tq.profile.name") == "Bravo", "profile is not Bravo's")


# ---- Phase 3 ----------------------------------------------------------------- #

@test("B04 double-click Save on place, achievement and profile forms saves once")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    list_mode(p); reload(p)
    for m in ("add", "update", "saveProfile"):
        slow_store(p, m, 400)
    open_add_place(p)
    p.fill("#place-form [name=name]", "Once Only")
    p.dblclick("#place-form button[type=submit]")
    p.wait_for_selector(".place-card:has-text('Once Only')")
    p.wait_for_timeout(900)
    check(len(my_places(p)) == 1, f"{len(my_places(p))} places saved")
    check(len(my_activity(p, "place")) == 1, f"{len(my_activity(p, 'place'))} place posts")
    go(p, "#/achievements")
    p.click("#a-new")
    p.fill("#ach-form [name=title]", "Once Goal")
    p.dblclick("#ach-form button[type=submit]")
    p.wait_for_selector(".ach-card:has-text('Once Goal')")
    p.wait_for_timeout(900)
    check(len(my_achievements(p)) == 1, f"{len(my_achievements(p))} achievements saved")
    check(len(my_activity(p, "goal")) == 1, f"{len(my_activity(p, 'goal'))} goal posts")
    go(p, "#/me")
    p.fill("#me-form [name=name]", "Twice Clicked")
    p.evaluate("""() => { window.__saves = 0; const s = tq.store.saveProfile.bind(tq.store);
                         tq.store.saveProfile = (...a) => { window.__saves++; return s(...a); }; }""")
    p.dblclick("#me-form button[type=submit]")
    p.wait_for_timeout(1200)
    check(p.evaluate("window.__saves") == 1, f"profile saved {p.evaluate('window.__saves')} times")
    check(my_profile(p)["name"] == "Twice Clicked", "profile name didn't save")
    check(p.locator("#me-form button[type=submit]").is_enabled(), "Save button stayed disabled after saving")


@test("B04 double-tap Log visit saves one visit")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    add_place(p, "Double Tap"); list_mode(p); reload(p)
    open_place(p, "Double Tap")
    p.fill("#visit-form [name=dish]", "Tacos")
    slow_store(p, "update", 400)
    p.dblclick("#visit-form button[type=submit]")
    p.wait_for_timeout(1600)
    visits = len(my_places(p)[0]["visits"])
    posts = len(my_activity(p, "visit"))
    check(visits == 1, f"{visits} visits saved")
    check(posts == 1, f"{posts} feed posts")
    check(modals(p) <= 1, f"{modals(p)} popups open")


@test("B06 double-click ✓ unlocks once")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    add_achievement(p, "Double Check")
    go(p, "#/achievements"); reload(p)
    slow_store(p, "update", 400)
    p.dblclick(".check")
    p.wait_for_timeout(1000)
    cards = p.locator(".unlock").count()
    p.wait_for_timeout(600)
    posts = len(my_activity(p, "achievement"))
    check(posts == 1, f"{posts} unlock posts")
    check(cards <= 1, f"{cards} celebration cards at once")


# ---- Phase 4 ----------------------------------------------------------------- #

@test("B05 8:30 pm America/Chicago default visit date is the same day")
def _(h: Harness):
    p = h.page(timezone_id="America/Chicago")
    # 8:30 pm in Austin on Dec 10 is 02:30 UTC on Dec 11
    p.clock.set_fixed_time(datetime(2026, 12, 11, 2, 30, tzinfo=timezone.utc))
    h.signup(p)
    add_place(p, "Late Dinner"); list_mode(p); reload(p)
    open_place(p, "Late Dinner")
    v = p.input_value("#visit-form [name=date]")
    check(v == "2026-12-10", f"default date is {v}")


@test("B05 8:30 pm America/Chicago: a goal due today isn't overdue, one due yesterday is")
def _(h: Harness):
    p = h.page(timezone_id="America/Chicago")
    p.clock.set_fixed_time(datetime(2026, 12, 11, 2, 30, tzinfo=timezone.utc))  # Dec 10, 8:30 pm local
    h.signup(p)
    add_achievement(p, "Due Today", dueDate="2026-12-10")
    add_achievement(p, "Due Yesterday", dueDate="2026-12-09")
    go(p, "#/achievements"); reload(p)
    red = lambda t: p.locator(f".ach-card:has-text('{t}') .trip-lands.is-late").count()  # D4: the landing line in red ink (was a chip styled --danger)
    check(red("Due Today") == 0, "a goal due today shows as overdue at 8:30 pm")
    check(red("Due Yesterday") == 1, "a goal due yesterday isn't marked overdue")


@test("B09 Escape on 'Are you sure?' leaves the place popup open")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    add_place(p, "Escape Test"); list_mode(p); reload(p)
    open_place(p, "Escape Test")
    p.click("#del-place")
    p.wait_for_function("() => document.querySelectorAll('.modal-back').length === 2")
    p.keyboard.press("Escape")
    p.wait_for_timeout(300)
    check(modals(p) == 1, f"{modals(p)} popups open after one Escape (expected 1)")
    check(len(my_places(p)) == 1, "place was deleted")
    check(p.locator(".modal[aria-label='Are you sure?']").count() == 0, "the confirm box is the one still open")
    p.keyboard.press("Escape")                           # B09: the next Escape closes the place popup
    p.wait_for_timeout(200)
    check(modals(p) == 0, f"{modals(p)} popups open after a second Escape (expected 0)")


@test("B10 two tabs in demo mode both save")
def _(h: Harness):
    ctx = h.context()
    a = h.page(ctx)
    h.signup(a)
    b = h.page(ctx)
    h.open(b, "#/food")
    wait_ready(b)
    add_place(a, "From Tab A")
    add_place(b, "From Tab B")
    reload(a)
    names = sorted(x["name"] for x in my_places(a))
    check(names == ["From Tab A", "From Tab B"], f"saved places: {names}")


@test("B10 a tab sees a place saved in another tab without reloading")
def _(h: Harness):
    ctx = h.context()
    a = h.page(ctx)
    h.signup(a)
    b = h.page(ctx)
    h.open(b, "#/food")
    wait_ready(b)
    add_place(a, "Seen In B")
    b.wait_for_function("() => Object.values(tq.store.db.places).some(p => p.name === 'Seen In B')", timeout=3000)
    names = b.evaluate("tq.store.list('places', tq.user.uid).then(l => l.map(p => p.name))")
    check(names == ["Seen In B"], f"tab B lists {names}")


@test("B12 a player's page shows their posts even under 120 newer posts by others")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    p.evaluate("""() => {
        const db = tq.store.db, me = tq.user.uid, t0 = Date.now() - 3600e3;
        db.activity['b12-mine'] = { id: 'b12-mine', uid: me, type: 'place', icon: '📍', text: 'B12 my old post', at: t0 };
        for (let i = 0; i < 120; i++)
            db.activity['b12-' + i] = { id: 'b12-' + i, uid: 'demo-maya', type: 'visit', icon: '🌮', text: 'spam ' + i, at: t0 + 1000 + i };
        localStorage.setItem('tq-db-v1', JSON.stringify(db));
    }""")
    reload(p)
    uid = p.evaluate("tq.user.uid")
    go(p, f"#/player/{uid}")
    p.wait_for_selector(".profile-head")
    check(p.locator(".feed li:has-text('B12 my old post')").count() == 1, "the player's own post is missing from their page")
    check(p.locator(".feed li:has-text('spam')").count() == 0, "another player's posts show on this page")


@test("B13 UX1 every Firebase auth error code gets a plain message with a next step")
def _(h: Harness):
    p = h.page()
    h.open(p)
    cases = {
        "auth/operation-not-allowed": "Sign-ups are turned off",
        "auth/too-many-requests": "Too many tries",
        "auth/network-request-failed": "Check your connection, then try again",
        "auth/user-disabled": "account has been turned off",
        "auth/email-already-in-use": "already has an account. Log in instead.",
        "auth/invalid-credential": "Check both, or use Forgot password",
        "auth/wrong-password": "Check both, or use Forgot password",
        "auth/user-not-found": "Check both, or use Forgot password",
        "auth/weak-password": "Use a password with at least 6 characters",
        "auth/invalid-email": "Enter an email like name@example.com",
    }
    got = p.evaluate("""async (codes) => {
        const { friendlyAuthError } = await import('./js/ui.js');
        const out = {};
        for (const c of codes) out[c] = friendlyAuthError({ code: c, message: `Firebase: Error (${c}).` });
        out.unknown = friendlyAuthError({ code: 'auth/some-new-thing', message: 'Firebase: Error (auth/some-new-thing).' });
        out.nocode = friendlyAuthError({ message: 'Firebase: Error (auth/internal-error).' });
        out.demo = friendlyAuthError(new Error('Wrong password. Check it and try again.'));
        out.empty = friendlyAuthError({});
        return out;
    }""", list(cases))
    for code, want in cases.items():
        check(want in got[code], f"{code} → {got[code]!r}")
    for k in ("unknown", "nocode", "empty", *cases):
        check("Firebase" not in got[k], f"{k} shows raw Firebase text: {got[k]!r}")
        check("Please" not in got[k] and "Something went wrong" not in got[k], f"{k} uses old vague wording: {got[k]!r}")
    check(got["unknown"] == "That didn't work (some-new-thing). Try again in a minute.", f"unknown → {got['unknown']!r}")
    check(got["demo"] == "Wrong password. Check it and try again.", f"demo-mode message changed: {got['demo']!r}")


@test("B14 pin emoji keeps 🧑‍🍳")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    list_mode(p); reload(p)
    open_add_place(p)
    p.fill("#place-form [name=name]", "Chef Spot")
    p.click("#place-form [name=emoji]")
    p.keyboard.insert_text("🧑‍🍳")
    p.click("#place-form button[type=submit]")
    p.wait_for_selector(".place-card:has-text('Chef Spot')")
    e = my_places(p)[0]["emoji"]
    check(e == "🧑‍🍳", f"saved pin emoji is {e!r}")


@test("B14 avatar keeps 🏳️‍🌈")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    go(p, "#/me")
    p.click("#me-form [name=avatarCustom]")
    p.keyboard.insert_text("🏳️‍🌈")
    p.click("#me-form button[type=submit]")
    p.wait_for_timeout(400)
    a = my_profile(p)["avatar"]
    check(a == "🏳️‍🌈", f"saved avatar is {a!r}")


@test("B14 badge keeps two emoji 🧑‍🍳🏳️‍🌈")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    go(p, "#/achievements")
    p.click("#a-new")
    p.fill("#ach-form [name=title]", "Badge Emoji")
    p.click("#ed-custom")
    p.keyboard.insert_text("🧑‍🍳🏳️‍🌈")
    p.click("#ach-form button[type=submit]")
    p.wait_for_timeout(400)
    e = my_achievements(p)[0]["icon"]["emoji"]
    check(e == "🧑‍🍳🏳️‍🌈", f"saved badge emoji is {e!r}")


@test("B14 extra emoji are dropped whole: pin keeps 1, badge keeps 2")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    list_mode(p); reload(p)
    open_add_place(p)
    p.click("#place-form [name=emoji]")
    p.keyboard.insert_text("🌮🧑‍🍳🍜")
    v = p.input_value("#place-form [name=emoji]")
    check(v == "🌮", f"pin field shows {v!r}")
    p.keyboard.press("Escape")
    go(p, "#/achievements")
    p.click("#a-new")
    p.click("#ed-custom")
    p.keyboard.insert_text("🏳️‍🌈🧑‍🍳🌮")
    v = p.input_value("#ed-custom")
    check(v == "🏳️‍🌈🧑‍🍳", f"badge field shows {v!r}")
    got = p.evaluate("import('./js/ui.js').then(m => m.firstGraphemes('a' + '\\u0301'.repeat(30), 1))")
    check(got == "", f"an over-long grapheme should be dropped, got {len(got)} code units")


@test("B15 blank place name isn't saved")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    open_add_place(p)
    p.fill("#place-form [name=name]", "   ")
    p.click("#place-form button[type=submit]")
    p.wait_for_timeout(500)
    check(len(my_places(p)) == 0, "a place with a blank name was saved")


@test("B15 blank display name isn't saved")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    go(p, "#/me")
    p.fill("#me-form [name=name]", "   ")
    p.click("#me-form button[type=submit]")
    p.wait_for_timeout(500)
    n = my_profile(p)["name"]
    check(n.strip() != "", f"display name saved as {n!r}")


@test("B15 blank achievement title isn't saved")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    go(p, "#/achievements")
    p.click("#a-new")
    p.fill("#ach-form [name=title]", "   ")
    p.click("#ach-form button[type=submit]")
    p.wait_for_timeout(500)
    check(len(my_achievements(p)) == 0, "an achievement with a blank title was saved")


@test("B15 blank names are refused by the save code too, with a message (browser checks removed)")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    strip = "sel => { const i = document.querySelector(sel); i.removeAttribute('pattern'); i.removeAttribute('required'); }"
    # place
    open_add_place(p)
    p.evaluate(strip, "#place-form [name=name]")
    p.fill("#place-form [name=name]", "   ")
    p.click("#place-form button[type=submit]")
    p.wait_for_selector(".toast:has-text('name')")
    check(len(my_places(p)) == 0, "a place with a blank name was saved")
    check(modals(p) == 1, "the place form closed instead of staying open")
    p.keyboard.press("Escape")
    # achievement
    go(p, "#/achievements")
    p.click("#a-new")
    p.evaluate(strip, "#ach-form [name=title]")
    p.fill("#ach-form [name=title]", "   ")
    p.click("#ach-form button[type=submit]")
    p.wait_for_selector(".toast:has-text('title')")
    check(len(my_achievements(p)) == 0, "an achievement with a blank title was saved")
    p.keyboard.press("Escape")
    # display name
    go(p, "#/me")
    before = my_profile(p)["name"]
    p.evaluate(strip, "#me-form [name=name]")
    p.fill("#me-form [name=name]", "   ")
    p.click("#me-form button[type=submit]")
    p.wait_for_selector(".toast:has-text('blank')")
    check(my_profile(p)["name"] == before, f"display name changed to {my_profile(p)['name']!r}")


@test("B16 #/player/constructor shows Traveller not found")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    p.evaluate("location.hash = '#/player/constructor'")
    p.wait_for_timeout(800)
    check(p.locator("text=Traveller not found").count() == 1, "didn't show 'Traveller not found'")  # F09: was Player


@test("B16 other built-in names in the URL or the feed don't match a player")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    before = len(h.errors)
    for name in ("__proto__", "toString", "hasOwnProperty", "valueOf"):
        p.evaluate(f"location.hash = '#/player/{name}'")
        p.wait_for_selector("text=Traveller not found", timeout=3000)
    p.evaluate("""() => {
        const db = tq.store.db;
        db.activity['b16'] = { id: 'b16', uid: 'constructor', type: 'place', icon: '📍', text: 'B16 odd post', at: Date.now() };
        localStorage.setItem('tq-db-v1', JSON.stringify(db));
    }""")
    reload(p)
    go(p, "#/players")
    row = p.locator("#feed li:has-text('B16 odd post')")
    row.wait_for()
    check("Someone" in row.inner_text(), f"feed row shows {row.inner_text()!r}")
    check(len(h.errors) == before, f"console errors: {h.errors[before:][:2]}")


@test("B17 a javascript: website isn't saved or linked")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    list_mode(p); reload(p)
    open_add_place(p)
    p.fill("#place-form [name=name]", "Bad Link")
    p.fill("#place-form [name=website]", "javascript:alert(1)")
    p.click("#place-form button[type=submit]")
    p.wait_for_selector(".place-card:has-text('Bad Link')")
    site = (my_places(p)[0].get("website") or "")
    check(not site.lower().startswith("javascript"), f"website saved as {site!r}")
    open_place(p, "Bad Link")
    bad = p.evaluate("[...document.querySelectorAll('a[href]')].filter(a => a.href.trim().toLowerCase().startsWith('javascript')).length")
    check(bad == 0, "a javascript: link is on the page")


@test("B17 'example.com' gets https://, and an old javascript: link in saved data isn't linked")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    list_mode(p); reload(p)
    open_add_place(p)
    p.fill("#place-form [name=name]", "Plain Site")
    p.fill("#place-form [name=website]", "example.com")
    p.click("#place-form button[type=submit]")
    p.wait_for_selector(".place-card:has-text('Plain Site')")
    site = my_places(p)[0]["website"]
    check(site == "https://example.com/", f"website saved as {site!r}")
    add_place(p, "Old Bad Link", website="javascript:alert(1)")   # written before B17, skipping the form
    reload(p)
    open_place(p, "Old Bad Link")
    bad = p.evaluate("[...document.querySelectorAll('a[href]')].filter(a => !/^https?:/i.test(a.href)).map(a => a.href)")
    check(bad == [], f"unsafe links on the page: {bad}")
    p.keyboard.press("Escape")
    open_place(p, "Plain Site")
    check(p.locator(".modal a[href='https://example.com/']").count() == 1, "the safe link isn't shown")


@test("B18 Tab reaches a place card and Enter opens it")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    add_place(p, "Keyboard Cafe", lat=None, lng=None); list_mode(p); reload(p)  # no pin: F04 opens its details
    p.wait_for_selector(".place-card")
    p.evaluate("document.activeElement?.blur()")
    reached = False
    for _i in range(60):
        p.keyboard.press("Tab")
        if p.evaluate("!!document.activeElement?.closest('.place-card')"):
            reached = True
            break
    check(reached, "Tab never reached a place card")
    p.keyboard.press("Enter")
    p.wait_for_timeout(400)
    check(modals(p) == 1, "Enter didn't open the place")


def tab_to(p: Page, selector: str, tries: int = 80) -> bool:
    """Press Tab until the focused element matches selector."""
    p.evaluate("document.activeElement?.blur()")
    for _i in range(tries):
        p.keyboard.press("Tab")
        if p.evaluate("s => !!document.activeElement?.matches(s)", selector):
            return True
    return False


@test("B18 Tab reaches traveller rows and feed names; Enter and Space open the player page")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    go(p, "#/players")
    p.wait_for_selector("#travellers .player-row")
    before = len(h.errors)
    check(tab_to(p, "#travellers .player-row[data-player='demo-maya']"), "Tab never reached Maya's traveller row")
    check(p.evaluate("document.activeElement.getAttribute('role')") == "button", "traveller row has no button role")
    p.keyboard.press("Enter")
    p.wait_for_function("() => location.hash === '#/player/demo-maya'")
    go(p, "#/players")
    p.wait_for_selector("#feed b[data-player]")
    uid = p.evaluate("document.querySelector('#feed b[data-player]').dataset.player")
    check(tab_to(p, "#feed b[data-player]"), "Tab never reached a name in the feed")
    p.keyboard.press(" ")
    p.wait_for_function("u => location.hash === '#/player/' + u", arg=uid)
    go(p, "#/players")
    p.wait_for_selector("#feed .avatar-btn")
    label = p.evaluate("document.querySelector('#feed .avatar-btn').getAttribute('aria-label')")
    check(bool(label) and label.startswith("Open "), f"feed avatar has no label: {label!r}")
    check(len(h.errors) == before, f"console errors: {h.errors[before:]}")


@test("B18 Space opens a place card once and doesn't scroll the page")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    add_place(p, "Space Bar", lat=None, lng=None); list_mode(p); reload(p)  # no pin: F04 opens its details
    p.wait_for_selector(".place-card")
    check(tab_to(p, ".place-card"), "Tab never reached a place card")
    y = p.evaluate("scrollY")
    p.keyboard.press(" ")
    p.wait_for_timeout(400)
    check(modals(p) == 1, f"Space opened {modals(p)} popups")
    check(p.evaluate("scrollY") == y, "Space scrolled the page")


@test("B19 Drop pin here opens the add form at the map's center and saves the pin there")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    list_mode(p); reload(p)
    before = len(h.errors)
    # Catch the food map when it's built (switching List -> Map builds a new one), then move it
    # somewhere known and use the button the way a phone would (a tap, no right-click).
    p.evaluate("void L.Map.addInitHook(function () { window.__foodMap = this; })")
    p.click("[data-mode=map]")
    p.wait_for_selector("#drop-pin")
    p.wait_for_function("() => !!window.__foodMap")
    p.wait_for_timeout(300)  # let the map's own invalidateSize (50 ms after it's built) run first
    p.evaluate("window.__foodMap.setView([30.2849, -97.7341], 16, { animate: false })")
    p.click("#drop-pin")
    p.wait_for_selector("#place-form")
    center = p.evaluate("() => { const c = window.__foodMap.getCenter(); return [c.lat, c.lng]; }")
    check(abs(center[0] - 30.2849) < 1e-3 and abs(center[1] + 97.7341) < 1e-3, f"map didn't move: {center}")
    check(modals(p) == 1, f"{modals(p)} popups open")
    p.fill("#place-form [name=name]", "Dropped Pin Diner")
    p.click("#place-form [type=submit]")
    p.wait_for_function("() => !document.querySelector('#place-form')")
    saved = [x for x in my_places(p) if x["name"] == "Dropped Pin Diner"]
    check(len(saved) == 1, f"saved {len(saved)} places")
    check(saved[0]["lat"] is not None and saved[0]["lng"] is not None, "the place has no pin")
    check(abs(saved[0]["lat"] - center[0]) < 1e-6 and abs(saved[0]["lng"] - center[1]) < 1e-6,
          f"pin {saved[0]['lat']},{saved[0]['lng']} isn't the map center {center}")
    check(len(h.errors) == before, f"console errors: {h.errors[before:]}")


def ach_titles(p: Page) -> list[str]:
    return p.eval_on_selector_all("#a-list .ach-card h3", "els => els.map(e => e.textContent.trim())")


@test("B20 Unlocked tab defaults to Unlocked date, and A-Z sorts it A-Z")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    # Unlocked in the order B, C, A (oldest first), so neither A-Z nor Newest matches the unlock order.
    now = p.evaluate("Date.now()")
    for title, mins_ago in (("Bravo Bites", 30), ("Charlie Chow", 20), ("Alpha Eats", 10)):
        add_achievement(p, title, done=True, doneAt=now - mins_ago * 60000, firstUnlockedAt=now - mins_ago * 60000)
    add_achievement(p, "Delta Dinner")
    reload(p); go(p, "#/achievements")
    p.click("[data-tab=done]")
    check(p.input_value("#a-sort") == "unlocked", f"Unlocked tab's sort shows {p.input_value('#a-sort')!r}")
    got = ach_titles(p)
    check(got[:3] == ["Alpha Eats", "Charlie Chow", "Bravo Bites"] and len(got) == 3, f"default Unlocked order: {got}")
    p.select_option("#a-sort", "title")
    got = ach_titles(p)
    check(got == ["Alpha Eats", "Bravo Bites", "Charlie Chow"], f"A-Z on the Unlocked tab gave {got}")
    # Dan's pick is kept when switching tabs and back.
    p.click("[data-tab=all]"); p.click("[data-tab=done]")
    check(p.input_value("#a-sort") == "title", "switching tabs dropped the chosen sort")
    check(ach_titles(p) == ["Alpha Eats", "Bravo Bites", "Charlie Chow"], f"after switching tabs: {ach_titles(p)}")
    # The new option also works on All: unlocked ones newest first, the locked one last.
    p.click("[data-tab=all]"); p.select_option("#a-sort", "unlocked")
    got = ach_titles(p)
    check(got == ["Alpha Eats", "Charlie Chow", "Bravo Bites", "Delta Dinner"], f"Unlocked date on All: {got}")


def visit_ids(p: Page, name: str) -> list[str]:
    return [v["id"] for x in my_places(p) if x["name"] == name for v in x.get("visits", [])]


@test("Q01 deleting a visit shows Undo for 5 s, and Undo puts it back")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    add_place(p, "Undo Diner", status="visited", visits=[
        {"id": "v1", "date": "2026-12-01", "spent": 12, "dish": "Brisket", "note": "", "rating": 4},
        {"id": "v2", "date": "2026-12-05", "spent": 0, "dish": "Tacos", "note": "", "rating": 0}])
    list_mode(p); reload(p)
    before = len(h.errors)
    open_place(p, "Undo Diner")
    p.click("[data-del-visit=v1]")
    p.wait_for_function("() => !document.querySelector('[data-del-visit=v1]')")
    check(visit_ids(p, "Undo Diner") == ["v2"], f"after delete: {visit_ids(p, 'Undo Diner')}")
    undo = p.locator(".toast .toast-action", has_text="Undo")
    check(undo.count() == 1, "no Undo button in a toast")
    check("Visit deleted" in p.locator(".toast.has-action").inner_text(), "toast doesn't say Visit deleted")
    undo.click()
    p.wait_for_selector("[data-del-visit=v1]")  # the open popup shows it again
    ids = visit_ids(p, "Undo Diner")
    check(sorted(ids) == ["v1", "v2"], f"after undo: {ids}")
    v1 = [v for x in my_places(p) if x["name"] == "Undo Diner" for v in x["visits"] if v["id"] == "v1"][0]
    check(v1["dish"] == "Brisket" and v1["spent"] == 12 and v1["rating"] == 4, f"restored visit changed: {v1}")
    check(modals(p) == 1, f"{modals(p)} popups open after undo")
    check(p.locator(".toast-action").count() == 0, "Undo button still there after use")
    check(len(h.errors) == before, f"console errors: {h.errors[before:]}")


@test("Q01 Undo goes away after 5 s, and a used Undo can't add the visit twice")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    add_place(p, "Timer Taqueria", status="visited", visits=[
        {"id": "t1", "date": "2026-12-01", "spent": 0, "dish": "", "note": "", "rating": 0}])
    list_mode(p); reload(p)
    open_place(p, "Timer Taqueria")
    p.click("[data-del-visit=t1]")
    p.wait_for_selector(".toast-action")
    p.wait_for_timeout(4500)
    check(p.locator(".toast-action").count() == 1, "Undo vanished before 5 s")
    p.wait_for_timeout(900)
    check(p.locator(".toast-action").count() == 0, "Undo still showing after 5 s")
    check(visit_ids(p, "Timer Taqueria") == [], "visit came back without Undo")
    # Second round: double-click Undo, the visit comes back once.
    p.evaluate("""async () => { const s = tq.store, x = Object.values(s.db.places).find(x => x.name === 'Timer Taqueria');
        await s.update('places', x.id, { visits: [{ id: 't2', date: '2026-12-02', spent: 0, dish: '', note: '', rating: 0 }] }); }""")
    p.keyboard.press("Escape"); list_mode(p); reload(p)
    open_place(p, "Timer Taqueria")
    p.click("[data-del-visit=t2]")
    p.wait_for_selector(".toast-action")
    p.locator(".toast-action").dblclick()
    p.wait_for_selector("[data-del-visit=t2]")
    p.wait_for_timeout(300)
    check(visit_ids(p, "Timer Taqueria") == ["t2"], f"double Undo gave {visit_ids(p, 'Timer Taqueria')}")


@test("Q02 Log visit in the map pin popup opens the place with the visit form focused")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    long_notes = "\n".join(f"Line {i} of notes" for i in range(60))  # pushes the visit form down
    add_place(p, "Pin Popup Pho", notes=long_notes)
    p.evaluate("localStorage.setItem('tq-food-mode', 'map')"); reload(p)
    before = len(h.errors)
    p.wait_for_selector(".place-pin")
    p.click(".place-pin")
    p.wait_for_selector(".leaflet-popup [data-pop=visit]")
    check(p.locator(".leaflet-popup [data-pop=open]").count() == 1, "the Open button is gone")
    p.click(".leaflet-popup [data-pop=visit]")
    p.wait_for_selector("#visit-form")
    p.wait_for_function("() => document.activeElement?.matches('#visit-form [name=dish]')")
    check(modals(p) == 1, f"{modals(p)} popups open")
    p.wait_for_timeout(300)  # Leaflet fades a closed popup out over 200 ms before removing it
    check(p.locator(".leaflet-popup").count() == 0, "the map popup is still open")
    in_view = p.evaluate("""() => { const r = document.querySelector('#visit-form [name=dish]').getBoundingClientRect();
        const m = document.querySelector('.modal').getBoundingClientRect(); return r.top >= m.top && r.bottom <= m.bottom; }""")
    check(in_view, "the visit form isn't scrolled into view")
    p.keyboard.type("Pho tai")
    p.click("#visit-form [type=submit]")
    p.wait_for_function("() => document.querySelectorAll('#visits .visit').length === 1")
    v = [x for x in my_places(p) if x["name"] == "Pin Popup Pho"][0]["visits"]
    check(len(v) == 1 and v[0]["dish"] == "Pho tai", f"visits saved: {v}")
    # Open still behaves as before: the place popup with the first field (the date) focused.
    p.keyboard.press("Escape")
    p.click(".place-pin"); p.click(".leaflet-popup [data-pop=open]")
    p.wait_for_function("() => document.activeElement?.matches('#visit-form [name=date]')")
    check(len(h.errors) == before, f"console errors: {h.errors[before:]}")


def visible_cards(p: Page) -> list[str]:
    return p.eval_on_selector_all(".place-card h3", "els => els.map(e => e.textContent.trim())")


def food_filters(p: Page) -> dict:
    return p.evaluate("""() => Object.fromEntries(['q', 'category', 'price', 'minRating', 'status', 'tag', 'fav']
        .map(k => [k, k === 'fav' ? document.querySelector('#f-fav').checked : document.querySelector('#f-' + k).value]))""")


@test("Q03 every food filter survives a reload, and Clear filters clears the saved copy")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    add_place(p, "Keeper Kitchen", category="BBQ", price=3, rating=5, status="regular", tags=["patio"], favorite=True, notes="smoky brisket")
    add_place(p, "Other Oven", category="Pizza", price=1, rating=2, status="wishlist", tags=["late"], favorite=False)
    list_mode(p); reload(p)
    before = len(h.errors)
    p.click("#f-toggle")
    p.fill("#f-q", "Brisket")
    for sel, val in (("#f-category", "BBQ"), ("#f-price", "3"), ("#f-minRating", "4"), ("#f-status", "regular"), ("#f-tag", "patio")):
        p.select_option(sel, val)
    p.check("#f-fav")
    want = {"q": "Brisket", "category": "BBQ", "price": "3", "minRating": "4", "status": "regular", "tag": "patio", "fav": True}
    check(food_filters(p) == want, f"before reload: {food_filters(p)}")
    check(visible_cards(p) == ["🍖Keeper Kitchen"], f"cards before reload: {visible_cards(p)}")
    reload(p)
    check(food_filters(p) == want, f"after reload: {food_filters(p)}")
    check(visible_cards(p) == ["🍖Keeper Kitchen"], f"cards after reload: {visible_cards(p)}")
    check(p.inner_text("#f-count") == "6", f"filter badge shows {p.inner_text('#f-count')!r}")
    # Leaving the page and coming back keeps them too.
    go(p, "#/achievements"); go(p, "#/food")
    check(food_filters(p) == want, f"after leaving and coming back: {food_filters(p)}")
    p.click("#f-toggle"); p.click("#f-clear")
    reload(p)
    empty = {"q": "", "category": "", "price": "", "minRating": "0", "status": "", "tag": "", "fav": False}
    check(food_filters(p) == empty, f"after Clear filters and reload: {food_filters(p)}")
    check(len(visible_cards(p)) == 2, f"cards after clear: {visible_cards(p)}")
    check(p.evaluate("localStorage.getItem('tq-food-filters')") is None, "saved filters not removed")
    check(len(h.errors) == before, f"console errors: {h.errors[before:]}")


@test("Q03 a saved tag or category that no longer exists, or a damaged saved copy, falls back to Any")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    add_place(p, "Only Place", category="Tacos", tags=["cheap"])
    list_mode(p)
    p.evaluate("""localStorage.setItem('tq-food-filters', JSON.stringify(
        { qText: '', category: 'Gone Category', price: '9', minRating: 'x', status: 'constructor', tag: 'gone-tag', fav: 'yes' }))""")
    reload(p)
    empty = {"q": "", "category": "", "price": "", "minRating": "0", "status": "", "tag": "", "fav": False}
    check(food_filters(p) == empty, f"stale values kept: {food_filters(p)}")
    check(visible_cards(p) == ["🌮Only Place"], f"cards: {visible_cards(p)}")
    p.evaluate("localStorage.setItem('tq-food-filters', '{not json')")
    reload(p)
    check(visible_cards(p) == ["🌮Only Place"], "a damaged saved copy broke the page")


HERE = {"latitude": 30.2500, "longitude": -97.7500}  # a spot in Austin away from the default center


@test("Q04 Near me centers the food map and sets the pin in the add form")
def _(h: Harness):
    p = h.page(geolocation=HERE, permissions=["geolocation"])
    h.signup(p)
    list_mode(p); reload(p)
    p.evaluate("void L.Map.addInitHook(function () { window.__lastMap = this; })")
    p.click("[data-mode=map]")
    p.wait_for_selector("#near-me")
    p.wait_for_timeout(300)
    before = len(h.errors)
    p.click("#near-me")
    p.wait_for_function("""([la, lo]) => { const c = window.__lastMap.getCenter();
        return Math.abs(c.lat - la) < 1e-4 && Math.abs(c.lng - lo) < 1e-4; }""", arg=[HERE["latitude"], HERE["longitude"]])
    check(not p.is_disabled("#near-me"), "Near me button stayed disabled")
    # In the add form: Near me sets the pin, and saving keeps it.
    open_add_place(p)
    p.fill("#place-form [name=name]", "Right Here Ramen")
    p.click("#pin-near")
    p.wait_for_function("() => document.querySelectorAll('#pick-map .leaflet-marker-icon').length === 1")
    p.click("#place-form [type=submit]")
    p.wait_for_function("() => !document.querySelector('#place-form')")
    x = [x for x in my_places(p) if x["name"] == "Right Here Ramen"][0]
    check(abs(x["lat"] - HERE["latitude"]) < 1e-6 and abs(x["lng"] - HERE["longitude"]) < 1e-6, f"saved pin {x['lat']},{x['lng']}")
    check(len(h.errors) == before, f"console errors: {h.errors[before:]}")


@test("Q04 Near me with location blocked shows a toast and changes nothing")
def _(h: Harness):
    p = h.page(geolocation=HERE)  # no permission granted: the browser refuses
    h.signup(p)
    list_mode(p); reload(p)
    p.evaluate("void L.Map.addInitHook(function () { window.__lastMap = this; })")
    p.click("[data-mode=map]")
    p.wait_for_selector("#near-me"); p.wait_for_timeout(300)
    start = p.evaluate("(() => { const c = window.__lastMap.getCenter(); return [c.lat, c.lng]; })()")
    p.click("#near-me")
    p.wait_for_selector(".toast:has-text('Location is blocked')")
    end = p.evaluate("(() => { const c = window.__lastMap.getCenter(); return [c.lat, c.lng]; })()")
    check(start == end, f"the map moved: {start} -> {end}")
    open_add_place(p)
    p.click("#pin-near")
    p.wait_for_function("() => document.querySelectorAll('.toast').length >= 2")
    check(p.locator("#pick-map .leaflet-marker-icon").count() == 0, "a pin was set without a location")
    check(not p.is_disabled("#pin-near"), "the form's Near me button stayed disabled")


@test("Q05 Clear pin removes a place's map location and its marker")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    add_place(p, "Pinned Pizza", lat=30.27, lng=-97.74)
    list_mode(p); reload(p)
    before = len(h.errors)
    open_place(p, "Pinned Pizza")
    p.click("#edit-place")
    p.wait_for_selector("#place-form")
    p.wait_for_function("() => document.querySelectorAll('#pick-map .leaflet-marker-icon').length === 1")
    check(p.is_visible("#pin-clear"), "no Clear pin link on a pinned place")
    p.click("#pin-clear")
    check(p.locator("#pick-map .leaflet-marker-icon").count() == 0, "the marker is still on the mini map")
    check(not p.is_visible("#pin-clear"), "Clear pin still shows with no pin")
    p.click("#place-form [type=submit]")
    p.wait_for_function("() => !document.querySelector('#place-form')")
    x = [x for x in my_places(p) if x["name"] == "Pinned Pizza"][0]
    check(x["lat"] is None and x["lng"] is None, f"saved lat/lng {x['lat']},{x['lng']}")
    check(x["address"] == "1 Test St", "the address was changed")
    # On the food map it now has no pin and is counted as missing a location.
    p.click("[data-mode=map]")
    p.wait_for_selector(".map-missing")
    check(p.locator(".place-pin").count() == 0, "the place still has a pin on the food map")
    # Tapping the mini map gives it a pin again, and Clear pin comes back.
    p.click("[data-mode=list]"); open_place(p, "Pinned Pizza"); p.click("#edit-place")
    p.wait_for_selector("#place-form")
    check(not p.is_visible("#pin-clear"), "Clear pin shows on a place with no pin")
    p.wait_for_timeout(300)
    p.click("#pick-map", position={"x": 60, "y": 60})
    p.wait_for_function("() => document.querySelectorAll('#pick-map .leaflet-marker-icon').length === 1")
    check(p.is_visible("#pin-clear"), "Clear pin didn't come back after placing a pin")
    check(len(h.errors) == before, f"console errors: {h.errors[before:]}")


def save_new_place(p: Page, name: str, category: str) -> dict:
    open_add_place(p)
    p.fill("#place-form [name=name]", name)
    p.fill("#place-form [name=category]", category)
    p.click("#place-form [type=submit]")
    p.wait_for_function("() => !document.querySelector('#place-form')")
    return [x for x in my_places(p) if x["name"] == name][0]


@test("Q06 a typed category that matches an existing one ignoring case and spaces uses its spelling")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    add_place(p, "Older One", category="Late Night Eats")
    add_place(p, "Older Two", category="Late Night Eats")
    add_place(p, "Odd One", category="late night eats")
    list_mode(p); reload(p)
    before = len(h.errors)
    cases = [("A", "food truck", "Food truck"), ("B", "  FOODTRUCK ", "Food truck"), ("C", "bbq", "BBQ"),
             ("D", "LATE   night eats", "Late Night Eats"), ("E", "latenighteats", "Late Night Eats"),
             ("F", "Brand  New   Thing", "Brand New Thing"), ("G", "", "Other")]
    for name, typed, want in cases:
        got = save_new_place(p, f"Place {name}", typed)["category"]
        check(got == want, f"typed {typed!r}: saved {got!r}, wanted {want!r}")
    # The category filter now lists one "Late Night Eats", not several spellings.
    cats = p.eval_on_selector_all("#f-category option", "os => os.map(o => o.textContent)")
    check(cats.count("Late Night Eats") == 1 and "LATE   night eats" not in cats, f"category options: {cats}")
    # Renaming the only place with a custom category to a new capitalisation keeps the new one.
    add_place(p, "Solo", category="tiny diner"); reload(p)
    open_place(p, "Solo"); p.click("#edit-place"); p.wait_for_selector("#place-form")
    p.fill("#place-form [name=category]", "Tiny Diner")
    p.click("#place-form [type=submit]")
    p.wait_for_function("() => !document.querySelector('#place-form')")
    got = [x for x in my_places(p) if x["name"] == "Solo"][0]["category"]
    check(got == "Tiny Diner", f"renaming its own category gave {got!r}")
    check(len(h.errors) == before, f"console errors: {h.errors[before:]}")


STATS_LAYOUT = """() => { const ss = [...document.querySelectorAll('#food-stats .stat')];
    return { n: ss.length, rows: new Set(ss.map(s => Math.round(s.getBoundingClientRect().top))).size,
             spill: ss.filter(s => s.scrollWidth > s.clientWidth + 1).map(s => s.textContent.trim()),
             numPx: parseFloat(getComputedStyle(document.querySelector('#food-stats .stat b')).fontSize) }; }"""


@test("Q07 below 600 px the four food stats sit in one row with smaller numbers")
def _(h: Harness):
    for width, phone in ((390, True), (320, True), (1280, False)):
        p = h.page(viewport={"width": width, "height": 844})
        h.signup(p)
        visits = [{"id": f"v{i}", "date": "2026-12-01", "spent": 4150, "dish": "", "note": "", "rating": 0} for i in range(30)]
        add_place(p, "Big Spender", visits=visits)  # $124500 spent: a long number
        reload(p)
        p.wait_for_selector("#food-stats .stat")
        got = p.evaluate(STATS_LAYOUT)
        check(got["n"] == 4, f"{width}px: {got['n']} stats")
        check(not got["spill"], f"{width}px: text spills out of {got['spill']}")
        if phone:
            check(got["rows"] == 1, f"{width}px: stats take {got['rows']} rows")
            check(got["numPx"] < 20, f"{width}px: numbers are still {got['numPx']}px")
        else:
            check(got["numPx"] > 25, f"desktop numbers shrank to {got['numPx']}px")


@test("Q08 the pencil on a visit refills the form and saves over that visit")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    add_place(p, "Edit Eatery", status="visited", rating=3, visits=[
        {"id": "e1", "date": "2026-12-01", "spent": 10, "dish": "Brisket", "note": "good", "rating": 3},
        {"id": "e2", "date": "2026-12-03", "spent": 0, "dish": "Ribs", "note": "", "rating": 0}])
    list_mode(p); reload(p)
    posts = len(my_activity(p, "visit"))
    before = len(h.errors)
    open_place(p, "Edit Eatery")
    p.click("[data-edit-visit=e1]")
    check(p.input_value("#visit-form [name=date]") == "2026-12-01", "date not filled in")
    check(p.input_value("#visit-form [name=spent]") == "10", "spent not filled in")
    check(p.input_value("#visit-form [name=dish]") == "Brisket", "dish not filled in")
    check(p.input_value("#visit-form [name=note]") == "good", "note not filled in")
    check(p.locator("#visit-rating .on").count() == 3, "rating not filled in")
    check(p.inner_text("#visit-submit").strip() == "Save visit", f"button says {p.inner_text('#visit-submit')!r}")  # D3: was "💾 Save visit"; the 💾 is a drawn icon now
    check(p.evaluate("document.activeElement.name") == "dish", "the dish field isn't focused")
    p.fill("#visit-form [name=dish]", "Brisket and sausage")
    p.fill("#visit-form [name=spent]", "18.5")
    p.click("#visit-rating [data-v='5']")
    p.click("#visit-submit")
    p.wait_for_selector(".toast:has-text('Visit updated')")
    p.wait_for_selector("#visit-form")
    vs = {v["id"]: v for x in my_places(p) if x["name"] == "Edit Eatery" for v in x["visits"]}
    check(sorted(vs) == ["e1", "e2"], f"visits after edit: {sorted(vs)}")
    check(vs["e1"]["dish"] == "Brisket and sausage" and vs["e1"]["spent"] == 18.5 and vs["e1"]["rating"] == 5
          and vs["e1"]["date"] == "2026-12-01" and vs["e1"]["note"] == "good", f"edited visit: {vs['e1']}")
    check(vs["e2"]["dish"] == "Ribs", f"other visit changed: {vs['e2']}")
    check(len(my_activity(p, "visit")) == posts, "editing a visit posted to the feed")
    check(modals(p) == 1, f"{modals(p)} popups open")
    # The reopened form is back to logging a new visit.
    check(p.inner_text("#visit-submit").strip() == "Log visit", "form still in edit mode after saving")  # D3: was "＋ Log visit" (＋ is a drawn icon now)
    check(p.input_value("#visit-form [name=dish]") == "", "form not cleared after saving")
    check(len(h.errors) == before, f"console errors: {h.errors[before:]}")


@test("Q08 Cancel edit goes back to logging a new visit")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    add_place(p, "Cancel Cafe", status="visited", visits=[
        {"id": "c1", "date": "2026-12-01", "spent": 7, "dish": "Latte", "note": "", "rating": 4}])
    list_mode(p); reload(p)
    open_place(p, "Cancel Cafe")
    p.click("[data-edit-visit=c1]")
    p.click("#visit-cancel-edit")
    check(p.inner_text("#visit-submit").strip() == "Log visit", "still in edit mode")  # D3: was "＋ Log visit" (＋ is a drawn icon now)
    check(p.input_value("#visit-form [name=dish]") == "" and p.locator("#visit-rating .on").count() == 0, "form not cleared")
    check(not p.is_visible("#visit-cancel-edit"), "Cancel edit still showing")
    p.fill("#visit-form [name=dish]", "Mocha")
    p.click("#visit-submit")
    p.wait_for_function("() => document.querySelectorAll('#visits .visit').length === 2")
    vs = [v for x in my_places(p) if x["name"] == "Cancel Cafe" for v in x["visits"]]
    check(sorted(v["dish"] for v in vs) == ["Latte", "Mocha"], f"visits: {vs}")


def confirm_open(p: Page) -> bool:
    return p.locator(".modal-back:has-text('Discard changes?')").count() == 1


@test("Q09 a changed place form asks before Escape, backdrop or close discards it")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    list_mode(p); reload(p)
    before = len(h.errors)
    open_add_place(p)
    p.fill("#place-form [name=name]", "Half Typed Hut")
    # Escape asks; Escape again closes only the question (B09) and keeps the typing.
    p.keyboard.press("Escape")
    p.wait_for_selector(".modal-back:has-text('Discard changes?')")
    check(modals(p) == 2, f"{modals(p)} popups after Escape")
    p.keyboard.press("Escape")
    check(modals(p) == 1 and p.input_value("#place-form [name=name]") == "Half Typed Hut", "Escape on the question lost the form")
    # Close asks; Cancel keeps the form.
    p.click(".modal-back:has(#place-form) .close-x")
    p.wait_for_selector(".modal-back:has-text('Discard changes?')")
    p.click(".modal-back:has-text('Discard changes?') [data-no]")
    check(modals(p) == 1 and p.input_value("#place-form [name=name]") == "Half Typed Hut", "Cancel didn't keep the form")
    # Backdrop asks; Discard closes it and saves nothing.
    p.mouse.click(5, 5)
    p.wait_for_selector(".modal-back:has-text('Discard changes?')")
    p.click(".modal-back:has-text('Discard changes?') [data-yes]")
    p.wait_for_function("() => document.querySelectorAll('.modal-back').length === 0")
    check(not [x for x in my_places(p) if x["name"] == "Half Typed Hut"], "the discarded place was saved")
    # A change that isn't typing (a price button) also counts.
    open_add_place(p)
    p.click("#pe-price button >> nth=1")
    p.keyboard.press("Escape")
    p.wait_for_selector(".modal-back:has-text('Discard changes?')")
    p.click(".modal-back:has-text('Discard changes?') [data-yes]")
    check(len(h.errors) == before, f"console errors: {h.errors[before:]}")


@test("Q09 an unchanged form closes at once, and saving never asks")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    add_place(p, "Untouched Tavern")
    list_mode(p); reload(p)
    open_add_place(p)
    p.keyboard.press("Escape")
    check(modals(p) == 0, "an untouched add form asked before closing")
    open_place(p, "Untouched Tavern"); p.click("#edit-place"); p.wait_for_selector("#place-form")
    p.wait_for_timeout(200)
    p.click(".modal-back:has(#place-form) .close-x")
    check(modals(p) == 0 and not confirm_open(p), "an untouched edit form asked before closing")
    # Typing then changing it back counts as unchanged.
    open_add_place(p)
    p.fill("#place-form [name=name]", "x"); p.fill("#place-form [name=name]", "")
    p.keyboard.press("Escape")
    check(modals(p) == 0, "a form changed back to how it opened still asked")
    # Saving closes without asking.
    open_add_place(p)
    p.fill("#place-form [name=name]", "Saved Spot")
    p.click("#place-form [type=submit]")
    p.wait_for_function("() => document.querySelectorAll('.modal-back').length === 0")
    check(not confirm_open(p), "saving asked to discard")
    # Drop pin here fills the address by itself; that alone isn't a change.
    p.evaluate("localStorage.setItem('tq-food-mode', 'map')"); reload(p)
    p.evaluate("""() => { const real = window.fetch;
        window.fetch = (u, o) => String(u).includes('/reverse') ?
          Promise.resolve(new Response(JSON.stringify({ display_name: '9 Auto Ave, Austin, TX, USA' }))) : real(u, o); }""")
    p.wait_for_selector("#drop-pin"); p.click("#drop-pin")
    p.wait_for_function("() => document.querySelector('#place-form [name=address]')?.value.startsWith('9 Auto Ave')")
    p.keyboard.press("Escape")
    check(modals(p) == 0, "the auto-filled address made the form ask")


@test("Q09 a changed achievement form asks, including icon designer changes")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    go(p, "#/achievements")
    p.click("#a-new"); p.wait_for_selector("#ach-form")
    p.keyboard.press("Escape")
    check(modals(p) == 0, "an untouched achievement form asked")
    p.click("#a-new"); p.wait_for_selector("#ach-form")
    p.click("#ach-form [data-s]:not(.on) >> nth=0")  # change only the badge shape
    p.keyboard.press("Escape")
    p.wait_for_selector(".modal-back:has-text('Discard changes?')")
    p.click(".modal-back:has-text('Discard changes?') [data-no]")
    check(p.locator("#ach-form").count() == 1, "Cancel closed the achievement form")
    p.click(".modal-back:has(#ach-form) [data-cancel]")
    check(modals(p) == 0, "the form's own Cancel button should close without asking")


def discard_question(p: Page):
    return p.locator(".modal-back:has-text('Discard changes?')")


@test("Q09 leaving My Profile with unsaved changes asks first (menu, go, back button)")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    go(p, "#/food"); go(p, "#/me")
    p.wait_for_selector("#me-form")
    before = len(h.errors)
    p.fill("#me-form [name=bio]", "Unsaved bio")
    # Menu link: asks, the page stays, Cancel keeps the typing.
    p.click(".nav-link[data-route=achievements]")
    discard_question(p).wait_for()
    check(p.evaluate("location.hash") == "#/me", f"hash moved to {p.evaluate('location.hash')}")
    discard_question(p).locator("[data-no]").click()
    check(p.input_value("#me-form [name=bio]") == "Unsaved bio", "Cancel lost the typing")
    check(p.locator("#ach-form, #a-list").count() == 0, "the Achievements page was drawn anyway")
    # Back button: asks too; Discard goes where it was heading.
    p.go_back()
    discard_question(p).wait_for()
    check(p.input_value("#me-form [name=bio]") == "Unsaved bio", "going back lost the typing before the answer")
    discard_question(p).locator("[data-yes]").click()
    p.wait_for_function("() => location.hash === '#/food' && !!document.querySelector('#food-body')")
    p.go_forward()  # history is in order: Forward goes back to the profile, which asks nothing now
    p.wait_for_function("() => location.hash === '#/me' && !!document.querySelector('#me-form')")
    check(discard_question(p).count() == 0, "an untouched profile asked")
    # Nothing was saved.
    check((my_profile(p).get("bio") or "") == "", f"bio saved anyway: {my_profile(p).get('bio')!r}")
    # A change that isn't typing (an avatar button) counts too; ctx.go asks as well.
    go(p, "#/me"); p.wait_for_selector("#me-form")
    p.click("[data-av]:not(.on) >> nth=0")
    p.evaluate("tq.go('#/players')")
    discard_question(p).wait_for()
    discard_question(p).locator("[data-yes]").click()
    p.wait_for_function("() => location.hash === '#/players'")
    check(len(h.errors) == before, f"console errors: {h.errors[before:]}")


@test("Q09 My Profile without unsaved changes leaves at once, also right after saving")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    go(p, "#/me"); p.wait_for_selector("#me-form")
    p.click(".nav-link[data-route=food]")
    p.wait_for_function("() => location.hash === '#/food'")
    check(discard_question(p).count() == 0, "an untouched profile asked")
    go(p, "#/me"); p.wait_for_selector("#me-form")
    p.fill("#me-form [name=bio]", "Saved bio")
    p.click("#me-form [type=submit]")
    p.wait_for_selector(".toast:has-text('Passport saved')")
    p.click(".nav-link[data-route=players]")
    p.wait_for_function("() => location.hash === '#/players'")
    check(discard_question(p).count() == 0, "asked after saving")
    check(my_profile(p)["bio"] == "Saved bio", "bio not saved")


@test("Q09 closing the tab with unsaved profile changes gets the browser's Leave site question")
def _(h: Harness):
    seen = []
    for changed in (False, True):
        p = h.page()
        h.signup(p, name=f"Leaver{int(changed)}")
        go(p, "#/me"); p.wait_for_selector("#me-form")
        p.click("#me-form [name=bio]")  # a real click: Chromium only asks after the page was used
        if changed:
            p.keyboard.type("half a thought")
        got = []
        p.on("dialog", lambda d: (got.append(d.type), d.dismiss()))
        p.close(run_before_unload=True)
        try:
            p.wait_for_timeout(500)  # lets the dialog event arrive
        except Exception:
            pass  # with nothing to ask, the page simply closed
        seen.append(got)
    check(seen[0] == [], f"asked with nothing changed: {seen[0]}")
    check(seen[1] == ["beforeunload"], f"no Leave site question with changes: {seen[1]}")


def step_state(p: Page, title: str) -> list[tuple]:
    a = [x for x in my_achievements(p) if x["title"] == title][0]
    return [(s.get("id"), s["text"], s["done"]) for s in a["steps"]]


@test("Q11 rewording a ticked step keeps its tick; a new step with old words doesn't get one")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    go(p, "#/achievements")
    p.click("#a-new"); p.wait_for_selector("#ach-form")
    p.fill("#ach-form [name=title]", "Step Saga")
    p.click("#step-add"); p.keyboard.type("Buy beans")
    p.keyboard.press("Enter"); p.keyboard.type("Grind")       # Enter adds a step, it doesn't save
    check(p.locator("#ach-form").count() == 1, "Enter in a step saved the form")
    p.keyboard.press("Enter"); p.keyboard.type("Brew")
    p.click("#ach-form [type=submit]")
    p.wait_for_selector(".ach-card:has-text('Step Saga')")
    st = step_state(p, "Step Saga")
    check([t for _i, t, _d in st] == ["Buy beans", "Grind", "Brew"], f"steps saved: {st}")
    check(all(i and isinstance(i, str) for i, _t, _d in st) and len({i for i, _t, _d in st}) == 3, f"ids: {st}")
    ids = [i for i, _t, _d in st]
    # Tick "Grind" by its box.
    p.check(f".ach-card:has-text('Step Saga') [data-sid='{ids[1]}']")
    p.wait_for_function("() => Object.values(tq.store.db.achievements).some(a => a.title === 'Step Saga' && a.steps[1].done)")
    # Edit: reword Grind, remove "Buy beans", add a new step called "Grind".
    p.click(".ach-card:has-text('Step Saga') [data-edit]"); p.wait_for_selector("#ach-form")
    p.fill(f".step-row[data-sid='{ids[1]}'] input", "Grind finely")
    p.click(f".step-row[data-sid='{ids[0]}'] [data-step-del]")
    p.click("#step-add"); p.keyboard.type("Grind")
    p.click("#ach-form [type=submit]")
    p.wait_for_function("() => !document.querySelector('#ach-form')")
    st = step_state(p, "Step Saga")
    got = {t: (i, d) for i, t, d in st}
    check(sorted(got) == ["Brew", "Grind", "Grind finely"], f"steps after edit: {st}")
    check(got["Grind finely"] == (ids[1], True), f"the reworded step lost its id or tick: {got['Grind finely']}")
    check(got["Grind"][1] is False and got["Grind"][0] not in ids, f"the new 'Grind' step took the old tick or id: {got['Grind']}")
    check(got["Brew"] == (ids[2], False), f"Brew changed: {got['Brew']}")


@test("Q11 old steps without ids are read, ticked and edited correctly")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    # Old shapes: plain strings, and objects with text/done but no id.
    add_achievement(p, "Old Strings", steps=["alpha", "beta"])
    add_achievement(p, "Old Objects", steps=[{"text": "same", "done": True}, {"text": "same", "done": False}])
    reload(p); go(p, "#/achievements")
    p.wait_for_selector(".ach-card:has-text('Old Objects')")
    before = len(h.errors)
    boxes = p.locator(".ach-card:has-text('Old Objects') [data-step]")
    check(boxes.count() == 2 and boxes.nth(0).is_checked() and not boxes.nth(1).is_checked(), "old object steps shown wrong")
    # Two steps with the same text: ticking the second must tick that one only (by id, not text).
    boxes.nth(1).click()  # the last box unlocks it, which redraws the card: click, then wait on the data
    p.wait_for_function("() => Object.values(tq.store.db.achievements).find(a => a.title === 'Old Objects')?.done === true")
    # Plain strings show as steps and can be ticked one at a time.
    sb = p.locator(".ach-card:has-text('Old Strings') [data-step]")
    check(sb.count() == 2, f"{sb.count()} string steps shown")
    sb.nth(0).click()
    p.wait_for_function("() => Object.values(tq.store.db.achievements).find(a => a.title === 'Old Strings').steps[0].done === true")
    st = step_state(p, "Old Strings")
    check(st == [("s0", "alpha", True), ("s1", "beta", False)], f"migrated steps saved as {st}")
    # Editing an old achievement keeps the tick on the right step.
    p.click(".ach-card:has-text('Old Strings') [data-edit]"); p.wait_for_selector("#ach-form")
    p.fill(".step-row[data-sid='s0'] input", "alpha two")
    p.click("#ach-form [type=submit]")
    p.wait_for_function("() => !document.querySelector('#ach-form')")
    check(step_state(p, "Old Strings") == [("s0", "alpha two", True), ("s1", "beta", False)], f"after edit: {step_state(p, 'Old Strings')}")
    check(len(h.errors) == before, f"console errors: {h.errors[before:]}")


def ach(p: Page, title: str) -> dict:
    return [x for x in my_achievements(p) if x["title"] == title][0]


def unlock_posts(p: Page, title: str) -> int:
    return len([a for a in my_activity(p, "achievement") if title in a["text"]])


def new_tracked(p: Page, title: str, by: str, value: str, goal: int) -> None:
    go(p, "#/achievements")
    p.click("#a-new"); p.wait_for_selector("#ach-form")
    p.fill("#ach-form [name=title]", title)
    p.check("#ach-form [name=trackOn]")
    p.select_option("#ach-form [name=trackBy]", by)
    p.fill("#ach-form [name=trackValue]", value)
    p.fill("#ach-form [name=trackGoal]", str(goal))
    p.click("#ach-form [type=submit]")
    p.wait_for_function("() => !document.querySelector('#ach-form')")


@test("Q10 a tracked achievement counts Been there / Regular places and unlocks when a place reaches the goal")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    add_place(p, "Patio One", status="visited", tags=["patio"])
    add_place(p, "Patio Two", status="regular", tags=["Patio"])      # tag case doesn't matter
    add_place(p, "Patio Wish", status="wishlist", tags=["patio"])    # wishlist doesn't count
    add_place(p, "Patio Nope", status="nope", tags=["patio"])        # never again doesn't count
    add_place(p, "No Tag", status="visited", tags=["indoor"])
    reload(p)
    before = len(h.errors)
    new_tracked(p, "Patio Season", "tag", "patio", 3)
    p.wait_for_selector(".ach-card:has-text('Patio Season') .track-line")
    line = p.inner_text(".ach-card:has-text('Patio Season') .track-line")
    check("2 / 3" in line and "#patio" in line, f"progress line: {line!r}")
    check(p.locator(".ach-card:has-text('Patio Season') .check").is_disabled(), "✓ can still be clicked on a tracked achievement")
    check(p.locator(".ach-card:has-text('Patio Season') .steps").count() == 0, "steps shown on a tracked achievement")
    check(not ach(p, "Patio Season")["done"], "unlocked before the goal")
    # Log a visit to the wishlist place: it becomes Been there, the third one.
    list_mode(p); go(p, "#/food")
    open_place(p, "Patio Wish")
    p.fill("#visit-form [name=dish]", "Spritz")
    p.click("#visit-form [type=submit]")
    p.wait_for_selector(".unlock")  # the normal celebration, on the food page
    p.wait_for_function("() => Object.values(tq.store.db.achievements).find(a => a.title === 'Patio Season')?.done === true")
    p.wait_for_timeout(300)
    check(unlock_posts(p, "Patio Season") == 1, f"{unlock_posts(p, 'Patio Season')} unlock posts")
    # Opening Achievements again doesn't unlock or post a second time.
    p.keyboard.press("Escape")
    go(p, "#/achievements"); p.wait_for_timeout(500)
    check(unlock_posts(p, "Patio Season") == 1, "a second unlock post after reopening")
    check(len(h.errors) == before, f"console errors: {h.errors[before:]}")


@test("Q10 by category, ignoring case; editing a place or saving the achievement can reach the goal")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    add_place(p, "Taco A", status="visited", category="Tacos")
    add_place(p, "Taco B", status="wishlist", category="Tacos")
    reload(p)
    # Goal already met when saved: it unlocks right away.
    new_tracked(p, "First Taco", "category", "tacos", 1)
    p.wait_for_function("() => Object.values(tq.store.db.achievements).find(a => a.title === 'First Taco')?.done === true")
    check(unlock_posts(p, "First Taco") == 1, "no unlock post for a goal met on save")
    # Goal 2: reached by editing Taco B's status to Regular spot in the place form.
    new_tracked(p, "Taco Pair", "category", "TACOS", 2)
    check(not ach(p, "Taco Pair")["done"], "Taco Pair unlocked too early")
    list_mode(p); go(p, "#/food")
    open_place(p, "Taco B"); p.click("#edit-place"); p.wait_for_selector("#place-form")
    p.select_option("#place-form [name=status]", "regular")
    p.click("#place-form [type=submit]")
    p.wait_for_function("() => Object.values(tq.store.db.achievements).find(a => a.title === 'Taco Pair')?.done === true")
    t = ach(p, "Taco Pair")["track"]
    check(t == {"by": "category", "value": "TACOS", "goal": 2}, f"saved rule: {t}")


@test("Q10 opening Achievements unlocks a goal reached elsewhere; the editor checks its fields")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    add_place(p, "Elsewhere", status="visited", tags=["brunch"])
    add_achievement(p, "Brunch Fan", track={"by": "tag", "value": "brunch", "goal": 1})
    add_achievement(p, "Untracked", steps=[{"id": "x", "text": "a step", "done": False}])
    reload(p)
    go(p, "#/achievements")
    p.wait_for_function("() => Object.values(tq.store.db.achievements).find(a => a.title === 'Brunch Fan')?.done === true")
    check(not ach(p, "Untracked")["done"], "an untracked achievement unlocked")
    # Editor: tracking on hides steps; an empty tag/category isn't saved; off brings steps back.
    p.click("#a-new"); p.wait_for_selector("#ach-form")
    p.fill("#ach-form [name=title]", "Half Set Up")
    check(p.is_visible("#steps-field") and not p.is_visible("#track-fields"), "wrong fields shown at first")
    p.check("#ach-form [name=trackOn]")
    check(not p.is_visible("#steps-field") and p.is_visible("#track-fields"), "tracking on didn't swap the fields")
    opts = p.eval_on_selector_all("#track-list option", "os => os.map(o => o.value)")
    check(opts == ["brunch"], f"tag suggestions: {opts}")
    p.click("#ach-form [type=submit]")
    p.wait_for_selector(".toast:has-text('Pick a tag or category')")
    check(not [a for a in my_achievements(p) if a["title"] == "Half Set Up"], "saved without a tag or category")
    p.uncheck("#ach-form [name=trackOn]")
    check(p.is_visible("#steps-field"), "steps didn't come back")
    p.click("#ach-form [type=submit]")
    p.wait_for_function("() => !document.querySelector('#ach-form')")
    check(ach(p, "Half Set Up").get("track") is None, f"untracked saved with a rule: {ach(p, 'Half Set Up').get('track')}")


def active_tab(p: Page) -> str:
    return p.get_attribute("[data-tab].active", "data-tab")


@test("Q12 the achievement tab and sort survive a reload and leaving the page")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    now = p.evaluate("Date.now()")
    for title, mins in (("Bravo", 30), ("Charlie", 20), ("Alpha", 10)):
        add_achievement(p, title, done=True, doneAt=now - mins * 60000, firstUnlockedAt=now - mins * 60000)
    reload(p); go(p, "#/achievements")
    check(active_tab(p) == "active", f"first visit tab: {active_tab(p)}")
    p.click("[data-tab=done]")
    p.select_option("#a-sort", "title")
    reload(p); go(p, "#/achievements")
    check(active_tab(p) == "done", f"tab after reload: {active_tab(p)}")
    check(p.input_value("#a-sort") == "title", f"sort after reload: {p.input_value('#a-sort')}")
    check(ach_titles(p) == ["Alpha", "Bravo", "Charlie"], f"cards after reload: {ach_titles(p)}")
    go(p, "#/food"); go(p, "#/achievements")
    check(active_tab(p) == "done" and p.input_value("#a-sort") == "title", "lost after leaving the page")


@test("Q12 with no saved sort B20's default still applies; junk saved values are ignored")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    p.evaluate("localStorage.setItem('tq-ach-tab', 'done')"); reload(p); go(p, "#/achievements")
    check(active_tab(p) == "done" and p.input_value("#a-sort") == "unlocked", "saved Unlocked tab without a sort should use Unlocked date")
    p.evaluate("localStorage.setItem('tq-ach-tab', 'constructor'); localStorage.setItem('tq-ach-sort', 'toString')")
    reload(p); go(p, "#/achievements")
    check(active_tab(p) == "active" and p.input_value("#a-sort") == "created", f"junk values used: {active_tab(p)}, {p.input_value('#a-sort')}")


def day(p: Page, offset: int) -> str:
    return p.evaluate("d => { const x = new Date(); x.setDate(x.getDate() + d); return x.toLocaleDateString('en-CA'); }", offset)


@test("Q13 Due soon tab lists what's due within 3 days (and overdue); the menu badge counts them")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    for title, off in (("Overdue", -1), ("Today", 0), ("In three", 3), ("In four", 4)):
        add_achievement(p, title, dueDate=day(p, off))
    add_achievement(p, "No date")
    add_achievement(p, "Done today", dueDate=day(p, 0), done=True, doneAt=p.evaluate("Date.now()"), firstUnlockedAt=p.evaluate("Date.now()"))
    reload(p)  # lands on the Food page: the badge is filled at login, before Achievements is opened
    p.wait_for_function("() => document.querySelector('#due-badge') && !document.querySelector('#due-badge').hidden")
    check(p.inner_text("#due-badge") == "3", f"badge says {p.inner_text('#due-badge')!r}")
    before = len(h.errors)
    go(p, "#/achievements")
    p.click("[data-tab=soon]")
    check(ach_titles(p) == ["Overdue", "Today", "In three"], f"Due soon lists {ach_titles(p)}")
    check(p.input_value("#a-sort") == "due", f"Due soon sort: {p.input_value('#a-sort')}")
    # Completing one updates the list and the badge.
    p.click(".ach-card:has-text('Today') [data-check]")
    p.wait_for_function("() => document.querySelector('#due-badge').textContent === '2'")
    p.wait_for_function("() => document.querySelectorAll('#a-list .ach-card').length === 2")
    # Giving the far one a near date adds it.
    p.click("[data-tab=all]")
    p.click(".ach-card:has-text('In four') [data-edit]"); p.wait_for_selector("#ach-form")
    p.fill("#ach-form [name=dueDate]", day(p, 1))
    p.click("#ach-form [type=submit]")
    p.wait_for_function("() => document.querySelector('#due-badge').textContent === '3'")
    # Logging out hides it.
    p.evaluate("tq.store.signOut()")
    p.wait_for_selector("#auth-screen:not([hidden])")
    check(p.locator("#due-badge").is_hidden(), "badge still showing after logout")
    check(len(h.errors) == before, f"console errors: {h.errors[before:]}")


@test("Q13 no badge with nothing due; the Due soon tab says so and is remembered (Q12)")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    add_achievement(p, "Far off", dueDate=day(p, 30))
    reload(p)
    p.wait_for_timeout(300)
    check(p.locator("#due-badge").is_hidden(), "badge shown with nothing due")
    go(p, "#/achievements"); p.click("[data-tab=soon]")
    check("Nothing landing in the next 3 days" in p.inner_text("#a-list"), f"empty text: {p.inner_text('#a-list')!r}")
    reload(p); go(p, "#/achievements")
    check(p.get_attribute("[data-tab].active", "data-tab") == "soon", "Due soon tab not remembered")


@test("Q13 the badge shows on the collapsed desktop menu and in the open one")
def _(h: Harness):
    p = h.page()  # 1280 px wide: the menu docks as a rail
    h.signup(p)
    add_achievement(p, "Soon", dueDate=day(p, 1))
    for menu in ("0", "1"):
        p.evaluate("m => localStorage.setItem('tq-menu', m)", menu)
        reload(p)
        p.wait_for_function("() => !document.querySelector('#due-badge').hidden")
        box = p.locator("#due-badge").bounding_box()
        check(box is not None and box["width"] > 0, f"badge not visible with tq-menu={menu}")
        check(p.inner_text("#due-badge") == "1", f"badge text {p.inner_text('#due-badge')!r}")


def auth_msgs(p: Page) -> tuple:
    err = p.inner_text("#auth-error") if p.is_visible("#auth-error") else ""
    info = p.inner_text("#auth-info") if p.is_visible("#auth-info") else ""
    return err, info


@test("Q14 Forgot password? is on the login form only; it needs an email; demo mode says it's online-only")
def _(h: Harness):
    p = h.page()
    h.open(p)
    p.wait_for_selector("#auth-screen:not([hidden])")
    check(p.is_visible("#forgot-pw"), "no Forgot password? link on the login form")
    p.click("[data-auth-tab=signup]")
    check(not p.is_visible("#forgot-pw"), "Forgot password? showing on Sign up")
    p.click("[data-auth-tab=login]")
    p.click("#forgot-pw")
    err, info = auth_msgs(p)
    check("Type your email above first" in err and not info, f"empty email: {err!r} / {info!r}")
    check(p.evaluate("document.activeElement?.name") == "email", "focus didn't move to the email box")
    p.fill("#auth-form [name=email]", "not-an-email")
    p.click("#forgot-pw")
    check("Type your email above first" in auth_msgs(p)[0], "an invalid email was accepted")
    p.fill("#auth-form [name=email]", "dan@example.test")
    p.click("#forgot-pw")
    err, info = auth_msgs(p)
    check("only works in online mode" in info and not err, f"demo note: {err!r} / {info!r}")
    # Switching tabs clears the note.
    p.click("[data-auth-tab=signup]")
    check(auth_msgs(p) == ("", ""), "note left showing after switching tabs")
    check(not h.errors, f"console errors: {h.errors}")


@test("Q14 online mode sends the reset to the typed email and explains the result or the error")
def _(h: Harness):
    p = h.page()
    h.open(p)
    p.wait_for_selector("#auth-screen:not([hidden])")
    # Stand in for Firebase (the harness is offline): pretend to be online, record the call.
    p.evaluate("""() => {
        window.__sent = [];
        tq.store.mode = "firebase";
        tq.store.resetPassword = async (email) => {
            await new Promise(r => setTimeout(r, 150));
            if (window.__fail) { const e = new Error("Firebase: Error (" + window.__fail + ")."); e.code = window.__fail; throw e; }
            window.__sent.push(email);
        };
    }""")
    p.fill("#auth-form [name=email]", "  dan@example.test ")
    p.click("#forgot-pw")
    check(p.evaluate("document.querySelector('#forgot-pw').disabled"), "link not busy while sending")
    p.wait_for_selector("#auth-info:not(:empty)")
    check(p.evaluate("window.__sent") == ["dan@example.test"], f"sent to {p.evaluate('window.__sent')}")
    check("reset link is on its way" in auth_msgs(p)[1] and "dan@example.test" in auth_msgs(p)[1], f"success text: {auth_msgs(p)}")
    # No account: the same message (no hint whether the account exists).
    p.evaluate("window.__fail = 'auth/user-not-found'")
    p.click("#forgot-pw"); p.wait_for_timeout(300)
    check("reset link is on its way" in auth_msgs(p)[1] and not auth_msgs(p)[0], f"user-not-found: {auth_msgs(p)}")
    p.evaluate("window.__fail = 'auth/too-many-requests'")
    p.click("#forgot-pw"); p.wait_for_timeout(300)
    check(auth_msgs(p) == ("Too many tries. Wait a few minutes, then try again.", ""), f"too-many-requests: {auth_msgs(p)}")
    # A normal login attempt clears the reset note.
    p.evaluate("window.__fail = null; tq.store.mode = 'local'")
    p.click("#forgot-pw")
    p.fill("#auth-form [name=password]", "whatever1")
    p.click("#auth-submit"); p.wait_for_selector("#auth-error:not(:empty)")
    check(not p.is_visible("#auth-info"), "reset note still showing next to a login error")


@test("UX2 a failed login is announced, and the Food search has a name")
def _(h: Harness):
    p = h.page()
    h.open(p)
    p.wait_for_selector("#auth-screen:not([hidden])")
    attrs = "s => { const e = document.querySelector(s); return e && [e.getAttribute('role'), e.hasAttribute('hidden'), e.textContent]; }"
    before = p.evaluate(f"({attrs})('#auth-error')")
    check(before == ["alert", False, ""], f"error box before attempt: {before}")
    # empty boxes stay rendered (in the accessibility tree) but take no space
    sizes = p.evaluate("['#auth-error', '#auth-info'].map(s => { const e = document.querySelector(s), c = getComputedStyle(e); return [c.display, e.getBoundingClientRect().height, c.marginTop, c.marginBottom]; })")
    for sel, (disp, hgt, mt, mb) in zip(("#auth-error", "#auth-info"), sizes):
        check(disp != "none" and hgt == 0 and mt == "0px" and mb == "0px", f"{sel} empty box: display={disp} height={hgt} margins={mt}/{mb}")
    p.fill("#auth-form [name=email]", "nobody-ux2@example.test")
    p.fill("#auth-form [name=password]", "whatever1")
    p.click("#auth-submit"); p.wait_for_selector("#auth-error:not(:empty)")
    role, hidden, text = p.evaluate(f"({attrs})('#auth-error')")
    check(role == "alert" and not hidden and text.strip(), f"error box after attempt: {role} {hidden} {text!r}")
    role, hidden, _t = p.evaluate(f"({attrs})('#auth-info')")
    check(role == "status" and not hidden, f"info box: {role} {hidden}")
    h.signup(p)
    p.evaluate("location.hash = '#/food'"); p.wait_for_selector("#f-q")
    check(p.get_by_role("searchbox", name="Search destinations").count() == 1, "Food search has no accessible name")
    check(not h.errors, f"console errors: {h.errors}")


_PHOTO_DIR: Path | None = None


def photo_files() -> dict:
    """P01 test pictures, made once: a small PNG, a big phone-sized JPEG (10 MB+), and a
    file that isn't a picture."""
    global _PHOTO_DIR
    if _PHOTO_DIR is None:
        import os
        from PIL import Image
        _PHOTO_DIR = Path(tempfile.mkdtemp(prefix="tq-photos-"))
        Image.new("RGB", (800, 600), (255, 120, 60)).save(_PHOTO_DIR / "small.png")
        w, h = 4032, 3024
        Image.frombytes("RGB", (w, h), os.urandom(w * h * 3)).save(_PHOTO_DIR / "big.jpg", quality=100)
        for i in range(4):
            Image.new("RGB", (640, 480), (40 * i, 160, 90)).save(_PHOTO_DIR / f"p{i}.png")
        (_PHOTO_DIR / "notes.txt").write_text("not a picture")
    d = _PHOTO_DIR
    return {k: str(d / f) for k, f in (("small", "small.png"), ("big", "big.jpg"), ("txt", "notes.txt"),
                                        ("p0", "p0.png"), ("p1", "p1.png"), ("p2", "p2.png"), ("p3", "p3.png"))}


def photos_db(p: Page) -> list:
    return p.evaluate("""() => Object.values(tq.store.db.photos || {}).map(ph => ({ ...ph,
        dataLen: (tq.store.db.photoData[ph.id]?.data || '').length,
        dataHead: (tq.store.db.photoData[ph.id]?.data || '').slice(0, 23) }))""")


def form_thumbs(p: Page) -> int:
    return p.locator("#visit-photos .photo-thumb").count()


def pick(p: Page, *files: str, expect: int) -> None:
    p.set_input_files("#photo-input", list(files))
    p.wait_for_function("n => document.querySelectorAll('#visit-photos .photo-thumb').length === n && !document.querySelector('#photo-add').disabled || n >= 3", arg=expect)
    p.wait_for_function("n => document.querySelectorAll('#visit-photos .photo-thumb').length === n", arg=expect)


@test("P01 a visit's photos are shrunk, saved, shown and opened full size (even a 10 MB phone photo)")
def _(h: Harness):
    f = photo_files()
    check(Path(f["big"]).stat().st_size > 10_000_000, f"test photo is only {Path(f['big']).stat().st_size} bytes")
    p = h.page()
    h.signup(p)
    add_place(p, "Photo Spot", status="visited")
    list_mode(p); reload(p); go(p, "#/food")
    before = len(h.errors)
    open_place(p, "Photo Spot")
    pick(p, f["small"], expect=1)
    pick(p, f["big"], expect=2)
    # ✕ removes one before saving; a file that isn't a picture is refused with a toast
    p.click("#visit-photos .photo-thumb >> nth=0 >> .photo-del")
    check(form_thumbs(p) == 1, "✕ didn't remove the photo")
    p.set_input_files("#photo-input", [f["txt"]])
    p.wait_for_selector(".toast:has-text(\"Couldn't read that photo\")")
    pick(p, f["small"], expect=2)
    p.fill("#visit-form [name=dish]", "Tacos")
    p.click("#visit-submit")
    p.wait_for_function("() => Object.keys(tq.store.db.photos || {}).length === 2")
    place = [x for x in my_places(p) if x["name"] == "Photo Spot"][0]
    vid = place["visits"][0]["id"]
    phs = photos_db(p)
    for ph in phs:
        check(ph["visitId"] == vid and ph["placeId"] == place["id"] and ph["uid"] == place["uid"], f"photo linked wrong: {ph}")
        check(ph["dataHead"] == "data:image/jpeg;base64,", f"full photo not a JPEG: {ph['dataHead']}")
        check(0 < ph["dataLen"] <= 700_000, f"full photo is {ph['dataLen']} characters")
        check(ph["thumb"].startswith("data:image/jpeg;base64,") and len(ph["thumb"]) <= 60_000, f"thumbnail is {len(ph['thumb'])} characters")
        check(max(ph["w"], ph["h"]) <= 1280, f"full photo is {ph['w']}x{ph['h']}")
        check(set(ph) - {"dataLen", "dataHead"} == {"id", "uid", "placeId", "visitId", "thumb", "w", "h", "createdAt"}, f"photo fields: {sorted(ph)}")
    raw = p.evaluate("({ photos: tq.store.db.photos, photoData: tq.store.db.photoData })")
    bad = rule_violations({"profiles": {}, "places": {}, "achievements": {}, "activity": {}, **raw})
    check(not bad, f"photos the rules would refuse: {bad}")
    big = max(phs, key=lambda x: x["w"])
    check((big["w"], big["h"]) == (1280, 960), f"big photo kept its shape? {big['w']}x{big['h']}")
    # After a reload: the visit shows both thumbnails, and one opens full size.
    reload(p); go(p, "#/food"); open_place(p, "Photo Spot")
    p.wait_for_function("() => document.querySelectorAll('#visits .visit-photos .photo-thumb').length === 2")
    check(form_thumbs(p) == 0, "the new-visit form shows old photos")
    p.click("#visits .photo-open >> nth=0")
    p.wait_for_selector(".photo-full img")
    src = p.get_attribute(".photo-full img", "src")
    first = p.evaluate("id => tq.store.db.photoData[id].data", p.get_attribute("#visits .photo-open >> nth=0", "data-photo"))
    check(src == first, "full-size view didn't show the full photo")
    p.keyboard.press("Escape")
    check(modals(p) == 1, f"{modals(p)} popups after Escape on the photo")
    check(len(h.errors) == before, f"console errors: {h.errors[before:]}")


@test("P01 at most 3 photos a visit; editing a visit adds and removes photos")
def _(h: Harness):
    f = photo_files()
    p = h.page()
    h.signup(p)
    add_place(p, "Three Max", status="visited")
    list_mode(p); reload(p); go(p, "#/food"); open_place(p, "Three Max")
    p.set_input_files("#photo-input", [f["p0"], f["p1"], f["p2"], f["p3"]])
    p.wait_for_selector(".toast:has-text('Up to 3 photos per visit')")
    p.wait_for_function("() => document.querySelectorAll('#visit-photos .photo-thumb').length === 3")
    check(p.locator("#photo-add").is_disabled(), "Add photo still enabled at 3")
    p.click("#visit-submit")
    p.wait_for_function("() => Object.keys(tq.store.db.photos || {}).length === 3")
    # Edit: the visit's 3 photos are in the form; remove one, add one, save.
    p.wait_for_selector("#visits [data-edit-visit]")
    p.wait_for_function("() => document.querySelectorAll('#visits .photo-thumb').length === 3")
    p.click("#visits [data-edit-visit]")
    check(form_thumbs(p) == 3, f"edit form shows {form_thumbs(p)} photos")
    old = sorted(x["id"] for x in photos_db(p))
    gone = p.get_attribute("#visit-photos .photo-del >> nth=0", "data-photo-del")
    p.click("#visit-photos .photo-del >> nth=0")
    pick(p, f["small"], expect=3)
    p.click("#visit-submit")
    p.wait_for_selector(".toast:has-text('Visit updated')")
    now = photos_db(p)
    ids = sorted(x["id"] for x in now)
    check(len(now) == 3 and gone not in ids and len(set(ids) & set(old)) == 2, f"after edit: {ids} (removed {gone})")
    check(p.evaluate("id => !(id in tq.store.db.photoData)", gone), "removed photo's full-size copy left behind")
    # Cancel edit drops unsaved picks.
    p.click("#visits [data-edit-visit]")
    p.click("#visit-photos .photo-del >> nth=0")
    p.click("#visit-cancel-edit")
    check(form_thumbs(p) == 0, "Cancel edit left photos in the form")
    check(len(photos_db(p)) == 3, "Cancel edit deleted a photo")


@test("P01 deleting a visit deletes its photos and Undo restores them; deleting a place deletes all")
def _(h: Harness):
    f = photo_files()
    p = h.page()
    h.signup(p)
    add_place(p, "Undo Spot", status="visited")
    list_mode(p); reload(p); go(p, "#/food"); open_place(p, "Undo Spot")
    pick(p, f["p0"], f["p1"], expect=2)
    p.click("#visit-submit")
    p.wait_for_function("() => Object.keys(tq.store.db.photos || {}).length === 2")
    p.fill("#visit-form [name=dish]", "Second visit, no photos")
    p.click("#visit-submit")
    p.wait_for_function("() => document.querySelectorAll('#visits .visit').length === 2")
    before = {x["id"]: x["dataLen"] for x in photos_db(p)}
    p.wait_for_function("() => document.querySelectorAll('#visits .photo-thumb').length === 2")
    p.click("#visits .visit:has(.photo-thumb) [data-del-visit]")
    p.wait_for_selector(".toast-action")
    check(photos_db(p) == [] and p.evaluate("Object.keys(tq.store.db.photoData).length") == 0, "photos left after deleting the visit")
    p.click(".toast-action")
    p.wait_for_selector(".toast:has-text('Visit restored')")
    after = {x["id"]: x["dataLen"] for x in photos_db(p)}
    check(after == before, f"Undo restored {after}, expected {before}")
    p.wait_for_function("() => document.querySelectorAll('#visits .photo-thumb').length === 2")
    p.click("#del-place"); p.click("[data-yes]")
    p.wait_for_function("() => Object.keys(tq.store.db.photos || {}).length === 0 && Object.keys(tq.store.db.photoData || {}).length === 0")


@test("P01 friends see the photos on your page; a full demo store says so and keeps the visit")
def _(h: Harness):
    f = photo_files()
    p = h.page()
    h.signup(p, name="Shooter")
    me = p.evaluate("tq.user.uid")
    add_place(p, "Shared Spot", status="visited")
    list_mode(p); reload(p); go(p, "#/food"); open_place(p, "Shared Spot")
    pick(p, f["p0"], expect=1)
    p.click("#visit-submit")
    p.wait_for_function("() => Object.keys(tq.store.db.photos || {}).length === 1")
    p.keyboard.press("Escape")
    p.evaluate("tq.store.signOut()"); p.wait_for_selector("#auth-screen:not([hidden])")
    h.signup(p, name="Friend")
    go(p, f"#/player/{me}")
    p.wait_for_selector(".place-card .visit-photos .photo-thumb")
    p.click(".place-card .photo-open")
    p.wait_for_selector(".photo-full img")
    check(p.get_attribute(".photo-full img", "src").startswith("data:image/jpeg;base64,"), "friend can't open the photo")
    p.keyboard.press("Escape")
    # Demo storage full: the visit saves, the photo doesn't, and the toast explains.
    add_place(p, "Full Spot", status="visited")
    list_mode(p); reload(p); go(p, "#/food"); open_place(p, "Full Spot")
    pick(p, f["p1"], expect=1)
    # Stand-in for a full browser store: refuse any save that adds pictures to the database.
    p.evaluate("""() => { const real = Storage.prototype.setItem;
        const pics = (v) => String(v).split('data:image').length;
        const now = pics(localStorage.getItem('tq-db-v1'));
        Storage.prototype.setItem = function (k, v) {
            if (k === 'tq-db-v1' && pics(v) > now) throw new DOMException('full', 'QuotaExceededError');
            return real.call(this, k, v); }; }""")
    p.fill("#visit-form [name=dish]", "Kept anyway")
    p.click("#visit-submit")
    p.wait_for_selector(".toast:has-text('storage in this browser is full')")
    place = [x for x in my_places(p) if x["name"] == "Full Spot"][0]
    check(len(place["visits"]) == 1 and place["visits"][0]["dish"] == "Kept anyway", "visit lost when the photo didn't fit")
    check(len([x for x in photos_db(p) if x["placeId"] == place["id"]]) == 0, "a photo was half-saved")


def tiny_jpeg(p: Page) -> str:
    return p.evaluate("""() => { const c = document.createElement('canvas'); c.width = c.height = 40;
        const g = c.getContext('2d'); g.fillStyle = '#c44'; g.fillRect(0, 0, 40, 40); return c.toDataURL('image/jpeg', 0.8); }""")


def friend_setup(h: Harness, p: Page) -> str:
    """Signs up "Alex" with places (one with 4 visits and a photo), then signs up "Bea", who
    looks at Alex. Returns Alex's uid."""
    h.signup(p, name="Alex")
    alex = p.evaluate("tq.user.uid")
    visits = [{"id": f"v{i}", "date": f"2026-0{i}-10", "dish": f"Dish {i}", "note": "", "spent": 10, "rating": 4} for i in range(1, 5)]
    big = add_place(p, "Taco Palace", status="regular", category="Tacos", rating=5, favorite=True, notes="Get the al pastor",
                    tags=["late night"], address="5 Taco Ln", website="https://taco.example", visits=visits)
    add_place(p, "Sushi Bar", status="visited", category="Sushi", rating=3, address="9 Fish St",
              visits=[{"id": "s1", "date": "2026-07-01", "dish": "Uni hand roll", "note": "", "spent": 30, "rating": 3}])
    add_place(p, "Bakery One", status="wishlist", category="Bakery", address="1 Bread Rd")
    add_place(p, "Burger Hut", status="nope", category="Burgers", rating=1)
    add_place(p, "Another Taco", status="visited", category="Tacos", rating=2)
    jpg = tiny_jpeg(p)
    p.evaluate("""([pid, jpg]) => tq.store.addPhoto({ uid: tq.user.uid, placeId: pid, visitId: 'v1', thumb: jpg, data: jpg, w: 40, h: 40 })""", [big, jpg])
    add_achievement(p, "Taco Tuesday", description="Ten taco spots", points=40, done=True, doneAt=1765400000000, firstUnlockedAt=1765400000000)
    p.evaluate("tq.store.signOut()"); p.wait_for_selector("#auth-screen:not([hidden])")
    h.signup(p, name="Bea")
    return alex


@test("P02 a friend's place opens read-only with every visit and photo")
def _(h: Harness):
    p = h.page()
    alex = friend_setup(h, p)
    before = len(h.errors)
    go(p, f"#/player/{alex}")
    card = ".place-card:has-text('Taco Palace')"
    p.wait_for_selector(card)
    check(p.locator(f"{card} .visit").count() == 2, "card should still show just the last 2 visits")
    p.click(f"{card} h3")
    p.wait_for_selector("#ro-visits")
    check(p.locator("#ro-visits .visit").count() == 4, f"{p.locator('#ro-visits .visit').count()} visits in the popup")
    whens = p.eval_on_selector_all("#ro-visits .visit b", "els => els.map(e => e.textContent)")
    check(whens == ["🍴 Dish 4", "🍴 Dish 3", "🍴 Dish 2", "🍴 Dish 1"], f"visit order: {whens}")
    body = p.text_content(".modal")  # the page's text, not its on-screen capitals (F02 theme)
    for want in ("Get the al pastor", "#late night", "5 Taco Ln", "Directions", "taco.example", "From Alex's Logbook"):
        check(want in body, f"popup missing {want!r}")
    p.wait_for_selector("#ro-visits .photo-thumb")
    for sel in ("#visit-form", "#edit-place", "#del-place", "[data-edit-visit]", "[data-del-visit]", "#photo-add"):
        check(p.locator(f".modal {sel}").count() == 0, f"edit control {sel} on a friend's place")
    p.click("#ro-visits .photo-open")
    p.wait_for_selector(".photo-full img")
    check(modals(p) == 2, "photo didn't open over the place")
    p.keyboard.press("Escape"); p.keyboard.press("Escape")
    check(modals(p) == 0, "popups left open")
    # Keyboard: Enter on a card opens it too (B18 style)
    p.focus(".place-card:has-text('Sushi Bar')"); p.keyboard.press("Enter")
    p.wait_for_selector(".modal:has-text('Uni hand roll')")
    p.keyboard.press("Escape")
    # The map pin's popup has Open
    p.click(".place-pin >> nth=-1")  # every test place is on the same spot; the top pin
    p.wait_for_selector(".leaflet-popup [data-pop-open]")
    p.click(".leaflet-popup [data-pop-open]")
    p.wait_for_selector("#ro-visits")
    p.keyboard.press("Escape")
    check(len(h.errors) == before, f"console errors: {h.errors[before:]}")


@test("P02 Want to try copies a friend's place into my diary once, without their notes or visits")
def _(h: Harness):
    p = h.page()
    alex = friend_setup(h, p)
    go(p, f"#/player/{alex}")
    p.click(".place-card:has-text('Taco Palace') h3")
    p.wait_for_selector("#want-try:not([disabled])")
    p.click("#want-try")
    p.wait_for_selector("#want-try:has-text('In your Logbook')")
    check(p.locator("#want-try").is_disabled(), "button still enabled after adding")
    mine = [x for x in my_places(p) if x["name"] == "Taco Palace"]
    check(len(mine) == 1, f"{len(mine)} copies")
    c = mine[0]
    check(c["status"] == "wishlist" and c["rating"] == 0 and c["visits"] == [] and c["notes"] == "" and c["tags"] == [] and not c["favorite"],
          f"copy carried over the friend's own data: {c}")
    check(c["address"] == "5 Taco Ln" and c["category"] == "Tacos" and c["website"] == "https://taco.example"
          and c["lat"] == 30.2672 and c["lng"] == -97.7431 and c["uid"] == p.evaluate("tq.user.uid"), f"copy lost place details: {c}")
    check(not rule_violations({"profiles": {}, "places": {c["id"]: c}, "achievements": {}, "activity": {}}), "copy breaks the rules")
    posts = [a["text"] for a in my_activity(p, "place")]
    check(posts == ["added to their wishlist: Taco Palace"], f"feed posts: {posts}")
    theirs = p.evaluate("id => Object.values(tq.store.db.places).filter(x => x.uid === id && x.name === 'Taco Palace')", alex)
    check(len(theirs) == 1 and theirs[0]["status"] == "regular" and len(theirs[0]["visits"]) == 4, "friend's place changed")
    # Reopening: already in the diary. A different place with the same name elsewhere can still be added.
    p.keyboard.press("Escape")
    p.click(".place-card:has-text('Taco Palace') h3")
    p.wait_for_selector("#want-try[disabled]:has-text('In your Logbook')")
    p.keyboard.press("Escape")
    # My own page: my places open read-only with no Want to try.
    me = p.evaluate("tq.user.uid")
    go(p, f"#/player/{me}")
    p.click(".place-card:has-text('Taco Palace') h3")
    p.wait_for_selector("#ro-visits")
    check(p.locator("#want-try").count() == 0, "Want to try on my own place")
    check("Your destination, as friends see it" in p.inner_text(".modal"), "own place not labelled")


@test("P02 a player's places can be searched, filtered and sorted without touching my food filters")
def _(h: Harness):
    p = h.page()
    alex = friend_setup(h, p)
    p.evaluate("localStorage.setItem('tq-food-filters', JSON.stringify({ qText: 'mine' }))")
    go(p, f"#/player/{alex}")
    p.wait_for_selector("#pp-places .place-card")
    names = lambda: p.eval_on_selector_all("#pp-places .place-card h3", "els => els.map(e => e.lastChild.textContent.trim())")
    check(len(names()) == 5 and p.text_content("#pp-count") == "5", f"start: {names()}")
    p.fill("#pp-q", "uni hand")  # matches a dish
    check(names() == ["Sushi Bar"] and p.text_content("#pp-count") == "1 of 5", f"dish search: {names()} {p.text_content('#pp-count')}")
    p.fill("#pp-q", "")
    p.select_option("#pp-cat", "Tacos")
    check(sorted(names()) == ["Another Taco", "Taco Palace"], f"category: {names()}")
    p.select_option("#pp-status", "regular")
    check(names() == ["Taco Palace"], f"category + status: {names()}")
    p.select_option("#pp-cat", ""); p.select_option("#pp-status", "")
    p.select_option("#pp-sort", "az")
    check(names() == sorted(names()), f"A-Z: {names()}")
    p.select_option("#pp-sort", "visits")
    check(names()[0] == "Taco Palace", f"most visits: {names()}")
    p.fill("#pp-q", "zzz")
    check("No destinations match" in p.inner_text("#pp-places"), "no empty message")
    check(p.evaluate("localStorage.getItem('tq-food-filters')") == '{"qText":"mine"}', "my food filters changed")


@test("P02 players can be found by name, and a trophy shows what it's for")
def _(h: Harness):
    p = h.page()
    alex = friend_setup(h, p)
    go(p, "#/players")
    p.wait_for_selector("#travellers [data-player]")
    total = p.locator("#travellers [data-player]:visible").count()
    p.fill("#player-q", "ale")
    rows = p.eval_on_selector_all("#travellers [data-player]:not([hidden])", "els => els.map(e => e.dataset.player)")
    check(rows == [alex], f"search 'ale' shows {rows}")
    check(p.locator("#player-none").is_hidden(), "no-match note shown with a match")
    p.fill("#player-q", "nobody-by-this-name")
    check(p.locator("#travellers [data-player]:visible").count() == 0 and p.is_visible("#player-none"), "nonsense search")
    p.fill("#player-q", "")
    check(p.locator("#travellers [data-player]:visible").count() == total, "clearing the search didn't bring rows back")
    p.fill("#player-q", "ALEX")
    p.click("#travellers [data-player]:visible")
    p.wait_for_url(f"**#/player/{alex}")
    p.click("[data-ach]:has-text('Taco Tuesday')")
    p.wait_for_selector(".trophy-detail")
    t = p.inner_text(".modal")
    check("Ten taco spots" in t and "Trip complete" in t and "pts" not in t, f"trophy popup: {t!r}")  # F09: no points


@test("P02 a player's page still opens when their activity can't load (missing Firestore index)")
def _(h: Harness):
    p = h.page()
    alex = friend_setup(h, p)
    # What the live site did: Firestore refuses the activity query until its index exists.
    p.evaluate("""() => { tq.store.listActivityFor = async () => {
        const e = new Error('The query requires an index. You can create it here: https://console.firebase.google.com/...');
        e.code = 'failed-precondition'; throw e; }; }""")
    go(p, f"#/player/{alex}")
    p.wait_for_selector("#pp-places .place-card")
    check("This page didn't load" not in p.inner_text("#view"), "whole page failed")  # W1 wording
    check("Recent departures couldn't load" in p.inner_text("#pp-activity"), f"activity note: {p.inner_text('#pp-activity')!r}")
    p.click(".place-card:has-text('Taco Palace') h3")
    p.wait_for_selector("#ro-visits .visit")


@test("My Profile and the avatar button open my public page; Edit profile is one tap away")
def _(h: Harness):
    p = h.page()
    h.signup(p, name="Dana")
    me = p.evaluate("tq.user.uid")
    active = lambda: p.eval_on_selector_all(".nav-link.active", "els => els.map(e => e.dataset.route)")
    before = len(h.errors)
    p.click(".nav-link[data-route=me]")
    p.wait_for_function("id => location.hash === '#/player/' + id && !!document.querySelector('.profile-head')", arg=me)
    check(active() == ["me"], f"active menu items on my page: {active()}")
    check(p.text_content("#page-title") == "My Passport", f"title: {p.text_content('#page-title')!r}")
    check("Dana" in p.text_content(".profile-head"), "not my page")
    p.click(".profile-head a:has-text('Edit passport')")
    p.wait_for_selector("#me-form")
    check(p.evaluate("location.hash") == "#/me" and active() == ["me"], f"edit page: {p.evaluate('location.hash')} {active()}")
    check(p.text_content("#page-title") == "Edit passport", f"edit title: {p.text_content('#page-title')!r}")
    go(p, "#/food")
    p.click("#me-btn")
    p.wait_for_function("id => location.hash === '#/player/' + id", arg=me)
    # Someone else's page still belongs under Players.
    go(p, "#/player/demo-maya")
    check(active() == ["players"] and p.text_content("#page-title") == "Maya's Passport", f"other page: {active()} {p.text_content('#page-title')!r}")
    # A second account's link points at their own page, not the last user's.
    p.evaluate("tq.store.signOut()"); p.wait_for_selector("#auth-screen:not([hidden])")
    h.signup(p, name="Eli")
    eli = p.evaluate("tq.user.uid")
    check(p.get_attribute(".nav-link[data-route=me]", "href") == f"#/player/{eli}", "menu link still points at the last user")
    check(len(h.errors) == before, f"console errors: {h.errors[before:]}")


def fire(p: Page, text: str):
    """The 🔥 button on the feed post whose text contains `text`."""
    return p.locator(f"#feed li:has-text('{text}') .react-btn")


def fire_state(p: Page, text: str):
    b = fire(p, text)
    return b.get_attribute("aria-pressed"), b.inner_text().replace("🔥", "").strip()


@test("Q15 a 🔥 on a feed post toggles, counts every player, and survives a reload")
def _(h: Harness):
    p = h.page()
    h.signup(p, name="Ana")
    add_place(p, "Fire Tacos")
    p.evaluate("tq.store.addActivity({ uid: tq.user.uid, type: 'place', icon: '📍', text: 'added Fire Tacos' })")
    before = len(h.errors)
    go(p, "#/players"); p.wait_for_selector("#feed li:has-text('added Fire Tacos') .react-btn")
    check(fire_state(p, "added Fire Tacos") == ("false", ""), f"start: {fire_state(p, 'added Fire Tacos')}")
    fire(p, "added Fire Tacos").click()
    p.wait_for_function("() => document.querySelector('#feed .react-btn.on')")
    check(fire_state(p, "added Fire Tacos") == ("true", "1"), f"after tap: {fire_state(p, 'added Fire Tacos')}")
    check(fire(p, "added Fire Tacos").evaluate("b => b === document.activeElement"), "focus left the button")
    reload(p); p.wait_for_selector("#feed li:has-text('added Fire Tacos') .react-btn.on")
    # A second player adds theirs: 2. Then takes it back: 1, and Ana's stays.
    p.evaluate("tq.store.signOut()"); p.wait_for_selector("#auth-screen:not([hidden])")
    h.signup(p, name="Ben")
    go(p, "#/players"); p.wait_for_selector("#feed li:has-text('added Fire Tacos') .react-btn")
    check(fire_state(p, "added Fire Tacos") == ("false", "1"), f"Ben sees: {fire_state(p, 'added Fire Tacos')}")
    fire(p, "added Fire Tacos").press("Enter")
    p.wait_for_function("() => document.querySelector('#feed .react-btn.on')")
    check(fire_state(p, "added Fire Tacos") == ("true", "2"), f"Ben's fire: {fire_state(p, 'added Fire Tacos')}")
    fire(p, "added Fire Tacos").click()
    p.wait_for_function("() => !document.querySelector('#feed .react-btn.on')")
    check(fire_state(p, "added Fire Tacos") == ("false", "1"), f"Ben took it back: {fire_state(p, 'added Fire Tacos')}")
    # Fast double tap counts once (the second is ignored while the first saves), and filters keep the state.
    p.evaluate("""() => { const r = tq.store.react.bind(tq.store);
        tq.store.react = (...a) => new Promise(ok => setTimeout(() => ok(r(...a)), 300)); }""")
    fire(p, "added Fire Tacos").click(); fire(p, "added Fire Tacos").click()
    p.wait_for_timeout(600)
    check(fire_state(p, "added Fire Tacos") == ("true", "2"), f"double tap: {fire_state(p, 'added Fire Tacos')}")
    p.click("[data-f=place]"); check(fire_state(p, "added Fire Tacos") == ("true", "2"), "filter lost the state")
    # Only the reactions (demo seed profiles never reach Firestore)
    db = p.evaluate("(() => { const d = JSON.parse(localStorage.getItem('tq-db-v1')); return { profiles: {}, places: {}, achievements: {}, activity: d.activity, reactions: d.reactions }; })()")
    check(len(db["reactions"]) == 1, f"reactions stored: {db['reactions']}")
    check(rule_violations(db) == [], f"rules: {rule_violations(db)}")
    check(len(h.errors) == before, f"console errors: {h.errors[before:]}")


@test("Q15 a 🔥 that can't be saved goes back and says so; a reactions failure keeps the feed")
def _(h: Harness):
    p = h.page()
    h.signup(p, name="Cy")
    p.evaluate("tq.store.addActivity({ uid: tq.user.uid, type: 'place', icon: '📍', text: 'added Rule Cafe' })")
    go(p, "#/players"); p.wait_for_selector("#feed li:has-text('added Rule Cafe') .react-btn")
    p.evaluate("""() => { tq.store.react = () => new Promise((_, no) => setTimeout(() => no(Object.assign(
        new Error('Missing or insufficient permissions.'), { code: 'permission-denied' })), 200)); }""")
    fire(p, "added Rule Cafe").click()
    check(fire_state(p, "added Rule Cafe") == ("true", "1"), "no instant feedback")
    p.wait_for_selector(".toast:has-text('Couldn')")
    check(fire_state(p, "added Rule Cafe") == ("false", ""), f"not undone: {fire_state(p, 'added Rule Cafe')}")
    # Reactions can't be read at all (rules not published yet): the feed still shows, without buttons.
    p.evaluate("""() => { tq.store.listReactions = async () => { throw Object.assign(
        new Error('Missing or insufficient permissions.'), { code: 'permission-denied' }); }; }""")
    go(p, "#/food"); go(p, "#/players")
    p.wait_for_selector("#feed li:has-text('added Rule Cafe')")
    check(p.locator("#feed .react-btn").count() == 0, "buttons shown without reactions")
    check(p.locator("#travellers [data-player]").count() >= 1, "traveller list missing")


# Q16: stands in for Firestore's onSnapshot listener. window.__live.push(list) delivers an
# update, __live.fail(err) stops it; it counts subscriptions, unsubscribes and store reads.
FAKE_LIVE = """() => {
    const s = tq.store, L = window.__live = { subs: 0, unsubs: 0, reads: { activity: 0, stats: 0 }, rxAsked: [] };
    s.watchActivity = (max, onChange, onError) => { L.subs++; L.max = max; L.push = onChange; L.fail = onError;
        s.listActivity(max).then(onChange); return () => { L.unsubs++; L.push = () => {}; }; };
    const la = s.listActivity.bind(s); s.listActivity = (...a) => { L.reads.activity++; return la(...a); };
    const all = s.listAll.bind(s); s.listAll = (c) => { if (c === 'places') L.reads.stats++; return all(c); };
    const lr = s.listReactions.bind(s); s.listReactions = (ids) => { L.rxAsked.push(ids.length); return lr(ids); };
}"""


def post(p: Page, text: str, who: str = "demo-maya") -> dict:
    """A new feed post, as the listener would deliver it (newest first)."""
    return p.evaluate("""async ([text, who]) => {
        await tq.store.addActivity({ uid: who, type: 'place', icon: '📍', text });
        return Object.values(tq.store.db.activity).find(a => a.text === text); }""", [text, who])


@test("Q16 online, new posts appear by themselves; no polling, and no one's places are read")
def _(h: Harness):
    p = h.page()
    h.signup(p, name="Liv")
    p.evaluate(FAKE_LIVE)
    before = len(h.errors)
    go(p, "#/players"); p.wait_for_selector("#feed .react-btn"); p.wait_for_selector("#travellers .player-row")
    L = lambda: p.evaluate("({ ...window.__live, push: undefined, fail: undefined })")
    check(L()["subs"] == 1 and L()["max"] == 60, f"listener: {L()}")
    check(p.evaluate("window.__activeIntervals()") == 0, "still polling while live")
    reads = L()["reads"]
    check(reads["activity"] == 1, f"the feed was fetched besides the listener: {reads}")
    check(reads["stats"] == 0, f"F08: the page read everyone's places on load: {reads}")
    # A friend posts: it shows without a reload, its 🔥 is fetched for that post only.
    post(p, "added Live Noodles")
    asked = len(L()["rxAsked"])
    p.evaluate("tq.store.listActivity(60).then(window.__live.push)")
    p.wait_for_selector("#feed li:first-child:has-text('added Live Noodles')")
    check(L()["rxAsked"][asked:] == [1], f"🔥 fetched for {L()['rxAsked'][asked:]} posts, not just the new one")
    check(L()["reads"]["stats"] == 0, "F08: a feed update read everyone's places")
    # The filter and my 🔥 survive an update.
    p.click("[data-f=place]")
    fire(p, "added Live Noodles").click(); p.wait_for_selector("#feed .react-btn.on")
    post(p, "added Second Spot")
    p.evaluate("tq.store.listActivity(60).then(window.__live.push)")
    p.wait_for_selector("#feed li:has-text('added Second Spot')")
    check(p.locator("[data-f=place].active").count() == 1, "filter reset by an update")
    check(fire_state(p, "added Live Noodles") == ("true", "1"), f"my 🔥 lost: {fire_state(p, 'added Live Noodles')}")
    # Refresh reloads every post's 🔥 (and still reads no one's places, F08).
    asked = len(L()["rxAsked"])
    p.click("#refresh"); p.wait_for_function("() => !document.querySelector('#refresh').disabled")
    p.wait_for_function(f"() => window.__live.rxAsked.length > {asked}")
    n_posts = p.evaluate("Math.min(60, Object.keys(tq.store.db.activity).length)")
    check(L()["rxAsked"][asked:] == [n_posts], f"Refresh fetched 🔥 for {L()['rxAsked'][asked:]} posts, not all {n_posts}")
    check(L()["reads"]["stats"] == 0, "F08: Refresh read everyone's places")
    # Leaving stops the listener, and a late update doesn't touch the next page.
    p.evaluate("window.__late = window.__live.push")
    go(p, "#/food"); p.wait_for_selector("#food-body")
    check(L()["unsubs"] == 1, f"listener not stopped: {L()}")
    p.evaluate("tq.store.listActivity(60).then(window.__late)"); p.wait_for_timeout(200)
    check(p.locator("#feed").count() == 0, "a late update drew the feed on another page")
    check(len(h.errors) == before, f"console errors: {h.errors[before:]}")


@test("Q16 if the live feed stops, the page falls back to checking every 30 s; logout stops both")
def _(h: Harness):
    p = h.page()
    h.signup(p, name="Max")
    p.evaluate(FAKE_LIVE)
    go(p, "#/players"); p.wait_for_selector("#feed .react-btn")
    check(p.evaluate("window.__activeIntervals()") == 0, "polling while live")
    p.evaluate("window.__live.fail(Object.assign(new Error('Missing or insufficient permissions.'), { code: 'permission-denied' }))")
    p.wait_for_function("() => window.__activeIntervals() === 1")
    check(p.locator("#feed li").count() >= 2, "feed emptied")
    p.evaluate("tq.store.signOut()"); p.wait_for_selector("#auth-screen:not([hidden])"); p.wait_for_timeout(200)
    check(p.evaluate("window.__activeIntervals()") == 0, "polling after logout")
    check(p.evaluate("window.__live.unsubs") == 1, "listener not stopped at logout")


def shared_place(p: Page, pid: str) -> dict:
    """The place as stored for everyone (what other players receive)."""
    return p.evaluate("id => JSON.parse(localStorage.getItem('tq-db-v1')).places[id]", pid)


def private_docs(p: Page) -> dict:
    return p.evaluate("(JSON.parse(localStorage.getItem('tq-db-v1')).private || {})")


def log_visit(p: Page, dish: str, spent: str, note: str) -> None:
    p.fill("#visit-form [name=dish]", dish)
    p.fill("#visit-form [name=spent]", spent)
    p.fill("#visit-form [name=note]", note)
    p.click("#visit-form button[type=submit]")
    p.wait_for_selector(f"#visit-form ~ * :text('{dish}'), .visit:has-text('{dish}')")


@test("Q17 Only me keeps a place's notes and amounts from other players, through visits and edits")
def _(h: Harness):
    p = h.page()
    h.signup(p, name="Pia")
    me = p.evaluate("tq.user.uid")
    pid = add_place(p, "Secret Sushi", status="visited", notes="Ask for the off-menu toro",
                    visits=[{"id": "v1", "date": "2026-11-01", "dish": "Toro", "note": "Pricey but worth it", "spent": 80, "rating": 5}])
    list_mode(p); reload(p)
    before = len(h.errors)
    open_place(p, "Secret Sushi")
    p.click("#edit-place"); p.wait_for_selector("#place-form")
    check(not p.is_checked("#place-form [name=private]"), "private by default")
    p.check("#place-form [name=private]")
    p.click("#place-form button[type=submit]"); p.wait_for_selector("#place-form", state="detached")
    pub = shared_place(p, pid)
    check(pub["notes"] == "" and pub["visits"][0]["spent"] == 0 and pub["visits"][0]["note"] == "", f"shared copy leaks: {pub}")
    check(pub["visits"][0]["dish"] == "Toro" and "private" not in pub, f"shared copy lost other fields: {pub}")
    priv = private_docs(p)[me][pid]
    check(priv == {"notes": "Ask for the off-menu toro", "visits": {"v1": {"spent": 80, "note": "Pricey but worth it"}}}, f"private: {priv}")
    # I still see everything, with a note that it's private; the spent total counts it.
    open_place(p, "Secret Sushi")
    t = p.inner_text(".modal")
    check("Ask for the off-menu toro" in t and "Pricey but worth it" in t and "$80" in t and "Only me" in t, f"owner view: {t[:400]}")
    # A new visit and an edit stay private too.
    log_visit(p, "Uni", "45", "Hidden note")
    pub = shared_place(p, pid)
    check(all(v["spent"] == 0 and v["note"] == "" for v in pub["visits"]) and len(pub["visits"]) == 2, f"new visit leaks: {pub['visits']}")
    check(sorted(x["spent"] for x in private_docs(p)[me][pid]["visits"].values()) == [45, 80], "new visit's amount not kept")
    p.click(".visit:has-text('Uni') [data-edit-visit]")
    p.fill("#visit-form [name=spent]", "50"); p.click("#visit-form button[type=submit]")
    p.wait_for_selector(".visit:has-text('$50')")
    check(all(v["spent"] == 0 for v in shared_place(p, pid)["visits"]), "edited visit leaks")
    # Search and the spent stat still use my private data.
    p.keyboard.press("Escape"); p.wait_for_timeout(200)
    p.click("[data-mode=list]")  # F04: opening it from the list left the page on the Map
    p.fill("#f-q", "off-menu"); p.wait_for_timeout(300)
    check(p.locator(".place-card:has-text('Secret Sushi')").count() == 1, "search can't find my private notes")
    p.fill("#f-q", "")
    # Another player sees nothing private, on the player page and in the read-only popup.
    p.evaluate("tq.store.signOut()"); p.wait_for_selector("#auth-screen:not([hidden])")
    h.signup(p, name="Quin")
    check(p.evaluate("id => tq.store.listPrivate(id)", me) == {}, "another player got my private notes")
    go(p, f"#/player/{me}"); p.wait_for_selector("#pp-places .place-card")
    p.click("#pp-places .place-card:has-text('Secret Sushi') h3"); p.wait_for_selector("#ro-visits .visit")
    t = p.inner_text(".modal")
    check(not any(x in t for x in ("off-menu", "Pricey", "Hidden note", "$80", "$50")), f"friend sees private data: {t[:400]}")
    check("Toro" in t and "Uni" in t, "friend lost the dishes")
    db = p.evaluate("JSON.parse(localStorage.getItem('tq-db-v1'))")
    db_mine = {"profiles": {}, "places": {pid: db["places"][pid]}, "achievements": {}, "activity": {}, "private": db.get("private", {})}
    check(rule_violations(db_mine) == [], f"rules: {rule_violations(db_mine)}")
    check(len(h.errors) == before, f"console errors: {h.errors[before:]}")


@test("Q17 turning Only me off shares them again; deleting the place removes the private copy")
def _(h: Harness):
    p = h.page()
    h.signup(p, name="Rae")
    me = p.evaluate("tq.user.uid")
    list_mode(p); reload(p)
    # A new place added as private never puts its notes in the shared copy.
    open_add_place(p)
    p.fill("#place-form [name=name]", "Quiet Cafe"); p.fill("#place-form [name=notes]", "Corner table")
    p.check("#place-form [name=private]")
    p.click("#place-form button[type=submit]"); p.wait_for_selector("#place-form", state="detached")
    pl = [x for x in my_places(p) if x["name"] == "Quiet Cafe"][0]
    check(pl["notes"] == "" and private_docs(p)[me][pl["id"]]["notes"] == "Corner table", f"new private place: {pl['notes']!r}")
    open_place(p, "Quiet Cafe"); log_visit(p, "Flat white", "6", "Barista Sam")
    p.click("#edit-place"); p.wait_for_selector("#place-form")
    check(p.is_checked("#place-form [name=private]"), "form forgot it's private")
    p.uncheck("#place-form [name=private]")
    p.click("#place-form button[type=submit]"); p.wait_for_selector("#place-form", state="detached")
    pub = shared_place(p, pl["id"])
    check(pub["notes"] == "Corner table" and pub["visits"][0]["spent"] == 6 and pub["visits"][0]["note"] == "Barista Sam", f"not shared again: {pub}")
    check(pl["id"] not in private_docs(p).get(me, {}), "private copy left behind")
    # Private again, then delete the place: the private copy goes too.
    open_place(p, "Quiet Cafe"); p.click("#edit-place"); p.wait_for_selector("#place-form")
    p.check("#place-form [name=private]"); p.click("#place-form button[type=submit]"); p.wait_for_selector("#place-form", state="detached")
    check(pl["id"] in private_docs(p)[me], "precondition: private again")
    open_place(p, "Quiet Cafe"); p.click("#del-place"); p.click("[data-yes]")
    p.wait_for_selector(".place-card:has-text('Quiet Cafe')", state="detached")
    check(pl["id"] not in private_docs(p).get(me, {}), "private copy kept after delete")


@test("Q17 if private notes can't load, the Food page still opens and says so")
def _(h: Harness):
    p = h.page()
    h.signup(p, name="Sol")
    add_place(p, "Open Diner")
    list_mode(p)
    p.evaluate("""() => { tq.store.listPrivate = async () => { throw Object.assign(new Error('Missing or insufficient permissions.'), { code: 'permission-denied' }); }; }""")
    go(p, "#/achievements"); go(p, "#/food")
    p.wait_for_selector(".place-card:has-text('Open Diner')")
    p.wait_for_selector(".toast:has-text('private notes')")


SLOW_LIST = """ms => { const s = tq.store, real = s.list.bind(s);
    s.list = (...a) => new Promise(ok => setTimeout(() => ok(real(...a)), ms)); }"""


@test("Q18 a slow page shows the loader, then the page; no loader left anywhere")
def _(h: Harness):
    p = h.page()
    h.signup(p, name="Tao")
    add_place(p, "Slow Noodles"); list_mode(p); reload(p)
    before = len(h.errors)
    for route, ready in [("#/food", ".place-card"), ("#/achievements", "#a-list"), ("#/players", "#travellers .player-row"), ("#/me", "#me-form")]:
        go(p, route); p.wait_for_selector(ready)
        check(p.locator("#view .skeleton").count() == 0, f"placeholder left on {route}")
    p.evaluate(SLOW_LIST, 900)
    go(p, "#/achievements")
    # F10: the loader is now one airplane on a dotted route (was 3 grey cards + sr-only text)
    p.wait_for_selector("#view .skeleton.loader-plane[role=status] .loader-cap", state="visible")
    check(p.locator("#view .skeleton").count() == 1, "expected one loader")
    said = p.evaluate("""() => { const c = document.querySelector('#view .skeleton[role=status]').cloneNode(true);
        c.querySelectorAll('[aria-hidden=true]').forEach(n => n.remove()); return c.textContent.trim(); }""")
    check(said == "Boarding…", f"loader announces {said!r}, not Boarding…")
    p.wait_for_selector("#a-list")
    check(p.locator("#view .skeleton").count() == 0, "placeholder stayed after the page drew")
    # Leaving a slow page for another one: the new page has no placeholder once drawn.
    go(p, "#/food"); go(p, "#/me"); p.wait_for_selector("#me-form"); p.wait_for_timeout(1100)
    check(p.locator("#view .skeleton").count() == 0 and p.locator("#me-form").count() == 1, "slow page leaked into the next")
    check(len(h.errors) == before, f"console errors: {h.errors[before:]}")


@test("Q18 a page that fails to load shows its error, never the placeholder")
def _(h: Harness):
    p = h.page()
    h.signup(p, name="Uma")
    p.evaluate("""() => { tq.store.list = () => new Promise((_, no) => setTimeout(() => no(new Error('Offline right now')), 400)); }""")
    go(p, "#/achievements")
    p.wait_for_selector("#view .skeleton")
    p.wait_for_selector("#view :text(\"This page didn't load\")")  # W1: was 'Something broke loading this page'
    check(p.locator("#view .skeleton").count() == 0, "placeholder still up after the error")
    # A page that draws nothing at all (here: a stub) doesn't keep it either.
    p.evaluate("""() => { tq.store.list = () => new Promise(ok => setTimeout(() => ok([]), 300)); }""")
    go(p, "#/food")
    p.wait_for_function("() => !document.querySelector('#view .skeleton')", timeout=4000)


@test("Q19 a save waits a few seconds for the server, then carries on offline and says so")
def _(h: Harness):
    p = h.page()
    h.signup(p, name="Vi")
    r = p.evaluate("""async () => {
        const { settle, SYNC_WAIT } = await import('./js/store.js');
        const ev = []; window.addEventListener('tq-sync', e => ev.push(e.detail.state));
        const later = (ms, v, fail) => new Promise((ok, no) => setTimeout(() => fail ? no(new Error(v)) : ok(v), ms));
        const out = { wait: SYNC_WAIT };
        out.quick = await settle(later(20, 'done'), 300);
        try { await settle(later(20, 'denied', true), 300); out.quickFail = 'no error'; } catch (e) { out.quickFail = e.message; }
        out.evQuick = ev.splice(0);
        let t = Date.now(); out.slow = await settle(later(600, 'x'), 150); out.slowMs = Date.now() - t;
        out.evSlow = ev.splice(0);
        await later(600); out.evSynced = ev.splice(0);
        t = Date.now(); out.slowFail = await settle(later(400, 'denied later', true), 100); out.slowFailMs = Date.now() - t;
        await later(500); out.evFailed = ev.splice(0);
        return out; }""")
    check(r["wait"] == 4000, f"wait: {r['wait']}")
    check(r["quick"] == "done" and r["quickFail"] == "denied" and r["evQuick"] == [], f"quick saves changed: {r}")
    check(r["slow"] is None and r["slowMs"] < 500 and r["evSlow"] == ["queued"], f"slow save didn't carry on: {r}")
    check(r["evSynced"] == ["synced"], f"no synced event: {r['evSynced']}")
    check(r["slowFail"] is None and r["slowFailMs"] < 400 and r["evFailed"] == ["queued", "failed"], f"late failure: {r}")
    # The page tells the user, once per 30 s for "saved on this device", every time for a failure.
    p.evaluate("""() => { for (const s of ['queued', 'queued', 'failed']) window.dispatchEvent(new CustomEvent('tq-sync', { detail: { state: s } })); }""")
    p.wait_for_selector(".toast:has-text('couldn')")
    texts = p.eval_on_selector_all(".toast", "els => els.map(e => e.textContent)")
    check(sum("Saved on this device" in t for t in texts) <= 1, f"queued note repeated: {texts}")


@test("Q19 Firestore opens with the offline cache, or without it if the browser refuses")
def _(h: Harness):
    p = h.page()
    h.signup(p, name="Wes")
    r = p.evaluate("""async () => {
        const { openFirestore } = await import('./js/store.js');
        const calls = [];
        const F = { persistentMultipleTabManager: () => 'tabs', persistentLocalCache: o => ({ cache: o }),
            initializeFirestore: (app, opts) => { calls.push(['init', opts]); return 'db-cached'; },
            getFirestore: () => { calls.push(['get']); return 'db-plain'; } };
        const a = openFirestore(F, 'app');
        const G = { ...F, initializeFirestore: () => { throw new Error('IndexedDB unavailable'); } };
        const b = openFirestore(G, 'app');
        return { a, b, calls }; }""")
    check(r["a"] == "db-cached" and r["calls"][0] == ["init", {"localCache": {"cache": {"tabManager": "tabs"}}}], f"cache: {r}")
    check(r["b"] == "db-plain", f"no fallback: {r}")
    # Every online save goes through settle(), and new ids are made on the device (no addDoc).
    src = (ROOT / "js" / "store.js").read_text(encoding="utf-8")
    fb = src[src.index("class FirebaseStore"):]
    check("addDoc(" not in fb, "addDoc still used (its id needs the server)")
    bare = [l.strip() for l in fb.splitlines() if re.search(r"await (this\.F\.)?(setDoc|updateDoc|deleteDoc)\(|await b\.commit\(", l)]
    check(not bare, f"saves that would hang with no signal: {bare}")
    check("openFirestore(this.F, this.app)" in fb, "FirebaseStore doesn't use openFirestore")


@test("Q15 firestore.rules uses only path names that its match lines define")
def _(h: Harness):
    # A $(name) in a rule path must be a {name} from an enclosing match. Q15's exists() used
    # $(database) while the top match names it {db}: Firestore refused every 🔥 online, and
    # the Python mirror (rule_violations) can't see paths, so nothing caught it.
    src = (ROOT / "firestore.rules").read_text(encoding="utf-8")
    stack, bad = [], []
    for n, line in enumerate(src.splitlines(), 1):
        code = line.split("//")[0]
        m = re.search(r"\bmatch\s+(\S+)\s*\{", code)
        if m:
            stack.append(set(re.findall(r"\{(\w+)(?:=\*\*)?\}", m.group(1))))
            code = code[m.end():]
        names = set().union(*stack) if stack else set()
        bad += [f"line {n}: $({v})" for v in re.findall(r"\$\((\w+)\)", code) if v not in names]
        for ch in code:
            if ch == "{": stack.append(set())
            elif ch == "}" and stack: stack.pop()
    check(not bad, f"path names no match defines: {bad}")


# ---- Beta: F tasks ----------------------------------------------------------- #

def pin_offset(p: Page, name: str) -> dict:
    """Where a place's pin sits in the food map, as a share of the map's size from its center (0 = center)."""
    return p.evaluate("""name => {
        const m = document.querySelector('#food-map').getBoundingClientRect();
        const pin = [...document.querySelectorAll('#food-map .leaflet-marker-icon')].find(e => e.title === name);
        if (!pin) return null;
        const r = pin.getBoundingClientRect();
        // the pin's point is its bottom middle (iconAnchor [18, 36])
        return { x: Math.abs(r.left + r.width / 2 - (m.left + m.width / 2)) / m.width,
                 y: Math.abs(r.bottom - (m.top + m.height / 2)) / m.height };
    }""", name)


@test("F04 tapping a list card shows its pin on the map, zoomed in, with its popup open")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    add_place(p, "Near Cafe")
    add_place(p, "Far Diner", lat=30.3100, lng=-97.7000)
    list_mode(p); reload(p); go(p, "#/food")
    p.wait_for_selector(".place-card:has-text('Far Diner')")
    p.click(".place-card:has-text('Far Diner')")
    p.wait_for_selector(".leaflet-popup:has-text('Far Diner')")
    check(p.locator("[data-mode=map].active").count() == 1, "Map isn't the active view")
    check(p.evaluate("localStorage.getItem('tq-food-mode')") == "map", "Map isn't remembered")
    check(modals(p) == 0, "details opened instead of the map")
    zooms = p.evaluate("[...new Set([...document.querySelectorAll('#food-map .leaflet-tile')].map(t => (t.src.match(/\\/(\\d+)\\/\\d+\\/\\d+\\.png/) || [])[1]))]")
    check(zooms == ["16"], f"map tiles are at zoom {zooms}, not 16")
    off = pin_offset(p, "Far Diner")
    check(off and off["x"] < 0.25 and off["y"] < 0.35, f"pin isn't near the map's center: {off}")
    # The popup's Open still shows the details
    p.click(".leaflet-popup [data-pop=open]")
    p.wait_for_selector("#visit-form")
    check(len(h.errors) == 0, f"console errors: {h.errors}")


@test("F04 Enter on a list card moves keyboard focus to the popup's Open button")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    add_place(p, "Key Cafe")
    list_mode(p); reload(p); go(p, "#/food")
    p.wait_for_selector(".place-card")
    check(tab_to(p, ".place-card"), "Tab never reached a place card")
    p.keyboard.press("Enter")
    p.wait_for_selector(".leaflet-popup:has-text('Key Cafe')")
    check(p.evaluate("document.activeElement?.matches('.leaflet-popup [data-pop=open]')"),
          f"focus is on {p.evaluate('document.activeElement?.outerHTML.slice(0, 80)')}")
    p.keyboard.press("Enter")
    p.wait_for_selector("#visit-form")


@test("F04 a place with no pin still opens its details from the list")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    add_place(p, "Pinless Pub", lat=None, lng=None, address="")
    list_mode(p); reload(p); go(p, "#/food")
    p.click(".place-card:has-text('Pinless Pub')")
    p.wait_for_selector("#visit-form")
    check(p.locator("[data-mode=list].active").count() == 1, "the view switched away from the list")
    check(p.evaluate("localStorage.getItem('tq-food-mode')") == "list", "mode changed for a place with no pin")


@test("F04 going back to the list scrolls to the card that was tapped")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    for i in range(14):
        add_place(p, f"Spot {i:02d}", lat=30.26 + i / 1000)
    list_mode(p); reload(p); go(p, "#/food")
    # sort by name so "Spot 13" is the last card, far down the page
    p.click("#f-toggle"); p.select_option("#f-sort", "name"); p.click("#f-toggle")
    p.locator(".place-card:has-text('Spot 13')").scroll_into_view_if_needed()
    p.click(".place-card:has-text('Spot 13')")
    p.wait_for_selector(".leaflet-popup:has-text('Spot 13')")
    p.evaluate("window.scrollTo(0, 0)")
    p.click("[data-mode=list]")
    p.wait_for_selector(".place-card:has-text('Spot 13')")
    box = p.evaluate("""() => { const r = [...document.querySelectorAll('.place-card')].find(e => e.textContent.includes('Spot 13')).getBoundingClientRect();
        return { top: r.top, bottom: r.bottom, h: innerHeight, y: scrollY }; }""")
    check(box["y"] > 0 and box["top"] >= 0 and box["bottom"] <= box["h"], f"tapped card isn't on screen: {box}")
    check(p.evaluate("document.activeElement?.textContent.includes('Spot 13')"), "tapped card doesn't have focus")


def open_pin(p: Page, name: str) -> None:
    """Map view: tap a place's pin and wait for its popup."""
    p.click(f"#food-map .leaflet-marker-icon[title={json.dumps(name)}]")
    p.wait_for_selector(f".leaflet-popup:has-text({json.dumps(name)})")


def wishlist_stat(p: Page) -> str:
    return p.evaluate("[...document.querySelectorAll('#food-stats .stat')].find(s => s.textContent.includes('wishlist')).querySelector('b').textContent")


@test("F05 a status tap in the map popup saves at once; stats update and the popup stays open")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    pid = add_place(p, "Status Spot", status="wishlist")
    reload(p); go(p, "#/food")
    check(wishlist_stat(p) == "1", "wishlist stat before")
    open_pin(p, "Status Spot")
    check(p.get_attribute(".leaflet-popup [data-status=wishlist]", "aria-pressed") == "true", "current status isn't pressed")
    p.click(".leaflet-popup [data-status=visited]")
    p.wait_for_function("id => tq.store.db.places[id].status === 'visited'", arg=pid)
    p.wait_for_selector(".leaflet-popup [data-status=visited][aria-pressed=true]")
    p.wait_for_timeout(400)  # Leaflet fades the old popup out over 200 ms
    check(p.locator(".leaflet-popup").count() == 1, f"popup didn't stay open: {p.locator('.leaflet-popup').count()} popups")
    check(p.evaluate("document.activeElement?.matches('.leaflet-popup [data-status=visited]')"), "focus isn't on the new status")
    check(wishlist_stat(p) == "0", f"wishlist stat after: {wishlist_stat(p)}")
    p.wait_for_selector(".toast:has-text('Marked') .toast-action:has-text('Undo')")
    check(my_activity(p, "place") == [] and my_activity(p, "visit") == [], "a status change posted to the feed")
    check(len(h.errors) == 0, f"console errors: {h.errors}")


@test("F05 a status filter hides the place after a tap, and Undo brings it back")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    pid = add_place(p, "Filter Spot", status="wishlist")
    reload(p); go(p, "#/food")
    p.click("#f-toggle"); p.select_option("#f-status", "wishlist"); p.click("#f-toggle")
    open_pin(p, "Filter Spot")
    p.click(".leaflet-popup [data-status=nope]")
    p.wait_for_function("id => tq.store.db.places[id].status === 'nope'", arg=pid)
    p.wait_for_selector("#food-map .leaflet-marker-icon[title='Filter Spot']", state="detached")
    p.click(".toast .toast-action:has-text('Undo')")
    p.wait_for_function("id => tq.store.db.places[id].status === 'wishlist'", arg=pid)
    p.wait_for_selector("#food-map .leaflet-marker-icon[title='Filter Spot']")
    p.wait_for_selector(".toast:has-text('Status put back')")


@test("F05 a status tap in the details view saves without closing it or losing a half-typed visit")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    pid = add_place(p, "Detail Spot", status="wishlist", lat=None, lng=None)
    list_mode(p); reload(p); go(p, "#/food")
    open_place(p, "Detail Spot")
    # the details view focuses its first field 50 ms after opening; wait for that, or it can steal focus later
    p.wait_for_function("!!document.activeElement?.closest('.modal')")
    p.fill("#visit-form [name=dish]", "Half typed")
    p.focus(".modal [data-status=regular]"); p.keyboard.press("Enter")
    p.wait_for_function("id => tq.store.db.places[id].status === 'regular'", arg=pid)
    p.wait_for_selector(".modal [data-status=regular][aria-pressed=true]")
    check(modals(p) == 1, "the details view closed")
    check(p.input_value("#visit-form [name=dish]") == "Half typed", "the half-typed visit was lost")
    check(p.get_attribute(".modal [data-status=wishlist]", "aria-pressed") == "false", "old status still pressed")
    check(p.evaluate("document.activeElement?.matches('.modal [data-status=regular]')"),
          f"keyboard focus moved to {p.evaluate('document.activeElement?.outerHTML.slice(0, 60)')}")
    # A visit logged now keeps Regular (only Want to try turns into Been there)
    p.click("#visit-submit")
    p.wait_for_function("id => tq.store.db.places[id].visits.length === 1", arg=pid)
    check(p.evaluate("id => tq.store.db.places[id].status", pid) == "regular", "logging a visit undid the new status")


@test("F05 Fix details opens the editor with the place filled in, from the popup and the details view")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    add_place(p, "Fixable Diner", address="9 Fix St", category="Tacos")
    reload(p); go(p, "#/food")
    open_pin(p, "Fixable Diner")
    p.click(".leaflet-popup [data-pop=fix]")
    p.wait_for_selector("#place-form")
    check(p.input_value("#place-form [name=name]") == "Fixable Diner" and p.input_value("#place-form [name=address]") == "9 Fix St"
          and p.input_value("#place-form [name=category]") == "Tacos", "editor isn't filled in (popup)")
    p.keyboard.press("Escape"); p.wait_for_selector("#place-form", state="detached")
    open_place(p, "Fixable Diner")
    p.click("#edit-place:has-text('Fix details')")
    p.wait_for_selector("#place-form")
    check(p.input_value("#place-form [name=name]") == "Fixable Diner", "editor isn't filled in (details)")


FRANKLIN = [
    {"name": "Franklin Barbecue", "display_name": "Franklin Barbecue, 900, East 11th Street, Austin, Texas, 78702, United States",
     "lat": "30.2701", "lon": "-97.7313", "address": {"house_number": "900", "road": "East 11th Street", "city": "Austin", "state": "Texas"}},
    {"name": "Franklin Park", "display_name": "Franklin Park, Austin, Texas, United States",
     "lat": "30.2900", "lon": "-97.7000", "address": {"city": "Austin", "state": "Texas"}},
]


def stub_nominatim(p: Page, results: list, delay_ms: int = 0) -> list[str]:
    """F06: answer Nominatim searches with these results; returns the list of search URLs asked for."""
    asked: list[str] = []
    def handle(route):
        asked.append(route.request.url)
        if delay_ms:
            time.sleep(delay_ms / 1000)
        route.fulfill(status=200, content_type="application/json", body=json.dumps(results))
    p.route("**/nominatim.openstreetmap.org/search**", handle)
    return asked


def viewbox(url: str) -> list[float]:
    from urllib.parse import urlparse, parse_qs
    return [float(x) for x in parse_qs(urlparse(url).query)["viewbox"][0].split(",")]


@test("F06 a name search lists matches in the small map's area; picking one fills name, address and pin")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    asked = stub_nominatim(p, FRANKLIN)
    go(p, "#/food"); open_add_place(p)
    name = p.evaluate("(() => { const i = document.querySelector('#place-form [name=name]'); return [...i.labels].map(l => l.textContent.trim()); })()")
    check(name == ["Name"], f"the name field's label reads {name}")
    p.fill("#place-form [name=name]", "franklin")
    p.click("#name-find")
    p.wait_for_selector("#name-results .geo-pick >> nth=1")
    check(len(asked) == 1, f"{len(asked)} searches")
    check("q=franklin" in asked[0] and "bounded=1" in asked[0] and "viewbox=" in asked[0], f"search isn't limited to the area: {asked[0]}")
    t = p.inner_text("#name-results")
    check("Franklin Barbecue" in t and "900 East 11th Street, Austin, Texas" in t, f"matches don't show name and address: {t}")
    check(p.evaluate("document.activeElement?.matches('#name-results .geo-pick')"), "focus isn't on the first match")
    p.keyboard.press("Enter")  # picks the focused (first) match
    check(p.evaluate("document.activeElement?.matches('#place-form [name=name]')"), "focus isn't back in the Name field")
    check(p.input_value("#place-form [name=name]") == "Franklin Barbecue", "name not filled")
    check(p.input_value("#place-form [name=address]") == "900 East 11th Street, Austin, Texas", "address not filled")
    p.click("#place-form button[type=submit]"); p.wait_for_selector("#place-form", state="detached")
    got = [x for x in my_places(p) if x["name"] == "Franklin Barbecue"]
    check(len(got) == 1 and got[0]["lat"] == 30.2701 and got[0]["lng"] == -97.7313, f"pin not saved: {got}")
    check(len(h.errors) == 0, f"console errors: {h.errors}")


@test("F06 one search per tap: double taps and repeats don't send more searches")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    asked = stub_nominatim(p, FRANKLIN, delay_ms=300)
    go(p, "#/food"); open_add_place(p)
    p.fill("#place-form [name=name]", "franklin")
    p.dblclick("#name-find")
    check(p.locator("#name-find").is_disabled(), "button not disabled while searching")
    p.wait_for_selector("#name-results .geo-pick")
    p.wait_for_function("() => !document.querySelector('#name-find').disabled")
    check(len(asked) == 1, f"double tap sent {len(asked)} searches")
    p.click("#name-find"); p.wait_for_timeout(300)
    check(len(asked) == 1, "the same search again sent a new request")
    # A different name is a new search, at least a second after the last one
    p.fill("#place-form [name=name]", "franklin park"); p.click("#name-find")
    p.wait_for_function("() => !document.querySelector('#name-find').disabled")
    check(len(asked) == 2, f"{len(asked)} searches after a new name")


@test("F06 a new place's form searches where the Food map was looking, not Austin")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    asked = stub_nominatim(p, [])
    list_mode(p)
    p.evaluate("localStorage.setItem('tq-food-view', JSON.stringify([-35.2809, 149.1300, 13]))")  # Canberra
    reload(p); go(p, "#/food"); open_add_place(p)
    p.fill("#place-form [name=name]", "Brodburger")
    p.click("#name-find")
    p.wait_for_selector("#name-results:has-text('Nothing called')")
    w, n, e, s_ = viewbox(asked[0])
    check(w < 149.13 < e and s_ < -35.28 < n, f"searched {asked[0]}, not around Canberra")
    t = p.inner_text("#name-results")
    check("Brodburger" in t and "Zoom the small map out" in t, f"no-match message: {t}")
    check(p.input_value("#place-form [name=address]") == "", "something was filled in")


@test("F06 when the search can't run, it says so (not \"nothing called\") and can be tried again")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    asked: list[str] = []
    p.route("**/nominatim.openstreetmap.org/search**", lambda r: (asked.append(r.request.url), r.fulfill(status=503, body="busy")))
    go(p, "#/food"); open_add_place(p)
    p.fill("#place-form [name=name]", "franklin")
    p.click("#name-find")
    p.wait_for_selector("#name-results:has-text(\"Couldn't reach the address search\")")
    check("Nothing called" not in p.inner_text("#name-results"), "blamed the name, not the connection")
    p.wait_for_function("() => !document.querySelector('#name-find').disabled")
    p.click("#name-find"); p.wait_for_function("() => !document.querySelector('#name-find').disabled")
    check(len(asked) == 2, f"a failed search wasn't tried again: {len(asked)} requests")


@test("F06 the address Find prefers the map's area without being limited to it")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    asked = stub_nominatim(p, FRANKLIN)
    go(p, "#/food"); open_add_place(p)
    p.fill("#place-form [name=address]", "900 E 11th St")
    p.click("#geo")
    p.wait_for_selector("#geo-results [data-i]")
    check(len(asked) == 1 and "viewbox=" in asked[0] and "bounded=1" not in asked[0], f"address search: {asked}")


def wish_names(p: Page) -> list[str]:
    """The Wishlist rows' names, top to bottom (DOM text, not the F02 capitals)."""
    return p.eval_on_selector_all(".wish-row h3", "els => els.map(e => e.textContent.replace(/^\\S+\\s+/, '').trim())")


def add_places_in_order(p: Page, *places: tuple) -> list[str]:
    """Adds places one by one, a little apart, so their createdAt order is certain."""
    ids = []
    for name, extra in places:
        ids.append(add_place(p, name, **extra))
        p.wait_for_timeout(15)
    return ids


@test("F07 the Wishlist shows Want to try destinations newest first; Been there takes one off and Undo puts it back")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    old = add_places_in_order(p, ("Old Wish", {}), ("Visited Spot", {"status": "visited"}),
                              ("Pinless Wish", {"lat": None, "lng": None, "address": ""}))[0]
    add_place(p, "New Wish", address="900 E 11th St, Austin, Texas, 78702, United States")
    reload(p); go(p, "#/wishlist")
    p.wait_for_selector(".wish-row")
    check(p.text_content("#page-title") == "Wishlist", f"title: {p.text_content('#page-title')}")
    check(p.locator(".nav-link.active[data-route=wishlist]").count() == 1, "Wishlist isn't the active menu link")
    names = wish_names(p)
    check(names == ["New Wish", "Pinless Wish", "Old Wish"], f"rows: {names}")
    check("3 destinations you want to try" in p.text_content("#wish-count"), f"count: {p.text_content('#wish-count')}")
    check("900 E 11th St, Austin" in p.text_content(".wish-row:has-text('New Wish')")
          and "United States" not in p.text_content(".wish-row:has-text('New Wish')"), "short address")
    pinless = ".wish-row:has-text('Pinless Wish')"
    check(p.locator(f"{pinless} [data-act=map]").count() == 0 and "No map pin yet" in p.text_content(pinless), "pinless row")
    check(p.locator(".wish-row:has-text('Old Wish') [data-act=map]").count() == 1, "pinned row has no Show on map")
    p.click(".wish-row:has-text('Old Wish') [data-act=been]")
    p.wait_for_function("id => tq.store.db.places[id].status === 'visited'", arg=old)
    p.wait_for_selector(".wish-row:has-text('Old Wish')", state="detached")
    check(wish_names(p) == ["New Wish", "Pinless Wish"], f"rows after Been there: {wish_names(p)}")
    p.click(".toast:has-text('Marked ✅ Been there') .toast-action:has-text('Undo')")
    p.wait_for_function("id => tq.store.db.places[id].status === 'wishlist'", arg=old)
    p.wait_for_selector(".wish-row:has-text('Old Wish')")
    p.wait_for_selector(".toast:has-text('Put back on your Wishlist')")
    check(wish_names(p) == ["New Wish", "Pinless Wish", "Old Wish"], f"rows after Undo: {wish_names(p)}")
    check(my_activity(p, "place") == [] and my_activity(p, "visit") == [], "Been there posted to the feed")
    check(len(h.errors) == 0, f"console errors: {h.errors}")


@test("F07 a destination copied from a friend says who it came from; my own says Added by you")
def _(h: Harness):
    p = h.page()
    alex = friend_setup(h, p)
    add_place(p, "My Own Wish")
    go(p, f"#/player/{alex}")
    p.click(".place-card:has-text('Taco Palace') h3")
    p.wait_for_selector("#want-try:not([disabled])")
    p.click("#want-try")
    p.wait_for_selector("#want-try:has-text('In your Logbook')")
    c = [x for x in my_places(p) if x["name"] == "Taco Palace"][0]
    check(c.get("fromUid") == alex and c.get("fromName") == "Alex", f"copy's source: {c.get('fromUid')!r} {c.get('fromName')!r}")
    p.keyboard.press("Escape")
    go(p, "#/wishlist")
    p.wait_for_selector(".wish-row:has-text('Taco Palace')")
    src = ".wish-row:has-text('Taco Palace') .wish-from"
    check(p.text_content(src).strip() == "From Alex", f"source line: {p.text_content(src)!r}")
    check(p.get_attribute(f"{src} a", "href") == f"#/player/{alex}", "source link")
    check(p.text_content(".wish-row:has-text('My Own Wish') .wish-from").strip() == "Added by you", "own row's source line")
    # The saved name is the fallback when the friend's profile isn't known
    p.evaluate("id => { delete tq.profiles[id]; }", alex)
    go(p, "#/food"); go(p, "#/wishlist")
    p.wait_for_selector(".wish-row:has-text('Taco Palace')")
    check(p.text_content(src).strip() == "From Alex", f"fallback source line: {p.text_content(src)!r}")
    p.click(f"{src} a")
    p.wait_for_function("h => location.hash === h", arg=f"#/player/{alex}")


@test("F07 Remove asks first; Cancel keeps the destination, Delete removes it with its photos")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    pid = add_place(p, "Gone Soon")
    jpg = tiny_jpeg(p)
    p.evaluate("""([pid, jpg]) => tq.store.addPhoto({ uid: tq.user.uid, placeId: pid, visitId: 'v1', thumb: jpg, data: jpg, w: 40, h: 40 })""", [pid, jpg])
    reload(p); go(p, "#/wishlist")
    row = ".wish-row:has-text('Gone Soon')"
    p.click(f"{row} [data-act=remove]")
    p.wait_for_selector(".modal:has-text('Remove “Gone Soon” from your Wishlist?')")
    p.click(".modal [data-no]")
    check(modals(p) == 0, "question didn't close")
    check(p.locator(row).count() == 1 and len(my_places(p)) == 1, "Cancel removed it")
    p.wait_for_function("document.activeElement?.matches('.wish-row [data-act=remove]')")
    p.click(f"{row} [data-act=remove]")
    p.click(".modal [data-yes]")
    p.wait_for_selector(".toast:has-text('Removed from your Wishlist')")
    check(my_places(p) == [], f"still saved: {my_places(p)}")
    check(p.evaluate("pid => tq.store.listPhotos({ uid: tq.user.uid, placeId: pid })", pid) == [], "its photos were left behind")
    p.wait_for_selector(".empty:has-text('Your Wishlist is empty')")
    check(p.evaluate("document.activeElement && document.activeElement !== document.body"), "focus fell to <body>")
    food = (ROOT / "js" / "food.js").read_text(encoding="utf-8")
    wish = (ROOT / "js" / "wishlist.js").read_text(encoding="utf-8")
    check("remove(\"places\"" not in food + wish and "deletePlace(store" in food and "deletePlace(store" in wish,
          "food.js and wishlist.js don't share one delete")


@test("F07 Show on map opens the Food map at that destination with its popup, even past a status filter")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    add_place(p, "Map Wish", lat=30.3100, lng=-97.7000)
    add_place(p, "Other Visited", status="visited")
    list_mode(p); reload(p)
    go(p, "#/food")
    p.click("#f-toggle"); p.select_option("#f-status", "visited"); p.click("#f-toggle")
    go(p, "#/wishlist")
    p.click(".wish-row:has-text('Map Wish') [data-act=map]")
    p.wait_for_function("location.hash === '#/food'")
    p.wait_for_selector(".leaflet-popup:has-text('Map Wish')")
    check(p.locator("[data-mode=map].active").count() == 1, "Map isn't the active view")
    check(p.input_value("#f-status") == "", "status filter wasn't cleared")
    check(p.evaluate("document.activeElement?.matches('.leaflet-popup [data-pop=open]')"), "focus isn't on the popup's Open")
    check(p.evaluate("sessionStorage.getItem('tq-food-show')") is None, "the request was left behind")
    # The next visit to the Food page doesn't show it again
    go(p, "#/players"); go(p, "#/food")
    p.wait_for_selector("#food-map")
    p.wait_for_timeout(300)
    check(p.locator(".leaflet-popup").count() == 0, "popup opened again on a later visit")
    check(len(h.errors) == 0, f"console errors: {h.errors}")


@test("F07 an empty Wishlist says how to add destinations and links to the Food Map")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    add_place(p, "Been Already", status="visited")
    reload(p); go(p, "#/wishlist")
    p.wait_for_selector(".empty")
    t = p.text_content(".empty")
    check("Your Wishlist is empty. Mark a destination Want to try on the Food Map, or copy one from a friend's Passport." in t, f"empty text: {t!r}")
    check(p.locator(".wish-row").count() == 0, "a visited place is listed")
    p.click(".empty a:has-text('Go to the Food Map')")
    p.wait_for_function("location.hash === '#/food'")
    p.wait_for_selector("#food-stats .stat")


@test("F07 after Been there, keyboard focus moves to the next row's first button, never <body>")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    add_places_in_order(p, ("Third", {}), ("Second", {}), ("First", {}))
    reload(p); go(p, "#/wishlist")
    p.wait_for_selector(".wish-row")
    p.focus(".wish-row:has-text('First') [data-act=been]")
    p.keyboard.press("Enter")
    p.wait_for_selector(".wish-row:has-text('First')", state="detached")
    check(p.evaluate("document.activeElement?.matches('.wish-row:first-of-type button')")
          and "Second" in p.evaluate("document.activeElement.closest('.wish-row')?.textContent || ''"),
          f"focus is on {p.evaluate('document.activeElement?.outerHTML.slice(0, 80)')}")
    # The last row: focus goes to the row before it
    p.focus(".wish-row:has-text('Third') [data-act=been]")
    p.keyboard.press("Enter")
    p.wait_for_selector(".wish-row:has-text('Third')", state="detached")
    check("Second" in p.evaluate("document.activeElement?.closest('.wish-row')?.textContent || ''"), "focus didn't go to the previous row")
    p.focus(".wish-row:has-text('Second') [data-act=been]")
    p.keyboard.press("Enter")
    p.wait_for_selector(".empty")
    check(p.evaluate("document.activeElement !== document.body"), "focus fell to <body>")


@test("F07 the Wishlist doesn't scroll sideways on a 320 px phone")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    add_place(p, "A Very Long Destination Name That Keeps Going And Going", category="Food truck",
              address="12345 Extraordinarily Long Boulevard Name, Austin, Texas")
    p.set_viewport_size({"width": 320, "height": 640})
    reload(p); go(p, "#/wishlist")
    p.wait_for_selector(".wish-row")
    w = p.evaluate("[document.documentElement.scrollWidth, innerWidth]")
    check(w[0] <= w[1], f"page is {w[0]} px wide in a {w[1]} px window")

# ---- F08 --------------------------------------------------------------------- #

@test("F08 Players shows the feed and a traveller search, no leaderboard; you first, then A-Z")
def _(h: Harness):
    p = h.page()
    h.signup(p, name="Zed")
    p.evaluate("""async () => {
        await tq.store.saveProfile('f08-al', { id: 'f08-al', name: 'alma', avatar: '🦉', color: '#123456', bio: '', joinedAt: Date.now() });
        await tq.store.saveProfile('f08-bo', { id: 'f08-bo', name: 'Bodhi', avatar: '🐝', color: '#654321', bio: '', joinedAt: Date.now() });
    }""")
    reload(p)
    before = len(h.errors)
    go(p, "#/players")
    p.wait_for_selector("#feed li:has-text('Maya')")
    p.wait_for_selector("#travellers .player-row")
    text = p.text_content("#view")  # not inner_text: the theme uppercases headings
    check("Leaderboard" not in text, "the page still says Leaderboard")
    check("pts" not in text and "🥇" not in text, "points or medals still shown")
    check("unlocked" not in p.inner_text("#travellers"), "counts still shown on traveller rows")
    check(p.locator("#view .rank").count() == 0, "a .rank element is still on the page")
    check(p.is_visible("h2:has-text('Find a traveller')"), "no 'Find a traveller' heading")
    check(p.get_attribute("#player-q", "placeholder") == "Find a traveller by name…", "search placeholder")
    check(p.get_attribute("#player-q", "aria-label") == "Find a traveller by name", "search label")
    names = p.eval_on_selector_all("#travellers .player-row .nm", "els => els.map(e => e.textContent.trim())")
    check(names[0].startswith("Zed (you)"), f"you aren't first: {names}")
    rest = [n.replace(" demo", "").strip() for n in names[1:]]
    check(rest == sorted(rest, key=str.lower), f"others aren't A-Z: {rest}")
    check(rest[:2] == ["alma", "Bodhi"], f"A-Z should ignore case: {rest}")
    # Find by name, any case; Enter opens their page
    p.fill("#player-q", "BODHI")
    rows = p.eval_on_selector_all("#travellers [data-player]:not([hidden])", "els => els.map(e => e.dataset.player)")
    check(rows == ["f08-bo"], f"search 'BODHI' shows {rows}")
    p.focus("#travellers [data-player='f08-bo']"); p.keyboard.press("Enter")
    p.wait_for_function("() => location.hash === '#/player/f08-bo'")
    p.wait_for_selector(".profile-head")  # let her page draw, or the router still counts Players as shown and skips the redraw
    go(p, "#/players"); p.wait_for_selector("#travellers .player-row")
    p.fill("#player-q", "zzz-nobody")
    check(p.is_visible("#player-none") and p.inner_text("#player-none") == "No traveller by that name.", "no-match line")
    p.fill("#player-q", "alm")
    p.click("#travellers [data-player]:visible")
    p.wait_for_function("() => location.hash === '#/player/f08-al'")
    check(len(h.errors) == before, f"console errors: {h.errors[before:]}")


@test("F08 loading Players and pressing Refresh reads no one's places or achievements")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    p.evaluate("""() => { const s = tq.store, all = s.listAll.bind(s); window.__allReads = [];
        s.listAll = (c) => { if (c !== 'profiles') window.__allReads.push(c); return all(c); }; }""")
    go(p, "#/players")
    p.wait_for_selector("#feed li:has-text('Maya')"); p.wait_for_selector("#travellers .player-row")
    p.click("#refresh"); p.wait_for_function("() => !document.querySelector('#refresh').disabled")
    p.wait_for_timeout(300)
    reads = p.evaluate("window.__allReads")
    check(reads == [], f"the Players page read everyone's data: {reads}")


@test("F08 Players doesn't scroll sideways on a 320 px phone")
def _(h: Harness):
    p = h.page()
    h.signup(p, name="Supercalifragilisticexpialidoc")  # 30 chars, the name limit, no spaces
    p.set_viewport_size({"width": 320, "height": 640})
    reload(p); go(p, "#/players")
    p.wait_for_selector("#travellers .player-row")
    w = p.evaluate("[document.documentElement.scrollWidth, innerWidth]")
    check(w[0] <= w[1], f"page is {w[0]} px wide in a {w[1]} px window")


# ---- F09 --------------------------------------------------------------------- #

# F09: words retired by docs/BRIEF.md (levels, points, XP, quest, unlocked) plus the old page names
RETIRED = re.compile(r"\b(levels?|points|pts|xp|quest|unlocked|achievements?|leaderboard|players?)\b", re.I)

# What a person sees or hears: the tab title, the rendered text (innerText skips hidden things),
# and the placeholders, labels, tooltips and menu options of elements that are on screen.
SCREEN_WORDS = """() => {
    const parts = [document.title, document.body.innerText];
    const shown = (el) => el.getClientRects().length > 0;
    for (const el of document.querySelectorAll('[placeholder], [aria-label], [title]')) {
        if (!shown(el)) continue;
        for (const a of ['placeholder', 'aria-label', 'title']) { const v = el.getAttribute(a); if (v) parts.push(v); }
    }
    for (const s of document.querySelectorAll('select')) if (shown(s)) for (const o of s.options) parts.push(o.textContent);
    return parts.join('\\n');
}"""


def retired_words(p: Page, where: str, seen: list[str]) -> None:
    text = p.evaluate(SCREEN_WORDS)
    for m in RETIRED.finditer(text):
        start, end = text.rfind("\n", 0, m.start()) + 1, text.find("\n", m.end())
        line = text[start:end if end >= 0 else len(text)]
        seen.append(f"{where}: {m.group(0)!r} in {line.strip()[:90]!r}")


@test("F09 no level, points or RPG words on any page or popup")
def _(h: Harness):
    p = h.page()
    hits: list[str] = []   # retired words, page by page
    wrong: list[str] = []  # new words missing; collected so one run reports everything
    soft = lambda cond, msg: cond or wrong.append(msg)
    first = lambda sel: (p.locator(sel).all_text_contents() or [""])[0].strip()  # no waiting: may be absent
    before = len(h.errors)
    # Sign-up screen: the tagline shows on the Sign up tab
    h.open(p)
    p.click("[data-auth-tab=signup]")
    soft(p.is_visible("text=Get your passport"), "no 'Get your passport' tagline on Sign up")
    retired_words(p, "sign-up screen", hits)
    p.fill("#auth-form [name=name]", "Wren")
    p.fill("#auth-form [name=email]", f"wren-{time.time_ns()}@example.test")
    p.fill("#auth-form [name=password]", "testpass123")
    p.click("#auth-submit")
    wait_ready(p)
    me = p.evaluate("tq.user.uid")
    add_place(p, "Corner Cafe", status="regular", visits=[{"id": "v1", "date": "2026-12-01", "dish": "Latte", "note": "", "spent": 5, "rating": 4}])
    add_place(p, "Noodle Spot", status="nope")
    add_place(p, "Wish Bistro", status="wishlist")
    add_place(p, "No Pin Diner", status="visited", lat=None, lng=None)
    add_achievement(p, "Coffee Crawl", points=50, dueDate=day(p, 1), steps=[{"id": "s0", "text": "First cup", "done": True}, {"id": "s1", "text": "Second cup", "done": False}])
    add_achievement(p, "Done Deal", points=30, done=True, doneAt=p.evaluate("Date.now()"), firstUnlockedAt=p.evaluate("Date.now()"))
    add_achievement(p, "Patio Hunt", track={"by": "tag", "value": "patio", "goal": 3})
    # Old feed posts keep their saved words; they're shown in the new ones
    p.evaluate("""() => {
        const db = tq.store.db, me = tq.user.uid, now = Date.now();
        db.activity['f09-a'] = { id: 'f09-a', uid: me, type: 'achievement', icon: '🌮', text: 'unlocked “Old Tour” (+50 pts)', at: now - 1000 };
        db.activity['f09-b'] = { id: 'f09-b', uid: me, type: 'goal', icon: '🎯', text: 'set a new goal: “Old Goal”', at: now - 2000 };
        db.activity['f09-c'] = { id: 'f09-c', uid: me, type: 'join', icon: '👋', text: 'joined Taste Quest', at: now - 3000 };
        localStorage.setItem('tq-db-v1', JSON.stringify(db));
    }""")
    p.evaluate("localStorage.setItem('tq-food-mode', 'map')")
    reload(p)

    # Food Map: map, a pin's popup, the details popup, Logbook with filters, the add form
    go(p, "#/food"); p.wait_for_selector("#food-map .place-pin"); p.wait_for_selector(".map-missing")
    retired_words(p, "food map", hits)
    p.click(".place-pin >> nth=-1"); p.wait_for_selector(".leaflet-popup [data-pop=open]")  # same spot: the top pin
    retired_words(p, "map popup", hits)
    p.click("[data-mode=list]"); p.wait_for_selector(".place-card")
    soft(first("[data-mode=list]") == "Logbook", f"List button says {first('[data-mode=list]')!r}")  # D3: was "📒 Logbook"; 📒 is a drawn icon now
    p.click("#f-toggle"); p.select_option("#f-group", "status")
    retired_words(p, "logbook", hits)
    open_place(p, "Corner Cafe")
    retired_words(p, "destination details", hits)
    p.keyboard.press("Escape"); p.wait_for_selector(".modal-back", state="detached")
    p.select_option("#f-group", "none"); p.click("[data-mode=list]")
    open_add_place(p)
    retired_words(p, "add-destination form", hits)
    # The form sizes its small map 120 ms after opening (food.js); closing it sooner makes that
    # call hit a removed map and throw. A known app bug outside F09, so close it as a person would.
    p.wait_for_timeout(200)
    p.keyboard.press("Escape"); p.wait_for_selector("#place-form", state="detached")

    go(p, "#/wishlist"); p.wait_for_selector(".wish-row")
    retired_words(p, "wishlist", hits)

    # Trips: every tab, the editor (tracking on shows its help text), a preview and a real completion
    go(p, "#/achievements"); p.wait_for_selector(".ach-card")
    soft(first("#trips-done") == "Trips complete 1 / 3", f"trips header: {first('#trips-done')!r}")  # not inner_text: headings are uppercased; D4: was "✈️ 1 of 3 trips complete"
    for tab in ("active", "done", "soon", "all"):
        p.click(f"[data-tab={tab}]"); p.wait_for_selector(f"[data-tab={tab}].active")
        retired_words(p, f"trips tab {tab}", hits)
    p.click(".ach-card:has-text('Coffee Crawl') [data-edit]"); p.wait_for_selector("#ach-form")
    retired_words(p, "trip editor", hits)
    p.click("#try"); p.wait_for_selector(".unlock")
    retired_words(p, "celebration preview", hits)
    p.wait_for_selector(".unlock", state="detached", timeout=5000)
    p.check("#ach-form [name=trackOn]")
    retired_words(p, "trip editor, tracking on", hits)
    p.keyboard.press("Escape"); p.wait_for_selector(".modal-back:has-text('Discard changes?')")
    retired_words(p, "discard question", hits)
    p.click(".modal-back:has-text('Discard changes?') [data-yes]"); p.wait_for_selector("#ach-form", state="detached")
    p.click("[data-tab=all]")
    p.click(".ach-card:has-text('Coffee Crawl') [data-check]"); p.wait_for_selector(".unlock")
    soft(first(".unlock-card small") == "✈️ Trip complete", f"celebration says {first('.unlock-card small')!r}")
    retired_words(p, "celebration", hits)
    p.click(".ach-card:has-text('Coffee Crawl') [data-check]"); p.wait_for_selector(".toast")
    soft(p.locator(".toast:has-text('Back in progress')").count() == 1, f"toasts: {p.locator('.toast').all_text_contents()}")
    retired_words(p, "back-in-progress toast", hits)
    p.click("#a-new"); p.wait_for_selector("#ach-form")
    retired_words(p, "new trip editor", hits)
    p.keyboard.press("Escape"); p.wait_for_selector("#ach-form", state="detached")

    # Travellers: the Departures board (with the old posts), a friend's passport and its popups, mine, editing
    go(p, "#/players"); p.wait_for_selector("#feed li:has-text('Maya')"); p.wait_for_selector("#feed li:has-text('Old Tour')")
    retired_words(p, "travellers", hits)
    go(p, "#/player/demo-maya"); p.wait_for_selector(".trophy-case [data-ach]")
    soft(p.text_content("#page-title") == "Maya's Passport", f"friend's title: {p.text_content('#page-title')!r}")
    retired_words(p, "Maya's passport", hits)
    p.click(".trophy-case [data-ach] >> nth=0"); p.wait_for_selector(".trophy-detail")
    retired_words(p, "patch popup", hits)
    p.keyboard.press("Escape")
    p.click("#pp-places .place-card >> nth=0"); p.wait_for_selector("#ro-visits")
    retired_words(p, "friend's destination", hits)
    p.keyboard.press("Escape")
    go(p, f"#/player/{me}"); p.wait_for_selector("#pp-activity li:has-text('Old Tour')")
    retired_words(p, "my passport", hits)
    go(p, "#/me"); p.wait_for_selector("#me-form")
    retired_words(p, "edit passport", hits)
    check(p.inner_text(".sidebar .brand").strip().endswith("My Town"), "brand changed")
    check(not hits and not wrong, " | ".join([f"{len(hits)} retired word(s) on screen"] + hits + wrong))  # one line: the runner prints only the first
    check(len(h.errors) == before, f"console errors: {h.errors[before:]}")


@test("F09 an old feed post shows in the new words; its saved text and a trip's saved points are kept")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    p.evaluate("""() => {
        const db = tq.store.db, me = tq.user.uid, now = Date.now();
        db.activity['old-1'] = { id: 'old-1', uid: me, type: 'achievement', icon: '🌮', text: 'unlocked “Taco Tour” (+50 pts)', at: now - 1000 };
        db.activity['old-2'] = { id: 'old-2', uid: me, type: 'achievement', icon: '🌶️', text: 'unlocked “Spice Lord”', at: now - 2000 };
        db.activity['old-3'] = { id: 'old-3', uid: me, type: 'goal', icon: '🎯', text: 'set a new goal: “Ramen Run”', at: now - 3000 };
        localStorage.setItem('tq-db-v1', JSON.stringify(db));
    }""")
    reload(p)
    go(p, "#/players"); p.wait_for_selector("#feed li:has-text('Taco Tour')")
    feed = p.locator("#feed .txt").all_text_contents()
    for want in ("completed the trip “Taco Tour” ✈️", "completed the trip “Spice Lord” ✈️", "planned a new trip: “Ramen Run”"):
        check(any(want in t for t in feed), f"feed doesn't show {want!r}: {feed}")
    check(not any("pts" in t or "unlocked" in t for t in feed), f"old words still shown: {feed}")
    stored = p.evaluate("tq.store.db.activity['old-1'].text")
    check(stored == "unlocked “Taco Tour” (+50 pts)", f"the saved post was rewritten: {stored!r}")
    go(p, f"#/player/{p.evaluate('tq.user.uid')}"); p.wait_for_selector("#pp-activity li:has-text('Taco Tour')")
    check("completed the trip “Taco Tour” ✈️" in p.text_content("#pp-activity"), f"passport feed: {p.text_content('#pp-activity')!r}")
    # A trip with points saved before F09 keeps them after an edit
    aid = add_achievement(p, "Fifty Points", points=50)
    go(p, "#/achievements"); reload(p)
    p.click(".ach-card:has-text('Fifty Points') [data-edit]"); p.wait_for_selector("#ach-form")
    p.fill("#ach-form [name=title]", "Fifty Points Renamed")
    p.click("#ach-form button[type=submit]")
    p.wait_for_selector(".ach-card:has-text('Fifty Points Renamed')")
    a = p.evaluate("id => tq.store.db.achievements[id]", aid)
    check(a["title"] == "Fifty Points Renamed" and a["points"] == 50, f"saved trip: title {a['title']!r}, points {a['points']!r}")
    # A new trip's post has no points
    p.click("[data-tab=all]"); p.click(".ach-card:has-text('Fifty Points Renamed') [data-check]")
    p.wait_for_function("() => Object.values(tq.store.db.activity).some(a => a.uid === tq.user.uid && a.text.includes('Fifty Points Renamed'))")
    post = [x["text"] for x in my_activity(p, "achievement") if "Renamed" in x["text"]][0]
    check(post == "completed the trip “Fifty Points Renamed” ✈️", f"new post: {post!r}")


# ---- F10 --------------------------------------------------------------------- #

@test("F10 a slow page shows the airplane loader, then the content; an error shows the error card")
def _(h: Harness):
    p = h.page()
    h.signup(p, name="Pilot")
    before = len(h.errors)
    p.evaluate(SLOW_LIST, 900)
    go(p, "#/achievements")
    p.wait_for_selector("#view .skeleton.loader-plane[role=status]", state="visible")
    d = p.evaluate("""() => { const l = document.querySelector('#view .loader-plane'), svg = l.querySelector('svg');
        return { hidden: svg?.getAttribute('aria-hidden'), path: svg?.querySelector('path')?.getAttribute('d'),
                 dash: svg && getComputedStyle(svg.querySelector('path')).strokeDasharray,
                 pins: svg ? svg.querySelectorAll('circle').length : 0,
                 plane: l.querySelector('.loader-jet')?.textContent, planeHidden: l.querySelector('.loader-jet')?.getAttribute('aria-hidden'),
                 cap: l.querySelector('.loader-cap')?.textContent, cards: l.querySelectorAll('.sk-card').length,
                 text: (c => { c.querySelectorAll('[aria-hidden=true]').forEach(n => n.remove()); return c.textContent.trim(); })(l.cloneNode(true)) }; }""")
    check(d["hidden"] == "true" and d["path"] == "M20,80 Q120,-10 220,80" and d["pins"] == 2, f"route: {d}")
    check(d["dash"] not in (None, "", "none"), f"route isn't dotted: {d}")
    check(d["plane"] == "✈️" and d["planeHidden"] == "true", f"plane: {d}")
    check(d["cap"] == "Boarding…" and d["text"] == "Boarding…" and d["cards"] == 0, f"caption: {d}")
    p.wait_for_selector("#a-list")
    check(p.locator("#view .skeleton").count() == 0, "loader stayed after the page drew")
    check(len(h.errors) == before, f"console errors: {h.errors[before:]}")
    # An error still replaces it with the error card (the router logs that error on purpose)
    p.evaluate("""() => { tq.store.list = () => new Promise((_, no) => setTimeout(() => no(new Error('Offline right now')), 400)); }""")
    go(p, "#/food")
    p.wait_for_selector("#view .loader-plane")
    p.wait_for_selector("#view :text(\"This page didn't load\")")  # W1: was 'Something broke loading this page'
    check(p.locator("#view .skeleton, #view .loader-plane").count() == 0, "loader still up after the error")


@test("F10 with reduce motion the plane rests still on the route")
def _(h: Harness):
    p = h.page(reduced_motion="reduce")
    h.signup(p, name="Still")
    p.evaluate(SLOW_LIST, 900)
    go(p, "#/achievements")
    p.wait_for_selector("#view .loader-plane .loader-jet", state="attached")
    a = p.evaluate("getComputedStyle(document.querySelector('#view .loader-jet')).animationName")
    check(a == "none", f"plane still animates: {a!r}")
    p.wait_for_selector("#a-list")


@test("F10 the loader doesn't scroll sideways on a 320 px phone")
def _(h: Harness):
    p = h.page()
    h.signup(p, name="Narrow")
    p.set_viewport_size({"width": 320, "height": 640})
    reload(p)
    p.evaluate(SLOW_LIST, 1200)
    go(p, "#/achievements")
    p.wait_for_selector("#view .loader-plane", state="visible")
    w = p.evaluate("[document.documentElement.scrollWidth, innerWidth]")
    check(w[0] <= w[1], f"page is {w[0]} px wide in a {w[1]} px window")
    p.wait_for_selector("#a-list")


# ---- W1 --------------------------------------------------------------------- #

# W1: words docs/BRIEF.md retires, words its tone rule bans, and developer talk (whole words, any case)
W1_WORDS = re.compile(r"\b(multiplayer|spots?|quest|xp|level|points|unlocked|leaderboard|please|firebase|readme)\b"
                      r"|visit\(s\)|something went wrong|something broke", re.I)


def w1_scan(p: Page, where: str, hits: list[str]) -> None:
    text = p.evaluate("document.body.innerText")
    for m in W1_WORDS.finditer(text):
        start, end = text.rfind("\n", 0, m.start()) + 1, text.find("\n", m.end())
        line = text[start:end if end >= 0 else len(text)]
        hits.append(f"{where}: {m.group(0)!r} in {line.strip()[:90]!r}")


@test("W1 no visible text uses a retired word")
def _(h: Harness):
    p = h.page()
    hits: list[str] = []
    before = len(h.errors)
    h.open(p); p.wait_for_selector("#mode-note:not(:empty)")
    w1_scan(p, "log-in screen", hits)
    p.click("[data-auth-tab=signup]")
    w1_scan(p, "sign-up screen", hits)
    p.fill("#auth-form [name=name]", "Wren")
    p.fill("#auth-form [name=email]", f"wren-{time.time_ns()}@example.test")
    p.fill("#auth-form [name=password]", "testpass123")
    p.click("#auth-submit")
    wait_ready(p)
    add_place(p, "Corner Cafe", status="visited", visits=[{"id": "v1", "date": "2026-12-01", "dish": "Latte", "note": "", "spent": 5, "rating": 4}])
    add_place(p, "Wish Bistro", status="wishlist")
    # A trip from a starter, saved through the form
    go(p, "#/achievements"); p.wait_for_selector("[data-tpl]")
    w1_scan(p, "trips, no trips yet", hits)
    p.click("[data-tpl] >> nth=0"); p.wait_for_selector("#ach-form")
    w1_scan(p, "starter trip form", hits)
    p.click("#ach-form button[type=submit]"); p.wait_for_selector(".ach-card")
    w1_scan(p, "trips", hits)
    p.evaluate("localStorage.setItem('tq-food-mode', 'map')")
    go(p, "#/food"); p.wait_for_selector("#food-map .place-pin")
    w1_scan(p, "food map", hits)
    p.click("[data-mode=list]"); p.wait_for_selector(".place-card")
    w1_scan(p, "logbook", hits)
    open_add_place(p)
    w1_scan(p, "add-destination form", hits)
    p.wait_for_timeout(200)  # the form sizes its small map after 120 ms (see F09's check)
    p.keyboard.press("Escape"); p.wait_for_selector("#place-form", state="detached")
    go(p, "#/wishlist"); p.wait_for_selector(".wish-row")
    w1_scan(p, "wishlist", hits)
    go(p, "#/players"); p.wait_for_selector("#feed li:has-text('Maya')")
    w1_scan(p, "travellers", hits)
    go(p, "#/player/demo-maya"); p.wait_for_selector("#pp-places .place-card")
    w1_scan(p, "Maya's passport", hits)
    go(p, "#/me"); p.wait_for_selector("#me-form")
    w1_scan(p, "edit passport", hits)
    check(not hits, " | ".join([f"{len(hits)} retired word(s) on screen"] + hits))  # one line: the runner prints only the first
    check(len(h.errors) == before, f"console errors: {h.errors[before:]}")


@test("W1 visit counts use real plurals")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    v = lambda i: {"id": f"v{i}", "date": f"2026-12-0{i}", "dish": "", "note": "", "spent": 0, "rating": 0}
    add_place(p, "Alpha Cafe", status="visited")
    add_place(p, "Bravo Cafe", status="visited", visits=[v(1)])
    add_place(p, "Charlie Cafe", status="visited", visits=[v(1), v(2)])
    list_mode(p); reload(p); p.wait_for_selector(".place-card")
    cards = {n: p.text_content(f".place-card:has-text('{n}')") for n in ("Alpha Cafe", "Bravo Cafe", "Charlie Cafe")}
    check("No visits yet" in cards["Alpha Cafe"] and not re.search(r"\b0 visit", cards["Alpha Cafe"]), f"0 visits: {cards['Alpha Cafe']!r}")
    check("unrated" not in cards["Alpha Cafe"].lower(), f"a card with no rating says so: {cards['Alpha Cafe']!r}")
    check(re.search(r"\b1 visit\b(?!s)", cards["Bravo Cafe"]) is not None, f"1 visit: {cards['Bravo Cafe']!r}")
    check("2 visits" in cards["Charlie Cafe"], f"2 visits: {cards['Charlie Cafe']!r}")
    check(not any("visit(s)" in t for t in cards.values()), f"cards: {cards}")
    # The details' History count and the delete question
    for name, badge, ask in (("Alpha Cafe", "0 visits · $0", "Delete “Alpha Cafe”?"),
                             ("Bravo Cafe", "1 visit · $0", "Delete “Bravo Cafe” and its 1 visit?"),
                             ("Charlie Cafe", "2 visits · $0", "Delete “Charlie Cafe” and its 2 visits?")):
        open_place(p, name)
        got = p.text_content(".modal h3.section-title .badge").strip()
        check(got == badge, f"{name} history says {got!r}, wanted {badge!r}")
        p.click("#del-place"); p.wait_for_selector(".modal-back:has-text('Are you sure?')")
        q = p.text_content(".modal-back:has-text('Are you sure?') .modal-body p").strip()
        check(q == ask, f"{name} delete question: {q!r}, wanted {ask!r}")
        p.click(".modal-back:has-text('Are you sure?') [data-no]")
        p.wait_for_selector(".modal-back:has-text('Are you sure?')", state="detached")
        p.keyboard.press("Escape"); p.wait_for_selector("#visit-form", state="detached")
    check(len(my_places(p)) == 3, "a place was deleted")


@test("W1 trips keep an old category")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    aid = add_achievement(p, "Mountain Day", category="Adventure")
    go(p, "#/achievements"); reload(p)
    p.wait_for_selector(".ach-card:has-text('Mountain Day')")
    new_cats = ["Food", "Drinks & coffee", "Explore", "With friends", "Cook at home", "Other"]
    opts = p.eval_on_selector_all("#a-cat option", "os => os.map(o => o.textContent)")
    check(all(c in opts for c in new_cats) and "Adventure" in opts, f"category filter offers {opts}")
    p.select_option("#a-cat", "Adventure")
    check(p.locator(".ach-card:has-text('Mountain Day')").count() == 1, "the Adventure filter hides the trip")
    p.click(".ach-card:has-text('Mountain Day') [data-edit]"); p.wait_for_selector("#ach-form")
    val = p.input_value("#ach-form [name=category]")
    check(val == "Adventure", f"edit form shows category {val!r}")
    dl = p.eval_on_selector_all("#ach-cats option", "os => os.map(o => o.value)")
    check(all(c in dl for c in new_cats) and "Adventure" in dl, f"edit form offers {dl}")
    p.click("#ach-form button[type=submit]"); p.wait_for_selector("#ach-form", state="detached")
    p.wait_for_selector(".toast:has-text('Saved')")
    saved = p.evaluate("id => tq.store.db.achievements[id].category", aid)
    check(saved == "Adventure", f"saved category became {saved!r}")


@test("W1 an old “logged a new spot” post reads “added a destination”; new posts say it too")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    got = p.evaluate("async () => (await import(new URL('js/players.js', location.href).href)).postText('logged a new spot: Uchi')")
    check(got == "added a destination: Uchi", f"postText gave {got!r}")
    p.evaluate("""() => {
        const db = tq.store.db, me = tq.user.uid;
        db.activity['old-spot'] = { id: 'old-spot', uid: me, type: 'place', icon: '🍣', text: 'logged a new spot: Uchi', at: Date.now() - 1000 };
        localStorage.setItem('tq-db-v1', JSON.stringify(db));
    }""")
    reload(p)
    go(p, "#/players"); p.wait_for_selector("#feed li:has-text('Uchi')")
    feed = p.locator("#feed .txt").all_text_contents()
    check(any("added a destination: Uchi" in t for t in feed) and not any("spot" in t for t in feed), f"feed: {feed}")
    check(p.evaluate("tq.store.db.activity['old-spot'].text") == "logged a new spot: Uchi", "the saved post was rewritten")
    # A new destination's post uses the new words
    go(p, "#/food"); open_add_place(p)
    p.fill("#place-form [name=name]", "Fresh Find")
    p.select_option("#place-form [name=status]", "visited")
    p.click("#place-form button[type=submit]"); p.wait_for_selector("#place-form", state="detached")
    posts = [a["text"] for a in my_activity(p, "place") if a["id"] != "old-spot"]
    check(posts == ["added a destination: Fresh Find"], f"new posts: {posts}")


@test("W1 dates use month names; Edit passport doesn't show the email")
def _(h: Harness):
    p = h.page()
    email = f"datey-{time.time_ns()}@example.test"
    h.signup(p, name="Datey", email=email)
    done_at = int(datetime(2026, 12, 9, 18, tzinfo=timezone.utc).timestamp() * 1000)
    add_achievement(p, "Done Trip", done=True, doneAt=done_at, firstUnlockedAt=done_at)
    month = re.compile(r"[A-Z][a-z]{2} \d{1,2}, \d{4}")
    numeric = re.compile(r"\d{1,2}/\d{1,2}/\d{2,4}")
    go(p, f"#/player/{p.evaluate('tq.user.uid')}"); p.wait_for_selector(".trophy-case [data-ach]")
    head = p.text_content(".profile-head")
    check(re.search(r"Joined " + month.pattern, head) and not numeric.search(head), f"passport header: {head!r}")
    p.click(".trophy-case [data-ach]"); p.wait_for_selector(".trophy-detail")
    t = p.text_content(".trophy-detail")
    check(re.search(r"Trip complete " + month.pattern, t) and not numeric.search(t), f"patch popup: {t!r}")
    p.keyboard.press("Escape")
    go(p, "#/achievements"); p.click("[data-tab=done]"); p.wait_for_selector(".ach-card:has-text('Done Trip')")
    chips = p.text_content(".ach-card:has-text('Done Trip') .meta")
    check(month.search(chips) and not numeric.search(chips), f"trip card: {chips!r}")
    go(p, "#/me"); p.wait_for_selector("#me-form")
    check(email not in p.inner_text("#view"), "Edit passport shows the email")


@test("W1 the map hint mentions right-click only with a mouse")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    p.wait_for_selector(".map-hint")
    got = " ".join(p.inner_text(".map-hint").split())
    check(got == "Click Drop pin here, or right-click the map, to add a destination", f"mouse hint: {got!r}")  # D3: 📍 is a drawn icon now
    m = h.page(is_mobile=True, has_touch=True, viewport={"width": 390, "height": 800})
    h.signup(m, name="Phone")
    m.wait_for_selector(".map-hint")
    got = " ".join(m.inner_text(".map-hint").split())
    check(got == "Tap Drop pin here to add a destination", f"touch hint: {got!r}")  # D3: 📍 is a drawn icon now



# ---- D1 --------------------------------------------------------------------- #

D1_STATUSES = {"visited": "Been there", "wishlist": "Want to try", "regular": "Common destination", "nope": "No return ticket"}


def _rgba(s: str) -> tuple[float, float, float, float]:
    m = re.match(r"rgba?\(([^)]+)\)", s.strip())
    if not m:
        raise AssertionError(f"can't read colour {s!r}")
    parts = [float(x) for x in re.split(r"[ ,/]+", m.group(1).strip()) if x]
    return (parts[0], parts[1], parts[2], parts[3] if len(parts) > 3 else 1.0)


def _over(fg: tuple, bg: tuple, opacity: float = 1.0) -> tuple:
    """fg (with its own alpha times the element's opacity) painted over an opaque bg."""
    a = fg[3] * opacity
    return tuple(fg[i] * a + bg[i] * (1 - a) for i in range(3)) + (1.0,)


def _lum(c: tuple) -> float:
    ch = [v / 255 for v in c[:3]]
    ch = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in ch]
    return 0.2126 * ch[0] + 0.7152 * ch[1] + 0.0722 * ch[2]


def contrast(fg: str | tuple, bg: str | tuple) -> float:
    b = _rgba(bg) if isinstance(bg, str) else bg
    f = _rgba(fg) if isinstance(fg, str) else fg
    f = _over(f, b)
    hi, lo = sorted((_lum(f), _lum(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


D1_COLOURS = """() => {
  const probe = (prop, v, parent = document.body) => { const d = document.createElement('div'); d.style[prop] = v; parent.append(d);
    const c = getComputedStyle(d)[prop]; d.remove(); return c; };
  const t = {}; for (const n of ['--ink', '--ink-2', '--page', '--paper']) t[n] = probe('color', `var(${n})`);
  const btn = (cls) => { const b = document.createElement('button'); b.className = cls; b.textContent = 'Test';
    document.querySelector('#view').append(b); const s = getComputedStyle(b); const r = [s.color, s.backgroundColor]; b.remove(); return r; };
  const add = document.querySelector('#add-place'), as = add && getComputedStyle(add);
  const stamps = [...document.querySelectorAll('.place-card .stamp')].map(e => { const s = getComputedStyle(e);
    return { cls: e.className, color: s.color, opacity: +s.opacity, px: parseFloat(s.fontSize),
             bg: getComputedStyle(e.closest('.place-card')).backgroundColor }; });
  return { t, primary: btn('btn btn-primary'), danger: btn('btn btn-danger'), add: as && [as.color, as.backgroundColor], stamps };
}"""


@test("D1 every status shows its stamp")
def _(h: Harness):
    p = h.page()
    h.signup(p, name="Stamper")
    for k in D1_STATUSES:
        add_place(p, f"Stamp {k}", status=k)
    add_place(p, "Stamp unknown", status="bogus")
    add_place(p, "Stamp blank", status="")
    list_mode(p); reload(p)
    p.wait_for_selector(".place-card")
    for k, label in D1_STATUSES.items():
        st = p.locator(f".place-card:has-text('Stamp {k}') .stamp")
        check(st.count() == 1, f"{k}: {st.count()} stamps")
        cls = (st.get_attribute("class") or "").split()
        check(f"stamp-{k}" in cls, f"{k}: stamp classes {cls}")
        check(label in (st.text_content() or ""), f"{k}: stamp reads {st.text_content()!r}")  # the words, not the CSS capitals
    for name in ("Stamp unknown", "Stamp blank"):
        card = p.locator(f".place-card:has-text('{name}')")
        check(card.locator(".stamp").count() == 0, f"{name} has a stamp")
        empty = card.locator(".chip, .stamp").evaluate_all("els => els.filter(e => !e.textContent.trim()).length")
        check(empty == 0, f"{name} has {empty} empty chips")
    # A friend's passport uses the same stamp (Maya's Franklin Barbecue is Want to try)
    go(p, "#/player/demo-maya")
    p.wait_for_selector(".place-card:has-text('Franklin Barbecue')")
    st = p.locator(".place-card:has-text('Franklin Barbecue') .stamp.stamp-wishlist")
    check(st.count() == 1 and "Want to try" in (st.text_content() or ""), "Maya's Franklin Barbecue has no Want to try stamp")


@test("D1 only the three passport fonts load")
def _(h: Harness):
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    links = re.findall(r'href="(https://fonts\.googleapis\.com/css2[^"]*)"', html)
    check(len(links) == 1, f"{len(links)} Google Fonts links")
    fams = sorted(re.findall(r"family=([^:&]+)", links[0]))
    check(fams == ["Fraunces", "IBM+Plex+Mono", "IBM+Plex+Sans"], f"families: {fams}")
    for bad in ("Baloo", "Nunito", "Oswald", "Space+Mono", "Space Mono"):
        check(bad not in html, f"index.html still mentions {bad}")
    css = (ROOT / "css" / "styles.css").read_text(encoding="utf-8")
    for bad in ("Baloo", "Nunito", "Oswald", "Space Mono"):
        check(bad not in css, f"styles.css still mentions {bad}")


@test("D1 text contrast is at least 4.5:1, light and dark")
def _(h: Harness):
    for scheme in ("light", "dark"):
        p = h.page(color_scheme=scheme)
        h.signup(p, name="Reader")
        for k in D1_STATUSES:
            add_place(p, f"Ink {k}", status=k)
        list_mode(p); reload(p)
        p.wait_for_selector(".place-card .stamp")
        c = p.evaluate(D1_COLOURS)
        t = c["t"]
        pairs = [("--ink on --page", t["--ink"], t["--page"]), ("--ink on --paper", t["--ink"], t["--paper"]),
                 ("--ink-2 on --page", t["--ink-2"], t["--page"]), ("--ink-2 on --paper", t["--ink-2"], t["--paper"]),
                 ("primary button", *c["primary"]), ("danger button", *c["danger"]), ("add button", *c["add"])]
        for name, fg, bg in pairs:
            r = contrast(fg, bg)
            check(r >= 4.5, f"{scheme}: {name} is {r:.2f}:1 ({fg} on {bg})")
        check(len(c["stamps"]) == 4, f"{scheme}: {len(c['stamps'])} stamps")
        for s in c["stamps"]:
            bg = _rgba(s["bg"])
            fg = _over(_rgba(s["color"]), bg, s["opacity"])
            r = contrast(fg, bg)
            check(r >= 4.5, f"{scheme}: {s['cls']} text is {r:.2f}:1 ({s['color']} at opacity {s['opacity']} on {s['bg']})")


D1_ROUTES = ["#/wishlist", "#/achievements", "#/players", "#/player/demo-maya", "#/me"]


@test("D1 no sideways scroll at 320 px, light and dark")
def _(h: Harness):
    width = "[document.documentElement.scrollWidth, innerWidth]"
    for scheme in ("light", "dark"):
        p = h.page(color_scheme=scheme, viewport={"width": 320, "height": 640})
        h.open(p)
        p.wait_for_selector("#auth-screen:not([hidden])")
        w = p.evaluate(width)
        check(w[0] <= w[1], f"{scheme} sign-in: {w[0]} px wide in a {w[1]} px window")
        h.signup(p, name="Narrowest")
        add_place(p, "A Very Long Destination Name That Keeps Going", status="regular", tags=["date night", "cheap eats"],
                  address="12345 Extraordinarily Long Boulevard Name, Austin, Texas")
        p.wait_for_selector("#food-map")
        w = p.evaluate(width)
        check(w[0] <= w[1], f"{scheme} #/food map: {w[0]} px wide in a {w[1]} px window")
        list_mode(p); reload(p)
        p.wait_for_selector(".place-card")
        w = p.evaluate(width)
        check(w[0] <= w[1], f"{scheme} #/food list: {w[0]} px wide in a {w[1]} px window")
        for route in D1_ROUTES:
            go(p, route)
            p.wait_for_timeout(250)
            w = p.evaluate(width)
            check(w[0] <= w[1], f"{scheme} {route}: {w[0]} px wide in a {w[1]} px window")


@test("D1 colour swatches are named, and a colour that isn't offered still shows")
def _(h: Harness):
    p = h.page()
    h.signup(p)
    add_place(p, "Old Pink", color="#ff4f8b")
    list_mode(p); reload(p)
    p.wait_for_selector(".place-card:has-text('Old Pink')")
    style = p.get_attribute(".place-card:has-text('Old Pink')", "style") or ""
    check("#ff4f8b" in style, f"saved colour was changed: {style!r}")
    hexy = re.compile(r"#?[0-9a-f]{3,8}", re.I)

    def swatches(sel):
        got = p.eval_on_selector_all(sel, "els => els.map(e => [e.getAttribute('aria-label'), e.dataset.col])")
        check(len(got) >= 6, f"{sel}: only {len(got)} swatches")
        bad = [g for g in got if not (g[0] or "").strip() or hexy.fullmatch(g[0].strip())]
        check(not bad, f"{sel}: unnamed swatches {bad}")
        check(len({g[0] for g in got}) == len(got), f"{sel}: names repeat {got}")
        check("#ff4f8b" not in [g[1] for g in got], f"{sel}: still offers the old candy pink")
        return got

    open_add_place(p)
    swatches("#place-form [data-col]")
    p.click("#place-form [data-cancel]")
    p.evaluate("async () => { await tq.store.saveProfile(tq.user.uid, { color: '#ff4f8b' }); tq.profile.color = '#ff4f8b'; }")
    go(p, "#/me"); p.wait_for_selector("#me-form")
    swatches("#me-form [data-col]")
    check(p.input_value("#me-form [name=color]") == "#ff4f8b", "the custom colour input lost the saved colour")


# ---- D2 · App shell (with UX3, UX5) ------------------------------------------ #

# Where the menu's links are: count, row/column, on screen, tall enough, labels not cut off.
D2_NAV = """() => {
    const shown = (el) => el.getClientRects().length > 0 && getComputedStyle(el).visibility !== 'hidden';
    const links = [...document.querySelectorAll('#sidebar .nav-link')].filter(shown);
    const r = links.map(a => a.getBoundingClientRect());
    const nav = document.querySelector('#sidebar').getBoundingClientRect();
    const fits = links.every((a, i) => {
        const label = a.querySelector('.nav-label') || a.lastElementChild;
        const rg = document.createRange(); rg.selectNodeContents(label);
        const t = rg.getBoundingClientRect();
        return t.left >= r[i].left - .5 && t.right <= r[i].right + .5;
    });
    return { n: links.length, routes: links.map(a => a.dataset.route),
             tops: r.map(x => Math.round(x.top)), lefts: r.map(x => Math.round(x.left)), heights: r.map(x => x.height),
             onScreen: r.every(x => x.left >= -.5 && x.right <= innerWidth + .5 && x.top >= -.5 && x.bottom <= innerHeight + .5),
             labelsFit: fits, nav: [nav.left, nav.top, nav.right, nav.bottom], vw: innerWidth, vh: innerHeight };
}"""

NAV_ROUTES = ["food", "wishlist", "achievements", "players", "me"]


def menu_button_gone(p: Page) -> bool:
    """D2: the ☰ / ✕ button is not on screen and can't be reached with Tab."""
    return p.locator("#menu-toggle").count() == 0 or not p.is_visible("#menu-toggle")


@test("D2 below 768 px the menu is a bottom tab bar with 5 links; no ☰ button or avatar")
def _(h: Harness):
    p = h.page(viewport={"width": 390, "height": 844})
    h.signup(p)
    before = len(h.errors)
    nav = p.evaluate(D2_NAV)
    check(nav["n"] == 5 and nav["routes"] == NAV_ROUTES, f"tab bar links: {nav['routes']}")
    check(nav["onScreen"], f"a tab isn't on screen: tops {nav['tops']} lefts {nav['lefts']}")
    check(len(set(nav["tops"])) == 1, f"tabs aren't in one row: tops {nav['tops']}")
    left, top, right, bottom = nav["nav"]
    check(abs(bottom - nav["vh"]) <= 1 and left <= 0 and right >= nav["vw"], f"tab bar isn't along the bottom: {nav['nav']}")
    check(min(nav["heights"]) >= 44, f"tabs shorter than 44 px: {nav['heights']}")
    check(nav["labelsFit"], "a tab label is cut off")
    check(menu_button_gone(p), "the ☰ menu button is still on screen")
    check(not p.is_visible("#me-btn"), "the top-bar avatar still shows on a phone")
    cur = lambda: p.eval_on_selector_all(".nav-link[aria-current=page]", "els => els.map(e => e.dataset.route)")
    check(cur() == ["food"], f"aria-current on {cur()}")
    p.click(".nav-link[data-route=wishlist]")
    try:
        p.wait_for_function("() => document.querySelector('.nav-link[data-route=wishlist]').getAttribute('aria-current') === 'page'", timeout=3000)
    except Exception:
        pass
    check(p.evaluate("location.hash") == "#/wishlist" and cur() == ["wishlist"], f"aria-current after a tap on Wishlist: {cur()}")
    # Nothing hides behind the bar: the end of a long page, and a toast.
    for i in range(12):
        p.evaluate("i => tq.log('visit', '🌮', 'had tacos ' + i)", i)
    go(p, "#/players"); p.wait_for_selector("#feed li:has-text('had tacos 11')")
    p.evaluate("scrollTo(0, document.documentElement.scrollHeight)"); p.wait_for_timeout(150)
    end, bar = p.evaluate("() => [document.querySelector('#view .page').getBoundingClientRect().bottom, document.querySelector('#sidebar').getBoundingClientRect().top]")
    check(end <= bar + 1, f"the end of the page ({end}) is behind the tab bar (top {bar})")
    go(p, "#/me"); p.wait_for_selector("#me-form")
    p.click("#me-form [type=submit]"); p.wait_for_selector(".toast")
    p.wait_for_timeout(400)  # the toast slides up 40 px as it appears
    t, bar = p.evaluate("() => [document.querySelector('.toast').getBoundingClientRect().bottom, document.querySelector('#sidebar').getBoundingClientRect().top]")
    check(t <= bar, f"the toast ({t}) is behind the tab bar (top {bar})")
    check(len(h.errors) == before, f"console errors: {h.errors[before:]}")


@test("D2 at 1280 px the sidebar shows with no ☰/✕; its collapse button is in it and remembered")
def _(h: Harness):
    p = h.page(viewport={"width": 1280, "height": 800})
    h.signup(p)
    nav = p.evaluate(D2_NAV)
    check(nav["n"] == 5 and nav["onScreen"], f"sidebar links: {nav['routes']} on screen {nav['onScreen']}")
    check(len(set(nav["lefts"])) == 1 and len(set(nav["tops"])) == 5 and nav["tops"] == sorted(nav["tops"]),
          f"links aren't stacked: tops {nav['tops']} lefts {nav['lefts']}")
    left, top, right, bottom = nav["nav"]
    check(bottom - top > 400 and right - left < 400 and left <= 0, f"the sidebar isn't down the left: {nav['nav']}")
    check(nav["labelsFit"], "a sidebar label is cut off")
    check(menu_button_gone(p), "a ☰/✕ menu button shows in the top bar")
    check(p.is_visible("#me-btn"), "the top-bar avatar is gone on desktop")
    collapse = p.locator("#sidebar button[aria-label='Collapse menu']")
    check(collapse.count() == 1 and collapse.is_visible(), "no Collapse menu button inside the sidebar")
    check(collapse.get_attribute("aria-expanded") == "true", "Collapse menu isn't aria-expanded=true")
    wide = right - left
    body = lambda: p.evaluate("document.body.classList.contains('menu-collapsed')")
    collapse.click()
    check(body(), "body isn't marked collapsed")
    expand = p.locator("#sidebar button[aria-label='Expand menu']")
    check(expand.count() == 1 and expand.is_visible() and expand.get_attribute("aria-expanded") == "false", "no Expand menu button after collapsing")
    reload(p)
    check(body(), "collapsed menu wasn't remembered")
    rail = p.evaluate(D2_NAV)
    check(rail["n"] == 5 and rail["nav"][2] - rail["nav"][0] < 100 < wide, f"rail width {rail['nav'][2] - rail['nav'][0]} (open {wide})")
    check(p.evaluate("document.querySelector('#view').getBoundingClientRect().left") < 100 + 40, "content didn't move over for the rail")
    names = [p.locator(f".nav-link[data-route={r}]").evaluate("a => a.innerText.trim()") for r in ("food", "wishlist", "achievements", "players", "me")]
    check(names == ["Map", "Wishlist", "Trips", "Travellers", "Passport"], f"rail links lost their names: {names}")
    expand.click()
    reload(p)
    check(not body() and collapse.is_visible(), "expanded menu wasn't remembered")


@test("D2 the Passport tab opens my passport with Edit passport; Log out sits at its foot on phones only")
def _(h: Harness):
    for width in (390, 1280):
        p = h.page(viewport={"width": width, "height": 844})
        h.signup(p, name="Dana")
        me = p.evaluate("tq.user.uid")
        before = len(h.errors)
        p.click(".nav-link[data-route=me]")
        p.wait_for_function("id => location.hash === '#/player/' + id && !!document.querySelector('.profile-head')", arg=me)
        check(p.text_content("#page-title") == "My Passport", f"{width}px title: {p.text_content('#page-title')!r}")
        edit = p.locator(".profile-head a:has-text('Edit passport')")
        check(edit.count() == 1 and edit.get_attribute("href") == "#/me", f"{width}px: no Edit passport link to #/me")
        out = p.locator("#view button:has-text('Log out')")
        if width == 390:
            check(out.count() == 1 and out.is_visible(), "no Log out at the foot of my passport on a phone")
            foot = out.locator("xpath=..").inner_text()
            check("local demo" in foot.lower(), f"the demo badge isn't next to Log out: {foot!r}")
            go(p, "#/player/demo-maya"); p.wait_for_selector(".profile-head:has-text('Maya')")
            check(p.locator("#view button:has-text('Log out')").count() == 0, "a friend's passport shows Log out")
            go(p, f"#/player/{me}"); p.wait_for_selector(".profile-head:has-text('Dana')")
            p.click("#view button:has-text('Log out')")
            p.wait_for_selector("#auth-screen:not([hidden])")
        else:
            check(out.count() == 0 or not out.is_visible(), "the phone-only Log out shows on desktop")
            check(p.is_visible("#logout-btn") and p.is_visible("#backend-badge"), "Log out and the badge left the sidebar")
        check(len(h.errors) == before, f"{width}px console errors: {h.errors[before:]}")


@test("D2 the due badge shows on the Trips tab on phones")
def _(h: Harness):
    p = h.page(viewport={"width": 390, "height": 844})
    h.signup(p)
    add_achievement(p, "Soon", dueDate=day(p, 1))
    reload(p)
    p.wait_for_function("() => !document.querySelector('#due-badge').hidden")
    b = p.locator("#due-badge").bounding_box()
    t = p.locator(".nav-link[data-route=achievements]").bounding_box()
    check(b is not None and b["width"] > 0 and p.inner_text("#due-badge") == "1", f"badge: {b}")
    mid = b["x"] + b["width"] / 2
    check(t["x"] <= mid <= t["x"] + t["width"], f"badge (x {mid}) isn't on the Trips tab ({t['x']}–{t['x'] + t['width']})")
    check(b["y"] >= 0 and b["y"] + b["height"] <= 844 and b["x"] >= 0 and b["x"] + b["width"] <= 390, f"badge off screen: {b}")


@test("D2 no sideways scroll at 320 px with the tab bar, and every tab label fits")
def _(h: Harness):
    p = h.page(viewport={"width": 320, "height": 640})
    width = "[document.documentElement.scrollWidth, innerWidth]"
    h.open(p); p.wait_for_selector("#auth-screen:not([hidden])")
    w = p.evaluate(width)
    check(w[0] <= w[1], f"sign-in: {w[0]} px wide in a {w[1]} px window")
    h.signup(p, name="Narrow")
    me = p.evaluate("tq.user.uid")
    for route in ["#/food", "#/wishlist", "#/achievements", "#/players", f"#/player/{me}", "#/player/demo-maya", "#/me"]:
        go(p, route); p.wait_for_timeout(250)
        w = p.evaluate(width)
        check(w[0] <= w[1], f"{route}: {w[0]} px wide in a {w[1]} px window")
        nav = p.evaluate(D2_NAV)
        check(nav["n"] == 5 and nav["onScreen"] and nav["labelsFit"], f"{route}: tab bar {nav['routes']} on screen {nav['onScreen']} labels fit {nav['labelsFit']}")


@test("UX3 the sign-in screen has no endless animation (the logo bob is gone)")
def _(h: Harness):
    p = h.page()
    h.open(p); p.wait_for_selector("#auth-screen:not([hidden])")
    p.wait_for_timeout(200)
    logo = p.evaluate("() => { const e = document.querySelector('.auth-logo'); return e ? getComputedStyle(e).animationName : null; }")
    check(logo in (None, "none"), f".auth-logo still animates: {logo}")
    endless = p.evaluate("""() => [...document.querySelectorAll('*')]
        .filter(el => el.getClientRects().length && getComputedStyle(el).animationIterationCount.split(',').some(v => v.trim() === 'infinite'))
        .map(el => el.tagName.toLowerCase() + (el.id ? '#' + el.id : '') + (el.className && typeof el.className === 'string' ? '.' + el.className.trim().replace(/\\s+/g, '.') : ''))""")
    check(not endless, f"endless animation on the sign-in screen: {endless}")


@test("UX5 every screen sets its own tab title ending “ · My Town”")
def _(h: Harness):
    p = h.page()
    h.open(p); p.wait_for_selector("#auth-screen:not([hidden])")
    check(p.title() == "My Town", f"sign-in tab title: {p.title()!r}")
    h.signup(p, name="Dana")
    me = p.evaluate("tq.user.uid")
    want = [("#/food", "Food Map"), ("#/wishlist", "Wishlist"), ("#/achievements", "Trips"), ("#/players", "Travellers"),
            (f"#/player/{me}", "My Passport"), ("#/player/demo-maya", "Maya's Passport"), ("#/me", "Edit passport")]
    seen = []
    for route, title in want:
        go(p, route)
        try:
            p.wait_for_function("t => document.title === t", arg=f"{title} · My Town", timeout=3000)
        except Exception:
            pass
        seen.append(p.title())
        check(p.title() == f"{title} · My Town", f"{route}: tab title {p.title()!r}")
        check(p.text_content("#page-title") == title, f"{route}: page title {p.text_content('#page-title')!r}")
    check(len(set(seen)) == len(seen), f"two screens share a title: {seen}")
    p.evaluate("tq.store.signOut()"); p.wait_for_selector("#auth-screen:not([hidden])")
    check(p.title() == "My Town", f"after logging out: {p.title()!r}")


@test("UX5 hover styles apply only with a mouse (every :hover is inside @media (hover: hover))")
def _(h: Harness):
    p = h.page()
    h.open(p); p.wait_for_selector("#auth-screen:not([hidden])")
    bare = p.evaluate("""() => {
        const sheet = [...document.styleSheets].find(s => (s.href || '').endsWith('css/styles.css'));
        if (!sheet) return ['styles.css not found'];
        const out = [];
        const walk = (rules, hover) => {
            for (const r of rules) {
                if (r instanceof CSSMediaRule) walk(r.cssRules, hover || /\\(\\s*hover\\s*:\\s*hover\\s*\\)/.test(r.media.mediaText));
                else if (r.cssRules && r.cssRules.length) walk(r.cssRules, hover);
                if (r.selectorText && r.selectorText.includes(':hover') && !hover) out.push(r.selectorText);
            }
        };
        walk(sheet.cssRules, false);
        return out;
    }""")
    check(not bare, f":hover outside @media (hover: hover): {bare}")



# ---- D3 · Food Map and Logbook ------------------------------------------------ #

def d3_places(p: Page) -> None:
    """A few places in every status, one with notes, tags, two visits and a heart."""
    add_place(p, "Veracruz All Natural", status="visited", color="#2d6e73", emoji="🌮", favorite=True, rating=5,
              notes="Migas taco. That's it. That's the note.", tags=["breakfast", "cheap eats"],
              visits=[{"id": "v1", "date": "2026-12-09", "dish": "Migas", "note": "", "spent": 9, "rating": 5},
                      {"id": "v2", "date": "2026-11-02", "dish": "", "note": "", "spent": 0, "rating": 0}])
    add_place(p, "Franklin Barbecue", status="wishlist", lat=30.2701, lng=-97.7313)
    add_place(p, "Uchi", status="regular", lat=30.2577, lng=-97.7612)
    add_place(p, "Sad Salad", status="nope", lat=30.2800, lng=-97.7500)


D3_TABBAR_TOP = "() => document.querySelector('#sidebar').getBoundingClientRect().top"
D3_WIDTH = "[document.documentElement.scrollWidth, innerWidth]"


@test("D3 on a phone the food map starts high and fills down to the tab bar; no sideways scroll")
def _(h: Harness):
    for w, ht in ((390, 844), (320, 640)):
        p = h.page(viewport={"width": w, "height": ht})
        h.signup(p, name="Mapper")
        d3_places(p); reload(p)
        p.wait_for_selector("#food-map .place-pin"); p.wait_for_timeout(300)
        m = p.evaluate("() => { const r = document.querySelector('#food-map').getBoundingClientRect(); return [r.top, r.bottom, r.height]; }")
        bar = p.evaluate(D3_TABBAR_TOP)
        if w == 390:
            check(m[0] <= 220, f"{w}px: the map starts {m[0]:.0f} px down (want 220 or less)")
        check(m[1] <= bar + 2, f"{w}px: the map's bottom ({m[1]:.0f}) is behind the tab bar (top {bar:.0f})")
        check(bar - m[1] <= 24, f"{w}px: the map stops {bar - m[1]:.0f} px above the tab bar; it should fill down to it")
        check(m[2] >= 320, f"{w}px: the map is only {m[2]:.0f} px tall")
        sw = p.evaluate(D3_WIDTH)
        check(sw[0] <= sw[1], f"{w}px map: {sw[0]} px wide in a {sw[1]} px window")
        list_mode(p); reload(p); p.wait_for_selector(".place-card")
        sw = p.evaluate(D3_WIDTH)
        check(sw[0] <= sw[1], f"{w}px Logbook: {sw[0]} px wide in a {sw[1]} px window")
    # Desktop: the map runs to the bottom of the window
    p = h.page(viewport={"width": 1280, "height": 800})
    h.signup(p, name="Desk")
    p.wait_for_selector("#food-map"); p.wait_for_timeout(200)
    bottom = p.evaluate("document.querySelector('#food-map').getBoundingClientRect().bottom")
    check(760 <= bottom <= 800, f"1280px: the map ends at {bottom:.0f} in an 800 px window")


@test("D3 each Logbook card is a visa page: one status stamp at the top right, and a last-visit entry line")
def _(h: Harness):
    p = h.page(viewport={"width": 390, "height": 844})
    h.signup(p, name="Visa")
    d3_places(p)
    list_mode(p); reload(p)
    p.wait_for_selector(".place-card")
    names = {"visited": "Veracruz All Natural", "wishlist": "Franklin Barbecue", "regular": "Uchi", "nope": "Sad Salad"}
    for k, name in names.items():
        card = p.locator(f".place-card:has-text({json.dumps(name)})")
        st = card.locator(".stamp")
        check(st.count() == 1, f"{name}: {st.count()} stamps")
        check(f"stamp-{k}" in (st.get_attribute("class") or "").split(), f"{name}: stamp classes {st.get_attribute('class')}")
        c, s = card.bounding_box(), st.bounding_box()
        check(s["x"] + s["width"] / 2 > c["x"] + c["width"] / 2 and s["y"] < c["y"] + c["height"] / 2,
              f"{name}: the stamp isn't at the card's top right (card {c}, stamp {s})")
    vera = p.locator(".place-card:has-text('Veracruz All Natural')")
    entry = vera.locator(".visa-entry")
    check(entry.count() == 1, "no last-visit entry line on a destination with visits")
    text = " ".join((entry.text_content() or "").split())
    want = p.evaluate("new Date('2026-12-09T12:00:00').toLocaleDateString(undefined, { month: 'short', day: 'numeric', year: 'numeric' })")
    check("Last visit" in text and want in text and "2 visits" in text, f"entry line reads {text!r}")
    style = entry.evaluate("e => { const s = getComputedStyle(e); return [s.fontFamily, s.borderTopStyle]; }")
    check("Mono" in style[0] or "mono" in style[0], f"entry line font: {style[0]}")
    check(style[1] == "dashed", f"entry line rule: {style[1]}")
    note = vera.locator(".visa-note")
    check(note.count() == 1 and note.evaluate("e => getComputedStyle(e).fontStyle") == "italic", "the notes aren't in italics")
    check(vera.locator(".fav").count() == 1, "the favourite heart is gone")
    franklin = p.locator(".place-card:has-text('Franklin Barbecue')")
    check("No visits yet" in (franklin.text_content() or ""), "a destination with no visits doesn't say No visits yet")
    check(not h.errors, f"console errors: {h.errors}")


@test("D3 the round Add button on phones, the text button on desktop; toasts stay clear of it")
def _(h: Harness):
    p = h.page(viewport={"width": 390, "height": 844})
    h.signup(p, name="Adder")
    p.wait_for_selector("#food-map")
    add = p.get_by_role("button", name="Add a destination", exact=True)
    check(add.count() == 1 and add.is_visible(), "no visible button named Add a destination")
    check(add.get_attribute("id") == "add-place", f"the round button isn't #add-place: {add.get_attribute('id')}")
    b = add.bounding_box()
    bar = p.evaluate(D3_TABBAR_TOP)
    check(48 <= b["width"] <= 64 and abs(b["width"] - b["height"]) <= 1, f"the Add button isn't round: {b}")
    check(b["y"] + b["height"] <= bar - 4, f"the Add button ({b['y'] + b['height']:.0f}) isn't above the tab bar ({bar:.0f})")
    check(b["x"] + b["width"] > 390 - 40, f"the Add button isn't at the right: {b}")
    radius = add.evaluate("e => getComputedStyle(e).borderRadius")
    check(radius in ("50%", "999px", "9999px") or float(radius.rstrip("px") or 0) >= 24, f"Add button radius {radius}")
    p.evaluate("() => import('./js/ui.js').then(m => m.toast('A message about something that happened', 4000))")
    p.wait_for_selector(".toast"); p.wait_for_timeout(400)
    t = p.locator(".toast").bounding_box()
    overlap = not (t["x"] + t["width"] <= b["x"] or b["x"] + b["width"] <= t["x"] or t["y"] + t["height"] <= b["y"] or b["y"] + b["height"] <= t["y"])
    check(not overlap, f"the toast {t} covers the Add button {b}")
    add.click()
    p.wait_for_selector("#place-form")
    p.wait_for_timeout(200)  # the form sizes its small map after 120 ms (see F09: closing sooner throws)
    p.keyboard.press("Escape"); p.wait_for_selector("#place-form", state="detached")
    d = h.page(viewport={"width": 1280, "height": 800})
    h.signup(d, name="Desk")
    d.wait_for_selector("#food-map")
    add = d.get_by_role("button", name="Add a destination", exact=True)
    check(add.count() == 1 and add.is_visible(), "no Add a destination button on desktop")
    check("Add a destination" in add.inner_text(), f"the desktop button reads {add.inner_text()!r}")
    check(add.evaluate("e => !!e.closest('.toolbar')"), "the desktop Add button isn't in the toolbar")
    b = add.bounding_box()
    check(b["width"] > 2 * b["height"], f"the desktop Add button isn't a text button: {b}")
    check(not h.errors, f"console errors: {h.errors}")


D3_ROW = """() => {
    const els = ['[data-mode=map]', '[data-mode=list]', '#f-q', '#f-toggle'].map(s => document.querySelector(s));
    const r = els.map(e => e.getBoundingClientRect());
    return { mids: r.map(x => Math.round(x.top + x.height / 2)), hs: r.map(x => x.height), ws: r.map(x => x.width),
             right: Math.max(...r.map(x => x.right)), vw: innerWidth };
}"""


@test("D3 on phones Map, Logbook, search and Filters share one row, with names and 44 px targets")
def _(h: Harness):
    for w in (390, 320):
        p = h.page(viewport={"width": w, "height": 740})
        h.signup(p, name="Rowan")
        p.wait_for_selector("#food-map")
        for name in ("Map", "Logbook"):
            b = p.locator(".toolbar").get_by_role("button", name=name, exact=True)
            check(b.count() == 1 and b.is_visible(), f"{w}px: no {name} button with that name in the controls")
        check(p.locator("[data-mode=map]").get_attribute("aria-pressed") == "true", f"{w}px: Map isn't pressed")
        check(p.locator("[data-mode=list]").get_attribute("aria-pressed") == "false", f"{w}px: Logbook is pressed")
        f = p.locator(".toolbar").get_by_role("button", name=re.compile(r"^Filters"))
        check(f.count() == 1 and f.get_attribute("id") == "f-toggle", f"{w}px: Filters has no accessible name")
        row = p.evaluate(D3_ROW)
        check(max(row["mids"]) - min(row["mids"]) <= 3, f"{w}px: the controls aren't in one row: middles {row['mids']}")
        check(min(row["hs"]) >= 44 and min(row["ws"]) >= 44, f"{w}px: a control is under 44 px: {row['hs']} x {row['ws']}")
        check(row["right"] <= row["vw"], f"{w}px: the row runs off the screen ({row['right']})")
        sw = p.evaluate(D3_WIDTH)
        check(sw[0] <= sw[1], f"{w}px: {sw[0]} px wide in a {sw[1]} px window")
        p.click("[data-mode=list]")
        check(p.locator("[data-mode=list]").get_attribute("aria-pressed") == "true", f"{w}px: Logbook isn't pressed after a tap")
    d = h.page(viewport={"width": 1280, "height": 800})
    h.signup(d, name="Desk")
    d.wait_for_selector("#food-map")
    for sel, word in (("[data-mode=map]", "Map"), ("[data-mode=list]", "Logbook"), ("#f-toggle", "Filters")):
        check(word in d.inner_text(sel), f"1280px: {sel} doesn't show its word: {d.inner_text(sel)!r}")
        check(d.locator(f"{sel} svg.icon").count() == 1, f"1280px: {sel} has no drawn icon")


D3_PINS = """() => [...document.querySelectorAll('#food-map .leaflet-marker-icon')].map(m => {
    const pin = m.querySelector('.place-pin'), r = (pin || m).getBoundingClientRect(), mr = m.getBoundingClientRect();
    return { title: m.title, w: r.width, h: r.height, mh: mr.height, bg: pin && getComputedStyle(pin).backgroundColor };
})"""


@test("D3 pins are small stamps in the place's own colour; the tiles get a paper tint, the pins don't")
def _(h: Harness):
    for scheme in ("light", "dark"):
        p = h.page(viewport={"width": 390, "height": 844}, color_scheme=scheme)
        h.signup(p, name="Pinner")
        d3_places(p); reload(p)
        p.wait_for_selector("#food-map .place-pin"); p.wait_for_timeout(200)
        pins = p.evaluate(D3_PINS)
        check(len(pins) == 4, f"{scheme}: {len(pins)} pins")
        for x in pins:
            check(24 <= x["w"] <= 34 and 24 <= x["h"] <= 34, f"{scheme}: {x['title']} pin is {x['w']}x{x['h']} px")
            check(x["mh"] <= 42, f"{scheme}: {x['title']} marker is {x['mh']} px tall")
        vera = next(x for x in pins if x["title"] == "Veracruz All Natural")
        check(vera["bg"] == "rgb(45, 110, 115)", f"{scheme}: the pin isn't the place's colour: {vera['bg']}")
        f = p.evaluate("""() => ['.leaflet-tile-pane', '.leaflet-marker-pane', '.leaflet-popup-pane'].map(s =>
            getComputedStyle(document.querySelector('#food-map ' + s)).filter)""")
        check(f[0] not in ("", "none"), f"{scheme}: the tiles have no tint")
        check(f[1] == "none" and f[2] == "none", f"{scheme}: pins or popups are filtered: {f[1:]}")
        check(p.locator("#food-map .leaflet-control-attribution:has-text('OpenStreetMap')").count() == 1, f"{scheme}: the OpenStreetMap credit is gone")
    # The small map in the add form uses the same pin
    p.click("[data-mode=list]"); p.wait_for_selector(".place-card")
    open_place(p, "Veracruz All Natural"); p.click("#edit-place")
    p.wait_for_selector("#pick-map .leaflet-marker-icon .place-pin")
    box = p.locator("#pick-map .place-pin").bounding_box()
    check(24 <= box["width"] <= 34, f"the form's pin is {box['width']} px")
    p.wait_for_timeout(200)
    check(not h.errors, f"console errors: {h.errors}")


# ---- D4 · Wishlist, Trips and Souvenirs ---------------------------------------- #

D4_LOCAL_DAY = "n => { const d = new Date(Date.now() + n * 864e5); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`; }"
D4_INK = "v => { const d = document.createElement('div'); d.style.color = `var(${v})`; document.querySelector('#view').append(d); const c = getComputedStyle(d).color; d.remove(); return c; }"
D4_EMOJI = re.compile(r"[\U0001F000-\U0001FFFF☀-➿️]")


@test("D4 Wishlist rows are visa pages: a Want to try stamp and a From line; Been there presses a Been there stamp first")
def _(h: Harness):
    p = h.page(viewport={"width": 390, "height": 844})
    h.signup(p, name="Wisher")
    add_place(p, "Mine To Try", status="wishlist")
    add_place(p, "Mayas Pick", status="wishlist", fromUid="demo-maya", fromName="Maya")
    reload(p); go(p, "#/wishlist"); p.wait_for_selector(".wish-row")
    for name, src in (("Mine To Try", "Added by you"), ("Mayas Pick", "From Maya")):
        row = p.locator(f".wish-row:has-text('{name}')")
        st = row.locator(".stamp")
        check(st.count() == 1, f"{name}: {st.count()} stamps")
        check("stamp-wishlist" in (st.get_attribute("class") or "").split(), f"{name}: stamp classes {st.get_attribute('class')}")
        check("Want to try" in (st.text_content() or ""), f"{name}: the stamp reads {st.text_content()!r}")
        c, s = row.bounding_box(), st.bounding_box()
        check(s["x"] + s["width"] / 2 > c["x"] + c["width"] / 2 and s["y"] < c["y"] + c["height"] / 2,
              f"{name}: the stamp isn't at the row's top right (row {c}, stamp {s})")
        line = " ".join((row.locator(".wish-from").text_content() or "").split())
        check(line == src, f"{name}: source line {line!r}")
        font = row.locator(".wish-from").evaluate("e => [getComputedStyle(e).fontFamily, getComputedStyle(e).fontVariantCaps]")
        check("Mono" in font[0] and "small-caps" in font[1], f"{name}: source line font {font}")
        for act in ("map", "been", "remove"):
            b = row.locator(f"[data-act={act}]")
            check(b.locator("svg.icon").count() == 1 and not D4_EMOJI.search(b.inner_text()), f"{name}: {act} button {b.inner_text()!r}")
    check(p.locator(".wish-row:has-text('Mayas Pick') .wish-from a").inner_text().strip() == "Maya", "the From link isn't Maya")
    count = p.locator("#wish-count").evaluate("e => [getComputedStyle(e).fontFamily, getComputedStyle(e).fontVariantCaps]")
    check("Mono" in count[0] and "small-caps" in count[1], f"count line font {count}")
    # Been there: the stamp is on the row before it leaves, and the save starts at once
    p.evaluate("""() => {
        const s = tq.store, upd = s.update.bind(s);
        s.update = (...a) => { window.__savedAt ??= performance.now(); return upd(...a); };
        document.addEventListener('click', () => { window.__tappedAt ??= performance.now(); }, true);
    }""")
    row = ".wish-row:has-text('Mine To Try')"
    p.click(f"{row} [data-act=been]")
    check(p.locator(f"{row} .stamp.stamp-visited").count() == 1, "no Been there stamp on the row after the tap")
    p.wait_for_selector(row, state="detached")
    gap = p.evaluate("window.__savedAt - window.__tappedAt")
    check(gap < 150, f"the save started {gap:.0f} ms after the tap; the stamp must not delay it")
    check(next(x for x in my_places(p) if x["name"] == "Mine To Try")["status"] == "visited", "the place isn't Been there")
    check(p.locator(".toast:has-text('Been there') .toast-action:has-text('Undo')").count() == 1, "no Undo toast")
    # Reduced motion: no press animation and no wait; the row still leaves and saves
    r = h.page(viewport={"width": 390, "height": 844}, reduced_motion="reduce")
    h.signup(r, name="Still")
    add_place(r, "Calm Wish", status="wishlist")
    reload(r); go(r, "#/wishlist"); r.wait_for_selector(".wish-row")
    r.click(".wish-row:has-text('Calm Wish') [data-act=been]")
    r.wait_for_selector(".wish-row:has-text('Calm Wish')", state="detached")
    check(my_places(r)[0]["status"] == "visited", "reduced motion: the place isn't Been there")
    check(not h.errors, f"console errors: {h.errors}")


@test("D4 trip cards are itinerary pages: legs as a dotted route that still saves, LATE in red, a TRIP COMPLETE stamp")
def _(h: Harness):
    p = h.page(viewport={"width": 390, "height": 844})
    h.signup(p, name="Router")
    yday, tmrw = p.evaluate(f"({D4_LOCAL_DAY})(-1)"), p.evaluate(f"({D4_LOCAL_DAY})(1)")
    legs = [{"id": "a", "text": "Leg One", "done": True}, {"id": "b", "text": "Leg Two", "done": False}, {"id": "c", "text": "Leg Three", "done": False}]
    add_achievement(p, "Route Trip", steps=legs)
    add_achievement(p, "Late Trip", dueDate=yday)
    add_achievement(p, "Soon Trip", dueDate=tmrw)
    done_at = int(datetime(2026, 12, 9, 18, tzinfo=timezone.utc).timestamp() * 1000)
    add_achievement(p, "Finished Trip", done=True, doneAt=done_at, firstUnlockedAt=done_at)
    go(p, "#/achievements"); reload(p)
    p.click("[data-tab=all]"); p.wait_for_selector(".ach-card:has-text('Route Trip') .steps")
    card = ".ach-card:has-text('Route Trip')"
    check(p.locator(f"{card} .steps li").count() == 3, "not one stop per leg")
    marks = p.eval_on_selector_all(f"{card} .steps [data-step]", """els => els.map(e => { const s = getComputedStyle(e), r = e.getBoundingClientRect();
        return { w: r.width, h: r.height, radius: s.borderRadius, look: s.appearance, checked: e.checked }; })""")
    check(len(marks) == 3, f"{len(marks)} markers for 3 legs")
    for m in marks:
        round_ = m["radius"] == "50%" or (m["radius"].endswith("px") and float(m["radius"][:-2]) >= m["w"] / 2 - 1)
        check(m["look"] == "none" and abs(m["w"] - m["h"]) <= 1 and round_, f"a leg marker isn't a circle: {m}")
    check([m["checked"] for m in marks] == [True, False, False], f"markers checked: {[m['checked'] for m in marks]}")
    line = p.locator(f"{card} .steps li").first.evaluate("li => getComputedStyle(li, '::after').borderLeftStyle")
    check(line == "dotted", f"the route between legs is {line!r}, not dotted")
    struck = p.locator(f"{card} .steps li.ok span").evaluate("e => getComputedStyle(e).textDecorationLine")
    check("line-through" in struck, f"a done leg isn't struck through: {struck}")
    check(p.locator(card).get_by_role("checkbox", name="Leg Two").count() == 1, "a leg's checkbox has no name")
    # Toggle a leg from the keyboard; it saves (still there after a reload)
    p.focus(f"{card} [data-sid=b]"); p.keyboard.press("Space")
    p.wait_for_function("() => Object.values(tq.store.db.achievements).find(a => a.title === 'Route Trip').steps[1].done === true")
    reload(p); p.click("[data-tab=all]"); p.wait_for_selector(f"{card} [data-sid=b]")
    check(p.locator(f"{card} [data-sid=b]").is_checked(), "the leg wasn't saved")
    check(p.locator(f"{card} .steps li").nth(1).get_attribute("class") == "ok", "the saved leg isn't drawn as done")
    # Landing time: mono, month-name; LATE in red ink once it's past
    red = p.evaluate(D4_INK, "--stamp-red-ink")
    late = p.locator(".ach-card:has-text('Late Trip') .trip-lands")
    check(late.count() == 1, "no landing line on the late trip")
    want = p.evaluate("d => new Date(d + 'T12:00:00').toLocaleDateString(undefined, { month: 'short', day: 'numeric', year: 'numeric' })", yday)
    txt = " ".join(late.inner_text().split())
    check(txt == f"LANDS {want.upper()} · LATE", f"late line reads {txt!r}")
    st = late.evaluate("e => [getComputedStyle(e).color, getComputedStyle(e).fontFamily]")
    check(st[0] == red, f"the late line is {st[0]}, not stamp red ink {red}")
    check("Mono" in st[1], f"the landing line font: {st[1]}")
    soon = p.locator(".ach-card:has-text('Soon Trip') .trip-lands")
    check("LATE" not in soon.inner_text().upper() and soon.evaluate("e => getComputedStyle(e).color") != red, "a trip landing tomorrow shows as late")
    # Complete: a TRIP COMPLETE stamp with its date, no ✅ chip
    fin = p.locator(".ach-card:has-text('Finished Trip')")
    st = fin.locator(".stamp")
    check(st.count() == 1 and "stamp-complete" in (st.get_attribute("class") or ""), f"done trip stamps: {st.count()}")
    words = " ".join(st.inner_text().split())
    check(words.startswith("TRIP COMPLETE") and re.search(r"[A-Z]{3} \d{1,2}, \d{4}", words), f"stamp reads {words!r}")
    check("✅" not in (fin.text_content() or ""), "the ✅ chip is still there")
    check(not h.errors, f"console errors: {h.errors}")


@test("D4 the trip delete button has the accessible name Delete trip")
def _(h: Harness):
    p = h.page()
    h.signup(p, name="Deleter")
    add_achievement(p, "Doomed Trip")
    add_achievement(p, "Kept Trip")
    go(p, "#/achievements"); reload(p); p.wait_for_selector(".ach-card")
    dels = p.get_by_role("button", name="Delete trip", exact=True)
    check(dels.count() == 2, f"{dels.count()} buttons named Delete trip for 2 trips")
    btn = p.locator(".ach-card:has-text('Doomed Trip')").get_by_role("button", name="Delete trip", exact=True)
    check(btn.locator("svg.icon").count() == 1 and not D4_EMOJI.search(btn.inner_text()), "the delete button isn't a drawn trash icon")
    b = btn.bounding_box()
    check(b["width"] >= 44 and b["height"] >= 44, f"the delete button is {b['width']}x{b['height']}")
    btn.click(); p.click(".modal-back [data-yes]")
    p.wait_for_selector(".ach-card:has-text('Doomed Trip')", state="detached")
    check([a["title"] for a in my_achievements(p)] == ["Kept Trip"], "the wrong trip was deleted")


@test("D4 starter trips and the patch designer use the ink palette; a saved off-palette patch keeps its colours")
def _(h: Harness):
    p = h.page()
    h.signup(p, name="Patcher")
    go(p, "#/achievements"); p.wait_for_selector("[data-tpl]")
    ink = p.evaluate("() => import('./js/ui.js').then(m => m.INK_COLOURS.map(([c]) => c.toLowerCase()))")
    n = p.locator("[data-tpl]").count()
    check(n == 5, f"{n} starter trips")
    for i in range(n):
        p.click(f"[data-tpl='{i}']"); p.wait_for_selector("#ach-form")
        cols = [p.input_value(s).lower() for s in ("#ed-bg1", "#ed-bg2")]
        check(all(c in ink for c in cols), f"starter {i} uses {cols}, not the ink palette")
        for part in ("bg1", "bg2"):
            on = p.locator(f"#ach-form [data-part={part}] .swatch.on")
            check(on.count() == 1 and (on.get_attribute("data-col") or "").lower() in ink, f"starter {i} {part}: no ink swatch chosen")
        p.keyboard.press("Escape"); p.wait_for_selector("#ach-form", state="detached")
    # A new trip: ink defaults, and each colour row offers the named inks plus a custom picker
    p.click("#a-new"); p.wait_for_selector("#ach-form")
    check(p.input_value("#ed-bg1").lower() in ink and p.input_value("#ed-bg2").lower() in ink, "the new-trip patch isn't in ink colours")
    for part in ("bg1", "bg2", "border"):
        got = p.eval_on_selector_all(f"#ach-form [data-part={part}] [data-col]", "els => els.map(e => [e.dataset.col.toLowerCase(), e.getAttribute('aria-label')])")
        check([g[0] for g in got][:len(ink)] == ink, f"{part} swatches: {got}")
        check(all(g[1] and not g[1].startswith("#") for g in got), f"{part} swatches aren't named: {got}")
        check(p.locator(f"#ach-form [data-part={part}] input[type=color]").count() == 1, f"{part}: no custom colour picker")
    p.click("#ach-form [data-part=bg1] [aria-label=Teal]")
    style = p.get_attribute("#ip .ach-icon", "style") or ""
    check("--bg1:#2d6e73" in style.replace(" ", ""), f"picking Teal didn't change the patch: {style!r}")
    check(p.input_value("#ed-bg1").lower() == "#2d6e73", "the custom picker doesn't follow the swatch")
    p.keyboard.press("Escape"); p.wait_for_selector(".modal-back:has-text('Discard changes?')")
    p.click(".modal-back:has-text('Discard changes?') [data-yes]"); p.wait_for_selector("#ach-form", state="detached")
    # An old candy-coloured patch: shown as the custom colour, and saved unchanged
    add_achievement(p, "Candy Patch")  # bg1 #ff4f8b, bg2 #ffc93c, border #ffffff
    reload(p); p.wait_for_selector(".ach-card:has-text('Candy Patch')")
    style = (p.get_attribute(".ach-card:has-text('Candy Patch') .ach-icon", "style") or "").replace(" ", "")
    check("--bg1:#ff4f8b" in style and "--bg2:#ffc93c" in style, f"the card's patch lost its colours: {style!r}")
    p.click(".ach-card:has-text('Candy Patch') [data-edit]"); p.wait_for_selector("#ach-form")
    check(p.input_value("#ed-bg1").lower() == "#ff4f8b", f"custom picker shows {p.input_value('#ed-bg1')}")
    check(p.locator("#ach-form [data-part=bg1] .swatch.on").count() == 0, "an ink swatch is marked for an off-palette colour")
    check("on" in (p.get_attribute("#ed-bg1", "class") or "").split(), "the custom colour isn't marked as chosen")
    p.fill("#ach-form [name=title]", "Candy Patch Renamed"); p.click("#ach-form button[type=submit]")
    p.wait_for_selector(".ach-card:has-text('Candy Patch Renamed')")
    icon_ = next(a for a in my_achievements(p) if a["title"] == "Candy Patch Renamed")["icon"]
    check((icon_["bg1"], icon_["bg2"], icon_["border"]) == ("#ff4f8b", "#ffc93c", "#ffffff"), f"saved colours changed: {icon_}")
    # Every shape gets a stitched edge inside its outline
    shapes = p.evaluate("""() => import('./js/fx.js').then(m => m.SHAPES.map(shape => {
        const box = document.createElement('div'); box.innerHTML = m.iconHTML({ shape, emoji: 'A' }); document.querySelector('#view').append(box);
        const patch = box.firstElementChild, line = patch.querySelector('svg.stitch > *');
        const r = patch.getBoundingClientRect(), s = line && line.getBoundingClientRect(), cs = line && getComputedStyle(line);
        const out = { shape, has: !!line, dash: cs && cs.strokeDasharray, width: cs && cs.strokeWidth,
          inset: s && Math.min(s.left - r.left, s.top - r.top, r.right - s.right, r.bottom - s.bottom) };
        box.remove(); return out; }))""")
    check(len(shapes) == 6, f"{len(shapes)} shapes")
    for s in shapes:
        check(s["has"] and s["dash"] not in (None, "none"), f"{s['shape']}: no dashed stitch {s}")
        check(s["inset"] is not None and s["inset"] >= 2, f"{s['shape']}: the stitch isn't inside the edge: {s}")
    check(not h.errors, f"console errors: {h.errors}")


D4_ROWS = """() => { const r = (s) => { const e = document.querySelector(s); if (!e) return null; const b = e.getBoundingClientRect();
    return { mid: Math.round(b.top + b.height / 2), top: b.top, bottom: b.bottom, left: b.left, right: b.right, w: b.width, h: b.height,
             shown: b.width > 0 && b.height > 0 && getComputedStyle(e).visibility !== 'hidden' }; };
  return { tabs: [...document.querySelectorAll('[data-tab]')].map(e => { const b = e.getBoundingClientRect(); return { mid: Math.round(b.top + b.height / 2), right: b.right, h: b.height, text: e.textContent.trim() }; }),
           q: r('#a-q'), f: r('#a-filters'), cat: r('#a-cat'), sort: r('#a-sort'), add: r('#a-new'), bar: r('#sidebar'), vw: innerWidth,
           sw: document.documentElement.scrollWidth }; }"""


@test("D4 Trips controls: one row of tabs at 390 and 320, a round New trip button, Filters opens Category and Sort; inline at 1280")
def _(h: Harness):
    for w, ht in ((390, 844), (320, 640)):
        p = h.page(viewport={"width": w, "height": ht})
        h.signup(p, name="Tabber")
        add_achievement(p, "Any Trip")
        go(p, "#/achievements"); reload(p); p.wait_for_selector(".ach-card")
        g = p.evaluate(D4_ROWS)
        mids = [t["mid"] for t in g["tabs"]]
        check([t["text"] for t in g["tabs"]] == ["In progress", "Complete", "Landing soon", "All"], f"{w}px tabs: {[t['text'] for t in g['tabs']]}")
        check(max(mids) - min(mids) <= 2, f"{w}px: the tabs wrap: middles {mids}")
        check(max(t["right"] for t in g["tabs"]) <= g["vw"], f"{w}px: the tabs run off the screen")
        check(min(t["h"] for t in g["tabs"]) >= 40, f"{w}px: a tab is under 40 px tall")
        check(g["sw"] <= g["vw"], f"{w}px: {g['sw']} px wide in a {g['vw']} px window")
        new = p.get_by_role("button", name="New trip", exact=True)
        check(new.count() == 1 and new.get_attribute("id") == "a-new", f"{w}px: no round button named New trip")
        a = g["add"]
        check(48 <= a["w"] <= 64 and abs(a["w"] - a["h"]) <= 1, f"{w}px: New trip isn't round: {a}")
        check(a["bottom"] <= g["bar"]["top"] - 4 and a["right"] > w - 40, f"{w}px: New trip isn't above the tab bar at the right: {a}, bar {g['bar']['top']}")
        check(not g["cat"]["shown"] and not g["sort"]["shown"], f"{w}px: Category/Sort show before Filters is opened")
        f = p.get_by_role("button", name="Filters", exact=True)
        check(f.count() == 1 and f.get_attribute("id") == "a-filters" and f.get_attribute("aria-expanded") == "false", f"{w}px: no Filters button")
        check(abs(g["q"]["mid"] - g["f"]["mid"]) <= 2 and g["f"]["w"] >= 44 and g["f"]["h"] >= 44, f"{w}px: search and Filters aren't one row of 44 px targets: {g['q']}, {g['f']}")
        check(g["q"]["top"] > max(t["mid"] for t in g["tabs"]), f"{w}px: search isn't under the tabs")
        f.click()
        g = p.evaluate(D4_ROWS)
        check(g["cat"]["shown"] and g["sort"]["shown"] and f.get_attribute("aria-expanded") == "true", f"{w}px: Filters didn't open Category and Sort")
        check(g["cat"]["top"] > g["q"]["bottom"], f"{w}px: the panel isn't under the search row")
        check(p.locator("#a-fcount").is_hidden(), f"{w}px: a count with nothing chosen")
        p.select_option("#a-cat", "Food")
        check(p.locator("#a-fcount").is_visible() and p.inner_text("#a-fcount") == "1", f"{w}px: no count after choosing a category")
        check(p.evaluate("document.documentElement.scrollWidth") <= w, f"{w}px: sideways scroll with Filters open")
        f.click()
        check(p.locator("#a-cat").is_hidden(), f"{w}px: Filters didn't close")
        new.click(); p.wait_for_selector("#ach-form")
        p.keyboard.press("Escape"); p.wait_for_selector("#ach-form", state="detached")
    d = h.page(viewport={"width": 1280, "height": 800})
    h.signup(d, name="Desk")
    add_achievement(d, "Any Trip")
    go(d, "#/achievements"); reload(d); d.wait_for_selector(".ach-card")
    g = d.evaluate(D4_ROWS)
    check([t["text"] for t in g["tabs"]] == ["In progress", "Complete", "Landing soon", "All"], f"1280px tabs: {[t['text'] for t in g['tabs']]}")
    check(not g["f"]["shown"], "1280px: the Filters button shows")
    for k in ("q", "cat", "sort", "add"):
        check(g[k]["shown"], f"1280px: {k} isn't shown")
    mids = [g["tabs"][0]["mid"], g["q"]["mid"], g["cat"]["mid"], g["sort"]["mid"], g["add"]["mid"]]
    check(max(mids) - min(mids) <= 4, f"1280px: the controls aren't inline: middles {mids}")
    check("New trip" in d.inner_text("#a-new") and g["add"]["w"] > 2 * g["add"]["h"], f"1280px: New trip isn't a text button: {g['add']}")
    check(d.locator("#a-cat").evaluate("e => !!e.closest('label')"), "1280px: Category has no label")
    check(not h.errors, f"console errors: {h.errors}")


@test("D4 no sideways scroll at 320 px on Wishlist and Trips, light and dark")
def _(h: Harness):
    for scheme in ("light", "dark"):
        p = h.page(color_scheme=scheme, viewport={"width": 320, "height": 640})
        h.signup(p, name="Narrow")
        long = "Supercalifragilistic Neighbourhood Expedition Across Town"
        add_place(p, "An Extraordinarily Long Destination Name For A Taqueria", status="wishlist",
                  address="12345 Extraordinarily Long Boulevard Name, Austin, Texas", fromUid="demo-maya", fromName="Maya")
        add_place(p, "Pinless", status="wishlist", lat=None, lng=None, address="")
        add_achievement(p, long, description="A very long description that goes on and on about tacos.", dueDate="2026-01-01",
                        steps=[{"id": "x", "text": "A long leg name that keeps going past the edge", "done": True}, {"id": "y", "text": "Short", "done": False}])
        add_achievement(p, "Tracked Long Goal", track={"by": "category", "value": "Restaurant", "goal": 40})
        add_achievement(p, "Tracked Short Goal", track={"by": "tag", "value": "patio", "goal": 12})
        add_achievement(p, "Done One", done=True, doneAt=int(time.time() * 1000), firstUnlockedAt=int(time.time() * 1000))
        reload(p)
        for route in ("#/wishlist", "#/achievements"):
            go(p, route); p.wait_for_timeout(250)
            w = p.evaluate(D3_WIDTH)
            check(w[0] <= w[1], f"{scheme} {route}: {w[0]} px wide in a {w[1]} px window")
        for tab in ("done", "soon", "all"):
            p.click(f"[data-tab={tab}]"); p.wait_for_timeout(100)
            w = p.evaluate(D3_WIDTH)
            check(w[0] <= w[1], f"{scheme} trips {tab}: {w[0]} px wide in a {w[1]} px window")
        p.click("#a-filters")
        w = p.evaluate(D3_WIDTH)
        check(w[0] <= w[1], f"{scheme} trips with Filters open: {w[0]} px wide in a {w[1]} px window")


# --------------------------------------------------------------------------- #
# Runner
# --------------------------------------------------------------------------- #

def main(argv: list[str]) -> int:
    filters = [a.upper() for a in argv]
    selected = [(n, f) for n, f in CHECKS if not filters or any(n.upper().startswith(x) for x in filters)]
    if not selected:
        print("No checks match", " ".join(argv))
        return 1

    ensure_leaflet()
    SHOTS.mkdir(exist_ok=True)
    for old in SHOTS.glob("*.png"):
        old.unlink()

    failed: list[str] = []
    with tempfile.TemporaryDirectory(prefix="taste-quest-test-") as tmp:
        site = Path(tmp) / "site"
        site.mkdir()
        build_site(site)
        httpd, base = serve(site)
        try:
            with sync_playwright() as pw:
                browser = pw.chromium.launch()
                print(f"Running {len(selected)} check(s) against a demo-mode copy at {base}\n")
                for name, fn in selected:
                    h = Harness(browser, base)
                    t0 = time.time()
                    try:
                        fn(h)
                        print(f"PASS  {name}  ({time.time() - t0:.1f}s)")
                    except Exception as e:
                        failed.append(name)
                        reason = str(e).splitlines()[0] if str(e) else type(e).__name__
                        print(f"FAIL  {name}  ({time.time() - t0:.1f}s)\n      {reason}")
                        if not isinstance(e, AssertionError):
                            print("      " + traceback.format_exc().strip().splitlines()[-1])
                        try:
                            pages = [pg for c in h.contexts for pg in c.pages]
                            if pages:
                                safe = re.sub(r"[^A-Za-z0-9]+", "_", name)[:60]
                                pages[-1].screenshot(path=str(SHOTS / f"{safe}.png"))
                        except Exception:
                            pass
                    finally:
                        h.close()
                browser.close()
        finally:
            httpd.shutdown()

    print(f"\n{len(selected) - len(failed)} passed, {len(failed)} failed")
    if failed:
        print("Failed: " + ", ".join(n.split(" ")[0] for n in failed))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
