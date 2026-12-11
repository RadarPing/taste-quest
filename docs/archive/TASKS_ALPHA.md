> **Archived 2026-12-11.** This is the full alpha task list and work record (T00–F02, the alpha Work log, and the first beta-day entries) exactly as it stood when the beta plan was written. The live list is `TASKS.md` at the repo root. Use this file for history only: task steps, how each alpha task was verified, and commit hashes.

# My Town (formerly Taste Quest): update plan and work record

> **Alpha complete (2026-12-10).** Dan closed the alpha build at live `main` `4924002` (tag `v0.1.0-alpha`, pushed). The beta continues from this file: see `docs/HANDOFF.md` §3. 37 tasks Done, 8 Needs Dan, 8 Not started; full suite 101 passed. **Beta (from 2026-12-10):** B12, P01, P02, Q16 and Q17 confirmed by Dan; Q15 reopened (🔥 won't save online). 43 Done, 2 Needs Dan (Q14, Q19).

This file is the task list **and** the record of finished work for the next Taste Quest update.
Claude Code reads it at the start of every session, works on one task at a time, and writes back here when a task is verified.

- **Source:** the code review of commit `bdd73de` (2026-12-10). Bug numbers B01–B20 match that review's table.
- **In scope:** the 20 bugs, the quality-of-life list, and the new restaurant data on the map.
- **Beta scope (Dan, 2026-12-11):** section 2b. Stamps, the travel theme and the airplane loading screens are now **in** scope; the rest of the Brainstorm list below still isn't.
- **Out of scope until Dan says otherwise:** everything from the review's *Brainstorm* section. That covers the fog-of-war map, taste duels, passport stamps, wishlist overlap, squad quests, the wheel, rarity tiers, the yearly recap, dish rankings, and all restyling: themes, fonts, map tile style, icon sets and the sound system. Don't start these, even partly. If a task seems to need one, stop and ask.

---

## 1. How to work from this file (read every session)

### 1.1 Start of every session

1. Read this whole file, then `git status` and `git log --oneline -10`.
2. Check the **Work log** (section 4) for the last entry, so you know what was done and how it was verified.
3. If a task is marked **In progress**, finish or resume that one first. Check its steps against the code to see how far it got.
4. Otherwise pick the **first task in the Beta table (section 2b) whose status is `Not started` and whose `Depends on` tasks are all `Done`.** (Section 2 is the alpha record.) Work through the table in order. Don't jump ahead because something looks easier.
5. Tell Dan in one line which task you're starting and why it's next.

### 1.2 Doing a task

1. Set its status to `In progress` in the Progress table and save this file.
2. Follow the task's **Steps**. They're a guide, not a cage: if you find a better way that meets the same **Done when** checks, use it and say so in the log.
3. Stay inside the task. If you notice another problem, don't fix it now: add it to **section 5, Found during work**, with the file, line and what you saw.
4. Keep the existing style: plain ES modules, no framework, no build step, every piece of user text through `esc()`, and the store interface used the same way by both backends.
5. Anything that changes behaviour in online mode must work in **both** `LocalStore` and `FirebaseStore`.

### 1.3 Verifying (a task isn't done until this passes)

A task is **Done** only when every item under its **Done when** list has been checked and passes. For each check:

- **Browser checks:** run the site locally (`python -m http.server 5173`) and check it in a real browser, or with the Playwright test suite in `tests/` (set up in T00). Where a task says "add a test", add it to `tests/run_tests.py` and make sure it passes.
- **Run the whole test suite** before marking any task Done, not only the new test, so nothing earlier broke.
- **Check the browser console:** no new errors. Blocked fonts and map tiles in the test harness don't count.
- **Firebase-only checks** (rules, indexes, auth emails) can't be finished alone. Do the code part, write exactly what Dan must do in the Firebase console, and set the status to `Needs Dan`. Mark it `Done` only after Dan confirms.
- **Phone-only checks** (for example iPhone long-press): same as above, `Needs Dan` with clear test steps.

If a check fails, the task stays `In progress`. Fix it, or set it to `Blocked` with the reason in the log.

### 1.4 Recording (after verification passes)

1. Commit that one task: `git commit -m "B04: disable submit while saving"`. Use one commit per task, with the task ID first.
2. In the **Progress table**, set the status to `Done`, and fill in the date and the short commit hash.
3. Tick the task's own **Done when** boxes (`- [x]`).
4. Add one row to the **Work log**: date, task, commit, what changed (files and one line), and **how it was verified** (which checks or tests, and the result).
5. Save this file and commit it with the task, or right after it as `docs: record B04`.
6. **Don't push.** Pushing to `main` publishes the live site. Push only when Dan says so; a natural point is the end of each phase.

### 1.5 Status values

| Status | Meaning |
| --- | --- |
| Not started | Nobody has touched it |
| In progress | Being worked on now (only one task at a time) |
| Needs Dan | Code is done; a console, phone or decision step is waiting on Dan. The log says exactly what. |
| Blocked | Can't continue; the reason is in the log |
| Deferred | Dan moved it after the beta; not picked up until he says so |
| Done | Every Done-when check passed and is recorded in the Work log |

---

## 2. Progress table

| ID | Task | Phase | Depends on | Status | Date | Commit |
| --- | --- | --- | --- | --- | --- | --- |
| T00 | Baseline and test harness | 0 Setup | none | Done | 2026-12-10 | 010db0b |
| B02 | Safe colors in `style=` attributes | 1 Shared data | T00 | Done | 2026-12-10 | 935aec5 |
| B03 | Server timestamps and feed limits | 1 Shared data | T00 | Done | 2026-12-10 | 4e7b2eb |
| S01 | Tighten `firestore.rules` | 1 Shared data | B02, B03 | Done | 2026-12-10 | 3e313f6 |
| B07 | Unlock posts once, points capped | 1 Shared data | S01 | Done | 2026-12-10 | a0cb6dd |
| B01 | Navigation race in `route()` | 2 Navigation | T00 | Done | 2026-12-10 | b356c5f |
| B11 | First login renders twice | 2 Navigation | B01 | Done | 2026-12-10 | cefcd99 |
| B08 | Clean up on logout | 2 Navigation | B01 | Done | 2026-12-10 | 1d6d971 |
| B04 | No double submit on forms | 3 Double submits | T00 | Done | 2026-12-10 | a5f6b92 |
| B06 | No double unlock on ✓ | 3 Double submits | B04 | Done | 2026-12-10 | 1e2676f |
| B05 | Local date, not UTC | 4 Other bugs | T00 | Done | 2026-12-10 | 97ecd9f |
| B09 | Escape closes only the top popup | 4 Other bugs | T00 | Done | 2026-12-10 | 93e1dca |
| B10 | Two tabs in demo mode | 4 Other bugs | T00 | Done | 2026-12-10 | c1f5d02 |
| B12 | Player page activity query | 4 Other bugs | B03 | Done | 2026-12-10 | 5778f0a |
| B13 | Friendly auth error messages | 4 Other bugs | T00 | Done | 2026-12-10 | 1845e9c |
| B14 | Emoji fields keep whole emoji | 4 Other bugs | T00 | Done | 2026-12-10 | a89f019 |
| B15 | No blank names | 4 Other bugs | T00 | Done | 2026-12-10 | 4773f2e |
| B16 | Profile lookups use own keys only | 4 Other bugs | T00 | Done | 2026-12-10 | c42db8d |
| B17 | Website links http(s) only | 4 Other bugs | T00 | Done | 2026-12-10 | 371fa4d |
| B18 | Keyboard access for cards and rows | 4 Other bugs | T00 | Done | 2026-12-10 | ed4ea13 |
| B19 | Drop-pin button (iPhone has no long-press) | 4 Other bugs | T00 | Done | 2026-12-10 | c8232ee |
| B20 | Unlocked tab respects Sort | 4 Other bugs | T00 | Done | 2026-12-10 | 4fcf70f |
| Q01 | Undo for deleted visits | 5 QOL food | B04 | Done | 2026-12-10 | c26f864 |
| Q02 | Log visit from the map popup | 5 QOL food | B04 | Done | 2026-12-10 | da844cd |
| Q03 | Remember all filters | 5 QOL food | T00 | Done | 2026-12-10 | 0c0612f |
| Q04 | "Near me" button | 5 QOL food | T00 | Done | 2026-12-10 | 555bcc8 |
| Q05 | Clear a place's pin | 5 QOL food | T00 | Done | 2026-12-10 | a77ca42 |
| Q06 | Categories match without regard to case | 5 QOL food | T00 | Done | 2026-12-10 | ed3f08b |
| Q07 | Compact stats on phones | 5 QOL food | T00 | Done | 2026-12-10 | 157ba98 |
| Q08 | Edit a visit | 5 QOL food | B04 | Done | 2026-12-10 | 1029e6d |
| Q09 | Ask before discarding a changed form | 5 QOL food | B09 | Done | 2026-12-10 | 229e251 |
| Q11 | Steps keep their own IDs | 5 QOL achievements | T00 | Done | 2026-12-10 | aa72b8e |
| Q10 | Achievements that count from the diary | 5 QOL achievements | Q11 | Done | 2026-12-10 | e38fd8b |
| Q12 | Remember achievement tab and sort | 5 QOL achievements | B20 | Done | 2026-12-10 | c94b845 |
| Q13 | "Due soon" view and menu badge | 5 QOL achievements | B05 | Done | 2026-12-10 | 09237d3 |
| Q14 | Forgot password | 5 QOL accounts | B13 | Needs Dan | 2026-12-10 | ac0d979 |
| P01 | Photos on visits (Dan's request) | 5 QOL food | Q08 | Done | 2026-12-10 | a8f15b6 |
| P02 | Viewing people's accounts (Dan's request) | 5 QOL accounts | P01 | Done | 2026-12-10 | a364b93 |
| F01 | My Profile opens my public page (Dan's fix) | 5 QOL accounts | P02 | Done | 2026-12-10 | 9d47a0c |
| F02 | Rename to "My Town" + quick passport/airport restyle (Dan's request) | 5 QOL everywhere | — | Done | 2026-12-10 | f43169a |
| P03 | "Michelin Stars": top 3 and a custom star (outline; Dan decides first) | 5 QOL accounts | P02 | Replaced by F12–F14 | 2026-12-11 | |
| Q15 | Reactions on feed posts | 5 QOL accounts | S01 | Done | 2026-12-11 | 2676819 |
| Q16 | Live feed with `onSnapshot` | 5 QOL accounts | B01, B08 | Done | 2026-12-10 | 49326fb |
| Q17 | Private notes and amounts | 5 QOL accounts | S01 | Done | 2026-12-10 | a6ce3e7 |
| Q18 | Loading states | 5 QOL everywhere | B01 | Done | 2026-12-10 | 6f948cd |
| Q19 | Firestore offline cache | 5 QOL everywhere | T00 | Needs Dan | 2026-12-10 | 02e83fa |
| Q20 | Installable app (PWA) | 5 QOL everywhere | T00 | Deferred | | |
| Q21 | Export / import my data | 5 QOL everywhere | T00 | Deferred | | |

---

## 2b. Beta plan (Dan, 2026-12-11)

**What My Town is (draft for F03; Dan approves the wording):** a travel passport for your own town. You collect **stamps** for the places you've been, keep a **wishlist** of where to go next, and see your friends' stamps on **one shared map**. No levels, no points, no leaderboard.

**The beta is done when** every task below is Done, the map shows real restaurant data, and Dan has pushed and tagged `v0.2.0-beta`.

**How we build fast**
1. **Words first (F03).** One short brief and a word list (`docs/BRIEF.md`) before any UI work, so every later screen uses the travel words once instead of being renamed twice.
2. **Quick wins next, no rules changes (B1).** Small, visible fixes that only touch the app's own files: Dan can check each one on his phone after a push.
3. **Batch the database rules.** Every change that needs a `firestore.rules` publish (feed clean-up, rarest stays, stamps, shared places) is designed up front in F11, so Dan publishes **once per phase**, not once per task. Pushes wait for the publish, as before.
4. **Mock up only where the look is the question.** The stamp designer (F13) and the airplane loading screen (F10) get one page of 2–3 options for Dan to pick from before building. Everything else is built straight from the steps.
5. **Map data before the shared map.** R01's restaurant snapshot gives every real place a stable ID (`osmId`), which makes matching duplicates (F15) far simpler and more reliable than matching names alone.
6. **Same rules as the alpha:** one task at a time, a test for each, the full suite before Done, commit `"<ID>: …"`, never push unless Dan asks. Push and check on the phone at the end of each phase.

**Open questions for Dan** (answer before the task that needs it; defaults in brackets)
- **(a) Achievements and points, before F09.** With no leaderboard and no RPG words, what happens to Achievements? [Keep the to-do list as **"Trips"** (goals with steps and due dates), drop points and "unlocked"; finishing one says "Trip complete".]
- **(b) Basic stamps, before F14.** Is a basic stamp something you give by hand, or does every place marked Been there get one automatically? [By hand, one tap, unlimited.]
- **(c) Shared map, before F15.** Does the shared map show every player's places (one pin per real place, with who has been there), or only merge your own duplicate copies? [Both: your copies merge, and the map shows one pin per real place with friends' stamps on it.]
- **(d) Wishlist, before F07.** A separate Wishlist tab (places marked Want to try, plus ones copied from friends) is the plan. [Yes.]

### Beta table (work in this order)

| ID | Task | Phase | Depends on | Status | Date | Commit |
| --- | --- | --- | --- | --- | --- | --- |
| F03 | Brief and word list (`docs/BRIEF.md`) | B0 Define | — | Not started | | |
| F04 | Tapping a place in the list shows it on the map | B1 Quick wins | F03 | Not started | | |
| F05 | Change a place's status, or fix its details, in one tap | B1 Quick wins | F03 | Not started | | |
| F06 | Find the address from a place's name | B1 Quick wins | F03 | Not started | | |
| F07 | Wishlist tab | B1 Quick wins | F03 | Not started | | |
| F08 | Remove the leaderboard | B1 Quick wins | F03 | Not started | | |
| F09 | Travel words everywhere; no levels, points or RPG words | B1 Quick wins | F03, F08 | Not started | | |
| F10 | Airplane loading screens | B1 Quick wins | F03 | Not started | | |
| F11 | Undone things leave the feed (+ the beta's rules design) | B2 Feed and rules | F09 | Not started | | |
| F12 | Rarest stays: your top 3, edited slot by slot | B3 Stamps | F11 | Not started | | |
| F13 | Stamp designer (placeholders first) | B3 Stamps | F11 | Not started | | |
| F14 | Give stamps: 5 special, unlimited basic | B3 Stamps | F12, F13 | Not started | | |
| R01 | Restaurant snapshot script | B4 Map data | F03 | Not started | | |
| R02 | "Discover" layer on the food map | B4 Map data | R01 | Not started | | |
| R03 | Add a place from a discovered pin | B4 Map data | R02 | Not started | | |
| R04 | Name search uses the snapshot first (extends F06) | B4 Map data | R01, F06 | Not started | | |
| F15 | One shared map: merge duplicate places | B4 Map data | R01, F11 | Not started | | |
| R05 | Document the data refresh | B4 Map data | R01 | Not started | | |
| F16 | Beta close-out: Q14, Q19, push, tag `v0.2.0-beta` | B5 Close-out | all above | Not started | | |

R01–R05 keep their steps from Phase 6 below.

### Beta tasks

#### F03 · Brief and word list
**Steps:** write `docs/BRIEF.md`: the one-paragraph "what My Town is" (above), who it's for, the four things you do (stamp, wish, plan trips, see friends), and a word list mapping today's words to the travel words (for example place → **spot**, visit → **stay** or **stop**, Achievements → **Trips** if (a) holds, unlocked → **complete**, activity feed → **Departures board**, player → **traveller**). Dan approves or changes the words.
**Done when**
- [ ] `docs/BRIEF.md` exists and Dan has approved the brief and the word list

#### F04 · Tapping a place in the list shows it on the map
**Steps:** in List view, tapping a place with a pin switches to Map view, flies to its pin (zoom 16) and opens its popup; the popup's "Open" still shows the details. A place with no pin opens its details as now. On wide screens, consider list and map side by side (decide in the task; ask Dan if it grows).
**Done when**
- [ ] Test: tap a card in List view → the map is showing, centred on that pin, with its popup open
- [ ] A place with no pin still opens its details

#### F05 · Change a place's status, or fix its details, in one tap
**Steps:** the place popup and details get status buttons (Been there / Want to try / Regular spot / Never again) that save at once, and a clear "✏️ Fix details" that opens the place editor (name, address, pin, category). Uses `savePlace` (Q17) and `busy` (B04).
**Done when**
- [ ] Test: change the status from the popup; it saves and the pin and filters update
- [ ] "Fix details" opens the editor with the place filled in

#### F06 · Find the address from a place's name
**Steps:** in the place form, typing a name and tapping **🔎 Find address** searches for that name near the map's current area (Nominatim with a `viewbox` around the map, `bounded=1`), shows up to 5 matches with their addresses, and picking one fills the address and the pin. R04 later makes it check the restaurant snapshot first.
**Done when**
- [ ] Test (network stubbed): a name search lists matches; picking one fills address and pin
- [ ] Only one search per tap (Nominatim's limit is one request per second)

#### F07 · Wishlist tab
**Steps:** a ✈️ Wishlist tab (menu entry) listing your Want to try places, newest first, with where each came from (yours, or copied from a friend via P02's Want to try). Each row: show on map (F04), mark Been there (F05), remove.
**Done when**
- [ ] Test: a Want to try place shows on the Wishlist; marking it Been there moves it off
- [ ] A place copied from a friend shows there with the friend's name

#### F08 · Remove the leaderboard
**Steps:** the Players page keeps the feed and **Find a player**; the leaderboard box and its loading go. The player search keeps working without it (it may need its own list of players).
**Done when**
- [ ] Test: Players shows the feed and the player search, no leaderboard; finding a player still opens their page

#### F09 · Travel words everywhere
**Steps:** apply F03's word list to every screen, toast and feed post. Remove levels, points, "unlocked" and other RPG words (about 80 places in `js/` today: `points` ×38, `unlocked` ×30, `level` ×7, `quest` ×7). Points stop showing; whether stored points are dropped follows question (a). Old feed posts keep their saved text. Tests that read on-screen words are updated in the same task.
**Done when**
- [ ] A search of `js/` and `index.html` finds none of the retired words on screen (test)
- [ ] Full suite passes with the new words

#### F10 · Airplane loading screens
**Steps:** mock up 2–3 options first (for example a plane crossing a dotted route, or a departures board flipping). Then replace Q18's grey placeholder cards with the chosen design, keeping Q18's rules: it shows only while loading, and an error still replaces it. Respect "reduce motion".
**Done when**
- [ ] Dan picked an option
- [ ] Test: a slow page shows the airplane loader, then the content; an error still shows the error card

#### F11 · Undone things leave the feed (+ the beta's rules design)
**Steps:**
1. Feed posts get a reference to what they're about (`ref`: place, visit or trip ID). Deleting a visit or place, un-marking a trip, or Undo removes or brings back its post.
2. Rules: the owner may delete their own posts, and `ref` is allowed. **In the same rules change, add everything B3 and F15 need** (rarest stays on the profile, stamps, stamp designs, shared place IDs), so Dan publishes once.
3. Update `rule_violations(db)` to match.
**Done when**
- [ ] Test: delete a visit → its post is gone; Undo → it's back
- [ ] `rule_violations` mirrors the new rules; Dan has published them (**Needs Dan**)

#### F12 · Rarest stays: your top 3
**Steps:** three slots on your passport page (My Profile → your public page). Each slot is edited directly: tap it, pick one of your places (search box), or clear it. Shown at the top of your page as three big cards; friends see them too. A deleted place leaves its slot empty.
**Done when**
- [ ] Test: set slot 2, reload, it's still there; a friend's view shows it; deleting the place empties the slot

#### F13 · Stamp designer (placeholders first)
**Steps:** a stamp designer built from the achievements' badge designer: shape (round, oval, rectangle, postage edge), ink color, an emoji or initials in the middle, text around the edge, a date line. Start with placeholder art; detailed stamps come later. Each player has **a few** stamp designs: a **basic** stamp and up to a few **special** stamps. Mock up first.
**Done when**
- [ ] Dan picked a direction from the mockup
- [ ] Test: design a stamp, save, reload; it draws the same

#### F14 · Give stamps
**Steps:** on your own places only: give a **basic** stamp (unlimited) or one of your **special** stamps (5 places in total can hold a special stamp), with an optional short note and the date. Stamps show on the card, popup, pin and your passport page; giving one posts to the feed. Rarest stays (F12) sit above them.
**Done when**
- [ ] Test: the 6th special stamp is refused with a clear message; basic stamps have no limit
- [ ] A friend sees your stamps on your page and the shared map

#### F15 · One shared map: merge duplicate places
**Steps:** decide with Dan per question (c). A place's **shared ID** is its `osmId` when it came from the snapshot; otherwise it's matched by the same address, or by being within about 40 m with a similar name (ignore case, punctuation, "the", "&"/"and"; a small edit-distance check). Your own duplicates offer **Merge** (keeps all visits and photos). The shared map draws one pin per real place, with who's been there.
**Done when**
- [ ] Tests: two copies with the same `osmId` merge; "Franklin BBQ" and "Franklin Barbecue" 20 m apart are matched; two different places 20 m apart aren't
- [ ] Merging keeps every visit and photo

#### F16 · Beta close-out
**Steps:** Dan's open phone checks (Q14 reset email, Q19 offline), a full suite run, a push with Dan's OK, his phone check of the whole beta, and the tag `v0.2.0-beta`.
**Done when**
- [ ] Q14 and Q19 Done; the beta is live and tagged

---

## 3. Tasks

### Phase 0: Setup

#### T00 · Baseline and test harness

**Why:** every later task is verified by tests, so they need a working harness first.

**Steps**
1. Confirm the working tree is clean and on `main`. Create a branch `update-2026-12` and do all the work there.
2. Check whether the evening date fix (B05) is already in the code: search `js/ui.js` for `localDate`. Note the result in the log.
3. Create `tests/run_tests.py` from the review's Playwright suite (Dan has the file `run_tests.py`; ask for it if it isn't in the repo). Change it so it:
   - builds a throwaway copy of the site in a temp folder, sets `FIREBASE_CONFIG = null` in that copy, and serves Leaflet from a local copy (`npm i leaflet@1.9.4` into `tests/`, never into the site itself);
   - uses relative paths and works on Windows (`python tests/run_tests.py`);
   - uses Playwright's own Chromium (`pip install playwright` then `python -m playwright install chromium`), not a hard-coded Chrome path;
   - prints `PASS` or `FAIL` per check and exits with code 1 if anything fails.
4. Flip each check so it **passes when the bug is fixed** (today most of them fail). Name each check after its task ID, for example `B04 double-tap Log visit saves one visit`.
5. Add `tests/node_modules/` and test screenshots to `.gitignore`.
6. Run the suite and record the baseline: which checks fail now. They should match B01, B04, B05, B06, B07, B08, B09, B10, B11, B14, B15, B16, B17 and B18.

**Done when**
- [x] `python tests/run_tests.py` runs from the repo root on Dan's PC
- [x] Baseline results are written in the Work log
- [x] The site's own files are unchanged by the harness (`git diff -- js css index.html` is empty)

---

### Phase 1: Shared data (do before inviting friends)

#### B02 · Safe colors in `style=` attributes

**Problem:** another player's `color` goes into `style="…"` unchecked. `esc()` doesn't stop `;`, so `red;background-image:url(https://…)` makes every viewer's browser request that URL.

**Steps**
1. Add `export const safeColor = (c, fallback = "#ff4f8b") => /^#[0-9a-f]{6}$/i.test(c || "") ? c : fallback;` to `ui.js`.
2. Use it everywhere a color reaches CSS: `avatar()` in `ui.js`; pins, cards and the popup header in `food.js`; place cards and pins in `players.js`; `bg1`, `bg2` and `border` in `iconHTML()` in `fx.js`.
3. Search for every `style="` and `--c:`, and check that none is left using raw data.
4. Add a test: set a profile color to `red;background-image:url(https://attacker.example/x)`, open Players, and assert that no request to `attacker.example` is made.

**Done when**
- [x] The new test passes, and so does the whole suite
- [x] Normal colors still show on avatars, pins, cards and badges (manual check)

#### B03 · Server timestamps and feed limits

**Problem:** feed posts carry `at: Date.now()` from the browser, so a post dated in the far future sits at the top of the feed forever.

**Steps**
1. In `FirebaseStore.addActivity`, write `at: serverTimestamp()`. When reading, turn Firestore `Timestamp`s into milliseconds (`d.at?.toMillis?.() ?? d.at`) so `timeAgo()` and sorting keep working.
2. Do the same for `createdAt` and `updatedAt` in `add` and `update`.
3. Limit `text` to 200 characters on the client before posting.
4. `LocalStore` keeps `Date.now()`, which is fine because it's one browser.

**Done when**
- [x] In demo mode the feed still shows and sorts correctly (test passes)
- [x] The rule part is covered by S01

#### S01 · Tighten `firestore.rules`

**Steps**
1. Update `firestore.rules`:
   - **profiles:** `name` is a string of 1–30 characters, `bio` is at most 160, `color` matches `^#[0-9a-fA-F]{6}$`, `avatar` is at most 16 characters, and only known keys are allowed (`hasOnly`).
   - **places:** `name` is 1–80 characters, `notes` at most 2000, `color` matches the hex pattern, `price` is 0–4, `rating` is 0–5, `visits` has at most 500 entries.
   - **achievements:** `title` is 1–60 characters, `points` is a whole number 0–1000.
   - **activity:** `type` is one of `join`, `place`, `visit`, `goal`, `achievement`; `text` is at most 200 characters; `at == request.time`.
2. Use the Firestore emulator if Dan has the Firebase CLI. Otherwise, write the test cases (allowed and denied writes) into the log for Dan to try in the console's Rules Playground.
3. Write the exact console steps for Dan: Firestore → Rules → paste → Publish.

**Done when**
- [x] Rules are written and each case is listed in the log as allowed or denied
- [x] Dan has published them and confirmed signup, add place, log visit and the feed still work online → then `Done` (until then: `Needs Dan`)

**Steps for Dan (written 2026-12-10)**

⚠️ **Timing:** the live site still runs the old code from `main`, which stamps feed posts with the phone's clock. Once these rules are published, the live site's feed posts are **refused** until this branch is pushed. Places and visits still save. So publish the rules, test locally (step 3), and push soon after.

1. *(Optional)* Firebase console → **Firestore Database → Rules → Rules Playground**: try the 19 cases in the S01 Work log row. 1–4 should be allowed and 5–19 denied.
2. Firestore Database → **Rules**: replace everything with the contents of `firestore.rules` from branch `update-2026-12`, then click **Publish**.
3. Test against the real Firebase from your PC. This branch's `config.js` is already in online mode, and `localhost` is authorized by default. In the project folder, run `python -m http.server 5173`, then open http://localhost:5173:
   - sign up (or log in);
   - add a place;
   - log a visit to it;
   - complete an achievement;
   - open **Players & Activity**: your posts should show, with "just now" times, newest first.
4. If anything fails, press F12 → Console and send Claude the red error. A `permission-denied` error names the rule that was hit.
5. Tell Claude it worked. S01 → `Done`, and it's a good point to push (end of the Phase 1 work).

#### B07 · Unlock posts once, points capped

**Problem:** re-lock then re-complete posts "unlocked" again each time, and points are self-assigned.

**Steps**
1. When an achievement is first completed, store `firstUnlockedAt`. Post the "unlocked" feed entry only when that field was empty.
2. Keep the points input range at 0–1000; the rules from S01 enforce it.
3. Add a test: complete, re-lock and complete again; the feed has exactly one unlock post.

**Done when**
- [x] The new test passes, and so does the whole suite (no new failures; the remaining 9 are the T00 baseline for tasks not yet done)

---

### Phase 2: Navigation

#### B01 · Navigation race in `route()`

**Problem:** leaving a page while it loads makes the old page's error or content replace the new page.

**Steps**
1. In `app.js`, add `let navId = 0`. In `route()`, set `const nav = ++navId` at the top.
2. After `await render…()`, if `nav !== navId`, call the returned cleanup right away and return without touching `#view`.
3. In the `catch`, show the error card only if `nav === navId`.
4. Pages that keep loading after their first render (`players.js` `load()` on its timer) must not write if their elements are gone. Check `view.isConnected`, or that the element exists, before writing.

**Done when**
- [x] The slow-backend test passes (Players → Achievements quickly; the Achievements page shows normally)
- [x] No console errors when clicking quickly between all four pages ten times

#### B11 · First login renders twice

**Problem:** `location.hash = "#/food"` fires `hashchange` and then `route()` is also called directly, so the food map is built twice and one map is leaked.

**Steps:** after login, if there's no hash, use `history.replaceState(null, "", "#/food")` and then call `route()` once.

**Done when**
- [x] The test "First login renders the Food page once" passes (`L.map` called once)

#### B08 · Clean up on logout

**Problem:** logging out from Players leaves its 30-second timer running, which errors every 30 s.

**Steps:** in the `onAuth` handler, when `user` is null: `navId++`, call `cleanup?.()`, set `cleanup = null`, run `closeAllModals()`, and clear `#view`.

**Done when**
- [x] The test "Players page stops polling after logout" passes
- [x] Logging out and in as a second user shows that user's data, with no leftovers (automated in place of the manual check: see Work log)

---

### Phase 3: Double submits

#### B04 · No double submit on forms

**Steps**
1. Add `busy(btn, fn)` to `ui.js`: if the button is disabled, return; otherwise disable it, `await fn()`, and re-enable it in `finally`.
2. Use it on every submit that saves: visit form, place form, achievement form, profile form, auth form, delete-visit and delete-place buttons.

**Done when**
- [x] The double-tap test passes: one visit saved, one feed post, one popup
- [x] Every form still saves normally (whole suite passes)

#### B06 · No double unlock on ✓

**Steps:** wrap `toggleDone` and `toggleStep` so a second click while saving is ignored (with `busy()` or an in-flight `Set` of achievement IDs).

**Done when**
- [x] The double-click ✓ test passes: one unlock post, one celebration card

---

### Phase 4: Other bugs

#### B05 · Local date, not UTC
**Steps:** if T00 found `localDate()` already in the code, check that it's used in `food.js`, `achievements.js` and the seed data in `store.js`. Otherwise add it and replace `today()` and every `toISOString().slice(0, 10)` meant as a calendar date.
**Done when**
- [x] The 8:30 pm America/Chicago test passes (the default date is the same day)

#### B09 · Escape closes only the top popup
**Steps:** in `ui.js`, keep open popups in an array (a stack). One shared `keydown` listener closes only the last one. `closeAllModals()` still closes them all.
**Done when**
- [x] Test passes: Escape on "Are you sure?" leaves the place popup open

#### B10 · Two tabs in demo mode
**Steps:** in `LocalStore`, listen for the `storage` event and reload `this.db` when `tq-db-v1` changes. Also re-read from localStorage at the start of each write and merge before saving.
**Done when**
- [x] Two-tab test passes: places from both tabs are saved

#### B12 · Player page activity query
**Steps:** add `listActivityFor(uid, n)` to both stores. Firebase uses `where("uid","==",uid)`, `orderBy("at","desc")` and `limit(n)`. Use it in `renderPlayer`. Firestore will ask for an index: the console error contains a link to create it. That's a `Needs Dan` step.
**Done when**
- [x] Demo mode: a player's page shows their activity even when 100+ newer posts by others exist (add a test)
- [x] Dan created the index and the player page loads online. **Reopened 2026-12-10:** on the live site every player page showed "Something broke… The query requires an index", so the index doesn't exist in the live database. Since P02's follow-up fix, the page still opens, with "Recent activity couldn't load right now" until the index is made.
  - **Dan's step:** while signed in to Firebase as the project owner, open this link and tap **Create index** (collection `activity`: `uid` Ascending, `at` Descending): https://console.firebase.google.com/v1/r/project/taste-quest-744cb/firestore/indexes?create_composite=ClJwcm9qZWN0cy90YXN0ZS1xdWVzdC03NDRjYi9kYXRhYmFzZXMvKGRlZmF1bHQpL2NvbGxlY3Rpb25Hcm91cHMvYWN0aXZpdHkvaW5kZXhlcy9fEAEaBwoDdWlkEAEaBgoCYXQQAhoMCghfX25hbWVfXxAC . Wait until it shows **Enabled** (usually 1–5 minutes, under Firestore Database → Indexes), then open a player's page: their recent posts show. Tell Claude → B12 `Done`.

**Steps for Dan (written 2026-12-10).** Do these together with the S01 local test (same server, same session):
1. With `python -m http.server 5173` running and logged in at http://localhost:5173, click your own avatar → your player page.
2. Until the index exists, the page shows "Something broke loading this page". Press F12 → Console. The red Firestore error says *"The query requires an index"* and contains a link to console.firebase.google.com.
3. Click that link (you must be signed in as the project owner) → **Create index**. It's on the `activity` collection: `uid` Ascending, `at` Descending.
4. Wait until its status is **Enabled** (usually 1–5 minutes; Firestore → Indexes shows it), then reload your player page. Your recent posts should show.
5. Tell Claude. B12 → `Done`. Push only after this, or the live player pages show the error until the index exists.

#### B13 · Friendly auth error messages
**Steps:** in `friendlyAuthError`, add messages for `operation-not-allowed` ("Sign-ups are turned off right now"), `too-many-requests`, `network-request-failed` and `user-disabled`. The fallback should never show raw "Firebase: Error (…)" text.
**Done when**
- [x] Each code maps to a plain message (check with a small unit test that calls the function with each code)

#### B14 · Emoji fields keep whole emoji
**Steps:** remove `maxlength` from the pin emoji, avatar and badge emoji inputs. On input, keep only the first grapheme: `[...new Intl.Segmenter().segment(v)][0]?.segment ?? ""`. The badge field may keep up to 2 graphemes.
**Done when**
- [x] Tests pass for 🧑‍🍳 and 🏳️‍🌈

#### B15 · No blank names
**Steps:** after `trim()`, if the place name, display name or achievement title is empty, show a toast and don't save. Also add `pattern=".*\S.*"` to those inputs.
**Done when**
- [x] The blank-name tests pass for all three forms

#### B16 · Profile lookups use own keys only
**Steps:** use `Object.hasOwn(ctx.profiles, id)` in `renderPlayer` and anywhere else `ctx.profiles[...]` takes an ID from the URL or from data.
**Done when**
- [x] Test passes: `#/player/constructor` shows "Player not found"

#### B17 · Website links http(s) only
**Steps:** on save, keep `website` only if `new URL(v).protocol` is `http:` or `https:`. If someone types `example.com`, add `https://`. Check again when rendering.
**Done when**
- [x] Test passes: a `javascript:` website isn't saved or linked

#### B18 · Keyboard access for cards and rows
**Steps:** make place cards, feed avatars and names, and leaderboard rows real `<button>` or `<a href>` elements (or add `tabindex="0"`, `role="button"` and an Enter/Space handler). Keep the current look.
**Done when**
- [x] Test passes: Tab reaches a place card and Enter opens it
- [x] The same works for a leaderboard row (automated in place of the manual check: see Work log)

#### B19 · Drop-pin button
**Steps:** add a small "📍 Drop pin here" button on the food map that opens the add form with the map's center. Keep right-click for desktop.
**Done when**
- [x] The button works in demo mode (test)
- [x] Dan confirms on his iPhone → `Done` (until then: `Needs Dan`)

**Steps for Dan (written 2026-12-10).** This needs the live site, because a local server on the PC can't be opened from the iPhone with login working (Firebase only accepts `localhost` and the GitHub Pages address). So do it after Claude pushes `update-2026-12` to `main` (ask Claude to push, then wait about a minute for GitHub Pages to update).
1. On your iPhone, open https://radarping.github.io/taste-quest/ in Safari and log in. If you still see the old version, pull down to reload.
2. Go to **Food Map & Diary** in **Map** view. You should see a **📍 Drop pin here** button in the top right corner of the map.
3. Drag the map so the spot you want is in the middle, then tap **📍 Drop pin here**.
4. The **Add a food place** form opens, and its small map shows a pin at that spot (the address may fill in by itself). Type a name and tap **Add place**.
5. The new pin shows on the food map at that spot. Delete the test place afterwards if you like.
6. Tell Claude it worked (or what went wrong). B19 → `Done`.

#### B20 · Unlocked tab respects Sort
**Steps:** add an "Unlocked date" sort option. On the Unlocked tab, default to it, but respect whatever Dan picks.
**Done when**
- [x] Choosing A–Z on the Unlocked tab sorts A–Z (test)

---

### Phase 5: Quality of life

Each item below needs a test or a written manual check in its log entry.

**Next up (added by Dan, 2026-12-10)**
- **P01 · Photos on visits.** Dan asked for this as the next change, ahead of Q15. Let a visit carry up to 3 photos of the food.
  - **Adding:** the visit form (log and Q08 edit) gets "📷 Add photo". On a phone it offers the camera or the photo library (`<input type=file accept="image/*" multiple>`). Picked photos show as small thumbnails with ✕ to remove before saving.
  - **Shrinking first:** each photo is resized in the browser (longest side about 1280 px, JPEG about 0.8 quality, so roughly 150–300 KB), and EXIF data such as GPS position is dropped because the image is redrawn. Phone photos are 3–10 MB, which would be slow on mobile data and fill the free tier fast.
  - **Showing:** thumbnails on each visit in the place popup; tapping one opens it full size in a popup (Escape/✕ close it, B09). The place card could show the newest photo; decide during the task.
  - **Deleting:** removing a photo, a visit (Q01 Undo must bring its photos back) or a place removes its photos too.
  - **Feed:** a visit posted with a photo may show a small thumbnail in the activity feed (optional; ask Dan).
  - **Where photos are stored: a decision for Dan before starting.**
    - (a) **Firebase Storage.** The usual place for files. But Cloud Storage for Firebase now needs the pay-as-you-go **Blaze** plan (a card on file). Small use stays inside the free allowance, and a budget alert can be set. Needs `storage.rules` (only the owner writes `photos/{uid}/…`, signed-in users read) and Dan to switch the plan in the Firebase console.
    - (b) **Firestore, no card needed (suggested to start).** Store each shrunk photo as its own document in a `photos` collection (`{ uid, placeId, visitId, data, createdAt }`), at most about 700 KB each (Firestore's limit is 1 MiB per document). Stays on the free Spark plan (1 GiB stored, 50k reads a day), enough for a few thousand photos among friends. Needs a `firestore.rules` entry (owner writes, size check, signed-in read), which Dan publishes. Can move to (a) later.
    - Demo mode keeps photos in localStorage, which only holds about 5 MB, so demo mode allows only a few photos and says so when full.
  - **Privacy:** photos are visible to the signed-in friends, like the rest of the diary. If Q17 (private notes) is done later, decide whether photos can be private too. Q21 (export) should include photos.
  - **Done when:** photos can be added, seen full size, removed, and survive a reload; deleting a visit or place removes its photos and Undo restores them; a 10 MB test image is stored under the size limit; no console errors; full suite passes. **Needs Dan:** publish the rules, then add a photo from the iPhone camera on the live site and see it from another account.
  - **Decision (Dan, 2026-12-10): (b) Firestore, no card.**
  - [x] Add, see full size, remove, survive a reload (test)
  - [x] Deleting a visit or place removes its photos; Undo restores them (test)
  - [x] A 10 MB+ test photo is stored under the size limits (test)
  - [x] No console errors; full suite passes
  - [x] **Dan's steps, in this order.** 1) Firebase console → Firestore Database → **Rules**: paste the whole of `firestore.rules` from this repo and tap **Publish**. Do this **before** step 2, or photo saves are refused (the visit still saves, with a "Couldn't save a photo" message). 2) Ask Claude to push. 3) On your iPhone, on the live site, open a place, tap **📷 Add photo**, take a photo with the camera, and log the visit. The thumbnail shows under the visit; tap it for the full photo. 4) Log in as another account (or ask a friend) and open your page under Players: the photo shows on that visit. 5) Delete a test visit with a photo and tap Undo: the photo comes back. Tell Claude what happened → P01 `Done`.

- **P02 · Viewing people's accounts.** Dan asked for this after photos (2026-12-10). Today a player's page (`#/player/{id}`, from the leaderboard or a feed name) shows their profile, level and stats, trophy case, "Working on", a map of their places, place cards with the last 2 visits (and P01 photos), and their recent posts. But nothing on it can be opened: their place cards are not clickable, and only 2 visits show per place. The plan:
  - **Open a friend's place:** tapping one of their place cards or map pins opens a **read-only** place popup: category, price, stars, status, address with Directions, website, tags, notes, and the **full visit history with all photos** (tap for full size). No Edit, Delete or Log visit buttons; their data can't be changed (the S01 rules already stop that).
  - **Their places as a list:** the same search, category, status and sort controls as the food page, read-only, so a friend with 80 places is easy to browse. Their filters aren't saved over Dan's own food-page filters (Q03).
  - **Get to people more easily:** a "Players" list with a search box by name, as well as the leaderboard; avatars and names in the feed already open player pages (B18).
  - **Their achievements:** tapping a trophy shows its description, points, and unlock date (read-only).
  - **Decisions for Dan before starting:** (1) Add a "📌 Want to try" button on a friend's place that copies it (name, address, pin, category) into Dan's own diary as Want to try? (2) Should Dan's own page (`View my public page`) look exactly like what friends see? (It does today.)
  - **Privacy note:** everything here is already readable by any signed-in player under the S01 rules; P02 only makes it easier to see. Q17 (private notes and amounts) is the task that hides things.
  - **Done when:** a friend's place opens read-only with every visit and photo; their places can be searched and filtered; players can be found by name; no edit controls appear on anyone else's data; tests for each, no console errors, full suite passes. Dan checks on his iPhone with a second account.
  - **Decisions (Dan, 2026-12-10):** (1) Yes, add "📌 Want to try". (2) Not answered, so kept as today: Dan's own page shows what friends see (his places open read-only there too, without Want to try).
  - [x] A friend's place opens read-only with every visit and photo; no edit controls (test)
  - [x] Their places can be searched, filtered and sorted (test)
  - [x] Players can be found by name; trophies show their details (test)
  - [x] Want to try copies once, without the friend's own data (test)
  - [x] No console errors; full suite passes
  - [x] **Dan's check (after a push):** on your iPhone, open a friend's page from Players (or the feed): tap one of their places and check you see every visit and photo, with no Edit or Delete. Tap **📌 Want to try** and check the place appears in your Food Map as Want to try. Try the search box on their places and the "Find a player" box on Players. Tell Claude → P02 `Done`.

- **P03 · "Michelin Stars" (outline only; Dan decides the open questions, then it becomes tasks).** Dan's idea (2026-12-10): each person shows off their best spots and gives out their own award.
  - **Part 1, My top 3:** each player picks up to 3 of their own places as their "stars", in order (⭐ 1, ⭐ 2, ⭐ 3). They show at the top of their player page as three big cards (name, category, photo if P01 has one, their rating), and tapping one opens it (P02's read-only popup for friends). Picking: a "⭐ Set as one of my top 3" option on a place, or a picker on My Profile listing places marked Been there or Regular spot. Changing the top 3 can post to the feed ("put Franklin Barbecue in their top 3").
    - *Data:* `profiles/{uid}.topPlaces = [placeId, placeId, placeId]` (up to 3, in order). The S01 rules list a profile's allowed keys, so `firestore.rules` changes and Dan publishes it. A deleted place drops out of the list.
  - **Part 2, My custom star:** each player designs one award of their own, using the badge designer the achievements already have (emoji, shape, colors; for example "🍴 Dan's Golden Fork"), and a short name and meaning ("Would drive an hour for this"). They can **award** it to places they think deserve it, with a short reason and the date. Awarded places show the star on their card, popup and map pin, and the player page gets a "Places I've awarded" row. Awarding posts to the feed ("awarded 🍴 Golden Fork to Veracruz").
    - *Data:* `profiles/{uid}.star = { name, meaning, icon }` and, per award, `places/{id}.award = { reason, at }` on the player's own place (so the rules stay simple: you can only award your own places). A new feed type `award` needs adding to the rules' list.
  - **Open questions for Dan:**
    1. **Name in the app.** "Michelin" is a real company's trademark, so the app shouldn't use the word on screen. Suggestions: "Taste Stars", "My Top 3", "Quest Stars". What should the top 3 and the custom award be called?
    2. **Top 3 from which places?** Only places marked Been there / Regular spot (suggested), or any of their places?
    3. **Award limits:** can the custom star go to any number of places, or a limited number (say 10), to keep it special?
    4. **Awarding friends' places:** only your own places (suggested: simple, and it works with P02's "Want to try" copy), or also a friend's place? The second means awards stored separately and shown on someone else's place.
    5. **One custom star, or a few?** (One is simpler and more special.)
    6. **Leaderboard:** should top 3s or awards count toward points? (Suggested: no, they're for showing off, not scoring.)
  - Once these are answered, P03 is split into tasks (likely: top 3 data and picker; top 3 on the player page; custom star designer; awarding and display; feed posts), each with tests and a rules step for Dan.

**Food map and diary**
- **Q01 · Undo for deleted visits.** Deleting a visit shows a toast "Visit deleted · Undo" for 5 s. Undo puts it back. Extend `toast()` to take an optional action button.
- **Q02 · Log visit from the map popup.** Add a "Log visit" button next to "Open" in the pin popup. It opens the place popup with the visit form focused.
- **Q03 · Remember all filters.** Save search, category, price, rating, status, tag and favorites the way `mode` and `sort` already are. "Clear filters" also clears the saved copy.
- **Q04 · "Near me" button.** Uses `navigator.geolocation`: centers the map, and in the add form sets the pin. If permission is denied, show a toast.
- **Q05 · Clear a place's pin.** A "Clear pin" link in the place form sets `lat`/`lng` to null and removes the marker.
- **Q06 · Categories match without regard to case.** When saving, if the typed category matches an existing one ignoring case and spaces, use the existing spelling.
- **Q07 · Compact stats on phones.** Below 600 px, show the four stats in one row of four with smaller numbers, so the map starts higher on screen. Screenshot at 390 px before and after, and put both in the log.
- **Q08 · Edit a visit.** A ✏️ button on each visit reopens the visit form filled in, and saves over that visit by its `id`.
- **Q09 · Ask before discarding a changed form.** If the place, achievement or profile form has changes, then Escape, a backdrop click or ✕ asks "Discard changes?". Needs B09's popup stack.
  - **Decision for Dan (2026-12-10):** the place and achievement forms are popups and now ask. The **profile form isn't a popup**: My Profile is a page, with no ✕, backdrop or Escape. Should leaving My Profile with unsaved changes (menu link, back button, closing or reloading the tab) ask "Discard changes?" too? (a) Yes, add that; it touches the router, so it gets its own tests. (b) No, profile stays as it is, and Q09 is Done as built.
  - **Dan chose (a)** (2026-12-10, in chat: "Yes, add it"). Built in 229e251.

**Achievements**
- **Q11 · Steps keep their own IDs.** Steps become `{ id, text, done }`. Editing keeps each step's checked state by ID, not by text. Migrate old steps when they're read.
- **Q10 · Achievements that count from the diary.** An achievement can optionally have a rule: *count places where tag = X (or category = X) and status is Been there or Regular, goal N*. The progress bar and step count come from the places list. It unlocks automatically, with the normal celebration, when the goal is reached. The editor gets a simple "Track automatically" section with those three fields.
- **Q12 · Remember achievement tab and sort**, like the food page's preferences.
- **Q13 · "Due soon" view and menu badge.** A "Due soon" tab for items due within 3 days, and a number badge on the Achievements menu link.

**Players and accounts**
- **Q14 · Forgot password.** Add a "Forgot password?" link on the login form that calls `sendPasswordResetEmail`. In demo mode it shows a note that this is online-only. Needs Dan to check that the email arrives.
  - **Dan's check (after the code is pushed):** 1) On https://radarping.github.io/taste-quest/ on your phone, log out if needed. 2) On the Log in tab, type your own account's email and tap **Forgot password?**. You should see "📧 If there's an account for …, a reset link is on its way." 3) Within a few minutes an email from Firebase (noreply@taste-quest-744cb.firebaseapp.com) should arrive. Check spam too. 4) Open its link, set a new password, then log in with it on the site. 5) Optional, in the Firebase console → Authentication → Templates → Password reset: you can change the sender name and wording. If no email arrives after 10 minutes, tell me what the site showed.
- **Q15 · Reactions on feed posts.** One 🔥 toggle per post, with a count. Store reactions in `activity/{id}/reactions/{uid}` so the rules let each user write only their own. Add the rule to `firestore.rules` (`Needs Dan` to publish).
  - [x] Demo mode: tapping 🔥 lights it and counts it; a second player's 🔥 adds to the count; tapping again takes only your own back; it survives a reload (tests)
  - [x] A failed save goes back and says so; if reactions can't be read at all (rules not published yet), the feed and leaderboard still show, just without 🔥 buttons (tests)
  - [x] **Dan publishes the rules and checks online.** Steps: 1) Firebase console → Firestore Database → **Rules**. 2) Replace everything there with the whole of `firestore.rules` from this folder (new part: `match /reactions/{rid}` inside `activity`), then **Publish**. 3) On the live site (after the push), open Players: each post has a grey 🔥. Tap one: it turns orange with a 1. Reload: still there. 4) Ask a friend to 🔥 the same post: it shows 2 for both of you. Tap yours again: back to 1. Tell Claude → Q15 `Done`.
  - **Reopened 2026-12-11:** on the live site Dan's 🔥 tap showed "Couldn't save your 🔥. Try again." The 🔥 buttons do show, so reading reactions works; the save is refused. The code and `firestore.rules` look right; the real Firestore error is needed next (browser console on a computer). **Found and fixed (2676819):** the error was "Missing or insufficient permissions". The `exists()` check used `$(database)`, but the top `match` names that part `{db}`, so the rule failed on every 🔥. It's now `$(db)`, and a new test checks every `$(name)` in the rules. **Dan's step:** publish the new `firestore.rules` (Firebase console → Firestore Database → Rules → paste the whole file → Publish), then tap a 🔥 on the live site. No push is needed.
