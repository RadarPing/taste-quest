# My Town: handoff from the alpha to the beta

Written 2026-12-10 at the end of the long **alpha** session. Dan called this the end of the alpha build: the next chat starts the **beta**.
**Read this, then `CLAUDE.md`, then all of `TASKS.md`.** If this file and `TASKS.md` disagree, `TASKS.md` wins: it's the live record, and this file is a snapshot. The previous handoff (written before B18) is in git history.

---

## 1. What you're picking up

**My Town** (called **Taste Quest** until F02 on 2026-12-10) is Dan's food passport web app. It has:

- a **Food Map & Diary**: a Leaflet map and a list of places, with visits, photos, price, rating, notes, tags, filters, address search, Near me and Drop pin;
- **Achievements**: a to-do list with a badge designer, steps, due dates, a Due soon tab, and goals that track the diary automatically;
- **profiles and login**, including forgot password;
- **Players**: a live activity feed with 🔥 reactions, a leaderboard with search, and read-only player pages with places, trophies and a map, where friends can copy a place with "Want to try";
- **"Only me"** private notes and amounts, an **offline cache**, loading placeholders, and a passport and airport look.

**How it's built and hosted**

- Plain HTML/CSS/JS ES modules, with no framework and no build step.
- **Live site:** https://radarping.github.io/taste-quest/, served by GitHub Pages from `main` of `RadarPing/taste-quest`. The repo, URL, Firebase project and all internal names (`tq-` localStorage keys, `window.tq`, the `taste-quest` launch config) still say Taste Quest. Only the visible name changed.
- **Two backends behind one interface in `js/store.js`:**
  - **`LocalStore`** is the demo mode. It keeps everything in localStorage `tq-db-v1` and includes demo players Maya and Leo.
  - **`FirebaseStore`** is online mode: Firebase 10.12.2 from gstatic, project `taste-quest-744cb`.
- **`js/config.js`** holds the real Firebase config on purpose. **Never commit `FIREBASE_CONFIG = null`.** The test harness makes its own demo copy.
- **This folder is not "Album Walks".** Ignore the parent folder's `CLAUDE.md`.

---

## 2. Where things stand (end of alpha)

**Git**

- You're working on branch `update-2026-12`, which equals `origin/main` at the end of the alpha. The last code change live is F02 (`4924002`); later commits are docs only.
- The alpha build is tagged **`v0.1.0-alpha`** on `4924002`, pushed to GitHub with Dan's OK. This handoff is on `main` too (`00b2cd6`).
- **How pushes were done this session**, each time only after Dan said "push":
  1. `git push origin update-2026-12:main`.
  2. Confirm with `curl -s "https://radarping.github.io/taste-quest/<changed file>?x=$RANDOM" | grep -c "<new code>"`. The Pages builds API lags behind, so curl is more reliable.
  3. Add a "Push (Dan asked)" row to the Work log.
- **Before pushing anything that needs new rules, Dan publishes the rules first.** He did that for Q15 and Q17.

**Tasks: 53 in the table. 37 Done, 8 Needs Dan, 8 Not started.**

