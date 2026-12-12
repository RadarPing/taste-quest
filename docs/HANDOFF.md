# My Town: handoff for the next beta chat

Written 2026-12-11, at the end of the chat that started the beta. **Read this, then `CLAUDE.md`, then all of `TASKS.md`** (288 lines now; the alpha record moved to `docs/archive/TASKS_ALPHA.md`). If this file and `TASKS.md` disagree, `TASKS.md` wins. Older handoffs are in git history.

---

## 1. What My Town is

**Draft brief (F03 makes it final with Dan):** a travel passport for your own town. You collect **stamps** for the places you've been, keep a **wishlist** of where to go next, and see your friends' stamps on **one shared map**. No levels, no points, no leaderboard. The look is passport and airport (F02).

**What it does today:**
- **Food Map & Diary:** a Leaflet map and a list, with visits, photos, price, rating, notes, tags, filters, address search, Near me and Drop pin.
- **Achievements:** a to-do list with a badge designer, steps, due dates and diary-tracked goals. These may become "Trips" (open question a).
- **Profiles and login**, including forgot password.
- **Players:** a live feed with 🔥, a leaderboard (F08 removes it), and read-only player pages where friends can copy a place with "Want to try".
- **"Only me"** private notes and amounts, and an offline cache.

**How it's built:** plain HTML/CSS/JS ES modules, no framework, no build step. **Live:** https://radarping.github.io/taste-quest/ (GitHub Pages from `main` of `RadarPing/taste-quest`). The repo, URL, Firebase project (`taste-quest-744cb`) and internal names (`tq-` keys, `window.tq`) still say Taste Quest; only the visible name changed. `js/store.js` has two backends behind one interface: `LocalStore` (demo mode, localStorage `tq-db-v1`, demo players Maya and Leo) and `FirebaseStore` (online). `js/config.js` holds the real Firebase config on purpose: **never commit `FIREBASE_CONFIG = null`**. This folder is **not** "Album Walks"; ignore the parent folder's `CLAUDE.md`.

---

## 2. Where things stand

**Git**
- Branch `update-2026-12`. The live site is `main` at `82f334f` (alpha code, tag `v0.1.0-alpha`). This branch is ahead by docs, the Q15 rules fix and its test; **nothing from the beta is pushed**, and nothing needs to be: the Q15 fix was a rules change, which Dan published.
- Push only when Dan says "push": `git push origin update-2026-12:main`, confirm with `curl -s "https://radarping.github.io/taste-quest/<changed file>?x=$RANDOM" | grep -c "<new code>"`, then a "Push (Dan asked)" log row. Dan publishes rules **before** any push that needs them.

