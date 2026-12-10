# Taste Quest: handoff for the next Claude Code session

Written 2026-12-10 at the end of a long session, so a fresh session can pick up without the old chat.
**Read this, then `CLAUDE.md`, then all of `TASKS.md`.** If this file and `TASKS.md` disagree, `TASKS.md` wins. It is the live record, and this file is a snapshot.

---

## 1. What you're picking up

**Taste Quest** is a static web app for Dan, the owner. It has:

- a collapsible menu;
- a **Food Map & Diary**: a Leaflet map plus a list of places, with visits, price, rating, notes, tags, filters and an address search;
- an **Achievements** to-do list with custom badges and unlock animations;
- **profiles and login**;
- a **Players** page with a shared activity feed, a leaderboard and read-only player pages.

**How it's built and hosted**

- Plain HTML/CSS/JS ES modules, with no framework and no build step.
- Hosted on GitHub Pages from `main`: https://radarping.github.io/taste-quest/ (repo `RadarPing/taste-quest`).
- Two backends behind one store interface (`js/store.js`):
  - **`LocalStore`** is the demo mode. It keeps everything in browser localStorage under the key `tq-db-v1`, with the session in `tq-session`, plus two seeded demo players, `demo-maya` and `demo-leo`.
  - **`FirebaseStore`** is online mode, using Firebase 10.12.2 Auth and Firestore from gstatic. The project ID is `taste-quest-744cb`.
- **`js/config.js`** holds the real Firebase config on purpose: it isn't secret, and the security rules protect the data. Never commit `FIREBASE_CONFIG = null`. Use demo mode only locally, or through the test harness, which makes its own demo copy.

**The current work** is the update plan in `TASKS.md`: bug fixes B01–B20, security rule S01, quality-of-life items Q01–Q21, and restaurant-data items R01–R05. Each task is done one at a time, tested, committed, recorded, and Dan is asked before the next one starts.

**This folder is not "Album Walks".** The parent folder's `CLAUDE.md` describes another project; ignore it here. This folder's `CLAUDE.md` says the same.

---

## 2. Where things stand (2026-12-10)

**Git**

- You're working on branch `update-2026-12`. The working tree is clean, apart from this new file.
- **`main` is at `5be1150`**. That's live: Dan approved the merge and push. It includes T00, B02, B03, S01, B01, B11, B08, B04, B06, B05, B09, B10 and B12.
- `update-2026-12` is **12 commits ahead of `main`** (B07, B13, B14, B15, B16, B17 and their records). **None of it is pushed.** Push only when Dan says so.
  - The usual way: `git checkout main`, `git merge --ff-only update-2026-12`, `git push origin main`, then check out `update-2026-12` again.
  - Afterwards, confirm the Pages build with `gh api repos/RadarPing/taste-quest/pages/builds/latest`. Wait for `built <hash>`.

**Tasks: 19 of 48 done, 0 waiting on Dan, 29 not started.**

| Status | Tasks |
| --- | --- |
| Done | T00, B02, B03, S01, B07, B01, B11, B08, B04, B06, B05, B09, B10, B12, B13, B14, B15, B16, B17 |
| Next (in table order) | **B18** keyboard access for cards and rows, then B19, B20, then Q01–Q21 (Q11 comes before Q10 in the table), then R01–R05 |

- S01 (Firestore rules) and B12 (a composite index on `activity`: `uid` asc, `at` desc) needed Firebase console steps. **Dan did both and reported they work online.** That report is recorded in the Work log.
- **Test suite: 45 passed, 1 failed.** The single failure is **B18**'s own test: it is the next task, and it's the last test still failing from the T00 baseline. Every task so far has removed its tests from the failing list without breaking anything else.

**Waiting on Dan right now:** only the go-ahead to start B18. He has said yes to every task in turn so far.

**Open item for Dan to decide:** "Found during work" in `TASKS.md` §5 has two items not yet made into tasks. Don't fix them unless Dan makes them tasks.

- **Built-in names in data lookups** (found in B16). Lookups like `CATEGORIES[p.category]`, `STATUSES[...]` and `ANIMATIONS[...]` also match built-in names. For example, the category `constructor` shows `function Object() { [native code] }` as a pin emoji. The fix is the `own()` helper that's already in `ui.js`.
- **Device clock for two timestamps** (found in B03). `doneAt` and `joinedAt` still come from the device clock in online mode.