| Status | Tasks |
| --- | --- |
| Done | T00, S01, B01–B11, B13–B20, Q01–Q13, Q18, F01, F02 |
| **Needs Dan** (his check, or a console step) | **B12** (create the Firestore index: link and steps under B12), **Q14** (reset email arrives), **P01** (photos on iPhone), **P02** (friends' places, Want to try), **Q15** (🔥 online), **Q16** (live feed online), **Q17** (Only me online), **Q19** (offline on the phone) |
| Not started (table order) | **Q20** installable app (PWA), **Q21** export/import my data, **R01–R05** restaurant data, and **P03** (an outline waiting on Dan's answers) |

- Dan confirmed B19 (Drop pin) on his iPhone; it's Done.
- **Dan reported that tapping other players didn't open their pages.** The cause was B12's missing Firestore index. A fix in `4121ce2` lets the page open anyway, with "Recent activity couldn't load right now" in place of the posts, until the index exists. I gave Dan the form values (composite; collection `activity`; `uid` Ascending, `at` Descending; scope Collection). He was going to create it; ask whether he did. Once it's done, B12 → Done.
- **Rules Dan has published:** S01, P01 (photos), Q15 (reactions) and Q17 (private). The live `firestore.rules` should match the file. If something is refused online, first ask whether the latest file was published.
- **Test suite: 101 passed, 0 failed** (`python tests/run_tests.py`, about 4–5 minutes).

**The last thing Dan asked for:** he said "Yes, start Q20", then stopped me before any work began, to move to this new chat. **Q20 is still `Not started` and untouched.** In the beta chat, start Q20 once Dan confirms. His last instruction was to start it, but check first, since he moved on.

**P03 ("Michelin Stars") waits on Dan.**

- The six open questions are in `TASKS.md` under P03.
- For question 1 (the name), I offered "Taste Stars" and "My Top 3", but he hasn't answered.
- "Michelin" is a trademark and shouldn't appear on screen. "Quest Stars" in the outline predates the rename. Something passport-flavoured, like "Stamps" or "Top 3 Destinations", may now fit better; offer that.

**§5 "Found during work"** in `TASKS.md` has items Dan hasn't made into tasks. Don't fix them unless he says so:

- the player map's +/− buttons slide over the sticky top bar;
- the visit form has no "Discard changes?" question;
- food page preferences are saved per browser, not per account;
- built-in names in lookups (`CATEGORIES[...]` and similar; use `own()`);
- `doneAt` and `joinedAt` come from the device clock.

**Dashboard:** the alpha dashboard artifact is https://claude.ai/artifact/CRgghEGKGtNHMGfVBza2jM (Data type, slug `5c86d504-b8ed-49b8-91cb-aadd02d383b4`, dataset `datasets/tasks`). **Its data is from P02 and out of date.** To refresh it:

1. Re-export with the script described in the old transcript (it splits on `|`), or write a new one.
2. Upload the CSV.
3. Run `db_write update` on `datasets/tasks` with `ifVersion`.

---

## 3. Going into beta

Dan named the phase change but hasn't said what beta should include. **At the start of the beta chat, ask him in one question.** Suggested default (his call):

1. Close out the alpha checks: the B12 index, then his phone checks for Q14, P01, P02, Q15, Q16, Q17 and Q19. `docs/TEST_CHECKLIST.md` lists them all.
2. Continue the table: Q20 → Q21 → R01–R05.
3. P03, once he answers its questions.
4. Any §5 items he promotes to tasks.

He may also want friends testing it, a version label in the app, or a restyle follow-up. Don't assume any of these.

The rules from `CLAUDE.md` and `TASKS.md` §1 carry over unchanged:

- one task at a time, in table order;
- run tests with and without the change, then the full suite;
- commit `"<ID>: summary"`, then `"docs: record <ID>"`;
- **never push unless Dan asks**;
- ask before starting the next task.

New requests from Dan that aren't in the table become **F** tasks (F01, F02 so far): add a Progress row, then do them the same way.

**Dan's working style**

- He reads over **Remote Control on his phone**. End every turn with a plain closing message: what changed, how it was verified (real numbers), what isn't verified, and **one question with its choices** as the last line. Call the wrap-up tool first.
- He approves step by step ("Yes, start X", "Yes, push"). Rules publishes are his job: give short numbered steps. **Don't create real accounts on the production Firebase.**
- He likes quick turnarounds; F02 was "a quick five minute redesign". When his request is ambiguous, ask one short multiple-choice question. The name "My Town" came from asking.

---

## 4. Running and testing

- **Local:** `python -m http.server 5173`, then http://localhost:5173. It runs in online mode, because the real config is committed. The `taste-quest` launch config in `.claude/launch.json` starts it.
- **Tests:** `python tests/run_tests.py [name-substring ...]` uses Playwright (Python, Chromium) on a demo copy with outside requests blocked. Google Fonts are blocked too, so screenshots show fallback fonts.
  - Helpers: `h.page`, `h.signup(p, name=)`, `go`, `reload`, `add_place` (writes straight to the store), `add_achievement`, `list_mode` (**call it, then `reload`**), `open_place`, `open_add_place`, `modals`, `my_places`, `check`, `rule_violations(db)`.
  - Newer helpers: `friend_setup` (Alex with places, a photo and a trophy, then Bea), `tiny_jpeg`, `fire` / `fire_state` (Q15), `FAKE_LIVE` / `post` (Q16), `shared_place` / `private_docs` / `log_visit` (Q17), `SLOW_LIST` (Q18).
- **`rule_violations(db)`** is a Python mirror of `firestore.rules`. It covers profiles, places, achievements, activity, photos, photoData, reactions and private. **Update it whenever the rules or the written data change.** Demo seed profiles (Maya, Leo) carry a `demo` key the rules would refuse, so check only the current user's data.
- **F02's theme uppercases** headings, chips, badges and the page title. Read those in tests with `text_content` (DOM text), not `inner_text` (on-screen text).
- **Screenshot scripts** I used are throwaway scripts in the session scratchpad. They import `run_tests` and use `build_site`, `serve` and `Harness`. Rewrite one when needed.

---

## 5. Code map (alpha)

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

## 6. Next task: Q20 (when Dan confirms)

From `TASKS.md`: add `manifest.json` (name, icons, theme color) and a small service worker that caches the app's own files, but not Firebase or map tiles. Check with Chrome's install prompt or Lighthouse.

Notes for it:

- **Name:** **"My Town"**, with theme color navy `#14213d`. The background can be paper `#f4efe2`.
- **Icons:** a ✈️ or 🛂 icon, as PNGs at 192 and 512 px, plus an `apple-touch-icon` for the iPhone home screen. iOS uses `apple-touch-icon` and `apple-mobile-web-app-*` meta tags.
- **Scope:** the site lives at `/taste-quest/`, so use relative `start_url` and `scope` values (`./`). Register the service worker at `./sw.js`.
- **Caching:** cache-first for the app shell, then update in the background. Bump a cache version on each release, so a push isn't stuck behind an old cache: Dan has been told "pull down to reload".
- **Don't cache** gstatic Firebase, Firestore, Google Fonts or map tiles. Q19 already covers offline data.
- **Tests:** Playwright can check that the manifest parses and the service worker registers on the demo copy. Dan checks "Add to Home Screen" on the iPhone, so the task ends as Needs Dan.

---

## 7. Environment quirks (Windows; Dan's PC)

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