**Done in the chat that started the beta**
- Dan confirmed **B12** (Firestore index), **P01** (photos), **P02** (friends' places), **Q15** (🔥), **Q16** (live feed) and **Q17** (Only me) on the live site.
- **Q15 bug:** 🔥 was refused online because `firestore.rules` used `$(database)` where the top match names it `{db}`. Fixed (`2676819`), with a new test that every `$(name)` in the rules is defined by an enclosing match. **Dan published the fixed rules**, and the live `firestore.rules` now matches the file.
- **Dan answered P03** and gave his beta list. Both are written up as the beta plan (`TASKS.md` §2): F03–F16 plus R01–R05. P03 is replaced by F12–F14; Q20 (PWA) and Q21 (export) are **Deferred**.
- The test suite: **102 passed, 0 failed.**

**Still waiting on Dan**
- **Q14** (the reset email arrives) and **Q19** (offline on the phone). Steps are in `TASKS.md` §4 and `docs/TEST_CHECKLIST.md`. F16 closes them.
- **Four open questions** in `TASKS.md` §2, each with a suggested default: (a) what Achievements become, before F09; (b) basic stamps by hand or automatic, before F14; (c) what the shared map shows, before F15; (d) a Wishlist tab, before F07.
- **Dan's last word:** "Not yet" to Q20, then the beta list, then "get this all ready for a new chat". He hasn't said "start F03" yet. **Ask before starting it.**

**Dan's P03 answers (the source for F12–F14)**
1. The feature is called **Stamps**. The top 3 are your **"rarest stays"**.
2. You edit the top 3 directly, choosing a spot for each slot.
3. Top 3, plus **5 special stamps**, plus **unlimited basic stamps**.
4. Only your own places.
5. **A few** custom stamp designs, not one.
6. **No leaderboard anymore.**

He also wants a **detailed stamp customization system**, starting with placeholders.

---

## 3. The next steps

> **Update 2026-12-11:** F03–F10, UX1 and UX2 are Done and live. Dan picked a full redesign, **A · Stamped passport** (`docs/DESIGN_REVIEW.md`). Next is **W1** (wording sweep), then D1–D6, then F11. See `TASKS.md` §2 (e) and §3.1.

1. **F03: brief and word list** (`docs/BRIEF.md`). It's first because every later task uses its words. Offer the travel words and let Dan pick. Question (a) about Achievements fits here too.
2. Then **B1, the quick wins** (F04–F10). None of them needs a rules change, so Dan can check each on his phone after a push.
3. **F11** designs **all** the beta's rules changes at once, so Dan publishes once.

**Skills that may help** (new ones may be installed by the next chat; check the list):
- **Words:** `better-writing` for F03 and F09.
- **Loading screens:** `better-motion` for F10's airplane loader (respect reduce-motion).
- **Mockups:** `knap:mockup` for the F10 and F13 option pages.
- **Look and polish:** `better-colors`, `better-ui` and `better-typography` for the stamp look.
- **Accessibility:** `better-accessibility` for new controls.
- **Wording and models:** `domain-modeling` (a glossary) suits the word list, and `grilling` suits pinning down "what this is" if Dan wants that.

Use a skill when it fits the current task. Dan's "tighten down what this is" request is F03.

**Dan's working style**
- He reads over **Remote Control on his phone**. End every turn with the wrap-up tool, then a plain closing message: what changed, how it was verified (real numbers), and what isn't verified. Ask **one** question.
- He approves step by step ("Yes, start X", "Yes, push"). Rules publishes are his job: give short numbered steps. **Don't create real accounts on the production Firebase.**
- He likes quick turnarounds and short multiple-choice questions when a request is ambiguous.
- With Dan's OK, Claude in Chrome (his real Chrome, signed in to the app and the Firebase console) worked well for reproducing a live bug and reading the published rules. Ask before acting in his account, and keep it to reading where possible.

---

## 4. Running and testing

- **Local:** `python -m http.server 5173`, then http://localhost:5173. It runs in online mode, because the real config is committed. The `taste-quest` launch config in `.claude/launch.json` starts it.
- **Tests (102 at the beta start):** `python tests/run_tests.py [name-substring ...]` uses Playwright (Python, Chromium) on a demo copy with outside requests blocked. Google Fonts are blocked too, so screenshots show fallback fonts.
  - Helpers: `h.page`, `h.signup(p, name=)`, `go`, `reload`, `add_place` (writes straight to the store), `add_achievement`, `list_mode` (**call it, then `reload`**), `open_place`, `open_add_place`, `modals`, `my_places`, `check`, `rule_violations(db)`.
  - Newer helpers: `friend_setup` (Alex with places, a photo and a trophy, then Bea), `tiny_jpeg`, `fire` / `fire_state` (Q15), `FAKE_LIVE` / `post` (Q16), `shared_place` / `private_docs` / `log_visit` (Q17), `SLOW_LIST` (Q18).
- **`rule_violations(db)`** is a Python mirror of `firestore.rules`. It covers profiles, places, achievements, activity, photos, photoData, reactions and private. **Update it whenever the rules or the written data change.** Demo seed profiles (Maya, Leo) carry a `demo` key the rules would refuse, so check only the current user's data.
- **F02's theme uppercases** headings, chips, badges and the page title. Read those in tests with `text_content` (DOM text), not `inner_text` (on-screen text).
- **Screenshot scripts** I used are throwaway scripts in the session scratchpad. They import `run_tests` and use `build_site`, `serve` and `Harness`. Rewrite one when needed.

---

---

## 5. Code map

| File | Role |
| --- | --- |
| `index.html` | Shell: login (passport card), `#app`, menu, `#view`, modal and toast roots |
| `js/app.js` | Boot, `ctx` (`window.tq`), auth, menu, **router** (`navId` page boxes, Q18 placeholders, Q09 leave guard), My Profile edit page (`#/me`), the F01 My Profile link to `#/player/<uid>`, the Q13 due badge, Q19 sync toasts |
| `js/store.js` | `LocalStore` and `FirebaseStore`, plus `openFirestore` and `settle` (Q19) |
| `js/food.js` | Food map and list, filters (Q03), place popup, visit form, photos (P01), place editor, geocoding, Near me, Drop pin |
| `js/private.js` | Q17: `stripPrivate`, `privatePart`, `mergePrivate`, `listMyPlaces`, `savePlace` |
| `js/photos.js` | P01: `shrinkPhoto`, `thumbsHTML`, `openPhoto`, `wireThumbs` |
| `js/placeview.js` | P02: `showPlaceReadOnly`, `wishlistCopy`, `alreadyHave` |
| `js/achievements.js` | List, tabs and sort, steps, tracked goals (Q10, `checkTracked`), due soon (Q13), badge designer |
| `js/players.js` | Feed (Q15 🔥, Q16 live) and leaderboard; player page (P02 tools, trophies, map, B12 fallback) |
| `js/fx.js`, `js/ui.js` | Icons, celebrations; shared helpers (`esc`, `busy`, `onSave`, `toast(msg, ms, action)`, `openModal` with `isDirty`, `confirmBox`, `clickable`, `own`, `safeUrl`, `safeColor`, …) |
| `css/styles.css` | All styles. **The F02 passport and airport theme is one override block at the end.** Adjust it there. |
| `firestore.rules` | The only copy of the rules (Dan publishes it in the console) |
| `docs/TEST_CHECKLIST.md` | Dan's live-site checklist |

**Patterns that later work must keep**

- **Every `FirebaseStore` write goes through `settle()`** (Q19). Otherwise Save hangs with no signal. Make new IDs on the device with `doc(collection(...))` plus `setDoc`; never use `addDoc`. A test checks the source for this.
- **Every place write in `food.js` goes through `savePlace(store, cur, patch)`** (Q17), so private places never leak their notes or amounts. Read your own places with `listMyPlaces`.
- **Pages return a cleanup function**, and check `view.isConnected` after every `await` (B01). The Players page cleanup stops the live listener and the poll timer.
- **The feed:**
  - `store.watchActivity(60, onChange, onError)` returns an unsubscribe function online, or `null` in demo mode, which means poll every 30 s.
  - The leaderboard reloads only on page load and on Refresh.
  - 🔥 counts come from `listReactions(ids)`, fetched only for new posts on live updates.
- **New fields** on `profiles`, `activity` or new collections need rules changes plus a Dan publish. Push only after he publishes.
- **Visible text** goes through `esc()`. Lookups keyed by saved data should use `own()`.

---

---

## 6. Environment quirks (Windows; Dan's PC)

- **Shells:** Bash is Git Bash; PowerShell is 5.1.
- **GitHub CLI:** `"/c/Program Files/GitHub CLI/gh.exe"`, logged in as RadarPing.
- **Not installed:** the Firebase CLI and Java, so there's no emulator. The rules are checked by the Python mirror and Dan's console.
- **The "LF will be replaced by CRLF" warnings** are normal.
- **Edit with Python scripts written to the session scratchpad.** Use the Write tool, then run `python <script> .`.
  - Assert `s.count(old) == 1` before every replace, and write with `newline="\n"`.
  - Bash heredocs with JS backticks or `${}` can trip the shell safety check.
- **Two slips from this session to avoid:**
  - Passing a bad `newline` value emptied `tests/run_tests.py`. It was restored from git at once.
  - A `sed` meant to fix a script's search anchor also changed its replacement text, which wrote a wrong commit hash into a Work log row (fixed in `fb30941`).
  - **Lesson:** after any scripted edit, run `git diff --stat` and read the changed lines.
- **Sizes:** `TASKS.md` and `tests/run_tests.py` are large. Read them in parts, or search them, rather than whole.