---

## 3. How to work (the rules you must follow)

The full process is in `TASKS.md` §1, so read it. In short:

1. **Start each session:** read `TASKS.md` in full, run `git status` and `git log --oneline -10`, and read the newest Work log row.
2. **Pick the task:** resume one marked `In progress`; otherwise start the first `Not started` task in **table order** whose dependencies are `Done`. Tell Dan in one line which task you're starting.
3. **Mark it:** set its status to `In progress` with the date in the Progress table.
4. **Do the task:** follow its Steps and stay in scope. Log anything else you notice under §5 "Found during work"; don't fix it there.
5. **Verify:**
   - Run the task's test(s) **with and without the fix**. Stash `js/` to run them without it: `git stash push -q -- js/`, run, then `git stash pop -q`. They should fail without the fix and pass with it. If they fail for a different reason without the fix, say so honestly in the log.
   - Then run the **full suite**. The only failures allowed are baseline tests for tasks not yet done.
6. **Commit the code** as `"<ID>: <summary>"`.
7. **Record it:** set the Progress row to `Done`, with the date and the short hash. Tick the Done-when boxes. Add a Work log row at the **top** of §4 saying what changed and **how it was verified**, with real numbers. Then commit `"docs: record <ID>"`.
8. **Firebase console or phone steps:** set the status to `Needs Dan`, with exact numbered steps under the task. Mark it `Done` only after Dan confirms.
9. **Don't push** unless Dan asks: pushing `main` updates the live site.
10. **Then stop and ask Dan** whether to start the next task (name it). Don't chain tasks without asking.
11. **Out of scope:** anything from the review's Brainstorm section (fog-of-war map, rarity tiers, themes, restyling, and so on).

**Commit trailer:** every commit message ends with the attribution line your session's system prompt asks for.

**Dan's preferences seen in this session**

- He reads progress over Remote Control (on his phone), so he may not see UI boxes. End each turn with a plain closing message: what changed, how it was verified, anything unverified, and a single question with its choices.
- He's happy to approve one task at a time with "Yes, start X".
- When he needs to do something, give short numbered steps. He didn't know how to start the local server; it turned out a preview server was already running.

---

## 4. Running and testing

**Running the site locally**

```
python -m http.server 5173
```

Then open http://localhost:5173. ES modules need http, not `file://`.

- This branch's `config.js` is in **online mode**, so a local server talks to the real Firebase project. `localhost` is an authorized domain by default.
- **Don't create real accounts in the production Firebase yourself.** Dan does any online checks.
- A preview server named `taste-quest` (port 5173) is set up in the app's launch config. Check `preview_list` before starting another.

**The test suite**

```
python tests/run_tests.py            # whole suite
python tests/run_tests.py B18        # only tests whose name starts with B18 (several prefixes allowed)
```

- It uses **Playwright 1.65.3** (Python) with its own Chromium. Leaflet 1.9.4 for the tests comes from `tests/node_modules` (`tests/package.json`). If it's missing, run `npm install` in `tests/`.
- **How a run works:**
  - It builds a throwaway copy of the site with `FIREBASE_CONFIG = null`, replacing only the real config line (a regex anchored at line start), and checks that the swap worked.
  - It serves that copy on a random port and blocks all outside requests. Nominatim (the address search) is stubbed to return `[]`.
  - It uses a fresh browser context for each test.
- **Output:** one PASS/FAIL line per test, then a summary. Failing tests save a screenshot to `tests/screenshots/`, which git ignores.
- A full run takes a few minutes, so use a long timeout (up to 500 s).

**Harness API in `tests/run_tests.py`.** Write each test as `@test("<ID> description")` over `def _(h: Harness):`.