- **Q16 · Live feed.** Replace the 30 s polling with `onSnapshot` on the feed query in Firebase mode. The unsubscribe goes in the page's cleanup. Demo mode can keep polling. Leaderboard stats refresh only on page load and with the Refresh button.
  - [x] Online (listener stand-in in tests): a new post shows without reload; no 30 s timer; the leaderboard isn't reloaded by feed updates; 🔥 is fetched only for new posts; filter and my 🔥 survive updates; 🔄 Refresh reloads the leaderboard and all 🔥 counts
  - [x] Leaving the page or logging out stops the listener; a late update doesn't draw on another page (B01, B08)
  - [x] If the listener fails, the page falls back to checking every 30 s
  - [x] **Dan's check (after the push):** have Players open on your phone while a friend (or you, on a computer) adds a place or logs a visit. The post should appear on the phone within a few seconds, with no reload or Refresh. Tell Claude → Q16 `Done`. No rules or console steps needed.
- **Q17 · Private notes and amounts.** A "Only me" checkbox for notes and amounts spent. Private fields are stored in `private/{uid}/places/{placeId}`, which only the owner can read (new rule; `Needs Dan`). Other players never receive them.
  - [x] A place marked "🔒 Only me": its notes and every visit's amount spent and note are stored only in the private copy; the shared copy has them blank, through new visits, visit edits and deletes (tests)
  - [x] The owner still sees everything (popup, list, search, spent total); another player sees none of it on the player page or in the read-only popup, and can't read the private copy (tests)
  - [x] Unticking shares them again and removes the private copy; deleting the place removes it too; if private notes can't load, the Food page opens with a note (tests)
  - [x] **Dan publishes the rules and checks online.** Steps: 1) Firebase console → Firestore Database → **Rules**. 2) Replace everything there with the whole of `firestore.rules` from this folder (new part: `match /private/{uid}/places/{placeId}`), then **Publish**. 3) After the push, on your phone: open one of your places → ✏️ Edit → tick **🔒 Only me** → Save. You should still see your notes and amounts. 4) Ask a friend to open your page → that place: no notes, no $ amounts. Tell Claude → Q17 `Done`.