| Helper | What it does |
| --- | --- |
| `h.page(ctx=None, **opts)` / `h.context()` | New page or context. Takes `timezone_id=...`, for example. Two pages in one context share localStorage, which is how the two-tab test works. |
| `h.signup(p, name="Tester")` | Opens the site and signs up a fresh demo user, then waits until the app is ready |
| `h.open(p, "#/food")`, `wait_ready(p)`, `go(p, "#/players")`, `reload(p)` | Navigation |
| `add_place(p, name, **extra)`, `add_achievement(p, title, **extra)` | Write straight to the store. **Call `reload(p)` afterwards** so the page shows them. |
| `list_mode(p)` | Sets the food page to List view (stored in localStorage, so reload after) |
| `open_place(p, name)`, `open_add_place(p)`, `modals(p)` | Place popups, and a count of open popups |
| `my_places / my_achievements / my_activity(p, type) / my_profile(p)` | Read the signed-in user's data from `tq.store.db` |
| `slow_store(p, "update", 400)` | Delays a store method, to widen race windows |
| `check(cond, msg)` | Assertion |
| `window.__activeIntervals()`, `window.__mapCalls` | Init scripts that count live timers and `L.map` calls |
| `h.errors` | Console and page errors collected for this test. Compare its length before and after an action. |
| `rule_violations(db)` | A Python copy of the `firestore.rules` field limits, used by the S01 contract test. **Update it if you change the rules or what the app writes.** |

The app exposes `window.tq` (the shared `ctx`), so tests can call `tq.store`, `tq.user`, `tq.profile` and so on.

---

## 5. Code map, including what this update added

| File | Role |
| --- | --- |
| `index.html` | Shell: login screen, `#app`, menu, `#view`, `#modal-root`, toast root |
| `js/app.js` | Boot, `ctx`, the auth screen, the `onAuth` handler, the menu, the **router** and the My Profile page |
| `js/store.js` | `LocalStore` and `FirebaseStore`, both with the same interface |
| `js/food.js` | Food map and list, filters, place popup, visit form, place editor, geocoding |
| `js/achievements.js` | Achievement list, tabs and sort, ✓ toggle, steps, and the badge or icon designer |
| `js/players.js` | Players feed and leaderboard (`renderPlayers`), and the player page (`renderPlayer`) |
| `js/fx.js` | `iconHTML`, particles and the unlock celebration |
| `js/ui.js` | Shared helpers (listed below) |
| `firestore.rules` | **The only copy of the rules.** The README points to it. |
| `css/styles.css` | All styles |
| `docs/PROJECT_REPORT.md` | An earlier full report, with the source of commit `bdd73de` embedded as gzip+base64 |

**Helpers in `ui.js`.** Use them rather than writing new ones.

| Helper | What it's for |
| --- | --- |
| `esc` | Escaping for every bit of user text in HTML |
| `safeColor(c, fallback)` | Only `#rrggbb` gets through (B02) |
| `localDate()` / `today()` | Local `YYYY-MM-DD` (B05) |
| `busy(btn, fn)` / `onSave(fn)` | One save per tap; `onSave` wraps an `onsubmit` handler (B04) |
| `friendlyAuthError(err)` | Login error text (B13) |
| `firstGraphemes(v, n)` / `limitGraphemes(input, n)` | Whole emoji; anything over 16 code points is dropped (B14) |
| `own(obj, key)` | `Object.hasOwn` lookup (B16) |
| `safeUrl(v)` | http(s) links only, and adds `https://` when missing (B17) |
| `openModal` / `confirmBox` / `closeAllModals` | Popups. Open popups are kept in a `modalStack`, and one shared Escape listener closes only the top one (B09). |

**Patterns this update introduced, which later tasks should keep**

- **Router (`app.js`)**
  - Every navigation increments `navId` and renders into a **fresh `.page` div** inside `#view`.
  - A render that finishes after a newer navigation runs its own cleanup and leaves `#view` alone.
  - Page modules check `view.isConnected` after every `await` (B01).
  - Logout increments `navId`, runs cleanup, closes popups and clears `#view` (B08).
  - After login with no hash, it uses `history.replaceState` and then a single `route()` (B11).
- **Each page returns a cleanup function** (timers, maps). The player-page map cleanup also sets `map = null`. The first `fitBounds` uses `animate: false`, because removing a Leaflet map mid-animation throws.
- **`LocalStore`** re-reads localStorage (`#refresh()`) right before every write and on the `storage` event, so two tabs don't overwrite each other (B10).
- **Timestamps.** `FirebaseStore` writes `createdAt`, `updatedAt` and the activity `at` with `serverTimestamp()`. `fromDoc()` turns Firestore timestamps back into milliseconds. Feed text is clipped by `clipFeedText` to 200 characters without splitting graphemes (B03).
- **Achievements**
  - A first completion stores `firstUnlockedAt`. Only that first unlock posts to the feed; for older data, `doneAt` stands in when re-locking.
  - Points go through `clampPoints` (whole number, 0–1000) (B07).
  - The ✓ and step toggles go through an in-flight `Set` per achievement (B06).
- **Player page.** It uses `store.listActivityFor(uid, 15)`. Firestore needs the `activity` index (`uid` asc, `at` desc), which now exists (B12).
- **`defaultProfile`** caps the name at 30 characters, falling back to "Player". The place notes field has `maxlength="2000"`. Both exist so normal use never trips the S01 rules.

**Firestore rules (S01, published by Dan)** check:

- **profiles:** only known keys, name 1–30, bio ≤160, hex color, avatar ≤16;
- **places:** name 1–80, notes ≤2000, hex color, `price` an integer 0–4, `rating` an integer 0–5, ≤500 visits, `uid` can't change;
- **achievements:** title 1–60, `points` an integer 0–1000;
- **activity:** known keys, type in [join, place, visit, goal, achievement], text ≤200, `at == request.time`.

**If you add a field to `profiles` or `activity`, you must add it to the rules' `hasOnly` list and get Dan to republish**, or online saves will be refused.

---

## 6. Next task: B18 (to get you started)

From `TASKS.md`: make place cards, feed avatars and names, and leaderboard rows real `<button>` or `<a href>` elements, or give them `tabindex="0"`, `role="button"` and an Enter/Space handler. **Keep the current look.**

**Done when:**

- the test "Tab reaches a place card and Enter opens it" passes; it's already in the suite and currently failing;
- the same works for a leaderboard row. That's listed as a manual check, but you can probably automate it, as was done for B08's manual check.

**Where the code is**

- `food.js`: the place cards in list view (`.place-card`, opened by click).
- `players.js`: feed rows (`[data-player]` on the avatar and name) and leaderboard rows (`.player-row[data-player]`), both handled with `el.onclick = () => ctx.go(...)`.
- On the player page, `players.js` draws its own place cards with `cursor:default`. These aren't clickable, so leave them alone.

---

## 7. Environment quirks (Windows; Dan's PC)

- **Shells:** the Bash tool is Git Bash and the PowerShell tool is Windows PowerShell 5.1.
- **GitHub CLI** is at `C:\Program Files\GitHub CLI\gh.exe`, logged in as `RadarPing`. It may not be on PATH in Bash; call it by full path: `"/c/Program Files/GitHub CLI/gh.exe"`.
- **Not installed:** the Firebase CLI and Java, so there's no Firestore emulator. Rules were checked with a Python contract test plus Dan's console checks.
- **Line endings:** git has `core.autocrlf=true`, so the "LF will be replaced by CRLF" warnings are normal.
- **Editing files with Python:**
  - Use `with open(p, "w", encoding="utf-8", newline="\n") as f:`. Don't pass `newline="\\n"`. That once raised an error *after* the file had been opened for writing and emptied `README.md`; it was restored from git.
  - **Bash heredocs containing JS template literals (backticks, `${...}`)** can trip Claude Code's safety check on shell commands. Write the edit script to the session's scratchpad folder with the Write tool and run it with `python <path> .` instead.
  - Every edit script asserted `s.count(old) == 1` before replacing. Keep doing that.
- **JS template literals:** HTML is built inside them, so a regex backslash in an HTML attribute must be doubled in the source. For example, `pattern=".*\\S.*"` renders as `.*\S.*`.

---

## 8. Earlier history (before the TASKS.md work)

- **Initial build.** Dan asked for a GitHub-hostable site with a collapsible menu, the food map and diary, and achievements with custom badges and animations, plus profiles, login and a multiplayer board. The site was built as Taste Quest.
- **Setup:** git, the GitHub CLI, the repo and GitHub Pages were set up, then Firebase.
- **First signup online** failed with `auth/operation-not-allowed`. Dan enabled Email/Password in Firebase Auth.
- **`docs/PROJECT_REPORT.md`** was written: the request, the build, its limits and a code walkthrough, with the source of `bdd73de` embedded. The unpack steps were checked byte for byte.
- **Evening date bug** (visit dates were UTC) was fixed in `88ed0ed`, before T00. B05 later only confirmed it and added a test.
- **Then Dan said "read and follow the claude and tasks MD files"**, which started the TASKS.md process. For T00 he chose to write the test suite from scratch.