**Everywhere**
- **Q18 · Loading states.** Show a skeleton card in `#view` while a page loads. It must never stay up after an error.
  - [x] A slow page shows 3 placeholder cards (with "Loading…" for screen readers), then the page; none left on any page; a slow page left for another doesn't leak into it (test)
  - [x] A page that fails shows its error and no placeholder; a page that draws nothing still loses it (test)
- **Q19 · Firestore offline cache.** Use `initializeFirestore` with `persistentLocalCache()`, so the app opens instantly and works with no signal. Dan checks online.
  - [x] Firestore opens with `persistentLocalCache` (shared by tabs), falling back to the plain cache if the browser refuses (test with stand-ins; the real 10.12.2 library checked to have every function and to start with the cache, with no warnings)
  - [x] Saves don't hang with no signal: each online save waits up to 4 s, then carries on (kept on the device, syncs later) with "📶 Saved on this device…"; a later failure shows a warning toast (tests). New ids are made on the device (no `addDoc`)
  - [ ] **Dan's check (after the push):** 1) On your phone, open the live site once with signal, and visit Food, Achievements and Players. 2) Turn on Airplane mode. 3) Close the tab and open the site again: your places and achievements should show. 4) Log a visit: after a few seconds you see "📶 Saved on this device…" and the visit shows. 5) Turn Airplane mode off and wait a moment: on a computer (or a friend's phone), the visit is there. Tell Claude → Q19 `Done`. (The map tiles and other players' new posts need signal.)
- **Q20 · Installable app.** Add `manifest.json` (name, icons, theme color) and a small service worker that caches the app's own files (not Firebase or map tiles). Check with Chrome's install prompt or Lighthouse.
- **Q21 · Export / import my data.** "Download my data" on My Profile writes a JSON file of your profile, places and achievements. "Import" reads that file into the current account, skipping duplicates. This also moves demo data into Firebase.

---

### Phase 6: Restaurant data on the map

**Goal:** show real restaurants, cafés, food trucks and bars on the food map, so Dan can add a place in two taps instead of typing it in.

**Source decision:** use OpenStreetMap data from the Overpass API, but **fetch it once with a script and save it as a file in the repo**. The app must **not** query Overpass live from each visitor's browser. Overpass's usage policy counts every user of a website against one shared allowance, and asks regular uses to stay around 100 queries a day. A saved snapshot also loads faster and works offline. The data is © OpenStreetMap contributors (ODbL), so the map must show that attribution.

#### R01 · Restaurant snapshot script
**Steps**
1. Write `tools/fetch-restaurants.mjs` (Node 18+, run by hand, not by the site). It sends **one** Overpass query for the Austin area (a bounding box set at the top of the file) for nodes and ways with `amenity` = restaurant, cafe, fast_food, bar, pub, ice_cream or food_court. Use `out center tags;` so ways get a point.
2. Keep only what the app needs, with short keys: `id` (for example `n123` or `w456`), `n` name, `la`/`lo` (5 decimals), `a` amenity, `c` cuisine, `ad` address built from `addr:housenumber`, `addr:street` and `addr:city`, `w` website, `p` phone. Drop entries with no name.
3. Write `data/restaurants-austin.json` as `{ "fetched": "<date>", "source": "OpenStreetMap contributors, ODbL", "places": [...] }`. Print the count and file size.
4. If the file is over about 1.5 MB, split it into grid tiles (`data/restaurants/<lat>_<lng>.json`, about 0.05° per tile) and write an index file listing the tiles.
**Done when**
- [ ] The script runs and the JSON is committed; count and size are in the log
- [ ] Spot check: 5 known Austin spots (for example Franklin Barbecue, Ramen Tatsu-Ya) are in the file with sensible coordinates

#### R02 · "Discover" layer on the food map
**Steps**
1. Add a "🍽️ Discover" toggle to the food map toolbar. It's off by default, and its state is remembered.
2. When it's turned on, load the snapshot once with `fetch("data/…")` (lazy, never on page load) and keep it in memory.
3. Show only restaurants inside the visible map area, and only at zoom 14 or closer. Further out, show a hint: "Zoom in to see restaurants". Cap it at 300 markers per view.
4. Draw them in their own Leaflet layer as small, plain dots, clearly different from Dan's own pins. Use one icon per amenity type (🍽️ ☕ 🚚 🍺 🍦). Redraw on `moveend`, waited out by 250 ms.
5. Hide snapshot entries that are already one of the user's places: same `osmId`, or the same name within 50 m.
6. Show "© OpenStreetMap contributors" in the map attribution while the layer is on.
7. All snapshot text goes through `esc()`. Websites go through B17's http(s) check.
**Done when**
- [ ] Toggle on at zoom 15 over downtown Austin shows dots; zoomed out shows the hint (test)
- [ ] Panning stays smooth, with no console errors
- [ ] Turning it off removes the layer, and the setting survives a reload

#### R03 · Add a place from a discovered pin
**Steps**
1. A discovered dot's popup shows its name, type, cuisine and address, with "＋ Add to my places" and "📌 Want to try".
2. "Add" opens the existing place form prefilled with name, category (mapped from cuisine or amenity to `CATEGORIES`: ramen → Ramen, pizza → Pizza, mexican or tacos → Tacos, coffee or cafe → Café, fast_food plus a truck tag → Food truck, otherwise Restaurant), address, lat/lng, website and phone. It also stores `osmId`.
3. "Want to try" saves immediately with status Want to try, and posts the usual feed entry.
4. After saving, the dot disappears (R02 step 5).
**Done when**
- [ ] Test: add from a dot; the place exists with the right fields and `osmId`, and the dot is gone
- [ ] The duplicate check works when the same place is added by hand first

#### R04 · Name search uses the snapshot first
**Steps:** in the place form, **🔎 Find** first searches the loaded snapshot by name (case-insensitive, closest to the map center first, up to 5 results). It falls back to Nominatim only if nothing matches. Picking a snapshot result fills the same fields as R03.
**Done when**
- [ ] Typing "franklin" and pressing Find offers Franklin Barbecue from the snapshot, with no Nominatim request (test checks network requests)

#### R05 · Document the data refresh
**Steps:** add a "Restaurant data" section to `README.md`: what the file is, the source and license, how to refresh it (`node tools/fetch-restaurants.mjs`, at most once a month), and how to change the area.
**Done when**
- [ ] README section written; Dan has read it

---

## 4. Work log

Newest at the top. One row per finished (or blocked) task.

| Date | Task | Commit | What changed | How it was verified |
| --- | --- | --- | --- | --- |
| 2026-12-11 | **Beta plan** | — | Dan's beta list (stamps with rarest stays / 5 special / unlimited basic, own places only, a few designs; no leaderboard; wishlist; list → map; quick status and fixes; feed clean-up on undo; one shared map with duplicate matching; travel words; airplane loaders; address from name; map data) written as section 2b: F03–F16 plus R01–R05, in order. P03 replaced by F12–F14; Q20 and Q21 deferred; Brainstorm scope opened for stamps and the travel theme. | Plan only; no code change. Four open questions for Dan in 2b. |
| 2026-12-11 | Q15 → Done | 2676819 | Dan published the fixed `firestore.rules`. No code change. | Dan: "Published, 🔥 works" on the live site. |
| 2026-12-11 | Q15 fix (**Needs Dan**) | 2676819 | `firestore.rules`: the reactions `exists()` path used `$(database)`; the top match is `{db}`, so it's now `$(db)`. `tests/run_tests.py`: new test "Q15 firestore.rules uses only path names that its match lines define". | Found with Dan's OK in his Chrome: tapping 🔥 on his own post on the live site logged `FirebaseError: Missing or insufficient permissions` (nothing saved); the published rules in the console matched the repo file, line 110 included. New test: fails before the fix (`line 110: $(database)`), passes after. Full suite 102 passed, 0 failed. Waits on Dan publishing the rules and tapping 🔥. |
| 2026-12-11 | Q16, Q17 → Done; Q15 reopened | — | Dan's phone checks on the live site: the live feed works, and Only me hides notes and amounts from friends. 🔥 fails online with "Couldn't save your 🔥. Try again.", so Q15 is back to In progress. Status changes only. | Dan's own checks on the live site. Q15: cause not found yet (see the note under Q15). Still Needs Dan: Q14, Q19. |
| 2026-12-10 | **Beta start:** B12, P01, P02 → Done | — | Dan chose to close the alpha checks before Q20. He ticked B12 (Firestore index created), P01 (photos on the iPhone) and P02 (friends' places, Want to try) in `docs/TEST_CHECKLIST.md`, plus Q04 (Near me) from the optional list. Status changes and ticks only; no code change. | Dan's own checks on the live site and in the Firebase console, recorded as ticks in `docs/TEST_CHECKLIST.md`. Still Needs Dan: Q14, Q15, Q16, Q17, Q19. |
| 2026-12-10 | **End of alpha** | — | Dan: "this will have been the alpha build, now we are moving into beta in the next chat." Q20 was approved, then stopped before any work began; it's still Not started. Rewrote `docs/HANDOFF.md` for the beta chat (state, Needs Dan list, patterns, next steps for Q20, beta questions for Dan); updated `docs/TEST_CHECKLIST.md` (all open phone and console checks) and `CLAUDE.md` (name, read the handoff first); tagged `v0.1.0-alpha` on `4924002`. Dan then asked to push both: `main` 4924002 → 00b2cd6 (docs only) and the tag are on GitHub. | Docs only. The task counts were taken from the Progress table (37 Done, 8 Needs Dan, 8 Not started). Last full suite: 101 passed, 0 failed (F02). |
| 2026-12-10 | Push (Dan asked) | 4924002 | Pushed F02 (`main` fb30941 → 4924002). No rules or config changes. | The live `index.html` has the title "My Town" and the live `css/styles.css` has the F02 theme block. |
| 2026-12-10 | F02 | f43169a | Dan asked to "change the name to my town" (he chose the literal name **My Town**) and for a quick passport/airport-themed redesign, which lifts the Brainstorm "restyling" hold for this. **Rename:** page title, login heading, menu brand (🛂), page-title fallback, favicon ✈️, description, and new join posts ("joined My Town"; old posts keep their text). Internal names (`tq-` keys, repo, Firebase project) unchanged. **Restyle:** one override block at the end of `css/styles.css` (easy to tweak or remove): passport navy and gold with paper background, departure-board yellow top bar border, page titles and primary buttons, passport-cover menu and login card, Oswald headings and Space Mono for tags, counts and times (Google Fonts), boarding-pass place cards (colour stub plus dashed perforation), trophies tilted like stamps, dark-mode colours. No layout or behaviour changes. | Screenshots at 390 px (login, food list, player page) and 1280 px (Players with menu): readable, nothing overlapping. Fixed during the check: the menu's Log out button was navy on navy. 4 existing checks read on-screen text that's now in capitals ("1 OF 5", "🙂 MY PROFILE", a chip, a heading), so they now read the page's text (`text_content`); same assertions otherwise. **Full suite: 101 passed, 0 failed.** Not pushed. |
| 2026-12-10 | Push (Dan asked) | fb30941 | Pushed Q19 (`main` ed2baa3 → fb30941). No rules or config changes. | The live `js/store.js` has `persistentLocalCache`. Dan's offline check is still open (steps under Q19). |
| 2026-12-10 | Q19 | 02e83fa | Offline cache. `store.js`: `openFirestore(F, app)` uses `initializeFirestore(app, { localCache: persistentLocalCache({ tabManager: persistentMultipleTabManager() }) })`, falling back to `getFirestore` with a console warning. A Firestore write only settles once the server has it, so with no signal every Save would hang. New `settle(write)` waits up to `SYNC_WAIT` (4 s): a quick success or failure behaves as before; after that the page carries on (the write is kept on the device and syncs itself) and a `tq-sync` event fires ("queued", then "synced" or "failed"). Every FirebaseStore write (add, update, remove, profile, photos ×2, private, reactions, activity) goes through it. `add` and `addActivity` make the id on the device (`doc(collection())` + `setDoc`), so it's known offline. `app.js` toasts "📶 Saved on this device. It'll sync when you're back online." (at most once per 30 s) and, for a late failure, "⚠️ A change you made offline couldn't be saved…". Not in demo mode (localStorage already works offline). No rules changes. | New tests "Q19 a save waits a few seconds for the server, then carries on offline and says so" (quick success and failure unchanged, slow save carries on with queued then synced, late failure gives failed, toasts) and "Q19 Firestore opens with the offline cache, or without it if the browser refuses" (stand-ins, plus a source check: no `addDoc`, no unwrapped save in FirebaseStore). Both fail without the change, pass with it. One-off check against the real Firebase 10.12.2 library (only gstatic allowed, dummy project, no database traffic): every function exists, Firestore starts with the cache and no warnings, and a new id is made locally. **Full suite: 101 passed, 0 failed.** Not pushed. |
| 2026-12-10 | Push (Dan asked) | ed2baa3 | Pushed Q18 (`main` 696cb0c → ed2baa3). No rules or config changes. | The live `js/app.js` has the placeholder cards. |
| 2026-12-10 | Q18 | 6f948cd | The router (`app.js`) puts 3 placeholder cards (`.skeleton` with `role=status` and a screen-reader "Loading…") into each new page box before the page loads. Pages replace them when they draw; the error message replaces them too; and after a render the router removes any still left. They fade in after 0.15 s, so quick pages don't flash; the shimmer follows the reduced-motion rule. CSS uses the site's colour tokens, so dark mode works. | New tests "Q18 a slow page shows placeholder cards, then the page; no placeholder left anywhere" and "Q18 a page that fails to load shows its error, never the placeholder"; both fail without the change and pass with it. Phone screenshot looks right. **Full suite: 99 passed, 0 failed.** Not pushed. |
| 2026-12-10 | Push (Dan asked) | 696cb0c | Pushed Q17 (`main` 8303fd2 → 696cb0c). Dan said he published the Q17 rules before this push. No `js/config.js` changes. | The live `js/private.js` is served. Dan's online check is still open (steps under Q17). |
| 2026-12-10 | Q17 | a6ce3e7 | "🔒 Only me" per place, in the place form. Private places keep their notes, plus each visit's amount spent **and visit note** (Claude's reading of "notes"), in `private/{uid}/places/{placeId}` = `{notes, visits: {visitId: {spent, note}}}`. The shared place keeps them blank, so other players never receive them. New `js/private.js`: `stripPrivate`, `privatePart`, `mergePrivate`, `listMyPlaces` (merges for the owner; if the private copies fail to load, shared copies plus the toast "Your private notes couldn't load right now") and `savePlace` (private: private copy first, so a failure loses nothing, then the blanked shared copy; unticking: shared copy gets everything back, then the private copy is removed). Every place write in `food.js` (add, edit, log, edit and delete visit, Undo) goes through `savePlace`; deleting a place removes its private copy. Stores: `listPrivate(uid)` (only your own; others get {}) and `setPrivate(placeId, data or null)`. **Rules:** owner-only read, write and delete; keys notes and visits; notes ≤ 2000; visits a map of ≤ 500. The popup says "🔒 Only me…". Your own public page (F01) shows what friends see. Status **Needs Dan**: publish the rules (steps under Q17). | New tests: "Q17 Only me keeps a place's notes and amounts from other players, through visits and edits", "Q17 turning Only me off shares them again; deleting the place removes the private copy", "Q17 if private notes can't load, the Food page still opens and says so". All three fail without the change and pass with it; the rules mirror checks private copies. Phone screenshot of the form looks right. **Full suite: 97 passed, 0 failed.** Not pushed. |
| 2026-12-10 | Push (Dan asked) | 8303fd2 | Pushed Q16 (`main` 400e2ff → 8303fd2). No `firestore.rules` or `js/config.js` changes. | The live `js/store.js` has `watchActivity`. Dan's live-feed check is still open (steps under Q16). |
| 2026-12-10 | Q16 | 49326fb | Live feed. **Stores:** `watchActivity(max, onChange, onError)`. Firebase uses `onSnapshot` on the newest 60 posts (`serverTimestamps: "estimate"`, so my own post-in-flight has a time) and returns the unsubscribe; demo returns null, meaning "poll". **Players page:** feed and leaderboard load separately. Online: the listener draws the feed; there's no timer; each update fetches 🔥 only for posts it hasn't seen (a stale update is dropped). If the listener errors, it falls back to a 30 s poll with a console warning. Demo: 30 s poll of the feed only (the leaderboard no longer reloads every 30 s). 🔄 Refresh (with `busy`, toast on failure) reloads the leaderboard and every post's 🔥. The listener and timer stop in the page's cleanup. Others' new 🔥 on posts already shown appear on Refresh or the next visit, not live. No rules or index changes. | New tests "Q16 online, new posts appear by themselves; no polling, and the leaderboard isn't reloaded" and "Q16 if the live feed stops, the page falls back to checking every 30 s; logout stops both", using a stand-in for the Firestore listener. Both fail without the change and pass with it; B01, B08, Q15 and P02 still pass. The real listener can only be checked online (Dan's step). **Full suite: 94 passed, 0 failed.** Not pushed. |
| 2026-12-10 | Push (Dan asked) | 400e2ff | Pushed F01 earlier (`main` 265782d → ae04c04) and now Q15 (ae04c04 → 400e2ff). Dan said he published the Q15 rules before this push. No `js/config.js` changes. | The live `js/app.js` has F01's `myPage`, and the live `js/players.js` has Q15's `toggleFire`. Dan's online 🔥 check is still open (steps under Q15). |
| 2026-12-10 | Q15 | 33972dc | 🔥 on every feed post, with a count. **Stores:** `listReactions(ids)` → `{post: [uids]}` and `react(post, on)`. Firebase keeps them at `activity/{post}/reactions/{uid}` (`{uid, at: serverTimestamp}`), one small read per post shown, so no new index; demo keeps `reactions` in `tq-db-v1`. **Rules:** read if signed in; create only your own (doc id = your uid, post must exist, keys uid + at, `at == request.time`); delete only your own; no update. **Feed (`players.js`):** the button lights orange with `aria-pressed`, changes at once, ignores a second tap while saving, and goes back with a toast "Couldn't save your 🔥" if the save fails. If reactions can't load (rules not published yet), the feed shows without buttons. Status **Needs Dan**: publish the rules (steps under Q15). | New tests "Q15 a 🔥 on a feed post toggles, counts every player, and survives a reload" (tap, Enter key, focus kept, second player, take back, fast double tap, filter keeps state, rules mirror) and "Q15 a 🔥 that can't be saved goes back and says so; a reactions failure keeps the feed". Both fail without the change, pass with it. Rules mirror in the tests checks reactions too. Feed screenshots at 390 px and 1280 px look right. **Full suite: 92 passed, 0 failed.** Not pushed. |
| 2026-12-10 | F01 | 9d47a0c | Dan asked that My Profile go to the public page instead of the edit page. `app.js`: at login the menu's **My Profile** link gets `href="#/player/<your uid>"`, and the top-right avatar button goes there too. Your own player page highlights My Profile in the menu (not Players) and is titled "🙂 My Profile". Its existing **✏️ Edit profile** button opens `#/me`, now titled "✏️ Edit profile" (still highlighting My Profile). `#/me` itself is unchanged, so Q09's unsaved-changes question still works there. Someone else's page still highlights Players, titled "👤 Player". | New test "My Profile and the avatar button open my public page; Edit profile is one tap away": the menu link opens `#/player/<me>` with My Profile active and its title; Edit profile opens the form at `#/me`; the avatar button opens the public page; a friend's page keeps Players active; after logging in as another account the link points at that account's page; no console errors. Fails without the change, passes with it; B01, B08, B11 and all Q09 tests still pass. **Full suite: 90 passed, 0 failed.** Not pushed. |
| 2026-12-10 | Push (Dan asked) | 265782d | Pushed the player-page fix with the B19, B12 and push records (`main` 46da494 → 265782d). No rules or config changes. | The live `js/players.js` contains the "Recent activity couldn't load" fallback. Player pages open now; recent posts show once Dan creates the B12 index. |
| 2026-12-10 | P02 follow-up: player pages online | 4121ce2 | Dan: tapping other players on the live site didn't open their accounts. Cause: the player page's recent-activity query needs B12's Firestore index (`activity`: `uid` ↑, `at` ↓), which isn't in the live database; the failed query made the whole page show "Something broke loading this page". Not in demo mode, which has no indexes. **Fix (`players.js`):** if the activity list fails, the rest of the page (profile, trophies, map, places, P02 popups) still shows, with "Recent activity couldn't load right now." in its place and a console warning. **B12 reopened** as Needs Dan: create the index (link under B12). | Seen on the live site in Dan's Chrome (signed in already; pages only read, nothing changed): Players lists 2 players; opening the other one showed the index error. New test "a player's page still opens when their activity can't load (missing Firestore index)" stubs the same error: fails on the old code (whole page broken), passes with the fix; the other P02 tests and B12 pass. **Full suite: 89 passed, 0 failed.** Not pushed. |
| 2026-12-10 | B19 (Dan's check) | c8232ee | B19 → **Done**. | Dan on his iPhone, live site: "B19 (Drop pin here) this works i believe." He also saw the P01 Add photo option. He reported he can't yet see another person's account (being looked into under P02). |
| 2026-12-10 | Push (Dan asked) | 46da494 | Pushed P02 (`main` 03d71cf → 46da494). No `firestore.rules` or `js/config.js` changes, so nothing to publish. | The live `js/placeview.js` and `js/players.js` (with `showPlaceReadOnly`) are the new files. GitHub's build list still named 03d71cf on its newest build, but the served files are P02's. Dan's iPhone check is still open (steps under P02). |
| 2026-12-10 | P02 | a364b93 | Dan chose to add Want to try; his own page stays as friends see it (not answered; kept as today). **New `js/placeview.js`:** `showPlaceReadOnly(ctx, place)` shows a place popup with "From X's diary" (or "Your place, as friends see it"), price, stars, category, status, favorite, address with Directions, website (B17's `safeUrl`), phone, tags, notes, and the **full visit history** newest first, with each visit's P01 photos (tap for full size). It has no visit form and no Edit, Delete, ✏️ or 🗑️ buttons. On someone else's place, **📌 Want to try** copies it into your diary as Want to try: name, category (matched to your own spellings, Q06), emoji, color, address, pin, price, website and phone; **not** their rating, notes, tags, favorite or visits. It posts "added to their wishlist: X" like a normal add. If you already have a place with the same name and address, the button reads "✓ In your diary" and nothing is added. **`players.js`:** player-page place cards are now buttons (B18 keyboard access) that open the read-only popup, and map pins get an Open button. There's a toolbar for their places: search (name, address, category, notes, tags, dishes, visit notes), category, status and sort (favorites then top rated, recently visited, most visits, A–Z), plus a count ("1 of 5"). It isn't saved, so Dan's own food filters (Q03) are untouched. Trophies and Working on badges open a popup with description, points and unlock date. The Players page leaderboard has a "Find a player by name" box. Lookups in `CATEGORIES`/`STATUSES`/sorts use `own()` (B16). `styles.css`: the player-place toolbar sits in one row on wide screens. | New tests: "a friend's place opens read-only with every visit and photo" (the card still shows 2 visits, the popup all 4 newest first, with notes, tags, address, website and the photo; none of the 6 edit controls; the photo opens over it; Enter on a card opens it; the map pin's Open works; no console errors). "Want to try copies a friend's place into my diary once, without their notes or visits" (one wishlist copy with the place details and none of the friend's own data, which passes the rules copy; one feed post; the friend's place is unchanged; reopening shows "In your diary"; on your own page there's no Want to try). "a player's places can be searched, filtered and sorted without touching my food filters" (a dish search, category + status, A–Z, most visits, the no-match message; `tq-food-filters` unchanged). "players can be found by name, and a trophy shows what it's for". Without the fix all 4 fail; with it all pass, as do B01, B12, B16 and P01. **Full suite: 88 passed, 0 failed.** Screenshots at 390 px and 1280 px (scratch only): the place popup with 4 visits, the photo and Want to try; the places toolbar (one row on desktop; search, then two selects, then sort, on a phone). Not checked on a phone or online. Not pushed. |
| 2026-12-10 | Push (Dan asked) + plans | 03d71cf | Dan published the new `firestore.rules`, then P01 was pushed (`main` 26f9ace → 03d71cf). Added **P02 · Viewing people's accounts** (next, with two choices for Dan) and **P03 · "Michelin Stars"** (an outline with six open questions; split into tasks once answered). | GitHub Pages built 03d71cf; the live `js/photos.js` is the new file. P01 still Needs Dan: his iPhone check. |
| 2026-12-10 | P01 | a8f15b6 | Dan chose Firestore (no card). **Storage:** each photo is two documents with the same id, written and deleted together in one batch: `photos/{id}` = `{ uid, placeId, visitId, thumb, w, h, createdAt }` with a 320 px JPEG thumbnail (≤ 60,000 characters), and `photoData/{id}` = `{ uid, data }` with the full photo (longest side 1280 px, ≤ 700,000 characters; the rules allow 900,000, under Firestore's 1 MiB). Only thumbnails are downloaded for lists, and the full photo loads when tapped, to save phone data. `store.js`: `listPhotos(match)`, `getPhotoData(id)`, `addPhoto(...)` (an optional `id`, used by Undo), `removePhoto(id)` in both stores. In demo mode a save that doesn't fit in the browser's storage is undone and throws a clear "storage is full" message. **New `js/photos.js`:** `shrinkPhoto(file)` decodes with `createImageBitmap` (`imageOrientation: from-image`, so phone photos stand the right way up; falls back to `<img>`) and redraws on a canvas as JPEG, which also drops EXIF data such as GPS; it steps quality 0.8 → 0.5 and then size down until it fits. Also `thumbsHTML`, `openPhoto` (full-size popup, B09 stack) and `wireThumbs`. **`food.js`:** the visit form has "📷 Add photo" (`accept="image/*" multiple`, so a phone offers camera or library), thumbnails with ✕, up to 3 per visit (more → toast; the button disables at 3), and "Couldn't read that photo" for a non-picture. Logging or ✏️ editing a visit saves new photos and deletes removed ones; Cancel edit drops unsaved picks. If a photo fails to save, the visit is still saved and a toast says so. Each visit in the place popup shows its thumbnails. Deleting a visit deletes its photos, keeping copies in memory, and Q01's Undo puts them back with the same ids. Deleting a place deletes all its photos. **`players.js`:** the recent visits on a player's page show their photos, so friends see them. **`firestore.rules`:** `photos` (read signed in; create only as yourself with exactly those keys, ids 1–64 characters, a JPEG data-URL thumbnail ≤ 60,000, w/h 1–4096, server `createdAt`; delete only your own; no updates) and `photoData` (keys `uid`, `data`; JPEG data URL ≤ 900,000; same read/create/delete). **Not done (optional parts):** no photo on the place card and none in the activity feed; ask Dan if wanted. | New tests: "a visit's photos are shrunk, saved, shown and opened full size (even a 10 MB phone photo)" (a 4032×3024 noise JPEG of 10 MB+ and a PNG; ✕ before saving; a .txt is refused; saved photos are JPEG, ≤ 700,000 / 60,000 characters, 1280×960 for the big one, exactly the allowed keys, linked to the new visit; they pass the Python copy of the new rules; after a reload the visit shows both, and a thumbnail opens the full photo; Escape closes only the photo; no console errors). "at most 3 photos a visit; editing a visit adds and removes photos" (4 picked → 3 and a toast; edit removes one and adds one, and the removed full-size copy is gone too; Cancel edit deletes nothing). "deleting a visit deletes its photos and Undo restores them; deleting a place deletes all" (Undo brings back the same ids with the full photos). "friends see the photos on your page; a full demo store says so and keeps the visit" (a second account sees and opens the photo on the first's player page; with storage made to refuse new pictures, the toast explains and the visit is still saved with no half-saved photo). The rules copy in the test file (`rule_violations`) now covers `photos` and `photoData`. Without the fix all 4 fail; with it all pass, as do S01, Q01 and Q08. **Full suite: 84 passed, 0 failed.** Screenshots at 390 px (scratch only): the form with 2 thumbnails and ✕, the visit with its photos, and the full-size popup ("Add photo" was full width at first; now as wide as its label). **Not checked:** the rules in the real Firestore (there's no emulator here; the Python copy only mirrors them), a real iPhone camera photo (HEIC → JPEG is left to Safari's file picker). **Needs Dan:** publish the rules, then push; steps under P01. Not pushed. |
| 2026-12-10 | Push (Dan asked) | 0489faf | Fast-forwarded `main` from `caca14e` to `0489faf` (33 commits: the earlier push record, B20, Q01–Q14 and their records) and pushed. No `firestore.rules`, indexes or `js/config.js` changes in the range, so nothing to publish in the console first; the real Firebase config is in place. Also added **P01 · Photos on visits** (Dan's request, next before Q15, with a storage decision for Dan), and `docs/TEST_CHECKLIST.md`, Dan's list of what to try on the live site. | GitHub Pages built `0489faf`; the live `index.html` contains the new `forgot-pw` link. Not yet checked on a phone. |
| 2026-12-10 | Q14 | ac0d979 | `index.html`: a "Forgot password?" link under Password, on the Log in tab only (`.login-only`), plus an `#auth-info` note line. `store.js`: `FirebaseStore.resetPassword(email)` calls `sendPasswordResetEmail`; `LocalStore.resetPassword` throws an online-only message. `app.js`: the link uses the email typed above (empty or invalid → "Type your email above first…" and focus moves to the box). In demo mode it shows "🧪 Password reset only works in online mode…". Online it shows "📧 If there's an account for X, a reset link is on its way. Check your spam folder too." The same text appears for `user-not-found`, so the form never reveals which emails have accounts; other errors use B13's plain messages. The link is busy while sending; switching tabs or submitting clears the note. `styles.css`: `.link-btn`, `.auth-info`. | New tests: "Forgot password? is on the login form only; it needs an email; demo mode says it's online-only" (also no console errors). "online mode sends the reset to the typed email and explains the result or the error": the harness is offline, so the test stands in for Firebase by switching the store's mode and replacing `resetPassword`; it checks the trimmed email is sent, the busy state, the success text, `user-not-found` reads the same, `too-many-requests` gives B13's message, and a login attempt clears the note. Without the fix both fail; with it both pass, and B13 still passes. **Full suite: 80 passed, 0 failed.** Screenshot at 390 px (scratch only): the link and demo note fit under Password. **Needs Dan** (after a push): see the steps under Q14 below. Not pushed. |
| 2026-12-10 | Q13 | 09237d3 | `achievements.js`: `dueSoon(a)` = not unlocked, with a due date no later than 3 days from today in local time (B05), which **includes overdue** ones because they need attention most. A "⏰ Due soon" tab lists them, sorted by due date unless Dan picked a sort (B20/Q12; the tab is remembered too), with its own empty message. `setDueBadge(items)` fills a pink count on the Achievements menu link; it's updated whenever the Achievements page loads or changes. `app.js`: `refreshDueBadge()` at login and whenever the app comes back into view (the date may have moved on); logout hides it. `index.html`: the badge sits inside the menu icon. `styles.css`: `.nav-badge`, plus a rule that keeps it visible on the collapsed desktop rail, whose CSS hides each link's last `span` (found by screenshot: the first version vanished there). | New tests: "Due soon tab lists what's due within 3 days (and overdue); the menu badge counts them" (overdue, today and +3 are in; +4, no date, and done-today are out; the badge says 3 on the Food page straight after login; the tab lists them in due order; completing one → 2; moving +4 to +1 → 3; logout hides it; no console errors). "no badge with nothing due; the Due soon tab says so and is remembered (Q12)". "the badge shows on the collapsed desktop menu and in the open one", which fails with the rail rule removed. Without the fix the first two fail; with it all pass, and B20/Q12 still pass. **Full suite: 78 passed, 0 failed.** Screenshots (scratch only): desktop rail with "2" on 🏆; 390 px with the open menu showing the badge. On a 390 px phone the four tabs fit, with each label on two lines (readable; left as is). The badge doesn't change at midnight while the app stays open in the foreground; it updates on the next page change or return to the app. Not pushed. |
| 2026-12-10 | Q12 | c94b845 | `achievements.js`: the tab is saved as `tq-ach-tab` when it's clicked, and the sort as `tq-ach-sort` when one is picked (localStorage, per browser, like the food page's `tq-food-*`). On load each is used only if it's one of the menu's own values, so damaged or built-in-name values are ignored. A saved sort counts as Dan's pick; with none, B20's default still applies (Unlocked date on the Unlocked tab, Newest elsewhere). Like the food page, this is per browser, not per account (see Found during work, Q03). | New test "the achievement tab and sort survive a reload and leaving the page": Unlocked + A–Z → after a reload the Unlocked tab and A–Z are shown and the cards are A, B, C; leaving to Food and back keeps them. New: "with no saved sort B20's default still applies; junk saved values are ignored": a saved Unlocked tab with no sort shows Unlocked date; `constructor` / `toString` fall back to In progress / Newest. Without the fix both fail (the tab resets to In progress); with it both pass, and B20's test still passes. **Full suite: 75 passed, 0 failed.** Not pushed. |
| 2026-12-10 | Q10 | e38fd8b | `achievements.js`: an optional `track: { by: "tag" | "category", value, goal }` (goal a whole number 1–500, `null` when off). `trackCount()` counts places whose status is Been there or Regular spot and whose tag or category matches, ignoring case and spaces (like Q06). **Card:** a tracked achievement shows a progress bar and "🔄 n / goal places tagged #x" (or "in Category") instead of its steps, and its ✓ is disabled ("Unlocks by itself"), so a manual re-lock can't fight the automatic unlock. **Editor:** "🔄 Track automatically from my food diary", with Count places by (Tag / Category), Which one (suggests your own tags or categories), and Goal. Turning it on hides Steps (they're kept, not deleted); an empty Which one is refused with a toast. **Unlocking:** a shared `unlock()` (also used by ✓ and the last step) plus `checkTracked(ctx)`, which runs one call at a time and rereads the data each time, so nothing unlocks twice. It runs after saving the place form, after a visit that changes the status, after saving a tracked achievement, and when Achievements opens. It plays the normal celebration, and posts to the feed only on the first unlock (B07). An unlocked tracked achievement stays unlocked if places later stop counting. No rules change (`achievements` has no key list). | New tests: "a tracked achievement counts Been there / Regular places and unlocks when a place reaches the goal": visited and regular count, a capitalised tag counts, wishlist, never-again and other tags don't; the card says "2 / 3 … #patio", ✓ disabled, no steps; logging a visit to the wishlist place unlocks it with the celebration on the food page and 1 feed post; reopening Achievements adds no second post; no console errors. "by category, ignoring case; editing a place or saving the achievement can reach the goal": a goal already met unlocks on save (1 post); "TACOS" goal 2 unlocks when the place form changes a Tacos place to Regular spot; the rule is saved as entered. "opening Achievements unlocks a goal reached elsewhere; the editor checks its fields": a tracked achievement set up in the data unlocks when the page opens, an untracked one doesn't; the editor swaps Steps for the tracking fields, suggests the user's tags, refuses an empty value, and saves `track: null` when unticked. Without the fix all 3 fail; with it all pass. **Full suite: 73 passed, 0 failed.** Screenshots at 390 px (scratch only): a card at 2 / 5 with its bar, and the editor section. Not checked online: tracked achievements on another device unlock when that device saves a place or opens Achievements, not instantly. Not pushed. |
| 2026-12-10 | Q11 | aa72b8e | `achievements.js`: steps are `{ id, text, done }`. `withStepIds()` runs on every read (`migrate()` after `store.list`): plain-string steps and objects without an id get ids from their position (`s0`, `s1`…), which stay the same until the achievement is next saved, when they're stored. Step boxes carry `data-sid`, and `toggleStep` changes the step with that id (reloads if it's gone). **The step editor changed** from one textarea (one step per line) to one input per step, each row carrying its step's id, with ✕ to remove and "＋ Add step". Enter in a step adds the next one instead of saving. A textarea can't keep an id per line, so this was needed for "by ID, not by text". Saving keeps each row's id and its `done`; new rows get a fresh id and start unticked. Templates' string steps become new steps. The Q09 change check now includes the rows' ids. `styles.css`: `.step-row` layout. No rules change (`achievements` has no key list). | New test "rewording a ticked step keeps its tick; a new step with old words doesn't get one": steps added with Enter (Enter doesn't save), 3 unique string ids; tick "Grind"; then reword it to "Grind finely", delete "Buy beans" and add a new "Grind" → "Grind finely" keeps its id and tick, the new "Grind" has a new id and no tick, "Brew" is unchanged. New: "old steps without ids are read, ticked and edited correctly": string steps and id-less objects (two with the same text) display right; ticking the second same-text step completes the achievement; ticking a string step saves `[(s0, alpha, ✓), (s1, beta, ✗)]`; rewording s0 keeps its tick. Without the fix: the first fails (no step editor); the second fails with the saved step missing `text`. So the old code also broke plain-string steps when ticked (they were spread into character keys). The S01 contract test now enters steps with the new rows and still passes. **Full suite: 70 passed, 0 failed.** Screenshot at 390 px (scratch only): one box per step with ✕, and "＋ Add step". Not pushed. |
| 2026-12-10 | Q09 (profile part; Q09 now Done) | 229e251 | Dan chose to protect My Profile too. `app.js`: a page can set `ctx.leaveGuard = () => true` while it has unsaved changes; `route()` clears it on every navigation, and so does logout. `renderMe` sets it by comparing the form, avatar and color with how the page opened, or how it was last saved. **Leaving** by menu link, `ctx.go`, or the back/forward button goes through `onHashChange`. If the guard says changed, the history step is undone (`history.back()` for a new entry or forward step, `history.forward()` for a back step), so the page isn't re-rendered and the typing is kept. Then "Discard changes?" opens, and Discard takes the same step again, so history ends up as if nobody had asked. To tell the direction, `route()` numbers every history entry (`history.state.step`, from `Date.now()`). A `hashchange` that lands back on the page on screen is ignored. **Closing or reloading the tab** gets the browser's own "Leave site?" through `beforeunload`. Logout still leaves without asking. | **First version found wanting by its own test:** putting the old URL back with `replaceState` left a duplicate history entry, so Back after a cancelled link did nothing. Replaced with the undo/redo above. New tests: "leaving My Profile with unsaved changes asks first (menu, go, back button)" (menu link asks, the URL stays `#/me`, Cancel keeps the typing and draws no other page; Back asks with the typing intact, Discard lands on `#/food`, and Forward returns to the profile with no question; nothing saved; an avatar-only change asks on `tq.go`; no console errors). "My Profile without unsaved changes leaves at once, also right after saving". "closing the tab with unsaved profile changes gets the browser's Leave site question" (Playwright `close(run_before_unload=True)`: no dialog when unchanged, one `beforeunload` dialog when changed). Without the fix the first and third fail and the second passes, as expected. B01, B08 and B11's router tests still pass. **Full suite: 68 passed, 0 failed.** Not checked on a phone: iPhone Safari often skips `beforeunload`, so closing the tab there may not ask; the in-app navigation question doesn't depend on it. Not pushed. |
| 2026-12-10 | Q09 (**Needs Dan**: a decision) | c6b7bf4 | `ui.js`: `openModal({ isDirty })`. Escape (via the B09 stack's top popup), a backdrop click and ✕ now go through `requestClose`: if `isDirty()` is true it opens `confirmBox("Discard changes?", "Discard")` and closes only on Discard. Plain `close()` (after a save, the form's own Cancel button, navigation, logout via `closeAllModals`) never asks. `food.js` (place form) and `achievements.js` (achievement form): `isDirty` compares the form now with a snapshot from when it opened: all form fields, plus the place's color, price, rating and pin, or the achievement's icon, animation and sound. So typing then undoing it counts as unchanged. When Drop pin here fills the address on its own, that's folded into the snapshot if nothing else was changed. **Profile form not done**: it's a page, not a popup (see the decision under Q09). | New tests: "a changed place form asks before Escape, backdrop or close discards it" (Escape asks, Escape again closes only the question and keeps the typing; ✕ asks, Cancel keeps it; backdrop asks, Discard closes and saves nothing; a price-button-only change also asks; no console errors). "a changed achievement form asks, including icon designer changes" (a badge-shape-only change asks; Cancel keeps it; the form's own Cancel closes at once). "an unchanged form closes at once, and saving never asks" (untouched add and edit forms, typed-then-undone, a normal save, and a drop-pin form whose address was auto-filled through a stubbed reverse geocode). Without the fix the first two fail (no question) and the third passes, as expected: it guards against needless questions. With the fold-in line removed, the third fails ("the auto-filled address made the form ask"), so that check works. B09's test still passes. **Full suite: 65 passed, 0 failed.** Not pushed. |
| 2026-12-10 | Q08 | 1029e6d | `food.js` (`showPlace`): each visit has a ✏️ button next to 🗑️. It fills the existing visit form with that visit's date, spent, dish, notes and stars, focuses "What did you have?" and scrolls the form into view, changes the button to "💾 Save visit" and shows "Cancel edit". Saving replaces that visit by its `id` (other fields on the visit and the other visits are kept), shows "Visit updated ✏️", and reopens the place with the form back to "＋ Log visit". An edit doesn't post to the feed or change the place's status or rating. If the visit was deleted meanwhile, it says so. The save goes through the same `onSave`/`busy` as logging (B04). | New test "the pencil on a visit refills the form and saves over that visit": all 5 fields fill in, the button reads Save visit, dish is focused; changing dish, spent and stars saves over e1 only (date and note kept, e2 untouched), no new feed post, 1 popup, and the form is back to Log visit and empty; no console errors. New: "Cancel edit goes back to logging a new visit": Cancel clears the form and hides itself, then logging adds a second visit. Without the fix both fail (no ✏️ button); with it both pass. B04, Q01 and Q02's visit tests still pass. **Full suite: 62 passed, 0 failed.** Screenshot at 390 px (scratch only): the filled form, Save visit and Cancel edit, and ✏️ 🗑️ on each visit. Not checked online, though it uses the same `store.update` as logging a visit. Not pushed. |
| 2026-12-10 | Q07 | 157ba98 | `styles.css`: under 600 px, `#food-stats` is a single row of 4 equal columns, with numbers at 1.15rem (was 1.7rem), smaller labels and padding, and long numbers allowed to wrap rather than spill. Scoped to the food page; the player page's stats are unchanged. No JS change. | **Before / after at 390×844** (12 places, 30 visits, 8 on wishlist, $1245 spent): before, the stats took **2 rows, 172 px**, and the map started **423 px** down ([before](docs/screenshots/q07-before-390px.png)); after, **1 row, 48 px**, and the map starts at **296 px**, 127 px higher ([after](docs/screenshots/q07-after-390px.png)). New test "below 600 px the four food stats sit in one row with smaller numbers" (with $124,500 spent, a long number): at 390 px and 320 px, 4 stats in 1 row, numbers under 20 px, no text spilling out of a box; at 1280 px, numbers still over 25 px. Fails without the CSS (at 390 px "$124500" spills out of its box, and it would wrap to 2 rows), passes with it. **Full suite: 60 passed, 0 failed.** Not checked on a real phone. Not pushed. |
| 2026-12-10 | Q06 | ed3f08b | `food.js`: `matchCategory(typed, otherPlaces)` compares categories lowercased with all spaces removed. On save, the typed category (trimmed, runs of spaces made single) becomes a built-in category's spelling if one matches ("foodtruck" → "Food truck", "bbq" → "BBQ"); otherwise the spelling most of Dan's *other* places use; otherwise it's kept as typed. The place being edited is left out of the count, so changing the capitals of a category only that place has ("tiny diner" → "Tiny Diner") keeps the new spelling. Empty still saves as "Other". Accents are not folded ("cafe" stays "cafe", not "Café"); Q06 only asks for case and spaces. Existing data isn't rewritten: only new saves are matched. | New test "a typed category that matches an existing one ignoring case and spaces uses its spelling": 7 new places ("food truck", "  FOODTRUCK " → Food truck; "bbq" → BBQ; "LATE   night eats", "latenighteats" → Late Night Eats, the spelling 2 of the 3 older places use; "Brand  New   Thing" → "Brand New Thing"; empty → Other); the category filter then lists "Late Night Eats" once; renaming its own only category keeps the new capitals; no console errors. Fails without the fix ("food truck" saved as typed), passes with it. **Full suite: 59 passed, 0 failed.** Not pushed. |
| 2026-12-10 | Q05 | a77ca42 | `food.js`: "✕ Clear pin" on the place form's Map pin line, next to Near me. It sets `p.lat`/`p.lng` to `null` and removes the mini map's marker, and saving writes `lat: null, lng: null` through the existing save code (same in both stores; `firestore.rules` doesn't restrict `lat`/`lng`). The address is kept. It shows only while the place has a pin: hidden when the form opens with no pin, shown again by `setPin` (a map tap, Find or Near me). | New test "Clear pin removes a place's map location and its marker": edit a pinned place, Clear pin → no marker, the link hides; save → `lat`/`lng` are `null` and the address is unchanged; the food map shows no pin and the "have no map location" note; reopening, the link is hidden; tapping the mini map adds a marker and brings the link back; no console errors. Fails without the fix (no link), passes with it; the Q04 tests still pass. **Full suite: 58 passed, 0 failed.** Not checked online, though it uses the same save path as any edit. Not pushed. |
| 2026-12-10 | Q04 | 555bcc8 | `food.js`: `myLocation()` wraps `navigator.geolocation.getCurrentPosition` (high accuracy, 10 s timeout, position up to 1 min old). It resolves to `{lat, lng}`, or `null` after a toast for each failure: blocked ("Allow it for this site in your browser settings…"), timed out, unavailable, or no geolocation in the browser. **🧭 Near me** on the food map centers it at zoom 16 (then B19's Drop pin here adds a place on that spot). **🧭 Near me** on the place form's Map pin line sets the pin, pans the mini map, and fills the address by reverse geocoding if it's empty. Both buttons go through `busy()`, so a second tap while locating is ignored. `styles.css`: B19's `.map-drop` became `.map-actions`, a top-right row holding both map buttons. | New test "Near me centers the food map and sets the pin in the add form" (Playwright geolocation 30.25, −97.75 with permission granted): the map's center moves there, the button is enabled again, and in the add form Near me puts one marker on the mini map; the saved place has exactly that lat/lng; no console errors. New: "Near me with location blocked shows a toast and changes nothing" (permission not granted): the "Location is blocked" toast shows, the map doesn't move, no pin is set in the form, and both buttons are enabled again. Without the fix both fail (no button); with it both pass, and B19's test still passes. **Full suite: 57 passed, 0 failed.** Screenshots at 390 px (scratch only): Near me and Drop pin here side by side at the top right of the map; Near me on the right of the form's Map pin line. **Not checked on a real phone**, so Safari's own location prompt hasn't been seen (it works only over https; the live site is https). Not pushed. |
| 2026-12-10 | Q03 | 0c0612f | `food.js`: search text (exactly as typed), category, price, min rating, status, tag and favorites are saved as one JSON value under `tq-food-filters`, next to the existing `tq-food-mode`/`sort`/`group`, on every change. On load, `savedFilters()` checks each value against what's possible now: a category or tag no current place has, a status that isn't one of the four (so built-in names like `constructor` are refused), a price or rating outside the menu, a non-boolean favorite or unparseable JSON all fall back to Any. The controls show the restored values, and the Filters badge counts them. "Clear filters" also removes `tq-food-filters`. | New test "every food filter survives a reload, and Clear filters clears the saved copy": sets all 7 filters (only one of two places matches), reloads → same 7 values, the same single card, badge 6; leaving to Achievements and back keeps them; Clear filters then reload → all Any, both cards, key removed; no console errors. Fails without the fix (all reset after reload), passes with it. New: "a saved tag or category that no longer exists, or a damaged saved copy, falls back to Any": passes both with and without the fix (the old code never read the key), so it guards the new restore code rather than catching an old bug. **Full suite: 55 passed, 0 failed.** Not pushed. |
| 2026-12-10 | Q02 | da844cd | `food.js`: the map pin popup has "＋ Log visit" next to "Open". It closes the map popup and calls `showPlace(p, { logVisit: true })`, which opens the usual place popup with the "What did you have?" field focused (the date already defaults to today) and scrolled into view. `ui.js`: `openModal` takes an optional `focus` selector; without it, behaviour is unchanged (the first field is focused, no scrolling). The visit is saved by the existing visit form, so B04's one-save-per-tap still applies. | New test "Log visit in the map pin popup opens the place with the visit form focused" (a place with 60 lines of notes, so the form starts below the fold): click the pin, then Log visit → 1 popup, the map popup closed, the dish field focused and inside the visible part of the popup; typing and saving gives exactly one visit with that dish; Open still focuses the date field; no console errors. Without the fix it fails (no Log visit button). With `scrollIntoView` taken out, it fails on "isn't scrolled into view", so that check works. 3 runs in a row pass. (The first run failed because the test checked before Leaflet's 200 ms popup fade-out; the test now waits.) **Full suite: 53 passed, 0 failed.** Not checked on a phone. Not pushed. |
| 2026-12-10 | Q01 | c26f864 | `ui.js`: `toast(msg, ms, action)` takes an optional `{ label, run }` and adds a button; it runs at most once and removes the toast. Existing `toast(msg)` and `toast(msg, ms)` calls are unchanged. `food.js`: deleting a visit shows "Visit deleted" with **Undo** for 5 s. `undoVisit` reloads, takes the latest saved copy of the place (so a visit logged since the delete is kept), skips it if the visit is already back, and says so if the place itself was deleted meanwhile. Then it saves, shows "Visit restored ↩️", and refreshes the place popup if it's still open (tracked through `openModal`'s `onClose`). Same `store.update` path for both stores. `styles.css`: a flex layout for toasts with a button, and a pink `.toast-action`. Not changed: deleting a visit never removed its feed post, and Undo doesn't post again. | New test "deleting a visit shows Undo for 5 s, and Undo puts it back": delete v1 (v2 stays), the toast says Visit deleted with one Undo, click it; v1 is back with its dish, spent and rating unchanged, the open popup shows it, 1 popup, the button is gone, and no console errors. New: "Undo goes away after 5 s, and a used Undo can't add the visit twice": still there at 4.5 s, gone by 5.4 s with nothing restored; a double-click on Undo restores the visit once. Without the fix both fail (no Undo button); with it both pass. **Full suite: 52 passed, 0 failed.** Screenshot at 390 px (scratch only): the toast shows "Visit deleted" and a pink Undo at the bottom, above the place popup. Not checked online, though it uses the same `store.update` as deleting. Not pushed. |
| 2026-12-10 | B20 | 4fcf70f | `achievements.js`: new sort option "Unlocked date" (newest unlock first; locked ones last, newest first). `f.sort` starts as `null`, meaning "use the tab's default": Unlocked date on the Unlocked tab, Newest elsewhere. Once Dan picks a sort it's used on every tab until the page is left (remembering it across visits is Q12). The dropdown is set to the sort actually in use on every draw. The old second `list.sort` by `doneAt` on the Unlocked tab, which overrode any choice, is gone. | New test "Unlocked tab defaults to Unlocked date, and A-Z sorts it A-Z" (3 unlocked achievements, unlocked in an order that matches neither A–Z nor Newest, plus 1 locked): the Unlocked tab's dropdown shows Unlocked date and lists newest unlock first; A–Z gives A, B, C; the pick survives switching to All and back; Unlocked date on All puts the locked one last. Without the fix it fails at its first check (the dropdown shows Newest). Run once more against the old code with the first two checks skipped, it fails on the A–Z check itself (gave Alpha, Charlie, Bravo), so the test catches the reported bug. **Full suite: 50 passed, 0 failed.** Not pushed. |
| 2026-12-10 | Push (Dan asked) | caca14e | `main` fast-forwarded from `5be1150` to `caca14e` and pushed, so the live site now has B07, B13, B14, B15, B16, B17, B18 and B19 (earlier rows that say "Not pushed" were true when written). Done so Dan can do B19's iPhone check. | Before: working tree clean, `js/config.js` has the real `FIREBASE_CONFIG` (not `null`), `origin/main` is an ancestor of the branch, and the full suite passed 49/49 on this exact code. After: `gh api …/pages/builds/latest` → `built caca14e`; the live `js/food.js` contains `id="drop-pin"` and the live `js/ui.js` contains `clickable`. Online behaviour not checked by Claude (no real-account testing in production). |
| 2026-12-10 | B19 (**Needs Dan**) | c8232ee | `food.js`: a real `<button id="drop-pin">📍 Drop pin here</button>` over the food map (inside `.map-wrap`, outside Leaflet's own element so Leaflet doesn't capture the tap). It calls `editPlace(null, map.getCenter())`, the same path as right-click, which still works on desktop. The 5-second hint now reads "Right-click the map, or tap 📍 Drop pin here, to add a place" (it used to promise a long-press, which iPhone Safari doesn't send). `styles.css`: `.map-drop` puts the button top right; the hint moved from `top: 10px` to `52px` so they don't overlap. The button was first placed bottom left, but a 390 px screenshot showed it below the screen edge on a phone, so it was moved. | New test "Drop pin here opens the add form at the map's center and saves the pin there": switches List → Map, catches the map with `L.Map.addInitHook`, moves it to a known spot, clicks the button, saves, and checks one place saved with `lat`/`lng` equal to the map center at the tap and no console errors. Fails without the fix (no button), passes with it; run 5 times in a row, all pass. (One full run first failed by 1e-6°: the test read the center before the map's own 50 ms `invalidateSize`. Fixed in the test by waiting 300 ms and reading the center at the tap.) **Full suite: 49 passed, 0 failed.** Screenshots at 390×844 with touch on (Playwright, scratch only, not committed): the button shows at the top right of the map without scrolling, the hint sits below it, and tapping it opens the form with the pin at the center. **Not verified on a real iPhone**: that's Dan's step (see B19). Not pushed. |
| 2026-12-10 | B18 | ed4ea13 | `ui.js`: `clickable(el, fn, label)` gives an element `tabindex=0`, `role="button"`, an optional `aria-label`, the click handler, and an Enter/Space handler (Space's default scroll is prevented; held-key repeats and keys from inner elements are ignored). Used on the list-view place cards (`food.js`), the feed avatars and names, and the leaderboard rows (`players.js`). The feed avatar has no text, so it gets `aria-label` "Open <name>'s page". The feed selector is now scoped to `#feed` and the board's to `view`. Elements stay `article`/`span`/`b`/`div`, and no CSS changed, so the look is the same; the browser's own focus ring shows on Tab, since nothing in `styles.css` removes the outline from these elements. The player page's own place cards (not clickable) are left alone. | T00 test "Tab reaches a place card and Enter opens it": fails without the fix, passes with it. The manual leaderboard check was automated as a new test, "Tab reaches leaderboard rows and feed names; Enter and Space open the player page": Tab to Maya's row, check `role=button`, Enter opens `#/player/demo-maya`; Tab to a feed name, Space opens that player's page; the feed avatar has an "Open …" label; no console errors. New: "Space opens a place card once and doesn't scroll the page". Without the fix all 3 fail (Tab never reaches them); with it, all 3 pass. The no-scroll check is weak, because a one-card page may not be tall enough to scroll. **Full suite: 48 passed, 0 failed**, the first fully green run; B18 was the last T00 baseline failure. The focus ring was not checked by eye or screenshot. Not pushed. |
| 2026-12-10 | B17 | 371fa4d | `ui.js`: `safeUrl(v)` adds `https://` when there's no `://`, parses with `new URL`, and returns the URL only if the protocol is `http:` or `https:` (otherwise ""). `food.js`: the website is saved through `safeUrl`, and a toast says when a typed website was left out (the place still saves). The place popup only links a website that passes `safeUrl` again when drawn, so old bad data isn't clickable. The website input changed from `type="url"` to `type="text" inputmode="url" autocomplete="url"`, because `type="url"` refused `example.com`, which B17 says to accept. | Spot check (node): `example.com` → `https://example.com/`; `example.com:8080/p` → `https://…:8080/p`; `javascript:alert(1)`, `JavaScript:…`, `javascript://%0a…`, `data:…`, `ftp://…` → "". T00 test "a javascript: website isn't saved or linked": fails without the fix, passes with it. New: "'example.com' gets https://, and an old javascript: link in saved data isn't linked": fails without (the browser won't submit `example.com`), passes with. Full suite: 45 passed, 1 failed; the 1 is the remaining T00 baseline (B18), nothing new. Not pushed. |
| 2026-12-10 | B16 | c42db8d | `ui.js`: `own(obj, key)` returns `obj[key]` only when `Object.hasOwn` says the key is really there. Used for every `ctx.profiles[...]` lookup: `renderPlayer` (ID from the URL), the Players feed (`a.uid` from saved data) and `ctx.refreshProfiles` in `app.js` (own uid; changed for consistency). | T00 test "`#/player/constructor` shows Player not found": without the fix it fails; with it, it passes. New: "other built-in names in the URL or the feed don't match a player" (`__proto__`, `toString`, `hasOwnProperty`, `valueOf` in the URL, plus a feed post whose `uid` is `constructor`, which must show as "Someone", with no console errors): fails without, passes with. Full suite: 43 passed, 2 failed; the 2 are the remaining T00 baseline (B17, B18), nothing new. Not pushed. The same problem in `CATEGORIES`/`STATUSES`/`ANIMATIONS` lookups is logged under Found during work (outside B16's scope). |
| 2026-12-10 | B15 | 4773f2e | Place name (`food.js`), achievement title (`achievements.js`) and display name (`app.js`): `pattern=".*\S.*"` with `title="Can't be blank"` on the input, so the browser refuses spaces-only; and in the save code, if the trimmed value is empty, a toast is shown and nothing is saved (the form stays open). | T00 tests ("   " typed into each field): without the fix all 3 fail (blank place saved, display name saved as `''`, blank achievement saved); with it, all 3 pass. New: "blank names are refused by the save code too" removes `pattern` and `required` before submitting, so only the code check can stop it: nothing is saved, the right toast shows for each form, the place form stays open and the display name is unchanged. Passes. Full suite: 41 passed, 3 failed; the 3 are the remaining T00 baseline (B16, B17, B18), nothing new. Not pushed. |
| 2026-12-10 | B14 | a89f019 | `ui.js`: `firstGraphemes(v, n)` (the first n graphemes via `Intl.Segmenter`, falling back to code points; returns "" if the result is over 16 code points, the S01 avatar limit, so a stacked-accent paste can't make an online save fail) and `limitGraphemes(input, n)`, which trims the field on every edit. Removed `maxlength` from the pin emoji (`food.js`, 1 grapheme, also applied at save), the custom avatar (`app.js`, 1) and the badge emoji (`achievements.js`, 2). | T00 tests for 🧑‍🍳 (pin), 🏳️‍🌈 (avatar) and 🧑‍🍳🏳️‍🌈 (badge): without the fix all 3 fail (saved `'🧑\u200d'`, `'🏳️\u200d'`, `'🧑\u200d🍳🏳️'`); with it, all 3 pass. New: "extra emoji are dropped whole": typing 🌮🧑‍🍳🍜 into the pin field leaves 🌮; typing 🏳️‍🌈🧑‍🍳🌮 into the badge field leaves 🏳️‍🌈🧑‍🍳; an `a` plus 30 accents is dropped. Passes. Full suite: 37 passed, 6 failed; the 6 are the remaining T00 baseline (B15 ×3, B16, B17, B18), nothing new. Not pushed. |
| 2026-12-10 | B13 | 1845e9c | `friendlyAuthError` moved from `app.js` to `ui.js` (exported, no side effects) so it can be unit-tested; `app.js` imports it. Added messages for `operation-not-allowed`, `too-many-requests`, `network-request-failed` and `user-disabled`; the existing four are unchanged. Fallback: a demo-mode error (no code, no "Firebase" in the text) keeps its own message; anything else shows "Something went wrong (short-code). Please try again.", never the raw "Firebase: Error (…)" text. The short code is kept so Dan can report it. | New unit test "every Firebase auth error code gets a plain message": imports the function in the browser and calls it with 10 codes, an unknown code, a code-less Firebase message, an empty error and a demo-mode `Error`. Each gets its plain message, none contains "Firebase", and the demo message is unchanged. It passes. Without the fix it fails, but because the function wasn't exported from `ui.js`; the old code also had no text for the 4 new codes (it fell back to the raw Firebase message). Sign-up and login in demo mode still work (SMOKE). Full suite: 33 passed, 9 failed; the 9 are the remaining T00 baseline, nothing new. Not pushed. |
| 2026-12-10 | B07 | a0cb6dd | `achievements.js` `toggleDone`: completing stores `firstUnlockedAt` (kept from then on), and the "unlocked" feed post is written only when it was empty. Re-locking also fills `firstUnlockedAt`, from `doneAt` for achievements completed before B07, so old unlocks don't post again either. The celebration still plays on every completion; only the feed post is once-only. Points from the form go through `clampPoints` (whole number, 0–1000), matching the input's min/max and the S01 rule; no rules change was needed because `achievements` has no key list. | T00 test "complete, re-lock, complete again posts one unlock": without the fix it fails (2 posts); with it, it passes. New: "an achievement unlocked before B07 doesn't post again after re-lock" (done, no `firstUnlockedAt`): fails without (1 post), passes with. New: "points are saved as a whole number 0–1000 even if the form limits are bypassed" (min/max removed, typed 5000 / 12.6 / −5 → 1000 / 13 / 0): fails without (5000 saved), passes with. Full suite: 32 passed, 9 failed; the 9 are the remaining T00 baseline (B14 ×3, B15 ×3, B16, B17, B18), nothing new. Not pushed. |
| 2026-12-10 | S01, B12 (Dan's online check) | — | No code change. S01 and B12 moved from Needs Dan to Done. | Dan reported (in chat, 2026-12-10) that he published `firestore.rules`, ran the steps at http://localhost:5173 against the real Firebase (served from branch `update-2026-12` in online mode, checked by Claude before he started), created the `activity` index, and that it all works. Dan did the online checks himself; Claude has no console access and did not see the results. If anything turns out wrong online, reopen the task. |
| 2026-12-10 | B12 (**Needs Dan**) | 5778f0a | `store.js`: `listActivityFor(uid, n)` on both stores. LocalStore filters by `uid`, sorts newest first, slices. FirebaseStore uses `where("uid","==",uid)`, `orderBy("at","desc")`, `limit(n)`. `players.js` `renderPlayer` now uses `listActivityFor(id, 15)` instead of fetching the newest 100 posts by everyone and filtering, which missed a player's posts once 100 newer ones existed. | New test "a player's page shows their posts even under 120 newer posts by others" (one own post an hour old, 120 newer posts by demo-maya): without the fix it fails (own post missing); with it, it passes, and no one else's posts show. Full suite: 29 passed, 10 failed; the 10 are the remaining T00 baseline, nothing new. **Online not verified:** the Firestore query needs a composite index (`activity`: `uid` asc, `at` desc) that only Dan can create; steps are under B12. |
| 2026-12-10 | B10 | c1f5d02 | `store.js` `LocalStore`: new `#refresh()` re-reads `tq-db-v1` from localStorage (ignored if the stored copy isn't seeded, e.g. cleared). It runs (1) on the `storage` event for that key, so other tabs' saves show up here, and (2) at the start of every write (`signUp` after its password hash, `saveProfile`, `add`, `update`, `remove`, `addActivity`), right before the write changes its one document. That is the "merge": each write applies its single change to the latest saved data instead of to this tab's old copy. | T00 test "two tabs in demo mode both save": without the fix it fails (only "From Tab B" is saved); with it, it passes (both). New: "a tab sees a place saved in another tab without reloading" (tests the `storage` listener): fails without the fix, passes with it. Full suite: 28 passed, 10 failed; the 10 are the remaining T00 baseline (B10 left it), nothing new. Demo mode only; online mode doesn't use `LocalStore`. Not handled: two tabs editing the *same* document at the same moment (last save wins), which is normal for a demo store. |
| 2026-12-10 | B09 | 93e1dca | `ui.js`: open popups are kept in `modalStack` (an array, oldest first) in place of the `openClosers` Set. Each popup used to add its own Escape listener, so one Escape closed every popup. Now one shared `keydown` listener closes only the top one. `close()` removes itself from the stack wherever it is, and `closeAllModals()` closes them all, newest first. Also moved the `closeAllModals` doc comment back above its function (B04's helpers had been inserted between them). | T00 test "Escape on 'Are you sure?' leaves the place popup open": without the fix it fails (0 popups left after one Escape); with it, it passes (1 popup left, and it's the place popup; the place is not deleted). Extended the same test: a second Escape closes the place popup (0 left). Navigating away still closes all popups (SMOKE checks and B08's logout test pass). Full suite: 26 passed, 11 failed; the 11 are the remaining T00 baseline (B09 left it), nothing new. |
| 2026-12-10 | B05 | 97ecd9f | No app change: the fix was already in `88ed0ed` (before T00). Checked: `localDate()` in `ui.js` builds YYYY-MM-DD from local getters, and `today()` uses it; it is used by the visit form default (`food.js:225`), the overdue check (`achievements.js:108`) and the demo visit dates (`store.js:152,154`). No `toISOString` or `getUTC*` is left in `js/`. Added one test for the overdue path, which had none. | T00 test "8:30 pm America/Chicago default visit date is the same day" passes. New: "a goal due today isn't overdue, one due yesterday is" (Chicago, clock fixed at 8:30 pm Dec 10). Both were also run against `js/` from `88ed0ed~1`: both fail there (the new one: "a goal due today shows as overdue at 8:30 pm"), so the tests do detect the bug. Full suite: 25 passed, 12 failed; the 12 are the remaining T00 baseline, nothing new. |
| 2026-12-10 | B06 | 1e2676f | `achievements.js`: an in-flight `Set` of achievement IDs with `once(id, fn)`. The ✓ button and the step checkboxes go through it, so a second click on the same achievement while it is saving is ignored. `toggleStep` still calls `toggleDone` directly when the last step is ticked, so that path isn't blocked by its own guard. A `Set` was used rather than `busy()` because a step box and ✓ are different elements for the same achievement. | T00 test "double-click ✓ unlocks once" (store `update` slowed 400 ms): without the fix it fails (2 unlock posts); with it, it passes (1 post, ≤1 celebration card). Normal unlock still works (SMOKE "complete an achievement" and the S01 contract test both pass). Full suite: 24 passed, 12 failed; the 12 are the remaining T00 baseline (B06 left it), nothing new. A double-click on a step checkbox has no test of its own. |
| 2026-12-10 | B04 | a5f6b92 | `ui.js`: `busy(btn, fn)` (returns if the button is disabled; otherwise disables it, awaits `fn`, re-enables in `finally`) and `onSave(fn)`, an `onsubmit` wrapper that calls `preventDefault` and runs `busy` on the form's submit button. Used on the visit, place, achievement, profile and auth forms, plus the delete-visit and delete-place buttons. The auth form's own disable/re-enable code was replaced by it. | T00 test "double-tap Log visit saves one visit" (store `update` slowed 400 ms): without the fix it fails (2 feed posts); with it, it passes (1 visit, 1 post, ≤1 popup). New: "double-click Save on place, achievement and profile forms saves once" (store slowed 400 ms): without the fix it fails (2 places saved); with it, it passes (1 place and 1 post, 1 achievement and 1 post, 1 profile save, and the Save button is enabled again afterwards). Full suite: 23 passed, 13 failed; the 13 are the remaining T00 baseline (B04 left it), so every form still saves (all SMOKE and S01 checks pass). Delete buttons are covered by the code change but have no test of their own. |
| 2026-12-10 | B08 | 1d6d971 | `app.js` `onAuth`, signed-out branch: `navId++`, `cleanup?.()`, `cleanup = null`, `closeAllModals()`, clear `#view`, then show the login screen. | T00 test "Players page stops polling after logout": without the fix 1 timer still runs (fails); with it, 0 (passes). The manual check was automated as a new test, "log out with a popup open, log in as someone else: no leftovers": user Alpha adds a place and leaves its popup open, then logs out. The test checks no popup and an empty `#view` on the login screen; then user Bravo signs up, and it checks Alpha's place isn't shown, there's no popup, there's one page box, and the profile is Bravo's. Without the fix it fails (popup still open on the login screen); with it, it passes. Full suite: 21 passed, 14 failed; the 14 are the remaining T00 baseline, nothing new. Not checked online (demo mode only); the logout code path is the same for both backends. |
| 2026-12-10 | B11 | cefcd99 | `app.js` login handler: with no hash, `history.replaceState(null, "", "#/food")` instead of `location.hash = "#/food"`, then `route()` once. The old line fired `hashchange`, which ran `route()` a second time and built a second map. | T00 test "first login renders the Food page once": without the fix `L.map` is called 2 times (fails); with it, once (passes). Full suite: 19 passed, 15 failed; the 15 are the remaining T00 baseline (B11 left it), nothing new. |
| 2026-12-10 | B01 | b356c5f | `app.js`: `navId` counter in `route()`. Each visit renders into a new `.page` box inside `#view`; a render that finishes after a newer navigation runs its own cleanup and leaves `#view` alone, and its error card is only shown if it's still the current page. `food.js`, `achievements.js`, `players.js`: return early if `view.isConnected` is false after each `await` (first load and later reloads, including the Players 30-second timer, which also now catches its own errors). `players.js`: the map is looked up inside its own page box and cleanup sets `map = null`. `food.js`, `players.js`: the first `fitBounds` doesn't animate, because removing a map mid-zoom threw `_leaflet_pos` (see Found during work). | The T00 test "leaving a slow page doesn't overwrite the next page" now passes. New: "clicking quickly between all four pages ten times" (store slowed by 90–180 ms, 35 ms between clicks, ends on Achievements) checks no console errors, one page box, no other page's content, no error card and no Players timer left running. New: "leaving a player page right away doesn't throw" (5 rounds). Without the fix: all 3 fail (`Cannot set properties of null` in `drawFeed`; `_leaflet_pos`). With it: all 3 pass. Full suite: 18 passed, 16 failed; the 16 are the remaining T00 baseline (B01 left it), nothing new. |
| 2026-12-10 | S01 (**Needs Dan**) | 3e313f6 | **`firestore.rules` rewritten:**<br>• **profiles:** keys only `id, name, avatar, color, bio, joinedAt, welcomed`; `id` = your uid; name 1–30; bio ≤160; `#rrggbb` color; avatar ≤16.<br>• **places:** name 1–80; notes ≤2000; hex color; `price` whole number 0–4; `rating` whole number 0–5; visits a list of ≤500. Ownership as before; `uid` can't change.<br>• **achievements:** title 1–60; `points` whole number 0–1000.<br>• **activity:** keys only `uid, type, icon, text, at`; type is one of the 5; text ≤200; `at == request.time`.<br>**App changes so normal use never trips the rules:** the notes box gets `maxlength="2000"` (`food.js`); `defaultProfile` caps the name at 30 characters, falling back to "Player" (`store.js`), because a signup with no display name used the email's first part, which can be 64 characters. **README:** the old copy of the rules is replaced with a pointer to `firestore.rules`, so there's only one copy. | No Firebase CLI or Java on this PC, so no emulator. **Contract test** "S01 everything the app writes fits the new rules": runs signup, a place with every field (80-character name, 2,100 characters typed into notes, $$$$, 5★), a visit, a 60-character / 1000-point achievement with steps that is then completed, and a profile edit (30-character name, 160-character bio). It then checks each of the user's saved documents against a Python copy of the rule limits. It **fails on the old code** (notes saved at 2,100 characters) and **passes now**. "Long email gets a name the rules accept" also fails on the old code (50 characters) and passes now. Full suite: 15 passed, 17 failed; the 17 are the T00 baseline, so nothing regressed.<br>**Rules Playground cases for Dan** (Firestore → Rules → Rules Playground; turn on *Authenticated*, provider *password*, and set the UID to `dan`). Expected **ALLOWED**: (1) *create* `profiles/dan` `{id:"dan", name:"Dan", avatar:"🦊", color:"#ff8a3d", bio:"", joinedAt:1, welcomed:true}`; (2) *create* `places/p1` `{uid:"dan", name:"Franklin", color:"#ff4f8b", price:3, rating:5, notes:"", visits:[]}`; (3) *create* `achievements/a1` `{uid:"dan", title:"Taco Tour", points:50}`; (4) *get* `places/p1` while signed in as another UID. Expected **DENIED**: (5) profile `name:""`; (6) profile `color:"red;background-image:url(x)"`; (7) profile with an extra field `admin:true`; (8) *create* `profiles/someoneelse` as `dan`; (9) place `price:9`; (10) place `rating:2.5`; (11) place `color:"blue"`; (12) place `name:""`; (13) *update* a place, changing `uid` to `"other"`; (14) achievement `points:5000`; (15) achievement `title:""`; (16) activity `{uid:"dan", type:"hack", icon:"x", text:"hi", at:<any timestamp>}`; (17) activity with a 201-character `text`; (18) activity with a valid type and text but a typed-in `at` timestamp (denied because only the server can set `request.time`, so feed posts are only accepted from the app); (19) any *get* with *Authenticated* turned off. |
| 2026-12-10 | B03 | 4e7b2eb | `js/store.js`: `FirebaseStore.add`, `update` and `addActivity` now write `createdAt`, `updatedAt` and `at` with `serverTimestamp()`. A new exported `fromDoc()` turns any top-level Firestore `Timestamp` into milliseconds on **every** read (`getProfile`, `list`, `listAll`, `listActivity`), so `timeAgo()` and sorting keep working. A new exported `clipFeedText()` caps feed text at 200 UTF-16 units and cuts on whole characters (`Intl.Segmenter`) so an emoji is never split; over-long text ends in "…". It's applied inside **both** stores' `addActivity`, not just `ctx.log`, so every caller is covered. `LocalStore` keeps `Date.now()` as the step says. | 3 new tests. "Feed text is capped" and "Firestore timestamps read back as milliseconds" **fail with `js/` stashed** (317 units stored; `fromDoc` missing) and **pass** with the change. "Demo feed shows a new post at the top" passes either way, which is expected: it guards that demo mode still works. Full suite: 13 passed, 17 failed; the 17 are exactly T00's baseline failures, so nothing regressed. **Not tested here:** the `serverTimestamp()` writes in online mode (the harness runs demo mode only, with no Firebase). That's checked when Dan confirms add place, log visit and the feed work online in S01. |
| 2026-12-10 | B02 | 935aec5 | `js/ui.js`: new `safeColor(c, fallback)`, which allows only `#rrggbb`; `avatar()` uses it. `js/food.js`: pin and card. `js/players.js`: card and pin. `js/fx.js`: `bg1`, `bg2`, `border` in `iconHTML()`. Searching for `style="…${` found only the code's own fixed color lists (`COLORS`, `PIN_COLORS`, `GRADIENTS`) and computed widths left over. (The task's "popup header in food.js" has no color in this code.) The new test goes further than the step asked: the attacker color is on a profile, a place **and** a badge (pins, cards, avatar and trophy case all covered). | `python tests/run_tests.py B02`: **PASS** with the fix, **FAIL** with `js/` stashed (the browser requested `https://attacker.example/x`), so the test catches the real bug. Full suite: 10 passed, 17 failed; the 17 are exactly T00's baseline failures (later tasks), so nothing regressed. Manual: Playwright screenshots of the list view (purple and green card stripes), Maya's page (orange avatar ring, red and orange pins, orange badge) and Achievements (blue-to-purple badge). All colors show normally. |
| 2026-12-10 | T00 | 010db0b | New `tests/run_tests.py` (Playwright 1.65.3, Python), `tests/package.json` (Leaflet 1.9.4, test-only), `.gitignore` adds `tests/node_modules/`, `tests/screenshots/`, `__pycache__/`. Branch `update-2026-12` created from `main` at `8c0db73`. **The suite was written from scratch** (the review's `run_tests.py` wasn't on this PC; Dan chose to write a new one). It builds a temp demo copy (`FIREBASE_CONFIG = null`, matched at line start so the commented-out example isn't touched), serves Leaflet locally, blocks all outside requests (Nominatim stubbed to `[]`), and uses a fresh browser context per check. It has 8 SMOKE checks plus checks for B01, B04–B11 and B14–B18. Tests for B02, B03, B12, B13, B19 and B20 are added by those tasks, as their steps say. **B05:** `localDate()` is already in `js/ui.js` (`today()` uses it) and in the seed data in `js/store.js`, from commit `88ed0ed`. | `python tests/run_tests.py` from the repo root, 3 runs, identical results. **Baseline: 9 passed, 17 failed.** PASS: all 8 SMOKE checks and B05. FAIL: B01 (Achievements replaced by the error card), B04 (2 feed posts from a double-tap), B06 (2 unlock posts), B07 (2 unlock posts after re-lock), B08 (1 timer still running after logout), B09 (Escape closed both popups), B10 (only Tab B's place survived), B11 (`L.map` called 2×), B14 ×3 (🧑‍🍳 → `🧑‍`, 🏳️‍🌈 → `🏳️‍`, badge cut to `🧑‍🍳🏳️`), B15 ×3 (blank place name, display name and title all saved), B16 (no "Player not found"), B17 (`javascript:alert(1)` saved), B18 (Tab never reaches a place card). That's the expected list minus B05, which is already fixed. `git diff -- js css index.html` is empty. |

## 5. Found during work

Problems noticed while working on something else. Don't fix them inside another task; Dan decides whether each becomes a new task.

| Date | Found while | File and line | What was seen |
| --- | --- | --- | --- |
| 2026-12-10 | P02 (screenshots) | `js/players.js` (`#player-map`), `css/styles.css` | On a player's page, scrolling down slides the map's +/− zoom buttons over the sticky top bar (phone and desktop). Leaflet's controls have a high `z-index`; the top bar needs a higher one, or the map box needs `isolation: isolate`. The food page map may do the same. |
| 2026-12-10 | P01 | `js/food.js` (`showPlace`: the visit form) | The place popup has no Q09 "Discard changes?" question: closing it after typing a visit, or after picking photos, loses them without asking. Q09 covered the place, achievement and profile forms, not the visit form. |
| 2026-12-10 | Q03 | `js/food.js` (`pref`/`setPref`: keys `tq-food-mode`, `-sort`, `-group`, and now `-filters`) | Food page preferences are saved per browser, not per account. If two people log in on the same device, the second sees the first one's view, sort and filters. Q03 limits the harm by dropping a category or tag the current user doesn't have, but a shared device still shares the rest. A fix would add the uid to the key. Q12 (achievement tab and sort) will face the same choice. Not changed: Q03 says to save filters "the way `mode` and `sort` already are". |
| 2026-12-10 | B16 | `js/food.js` (`CATEGORIES[p.category]` ×7, `STATUSES[p.status]` ×4), `js/players.js:125,126,142`, `js/fx.js:119` and `js/achievements.js:254` (`ANIMATIONS[...]`) | Same built-in-name problem as B16, on lookups keyed by saved data. Category is free text, so typing the category `constructor` makes the pin and card emoji show `function Object() { [native code] }`. `food.js:148` also puts `STATUSES[p.status]` into the popup without `esc()`. `ANIMATIONS["constructor"]` would make `celebrate` read `.particles` of a function. A fix is to use `own()` from `ui.js` (added in B16) at each lookup. Not fixed: outside B16's scope (profiles only). |
| 2026-12-10 | B03 | `js/achievements.js` (`toggleDone`: `doneAt: Date.now()`), `js/store.js` (`defaultProfile`: `joinedAt: Date.now()`) | These two times still come from the device clock in online mode. B03 only covered `at`, `createdAt` and `updatedAt`. A wrong phone clock gives a wrong "unlocked on" or "joined" date, and B07's planned `firstUnlockedAt` would have the same issue. They don't affect feed order. |
| 2026-12-10 | T00 (SMOKE page tour) — **fixed in B01** (b356c5f): needed for B01's "no console errors" check | `js/players.js:142` | `setTimeout(() => map?.invalidateSize(), 60)` still runs after the page's cleanup has called `map.remove()`. Leaving a player page within about 60 ms of opening it throws `Cannot read properties of undefined (reading '_leaflet_pos')`. Seen on #/player/demo-maya → #/me with no pause; not seen with a 1 s pause. Probably fits with B01 (navigation race). The SMOKE page tour now pauses 700 ms per page, so this doesn't mask other errors. |
