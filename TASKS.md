# My Town: beta task list and work record

> **Beta, started 2026-12-11.** The plan is section 2. The alpha (T00–F02, tag `v0.1.0-alpha`) is archived in `docs/archive/TASKS_ALPHA.md`; look there for any alpha task's steps, tests or commit. At the archive point: 43 alpha tasks Done, Q14 and Q19 Needs Dan, Q20 and Q21 Deferred; full suite 102 passed.

Claude Code reads this file at the start of every session, works on one task at a time, and writes back here when a task is verified.

- **Beta scope (Dan, 2026-12-11):** section 2. Stamps, the travel theme and the airplane loading screens are **in** scope.
- **Still out of scope until Dan says so:** the rest of the old review's Brainstorm list: fog-of-war map, taste duels, wishlist overlap, squad quests, the wheel, rarity tiers, the yearly recap, dish rankings, sound. Don't start these, even partly; ask.

---

## 1. How to work from this file (read every session)

### 1.1 Start of every session
1. Read `docs/HANDOFF.md`, then this whole file, then `git status` and `git log --oneline -10`.
2. Check the **Work log** (section 5) for the last entry.
3. If a task is **In progress**, resume it first (check its steps against the code).
4. Otherwise pick the **first task in the Beta table (2.1) whose status is `Not started` and whose `Depends on` tasks are all `Done`.** Work in table order.
5. Before a task that needs an answer to an **open question** (section 2), ask Dan that one question first.
6. Tell Dan in one line which task you're starting and why it's next, and wait for his OK.

### 1.2 Doing a task
1. Set its status to `In progress` in the Beta table and save this file.
2. Follow the task's **Steps**. If a better way meets the same **Done when** checks, use it and say so in the log.
3. Stay inside the task. Other problems go to **section 6, Found during work** (file, line, what you saw).
4. Keep the style: plain ES modules, no framework, no build step, user text through `esc()`, lookups through `own()`, both stores (`LocalStore`, `FirebaseStore`) behind the same interface.
5. Firebase writes go through `settle()` (Q19); place writes go through `savePlace()` (Q17). See `docs/HANDOFF.md` §5.

### 1.3 Verifying
A task is **Done** only when every **Done when** item passes:
- Add a test to `tests/run_tests.py` for each behaviour; see it fail without the change and pass with it.
- Run the **whole suite** (`python tests/run_tests.py`, about 5 minutes) before Done.
- No new console errors (blocked fonts and map tiles in the harness don't count).
- Firebase console steps (rules, indexes) and phone checks → `Needs Dan`, with exact numbered steps. `Done` only after Dan confirms.
- A failed check keeps the task `In progress`, or `Blocked` with the reason logged.

### 1.4 Recording
1. Commit the task: `"F04: tap a list entry to show it on the map"` (task ID first, one task per commit).
2. Beta table: status `Done`, date, short commit hash. Tick its **Done when** boxes.
3. One **Work log** row: date, task, commit, what changed, how it was verified (tests and numbers).
4. Commit the record as `docs: record F04`.
5. **Don't push** unless Dan says "push": `main` is the live site. When he does: `git push origin update-2026-12:main`, confirm with `curl` (HANDOFF §2), and add a "Push (Dan asked)" log row. Rules changes are published by Dan **before** the push that needs them.

### 1.5 Status values

| Status | Meaning |
| --- | --- |
| Not started | Nobody has touched it |
| In progress | Being worked on now (only one at a time) |
| Needs Dan | Code done; a console, phone or decision step waits on Dan (steps in the task or log) |
| Blocked | Can't continue; reason in the log |
| Deferred | Moved after the beta by Dan |
| Done | Every Done-when check passed and is in the Work log |

---

## 2. Beta plan (Dan, 2026-12-11)

**What My Town is (approved in F03; full brief and word list in `docs/BRIEF.md`):** a travel passport for your own town. Collect stamps for the food and drink destinations you've been to, keep a wishlist of where to go next, plan trips, and see your friends' stamps, whether they're across town or across the world. No levels, no points, no leaderboard. **Use the `docs/BRIEF.md` words in every new screen, toast, post and test.**

**The beta is done when** every task below is Done, the map shows real restaurant data, and Dan has pushed and tagged `v0.2.0-beta`.

**How we build fast**
1. **Words first (F03).** One short brief and a word list (`docs/BRIEF.md`) before any UI work, so every later screen uses the travel words once instead of being renamed twice.
2. **Quick wins next, no rules changes (B1).** Small, visible fixes that only touch the app's own files: Dan can check each one on his phone after a push.
3. **Batch the database rules.** Every change that needs a `firestore.rules` publish (feed clean-up, Best stamps, stamps, shared places) is designed up front in F11, so Dan publishes **once per phase**, not once per task. Pushes wait for the publish, as before.
4. **Mock up only where the look is the question.** The stamp designer (F13) and the airplane loading screen (F10) get one page of 2–3 options for Dan to pick from before building. Everything else is built straight from the steps.
5. **Map data before the shared map.** R01's restaurant snapshot gives every real place a stable ID (`osmId`), which makes matching duplicates (F15) far simpler and more reliable than matching names alone.
6. **Same rules as the alpha:** one task at a time, a test for each, the full suite before Done, commit `"<ID>: …"`, never push unless Dan asks. Push and check on the phone at the end of each phase.

**Open questions for Dan** (answer before the task that needs it; defaults in brackets)
- ~~**(a) Achievements and points, before F09.**~~ **Answered by Dan in F03 (2026-12-11):** Achievements become **Trips** (legs, a Landing time, "Trip complete"); points and "unlocked" leave the screen; stored points stay in the data, unused (no rules change); the badge is now the trip's **patch**, kept in **Souvenirs**. See `docs/BRIEF.md`.
- ~~**(e) Look and feel.**~~ **Answered by Dan (2026-12-11):** after UX1–UX2, a full redesign in direction **A · Stamped passport** (`docs/DESIGN_REVIEW.md`, mockup `docs/design/style_directions.html`), done as W1 then D1–D6 before F11. Also yes to: a bottom tab bar on phones (Map, Wishlist, Trips, Board, Passport); the Passport tab opens your own passport with an Edit button; emoji stay for pins, avatars, food categories and feed posts, and drawn line icons replace them in the menu, page titles and buttons; dark mode stays as a navy passport-cover version; the wording sweep (W1) goes first.
- **(b) Basic stamps, before F14.** Is a basic stamp something you give by hand, or does every place marked Been there get one automatically? [By hand, one tap, unlimited.]
- **(c) Shared map, before F15.** Does the shared map show every player's places (one pin per real place, with who has been there), or only merge your own duplicate copies? [Both: your copies merge, and the map shows one pin per real place with friends' stamps on it.]
- ~~**(d) Wishlist, before F07.**~~ **Answered by Dan (2026-12-11): yes**, a separate ✈️ Wishlist tab under the Food Map; copies from friends now save who they came from (old copies show "Added by you"); rows have Show on map, Been there (with Undo) and Remove (asks first); newest first; an empty state that points to the Food Map.

### 2.1 Beta table (work in this order)

| ID | Task | Phase | Depends on | Status | Date | Commit |
| --- | --- | --- | --- | --- | --- | --- |
| F03 | Brief and word list (`docs/BRIEF.md`) | B0 Define | — | Done | 2026-12-11 | bd0c14c |
| F04 | Tapping a place in the list shows it on the map | B1 Quick wins | F03 | Done | 2026-12-11 | 210ed67 |
| F05 | Change a place's status, or fix its details, in one tap | B1 Quick wins | F03 | Done | 2026-12-11 | fe4d4f2 |
| F06 | Find the address from a place's name | B1 Quick wins | F03 | Done | 2026-12-11 | 50bdf55 |
| F07 | Wishlist tab | B1 Quick wins | F03 | Done | 2026-12-11 | b7cbbe0 |
| F08 | Remove the leaderboard | B1 Quick wins | F03 | Done | 2026-12-11 | e27be1f |
| F09 | Travel words everywhere; no levels, points or RPG words | B1 Quick wins | F03, F08 | Done | 2026-12-11 | 01b8d13 |
| F10 | Airplane loading screens | B1 Quick wins | F03 | Done | 2026-12-11 | 4d74166 |
| UX1 | Login errors say how to recover | B1 Quick wins | F03 | Done | 2026-12-11 | 68e1061 |
| UX2 | Screen readers hear login errors; the Food search has a label | B1 Quick wins | — | Done | 2026-12-11 | 9d6c209 |
| W1 | Wording sweep: every visible string matches the word list | B1b Redesign | F03 | Done | 2026-12-11 | 9fcfd02 |
| D1 | Stamped passport design system: tokens, fonts, icons; the candy layer goes | B1b Redesign | W1 | Done | 2026-12-11 | 11476d1 |
| D2 | App shell: top bar, phone tab bar, page headers, sign-in (takes in UX3, UX5) | B1b Redesign | D1 | Done | 2026-12-11 | 9096bf1 |
| UX3 | Stop the endless logo bob on the sign-in screen (done inside D2) | B1b Redesign | D2 | Done | 2026-12-11 | 9096bf1 |
| UX5 | A page title per screen; hover effects only with a mouse (done inside D2) | B1b Redesign | D2 | Done | 2026-12-11 | 9096bf1 |
| D3 | Food Map and Logbook: visa-page cards, status stamps, compact controls, map style | B1b Redesign | D2 | Done | 2026-12-12 | 9c4d24c |
| D4 | Wishlist, Trips and Souvenirs in the passport style | B1b Redesign | D2 | Done | 2026-12-12 | 5a677c9 |
| D5 | Travellers, Departures board, Passports, Edit passport (takes in UX4) | B1b Redesign | D2 | Not started | | |
| UX4 | Phone-width fixes: Trips tabs, feed rows (done inside D5) | B1b Redesign | D5 | Not started | | |
| D6 | Polish: motion, dark mode, 320 px and desktop on every screen | B1b Redesign | D3, D4, D5 | Not started | | |
| F11 | Undone things leave the feed (+ the beta's rules design) | B2 Feed and rules | F09, D6 | Not started | | |
| F12 | Best stamps: your top 3, edited slot by slot | B3 Stamps | F11 | Not started | | |
| F13 | Stamp designer (placeholders first) | B3 Stamps | F11 | Not started | | |
| F14 | Give stamps: 5 special, unlimited basic | B3 Stamps | F12, F13 | Not started | | |
| R01 | Restaurant snapshot script | B4 Map data | F03 | Not started | | |
| R02 | "Discover" layer on the food map | B4 Map data | R01 | Not started | | |
| R03 | Add a place from a discovered pin | B4 Map data | R02 | Not started | | |
| R04 | Name search uses the snapshot first (extends F06) | B4 Map data | R01, F06 | Not started | | |
| F15 | One shared map: merge duplicate places | B4 Map data | R01, F11 | Not started | | |
| R05 | Document the data refresh | B4 Map data | R01 | Not started | | |
| F16 | Beta close-out: Q14, Q19, push, tag `v0.2.0-beta` | B5 Close-out | all above | Not started | | |

R01–R05's steps are in section 3.2.

---

## 3. Beta tasks

### 3.1 F tasks

#### F03 · Brief and word list
**Steps:** write `docs/BRIEF.md`: the one-paragraph "what My Town is" (above), who it's for, the four things you do (stamp, wish, plan trips, see friends), and a word list mapping today's words to the travel words (for example place → **spot**, visit → **stay** or **stop**, Achievements → **Trips** if (a) holds, unlocked → **complete**, activity feed → **Departures board**, player → **traveller**). Dan approves or changes the words.
**Done when**
- [x] `docs/BRIEF.md` exists and Dan has approved the brief and the word list

#### F04 · Tapping a place in the list shows it on the map
**Steps:** in List view, tapping a place with a pin switches to Map view, flies to its pin (zoom 16) and opens its popup; the popup's "Open" still shows the details. A place with no pin opens its details as now. On wide screens, consider list and map side by side (decide in the task; ask Dan if it grows).
**Done when**
- [x] Test: tap a card in List view → the map is showing, centred on that pin, with its popup open
- [x] A place with no pin still opens its details

#### F05 · Change a place's status, or fix its details, in one tap
**Steps:** the place popup and details get status buttons (Been there / Want to try / Regular spot / Never again) that save at once, and a clear "✏️ Fix details" that opens the place editor (name, address, pin, category). Uses `savePlace` (Q17) and `busy` (B04).
**Done when**
- [x] Test: change the status from the popup; it saves and the pin and filters update
- [x] "Fix details" opens the editor with the place filled in

#### F06 · Find the address from a place's name
**Steps:** in the place form, typing a name and tapping **🔎 Find address** searches for that name near the map's current area (Nominatim with a `viewbox` around the map, `bounded=1`), shows up to 5 matches with their addresses, and picking one fills the address and the pin. R04 later makes it check the restaurant snapshot first.
**Done when**
- [x] Test (network stubbed): a name search lists matches; picking one fills address and pin
- [x] Only one search per tap (Nominatim's limit is one request per second)

#### F07 · Wishlist tab
**Steps:** a ✈️ Wishlist tab (menu entry) listing your Want to try places, newest first, with where each came from (yours, or copied from a friend via P02's Want to try). Each row: show on map (F04), mark Been there (F05), remove.
**Done when**
- [x] Test: a Want to try place shows on the Wishlist; marking it Been there moves it off
- [x] A place copied from a friend shows there with the friend's name

#### F08 · Remove the leaderboard
**Steps:** the Players page keeps the feed and **Find a player**; the leaderboard box and its loading go. The player search keeps working without it (it may need its own list of players).
**Done when**
- [x] Test: Players shows the feed and the player search, no leaderboard; finding a player still opens their page

#### F09 · Travel words everywhere
**Steps:** apply F03's word list to every screen, toast and feed post. Remove levels, points, "unlocked" and other RPG words (about 80 places in `js/` today: `points` ×38, `unlocked` ×30, `level` ×7, `quest` ×7). Points stop showing; whether stored points are dropped follows question (a). Old feed posts keep their saved text. Tests that read on-screen words are updated in the same task.
**Done when**
- [x] A search of `js/` and `index.html` finds none of the retired words on screen (test; done as a scan of every page's visible text, which catches more than a code search)
- [x] Full suite passes with the new words

#### F10 · Airplane loading screens
**Steps:** mock up 2–3 options first (for example a plane crossing a dotted route, or a departures board flipping). Then replace Q18's grey placeholder cards with the chosen design, keeping Q18's rules: it shows only while loading, and an error still replaces it. Respect "reduce motion".
**Done when**
- [x] Dan picked an option (A, a plane on a dotted route)
- [x] Test: a slow page shows the airplane loader, then the content; an error still shows the error card

#### F11 · Undone things leave the feed (+ the beta's rules design)
**Steps:**
1. Feed posts get a reference to what they're about (`ref`: place, visit or trip ID). Deleting a visit or place, un-marking a trip, or Undo removes or brings back its post.
2. Rules: the owner may delete their own posts, and `ref` is allowed. **In the same rules change, add everything B3 and F15 need** (Best stamps on the profile, stamps, stamp designs, shared place IDs), so Dan publishes once.
3. Update `rule_violations(db)` to match.
**Done when**
- [ ] Test: delete a visit → its post is gone; Undo → it's back
- [ ] `rule_violations` mirrors the new rules; Dan has published them (**Needs Dan**)

#### F12 · Best stamps: your top 3
**Steps:** three slots on your passport page (My Profile → your public page). Each slot is edited directly: tap it, pick one of your places (search box), or clear it. Shown at the top of your page as three big cards; friends see them too. A deleted place leaves its slot empty.
**Done when**
- [ ] Test: set slot 2, reload, it's still there; a friend's view shows it; deleting the place empties the slot

#### F13 · Stamp designer (placeholders first)
**Steps:** a stamp designer built from the achievements' badge designer: shape (round, oval, rectangle, postage edge), ink color, an emoji or initials in the middle, text around the edge, a date line. Start with placeholder art; detailed stamps come later. Each player has **a few** stamp designs: a **basic** stamp and up to a few **special** stamps. Mock up first.
**Done when**
- [ ] Dan picked a direction from the mockup
- [ ] Test: design a stamp, save, reload; it draws the same

#### F14 · Give stamps
**Steps:** on your own places only: give a **basic** stamp (unlimited) or one of your **special** stamps (5 places in total can hold a special stamp), with an optional short note and the date. Stamps show on the card, popup, pin and your passport page; giving one posts to the feed. Best stamps (F12) sit above them.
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

#### UX1–UX5 · Interface fixes (from the 2026-12-11 design walkthrough)
Found by `viewport-audit` and a `better-interface` review of sign-in → Food. Reports: `Desktop\viewport-audit\AUSTIN WEBSITE-2026-12-11\report.md` and the review in the 2026-12-11 chat. Restyling stays out of scope; these are fixes, not a new look.

**UX1 · Login errors say how to recover.** Rewrite `AUTH_ERRORS` and the fallback in `js/ui.js` (67–83) and the demo error in `js/store.js:108` so each names the next step, in F03's words: for example "Email or password is wrong. Check both, or use Forgot password.", "Enter an email like name@example.com.", "No account with that email here. Check it, or sign up.", and a fallback with no "Something went wrong" or "Please".
- [x] Test: each `friendlyAuthError` case returns a message that names a next step (update the B13 test)

**UX2 · Screen readers hear login errors; the Food search has a label.** Keep `#auth-error` (`index.html:37`) in the page with `role="alert"` and change only its text (no `hidden` toggle, `js/app.js:56`). Add `aria-label="Search destinations"` (Dan, word list) to `#f-q` (`js/food.js:76`).
- [x] Test: a failed login puts the message in a `role="alert"` element; `#f-q` has an accessible name

**UX3 · Stop the endless logo bob.** `.auth-logo` (`css/styles.css:121`) animates forever with no pause (WCAG 2.2.2). Remove the animation, or run it once.
- [x] Test: `.auth-logo` has no infinite animation

**UX4 · Phone-width fixes.** At 320px: the Achievements tab row (`.seg`, `css/styles.css:107`) is 2px too wide and scrolls the page sideways; Players feed rows squeeze the sentence to a word per line (move the time under the text on phones). Title truncation ("FOOD MAP &…", `.page-title`, `:141`) is fixed by F09's shorter titles; check it after.
- [ ] Test: no screen scrolls sideways at 320px (an overflow check per route)
- [ ] Feed rows read on one or two lines at 390px (screenshot check)

**UX5 · A page title per screen; hover only with a mouse.** `route()` (`js/app.js:173`) sets `document.title` to "<screen> · My Town". Wrap the `:hover` rules (`css/styles.css` 71, 171, 232, 250, 293, 371, 406, 485) in `@media (hover: hover)` so a tapped button doesn't stay lifted on phones.
- [x] Test: each route sets its own `document.title`

#### W1, D1–D6 · Stamped passport redesign (Dan, 2026-12-11)
Source: `docs/DESIGN_REVIEW.md` (why it feels generic, the wording table, the plan) and the chosen mockup, direction A in `docs/design/style_directions.html`. Features don't change; only words and looks. Every task keeps the full suite green, ends with phone (390 px), 320 px and desktop (1280 px) screenshots reviewed by Claude, and moves tests that check old classes or words rather than deleting them.

**W1 · Wording sweep.** Inventory every visible string in `index.html` and `js/*.js` (buttons, labels, placeholders, toasts, confirms, empty states, feed posts, seed data, `aria-label`s) into a table, check each against `docs/BRIEF.md`, and fix what doesn't fit, starting with the `DESIGN_REVIEW.md` table: no "multiplayer"/README text on the sign-in screen, "spot" → destination (and an old-post rewrite for "logged a new spot" in `postText`), no "Right-click" on phones, real plurals instead of "visit(s)", food-and-travel starter trips and trip categories (ask Dan to approve the new list), dates written "Dec 11, 2026" everywhere, "Something broke…" and "Please try again" replaced with next steps, no raw email on Edit passport. New words go into the word list first, with Dan's OK.
- [x] The inventory is saved in `docs/design/WORDS.md`, each row marked kept or changed
- [x] Test: no visible text on any screen contains a retired word (multiplayer, spot, quest, XP, level, points, unlocked, "visit(s)", Please, Something went wrong/broke)
- [x] Dan approved the new starter trips and trip categories

**D1 · Design system.** Replace the two stacked themes in `css/styles.css` with one set of tokens for direction A: paper `#f2ead8` with fine security lines, page `#fbf6ea`, ink `#1d2b4f`, ink-2 `#4a5677`, stamp red `#c8432f`, stamp green `#2f6d4f`, gold foil `#e8c872`; fonts Fraunces (display, names, notes), IBM Plex Sans (body, inputs) and IBM Plex Mono (labels, dates, numbers), and nothing else (Baloo 2, Nunito, Oswald, Space Mono go). Dark mode: navy passport cover `#14203d`, pages `#1b2a4c`, ink `#efe6cf`, gold foil. One stamp component (`.stamp` with a variant per status: Been there green round, Want to try red dashed box, Common destination navy double oval, No return ticket red "VOID") and one line-icon set (inline SVG, `currentColor`, 1.75 px stroke) for map, wishlist, trips, board, passport, search, filter, add, edit, close, back, menu. Keep a demo page `docs/design/system.html` that shows every token, type style, stamp and icon.
- [x] Old candy tokens and the four old font families are gone from `css/styles.css` and `index.html`
- [x] Test: every status renders its stamp variant; body text contrast is at least 4.5:1 in light and dark
- [x] `docs/design/system.html` shows every token, stamp and icon

**D2 · App shell (takes in UX3, UX5).** Navy cover top bar with a gold-foil seal and a small-caps page title; a bottom tab bar on phones under 768 px (Map, Wishlist, Trips, Board, Passport; the Trips due badge moves onto it) while desktop keeps the sidebar with no ✕ showing; page headers use the drawn icons, not emoji; the Passport tab opens your own passport (Edit button on it), and `#/me` stays for editing; the sign-in screen becomes a passport cover (seal, small-caps title, gold rule) with the form as its first page. UX3's logo bob goes, and UX5's page titles and hover-only-with-a-mouse land here (tick their checks too).
- [x] Test: below 768 px a tab bar with 5 links is visible and the ☰ menu is gone; at 1280 px the sidebar shows and the tab bar is hidden
- [x] Test: the Passport tab opens your own passport, which has an Edit button
- [x] UX3 and UX5 checks pass and both rows are marked Done with D2's commit

**D3 · Food Map and Logbook.** Logbook cards become visa pages (name in Fraunces, mono meta, notes in italic serif, a rubber-ink stamp for the status, the last visit as a dashed entry line); the controls shrink to one row on phones (Map/Logbook, search, Filters) with Add as a round stamp-red button and the stats as one ruled strip; map tiles get a warm paper tint and pins become small stamp-coloured markers that keep the place's emoji; the place popup and details use the same visa-page style.
- [x] The map starts above 220 px from the top on a 390 px phone (it's about 310 px now)
- [x] Test: each Logbook card shows its status as a `.stamp`; existing F04–F06 tests still pass

**D4 · Wishlist, Trips and Souvenirs.** Wishlist rows as visa pages with a Want to try stamp and "From Maya"; trips as itinerary pages (legs as a dotted route, Landing time as a mono date, Trip complete as a stamp); Souvenir patches keep their shapes with ink-and-paper colours.
- [x] Screenshots of all three screens at 390 and 1280 px reviewed; no sideways scroll at 320 px

**D5 · Travellers, Departures board, Passports, Edit passport (takes in UX4).** The Departures board as a printed departures list (mono times, traveller, what they did); Find a traveller as a passenger list; a traveller's Passport as the photo page (avatar, name in Fraunces, joined date in mono) followed by their stamp pages; Edit passport as a form page. UX4's 320 px fixes (Trips tabs, feed rows) land here (tick its checks too).
- [ ] UX4 checks pass and its row is marked Done with D5's commit

**D6 · Polish.** One pass over every screen: motion (stamps press in once, with reduce motion respected), dark mode on every screen, 320 / 390 / 1280 px screenshots, focus rings visible on the new styles, no console errors.
- [ ] Test: no screen scrolls sideways at 320 px, light and dark
- [ ] Screenshot set of every screen sent to Dan; Dan checked it on his phone after the push

### 3.2 Restaurant data (R01–R05, from the alpha plan)

**Goal:** show real restaurants, cafés, food trucks and bars on the food map, so any traveller can add a destination in two taps instead of typing it in. **Cities (Dan, F03):** Austin; Atlanta and surrounding towns; Virginia Beach; Canberra and surrounding towns (Queanbeyan and the like). Adding a city must be repeatable.

**Source decision:** use OpenStreetMap data from the Overpass API, but **fetch it once with a script and save it as a file in the repo**. The app must **not** query Overpass live from each visitor's browser: the OpenStreetMap wiki says the public Overpass server is "for use by the OSM community only", that use in websites and apps is strongly discouraged, and that its response times are too long for direct user interaction (checked 2026-12-11). A saved snapshot also loads faster and works offline. The data is © OpenStreetMap contributors (ODbL), so the map must show that attribution.

#### R01 · Restaurant snapshot script
**Steps**
1. Write `data/cities.json`: a list of cities, each with an `id` (for example `austin`), a display name and a bounding box. Start with Austin, Atlanta (with surrounding towns), Virginia Beach and Canberra (with Queanbeyan and nearby towns).
2. Write `tools/fetch-restaurants.mjs` (Node 18+, run by hand, not by the site). `node tools/fetch-restaurants.mjs <city-id>` fetches or refreshes one city; with no argument it lists the cities. It sends **one** Overpass query per city (waiting between cities if several are given) for nodes and ways with `amenity` = restaurant, cafe, fast_food, bar, pub, ice_cream or food_court. Use `out center tags;` so ways get a point.
3. Keep only what the app needs, with short keys: `id` (for example `n123` or `w456`), `n` name, `la`/`lo` (5 decimals), `a` amenity, `c` cuisine, `ad` address built from `addr:housenumber`, `addr:street` and `addr:city`, `w` website, `p` phone. Drop entries with no name.
4. Write each city as grid tiles (`data/restaurants/<city-id>/<lat>_<lng>.json`, about 0.05° per tile), each `{ "fetched": "<date>", "source": "OpenStreetMap contributors, ODbL", "places": [...] }`, plus `data/restaurants/index.json` listing every city's tiles and fetch date. Refreshing a city replaces only its own folder. Print the count and size per city.
**Done when**
- [ ] The script runs for all four cities and the files are committed; count and size per city are in the log
- [ ] Spot check: 5 known Austin spots (for example Franklin Barbecue, Ramen Tatsu-Ya) and 2 known spots in each other city are in the files with sensible coordinates
- [ ] Adding a city is one entry in `data/cities.json` plus one command (checked by adding and removing a test city)

#### R02 · "Discover" layer on the food map
**Steps**
1. Add a "🍽️ Discover" toggle to the food map toolbar. It's off by default, and its state is remembered.
2. When it's turned on, load only the tiles in view with `fetch("data/restaurants/…")` (lazy, never on page load; the index tells which tiles exist) and keep them in memory. Outside every city, show "No restaurant data here yet".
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
**Steps:** add a "Restaurant data" section to `README.md`: what the files are, the source and license, how to refresh a city (`node tools/fetch-restaurants.mjs <city-id>`, at most once a month), and how to **add a city** (an entry in `data/cities.json`, finding its bounding box, then one command).
**Done when**
- [ ] README section written; Dan has read it

---

## 4. Left over from the alpha

**Needs Dan (phone checks; F16 closes them):**

- **Q14 · Forgot password.** Add a "Forgot password?" link on the login form that calls `sendPasswordResetEmail`. In demo mode it shows a note that this is online-only. Needs Dan to check that the email arrives.
  - **Dan's check (after the code is pushed):** 1) On https://radarping.github.io/taste-quest/ on your phone, log out if needed. 2) On the Log in tab, type your own account's email and tap **Forgot password?**. You should see "📧 If there's an account for …, a reset link is on its way." 3) Within a few minutes an email from Firebase (noreply@taste-quest-744cb.firebaseapp.com) should arrive. Check spam too. 4) Open its link, set a new password, then log in with it on the site. 5) Optional, in the Firebase console → Authentication → Templates → Password reset: you can change the sender name and wording. If no email arrives after 10 minutes, tell me what the site showed.
- **Q19 · Firestore offline cache.** Use `initializeFirestore` with `persistentLocalCache()`, so the app opens instantly and works with no signal. Dan checks online.
  - [x] Firestore opens with `persistentLocalCache` (shared by tabs), falling back to the plain cache if the browser refuses (test with stand-ins; the real 10.12.2 library checked to have every function and to start with the cache, with no warnings)
  - [x] Saves don't hang with no signal: each online save waits up to 4 s, then carries on (kept on the device, syncs later) with "📶 Saved on this device…"; a later failure shows a warning toast (tests). New ids are made on the device (no `addDoc`)
  - [ ] **Dan's check (after the push):** 1) On your phone, open the live site once with signal, and visit Food, Achievements and Players. 2) Turn on Airplane mode. 3) Close the tab and open the site again: your places and achievements should show. 4) Log a visit: after a few seconds you see "📶 Saved on this device…" and the visit shows. 5) Turn Airplane mode off and wait a moment: on a computer (or a friend's phone), the visit is there. Tell Claude → Q19 `Done`. (The map tiles and other players' new posts need signal.)

**Deferred until after the beta:**

- **Q20 · Installable app.** Add `manifest.json` (name, icons, theme color) and a small service worker that caches the app's own files (not Firebase or map tiles). Check with Chrome's install prompt or Lighthouse.
- **Q21 · Export / import my data.** "Download my data" on My Profile writes a JSON file of your profile, places and achievements. "Import" reads that file into the current account, skipping duplicates. This also moves demo data into Firebase.

---

## 5. Work log

Newest at the top. One row per finished (or blocked) task, push or decision. Alpha rows are in `docs/archive/TASKS_ALPHA.md`.

| Date | Task | Commit | What changed | How it was verified |
| --- | --- | --- | --- | --- |
| 2026-12-12 | D4 | 5a677c9 | Dan's picks: Wishlist rows as visa pages (Want to try stamp, From/Added by you, Been there presses a green stamp first, save starts at once, no animation with reduced motion); trip cards as itinerary pages (legs as a dotted route, tracked trips as dots or a dotted bar, "LANDS DEC 9, 2026 · LATE" in red, TRIP COMPLETE stamp, delete named "Delete trip", fixing the W1 §6 note); summary as a boarding-pass strip; stitched edge on every patch shape; starter trips, new-trip default and patch designer on the ink palette (saved colours kept); phone Trips controls like the Food Map (one tab row, Filters icon, round New trip button). | 6 new D4 tests failed on the old code and pass; 3 assertions moved (SMOKE and F09 summary text, B05 late line). Full suite 161 passed, 0 failed. Claude re-ran the screenshots (Wishlist, mid-stamp, Trips tabs, Filters, patch designer, all 6 shapes, Souvenirs) at 320/390/1280 px light and dark: no sideways scroll, no console errors. Not checked on Dan's phone (not pushed). |
| 2026-12-12 | Push (Dan asked) | 260934e | Pushed `fc9c764..260934e` to `main`: W1, D1, D2 (+UX3, UX5), D3 and their records. No rules changes. | curl on the live site: `app.js` has `menu-collapse` (live after ~30 s), `index.html` has the seal and "Food & Drink", `food.js` has the stamp and icon code, `icons.js` returns 200. Not yet checked on Dan's phone. |
| 2026-12-12 | D3 | 9c4d24c | Dan's picks: round stamp-red Add button on phones (desktop keeps the toolbar button), one phone controls row (Map/Logbook icon toggle, search, Filters icon with count), pins as 28 px round stamps in each place's own colour, warm tile tint (dimmed in dark), stats as one ruled mono strip. Logbook cards, map popup, details window and a friend's place view are visa pages (Fraunces names, mono meta, stamps, italic notes, dashed visit lines); the map starts under 220 px and fills to the tab bar (fixes the D2 §6 note); drawn icons replace emoji on buttons. | 5 new D3 tests failed on the old code and pass; 6 assertions moved off emoji button text (Q08 ×3, F09, W1 ×2). Full suite 155 passed, 0 failed. Claude reviewed map, popup, Logbook, details, Filters, add form and a friend's place at 320/390/1280 px, light and dark (re-shot the popup after the worker's hint fix): no sideways scroll, no console errors. Map tiles blank offline in the harness; tint checked via computed filter. Not checked on Dan's phone (not pushed). |
| 2026-12-11 | D2 (+UX3, UX5) | 9096bf1 | Passport-style app shell: phone tab bar under 768 px (5 drawn-icon tabs, due badge on Trips; no ☰, no top-bar avatar; Log out + badge at the foot of your own passport), desktop sidebar always shown with an in-sidebar collapse-to-rail button, navy top bar with gold seal and small-caps plain titles, sign-in as a passport cover ("Passport · Food & Drink", Dan's D2 pick, WORDS.md updated); UX3 logo bob removed; UX5 `document.title` per screen and every `:hover` inside `@media (hover: hover)`. Review fixes: rail labels hidden visually only (were `display:none`, so links had no accessible name) plus `title` tooltips; kicker wording. | 8 new tests (D2 ×5, UX3, UX5 ×2) failed on the old code and pass; rail-name check added in review; 5 title assertions moved to plain titles. Full suite 150 passed, 0 failed. Claude reviewed screenshots of 8 screens at 320/390/1280 px, light and dark: no sideways scroll, nothing behind the tab bar. Not checked on Dan's phone (not pushed). |
| 2026-12-11 | D1 → Done | 11476d1 | Dan picked: real-ink stamps, Lucide icons copied into the site, Google Fonts, navy main buttons (red for Add and delete), an ink palette for pin and avatar colours. `css/styles.css`: one token set (paper, page, ink, stamp red/green, gold; navy-cover dark mode), the F02 override layer merged away, smaller radii, gold focus ring; separate darker ink reds/greens for text so everything clears 4.5:1. Fonts: Fraunces, IBM Plex Sans, IBM Plex Mono only. `.stamp` per status via `stampHTML()` replaces the status chips (unknown status shows nothing). `js/icons.js`: 18 Lucide 0.468.0 icons (ISC notice), not on screens yet. Pickers use 8 named ink colours; new accounts get one too. `docs/design/system.html` shows it all, light and dark. `.seg` wraps at 320 px (part of UX4). | Built by a savvy-flow Careful worker; I reviewed screenshots of every screen at 390 and 1280 px, light and dark, plus the system page, and darkened the red fill to #b83c29 (cream text 5.2:1, was 4.53) and moved new-account colours to the ink palette. 5 new D1 tests (stamps per status, only three fonts, contrast in light and dark, no sideways scroll at 320 px in both, named swatches): all failed on the old code. Full suite 142 passed, 0 failed (my run). |
| 2026-12-11 | W1 → Done | 9fcfd02 | `docs/design/WORDS.md`: 331 visible strings, 38 changed. Dan approved the starter trips (Taco Trail, Hot Route, Early Departure, Neighbourhood Hop, Home Port) and categories (Food, Drinks & coffee, Explore, With friends, Cook at home, Other); old categories stay on saved trips and in the filter and editor. Demo note without Firebase/README/multiplayer; "spot" → destination (old "logged a new spot" posts reworded); a mouse-only right-click hint; real visit plurals ("No visits yet"); month-name dates everywhere (`fmtStamp`); no "unrated", "Please" or "Something broke"; no raw email on Edit passport; demo trips Taco Trail and Hot Route; default name Traveller. | Built by a savvy-flow Careful worker; I reviewed the diff and fixed two things (mouse hint says Click; Leo's demo trip renamed). 6 new W1 tests (no retired word on any screen, plurals, old category kept, old-post rewrite, and more): all failed on the old code. Full suite 137 passed, 0 failed (my run). Screenshots of every screen at 390 and 1280 px: no sideways scroll, no console errors. |
| 2026-12-11 | Redesign planned (Dan's decisions) | — | Full design and wording review (`docs/DESIGN_REVIEW.md`, screenshots of every screen at 390 and 1280 px) and three style mockups (`docs/design/style_directions.html`). **Dan picked A · Stamped passport** and said yes to the tab bar, own-passport tab, drawn icons, navy dark mode and words first. New tasks W1, D1–D6 go before F11; UX3, UX5 fold into D2 and UX4 into D5. | Decisions recorded in §2 (e). No code changed. |
| 2026-12-11 | Push (Dan asked) | fc9c764 | `git push origin update-2026-12:main` (7b87da9..fc9c764): UX1 and UX2 go live. No rules change. | curl on the live site after ~30 s: `js/app.js` has `clearAuthMsgs`, `js/ui.js` has the new wrong-password message, `index.html` has `#auth-error` with `role="alert"`. Not checked on Dan's phone. |
| 2026-12-11 | UX2 → Done | 9d6c209 | Dan picked: the blue reset note gets the same fix; the search label says "Search destinations" (word list). `index.html`: `#auth-error` (`role=alert`) and `#auth-info` (`role=status`) lose `hidden` and stay in the page. `js/app.js`: a `clearAuthMsgs()` helper; messages show and clear by text only, cleared before each attempt so a repeat is announced again. `css/styles.css`: empty boxes get zero margin and padding (not `display:none`, which would drop them from the accessibility tree), so the sign-in screen looks the same. `js/food.js`: `#f-q` gets `aria-label`. | Built by a savvy-flow Light worker; I reviewed the diff and swapped its `display:none` for zero-size boxes. New UX2 test (boxes in the page with their roles, empty ones take 0 px, a failed login fills the alert, the search box is named): failed on the old code. Q14 test selectors moved from `:not([hidden])` to `:not(:empty)`. Full suite 131 passed, 0 failed (my run). Not tested with a real screen reader. |
| 2026-12-11 | UX1 → Done | 68e1061 | Dan picked: keep the short code in the unknown-error line, no links in messages, online wrong email/password stay one message. `js/ui.js` `AUTH_ERRORS` and fallback rewritten so each names a next step ("Email or password is wrong. Check both, or use Forgot password.", "Enter an email like name@example.com.", fallback "That didn't work (code). Try again in a minute."). `js/store.js` demo messages: "No account with that email here. Check it, or sign up.", "Wrong password. Check it and try again.", "…Log in instead." | Built by a savvy-flow Light worker, diff reviewed by me. B13 test (now "B13 UX1…") expects the new messages and checks none says "Please" or "Something went wrong": failed on the old code, passes now. Full suite 130 passed, 0 failed (my run). Not on Dan's phone (not pushed). |
| 2026-12-11 | Push (Dan asked) | 7b87da9 | `git push origin update-2026-12:main` (82f334f..7b87da9): F03–F10 go live. No rules change needed (the only `firestore.rules` change, Q15, was already published). | curl on the live site after ~40 s: `js/app.js` has `loader-plane` (1), `js/wishlist.js` returns 200, `index.html` has the Wishlist tab. Not checked on Dan's phone. |
| 2026-12-11 | F06 → Done | 50bdf55 | `js/food.js`: **🔎 Find address** beside Name searches Nominatim for the name **inside the small map's area** (`viewbox` + `bounded=1`, `jsonv2` with `addressdetails`); up to 5 matches show name and a short address; picking one fills **name (official), address and pin** (Dan). The Address field's 🔎 Find now **prefers** that area without being limited to it (Dan). One search per tap: the button is disabled with "Searching…" and for 1 s after; the same search again reuses its results; a failed search isn't cached. No match: "Nothing called … in this map area. Zoom the small map out, or tap it to drop the pin." Can't search (offline, server error): "Couldn't reach the address search…". A new destination's small map starts **where the Food map is (or was last) looking** (`tq-food-view`), else around your pins, not Austin (Dan). The Name label no longer wraps the button. `css/styles.css`: `.geo-pick`. | Planned with Dan in a one-round `grilling`. 5 new F06 tests with Nominatim stubbed (area-limited search, matches, fill and saved pin, focus on the first match and back to Name; double tap and repeat send one request; Canberra view searches around Canberra, no-match message; server error says so and can retry; address search prefers but doesn't limit): all fail on the old code. Phone-width screenshot (390 px): no sideways scroll. Interface review (resumed after Dan restarted the session): fixed the Name label wrapping the button, the misleading no-match message when offline, focus lost after searching and picking (WCAG 2.4.3), and "place" → "destination" in the new toast. Full suite 115 passed, 0 failed. Not verified: real Nominatim results, and on Dan's phone (needs a push). |
| 2026-12-11 | F07 → Done | b7cbbe0 | New `js/wishlist.js`: a **✈️ Wishlist** menu tab under the Food Map lists Want to try destinations newest first, with a short address and where each came from: **"From Maya"** linking to her Passport, or **"Added by you"** (old copies too) (Dan). Rows: **🗺️ Show on map** (opens the Food map at it with its popup, clearing filters that hide it; pinless rows say "No map pin yet"), **✅ Been there** (one tap, Undo for 6 s, no feed post) and **🗑️ Remove** (asks first; deletes it with its private copy and photos). Empty state points to the Food Map. `js/placeview.js`: a friend's copy saves `fromUid` and `fromName` (no rules change). `js/private.js`: shared `deletePlace`, now also used by the details view's Delete. Focus moves to the next row after Been there or Remove (WCAG 2.4.3). | Planned with Dan in a one-round grill; built by a savvy-flow Medium worker, reviewed by me (diff read; fixed "destination(s)" to singular/plural). 7 new F07 tests (newest first, Been there + Undo, From link and fallback name, Remove cancel/delete with photos, Show on map past a filter, empty state, focus, 320 px no sideways scroll): all fail on the old code. The F05 details-view focus test was flaky at HEAD (1 in 3); it now waits for the view's own first focus. Phone-width screenshots (390 px): no sideways scroll, no console errors. Full suite 122 passed, 0 failed. Not verified: on Dan's phone (needs a push). |
| 2026-12-11 | F08 → Done | e27be1f | `js/players.js`: the 🏅 Leaderboard (ranks, medals, points, places/visits/unlocked counts) is gone; the box is now **🧳 Find a traveller** (placeholder "Find a traveller by name…", "No traveller by that name."): avatar and name only, **you first, then A–Z** (Dan). `statsFor` is removed, so the page **no longer reads everyone's places and achievements**; the list is drawn from the profiles, and 🔄 Refresh reloads profiles and the feed (Dan). Rest of the page (title Players, 🏆 Unlocks filter) waits for F09. `css/styles.css`: dropped the rank and counts rules; a 30-character name with no spaces no longer widens the page to 466 px on a 320 px phone (an old bug the new 320 px test caught). | Planned with Dan in a one-round grill; built by a savvy-flow Medium worker, reviewed by me. 3 new F08 tests (no leaderboard words, you first then A–Z ignoring case, search and Enter/click open the page; zero places/achievements reads on load and Refresh; 320 px no sideways scroll): all fail on the old code. Old tests moved from `#board` to `#travellers`; Q16 now checks the page never reads stats. Fixed a race in the new test (it went back to Players before the traveller page drew, so the router skipped the redraw; it failed only in the full run). Phone-width screenshots (390 px): no sideways scroll, no console errors. Full suite 125 passed, 0 failed. Not verified: on Dan's phone (needs a push). |
| 2026-12-11 | F09 → Done | 01b8d13 | Visible text only, across `index.html`, `js/app.js`, `achievements.js`, `fx.js`, `players.js`, `food.js`, `placeview.js`, `ui.js`, `store.js` (demo seed text) and `css/styles.css`. Menu and titles: 🗺️ Food Map, ✈️ Wishlist, 🧳 Trips, 👥 Travellers, 🛂 My Passport / "Maya's Passport", ✏️ Edit passport. Trips header "✈️ 3 of 8 trips complete" ("No trips planned yet" when empty) with the bar showing that share; **no levels or points on screen**: Points field, Most points sort, pts chips and "+N pts" gone; stored points kept (an edit keeps the saved number, clamped 0–1000 by the rules; new trips save 0) (Dan). Celebration "✈️ Trip complete", animation "🚀 Takeoff"; new posts "completed the trip “X” ✈️"; **old posts are reworded when shown** (`postText` in players.js; saved text unchanged) (Dan). Departures board, ✈️ Trips / 🧳 Planned filters, Souvenirs (patches), legs, Landing time, 🛬 Landing soon, destination(s), 📒 Logbook, 🏠 Common destination, 🚫 No return ticket, Price, Boarding…, "Get your passport" on Sign up. Stored keys, routes, rules unchanged. On phones under 375 px the food stat labels shrink slightly so "DESTINATIONS" fits (Q07). | Planned with Dan in a one-round grill; built by a savvy-flow Careful worker, reviewed by me (diff read; I chose the narrow-phone label size and fixed "0 of 0 trips complete"). 2 new F09 tests: a scan of every page and main popup's visible text for level(s), points, pts, xp, quest, unlocked, achievement(s), leaderboard, player(s) (finds 322 on the old code), and old-post rewording plus kept points; both fail on the old code. Tests that read the old words were updated to the new ones; B07 now checks stored points are kept and clamped. Phone-width screenshots (390 px, Trips, Maya's Passport, Food Map): no sideways scroll, no console errors; a long name in the title is cut with "…". Full suite 127 passed, 0 failed (run twice). Not verified: on Dan's phone (needs a push). |
| 2026-12-11 | F10 → Done | 4d74166 | Three mockups shown to Dan (A plane on a dotted route, B departures board, C boarding-pass cards); **Dan picked A**. `js/app.js` `route()`: Q18's three grey cards become one centred loader: an SVG dotted arc between two stamp-red pins with a ✈️ flying it (CSS `offset-path`, 2.2 s, nose along the route via `offset-rotate: auto 45deg`) and a visible "Boarding…" caption, inside the same `.skeleton[role=status]` root, so it still fades in after 150 ms, is removed when the page draws and an error replaces it. Reduce motion: the plane rests at the top of the arc. No motion-path support: it sits still above the arc. `css/styles.css`: `.sk-card`/`.sk-line` styles removed. | Built by a savvy-flow Medium worker, reviewed by me (diff read; screenshot of a slow Trips page at 390 px: plane on the arc, no console errors). Q18's first test now checks the new loader. 3 new F10 tests (slow page shows the loader then content, error card with no loader; reduce motion stops the plane; 320 px no sideways scroll): all fail on the old code. Full suite 130 passed, 0 failed. Not verified: the no-motion-path fallback (Chromium supports motion paths), and on Dan's phone (needs a push). |
| 2026-12-11 | F05 → Done | fe4d4f2 | `js/food.js`: the map popup and the details view show the four statuses as one-tap buttons (`statusPick`, `aria-pressed`, a ✓ as well as the color). `setStatus` saves at once through `savePlace`, toasts "Marked …" with **Undo** (Dan), posts nothing to the feed (Dan: F11's job), and runs `checkTracked`. The popup reopens on the same place with focus on the new status; the details view updates in place (and `p.status`), so a half-typed visit is kept. A status filter hides the place after a tap; Undo brings it back (Dan). "✏️ Fix details" added to the popup; the details view's "✏️ Edit" renamed (Dan). The popup pans 64 px clear of the map's top buttons. `css/styles.css`: `.status-pick`. Labels still come from `STATUSES`, so F09 renames them. | Planned with Dan in a one-round `grilling`. 4 new F05 tests (popup tap: saved, pressed, popup open, focus, stat, Undo toast, no feed post; filter hides and Undo restores; details: stays open, half-typed visit kept, keyboard focus kept, a later visit keeps the new status; Fix details filled in from both places): all 4 fail on the old `food.js`. Phone-width screenshots (390 px) of the popup and details: found the popup under the map's top buttons, fixed with `autoPanPaddingTopLeft`. `interface-review`: Approve after fixing focus lost to the date field in the details view (WCAG 2.4.3; test fails without the fix); Undo toast timing logged in section 6 (shared `toast()`). Full suite 110 passed, 0 failed. Not verified: on Dan's phone (needs a push). |
| 2026-12-11 | F04 → Done | 210ed67 | `js/food.js`: a list card with a pin (`showOnMap`) switches to the Map, remembered like the Map button (Dan), centres its pin at zoom 16 with no animation (B01), opens its popup and moves focus to the popup's Open button. Back in List view the tapped card is scrolled to and focused (Dan). A card with no pin opens its details as before. Side by side on wide screens left out (Dan) and logged in section 6. Tests: `open_place` now goes back to the List and through the popup; B08, B18 (×2) and Q17 adjusted for the new tap. | Planned with Dan in a one-round `grilling` (design-walkthrough Phase 2). 4 new F04 tests (map shown, tiles at zoom 16, pin near the centre, popup open, mode saved; Enter puts focus on Open; no-pin card opens details; List scrolls back to the card); the 3 behaviour tests fail on the old `food.js` (the focus one with focus on `<body>`). `interface-review` (Phase 4): Approve, its one MEDIUM (focus lost after Enter, WCAG 2.4.3) fixed in this commit. Full suite 106 passed, 0 failed. Not verified: on Dan's phone (needs a push). |
| 2026-12-11 | F03 → Done | bd0c14c | `docs/BRIEF.md`: the brief (a travel passport for your own town; food and drink first, more modules later on one map), who it's for (Dan and friends in Austin, Atlanta, Virginia Beach, Canberra), the four things you do, map data, tone and the word list (place → destination, top 3 → Best stamps, Achievements → Trips with legs, Landing time and patches in Souvenirs, Regular spot → Common destination, Never again → No return ticket, feed → Departures board, profile → Passport). Answered open question (a). `TASKS.md`: F12 renamed Best stamps; R01, R02 and R05 changed to a city list with a repeatable per-city fetch, after checking the OSM wiki (public Overpass discourages website and app use). | Decided with Dan in a `grilling` session (design-walkthrough Phase 2); Dan approved the final summary ("this is good"). Docs only, no code change. Full suite 102 passed, 0 failed. |
| 2026-12-11 | **Design audit** (UX1–UX5 added) | — | Dry run of the new `design-walkthrough` skill, Phase 1. `viewport-audit` (report only; evidence and `report.md` in `Desktop\viewport-audit\AUSTIN WEBSITE-2026-12-11`) and a `better-interface` review of sign-in → Food found 8 issues; they're filed as UX1–UX5 in the Beta table and section 3.1. No code change. | Rendered checks in a demo-mode copy built by the test harness (Python Playwright): every screen swept at 320–1920px; tab order, accessible names, contrast, target and input sizes on sign-in and Food at 390 and 1280px. Not verified: dialogs, dark mode, a real screen reader. |
| 2026-12-11 | **Handoff tidy** | — | Alpha record archived to `docs/archive/TASKS_ALPHA.md`; this file trimmed to the beta; `docs/HANDOFF.md` rewritten for the next chat; `CLAUDE.md` updated. | Docs only, no code change. Checked: the archive is identical to the old `TASKS.md` (diff), and every task, open question, Needs Dan step and Found-during-work row carried over. Last full suite: 102 passed, 0 failed (Q15 fix). |
| 2026-12-11 | **Beta plan** | — | Dan's beta list (stamps with rarest stays / 5 special / unlimited basic, own places only, a few designs; no leaderboard; wishlist; list → map; quick status and fixes; feed clean-up on undo; one shared map with duplicate matching; travel words; airplane loaders; address from name; map data) written as section 2b: F03–F16 plus R01–R05, in order. P03 replaced by F12–F14; Q20 and Q21 deferred; Brainstorm scope opened for stamps and the travel theme. | Plan only; no code change. Four open questions for Dan in 2b. |
| 2026-12-11 | Q15 → Done | 2676819 | Dan published the fixed `firestore.rules`. No code change. | Dan: "Published, 🔥 works" on the live site. |
| 2026-12-11 | Q15 fix (**Needs Dan**) | 2676819 | `firestore.rules`: the reactions `exists()` path used `$(database)`; the top match is `{db}`, so it's now `$(db)`. `tests/run_tests.py`: new test "Q15 firestore.rules uses only path names that its match lines define". | Found with Dan's OK in his Chrome: tapping 🔥 on his own post on the live site logged `FirebaseError: Missing or insufficient permissions` (nothing saved); the published rules in the console matched the repo file, line 110 included. New test: fails before the fix (`line 110: $(database)`), passes after. Full suite 102 passed, 0 failed. Waits on Dan publishing the rules and tapping 🔥. |
| 2026-12-11 | Q16, Q17 → Done; Q15 reopened | — | Dan's phone checks on the live site: the live feed works, and Only me hides notes and amounts from friends. 🔥 fails online with "Couldn't save your 🔥. Try again.", so Q15 is back to In progress. Status changes only. | Dan's own checks on the live site. Q15: cause not found yet (see the note under Q15). Still Needs Dan: Q14, Q19. |
| 2026-12-10 | **Beta start:** B12, P01, P02 → Done | — | Dan chose to close the alpha checks before Q20. He ticked B12 (Firestore index created), P01 (photos on the iPhone) and P02 (friends' places, Want to try) in `docs/TEST_CHECKLIST.md`, plus Q04 (Near me) from the optional list. Status changes and ticks only; no code change. | Dan's own checks on the live site and in the Firebase console, recorded as ticks in `docs/TEST_CHECKLIST.md`. Still Needs Dan: Q14, Q15, Q16, Q17, Q19. |

---

## 6. Found during work

Problems noticed while working on something else. Don't fix them inside another task; Dan decides whether each becomes a new task.

| Date | Found while | File and line | What was seen |
| --- | --- | --- | --- |
| 2026-12-12 | D4 (worker's review) | `css/styles.css` passport trophy-case; colour pickers; Trips Filters button; `docs/design/system.html` | On a passport page, unfinished trips' patches aren't greyed (a passport style overrides the locked look; older than D4, fits D5). In dark mode the Ink navy swatch is hard to see on the navy page. The Trips/Food Filters count badge isn't announced (fixed `aria-label`). system.html doesn't show D3–D4 parts yet. Remove/Replay buttons wrap to a second line on narrow rows (readable). New screen-reader words "Cream" and "custom colour" aren't in WORDS.md yet. |
| 2026-12-12 | D3 (worker's review) | `js/food.js` popup and status buttons; Leaflet popup ✕ | Popup buttons, the status buttons and Leaflet's popup close are under 44 px tall. Also: the search placeholder is cut short at 320 px. Fits D6 polish. |
| 2026-12-11 | D2 (worker's screenshots) | `css/styles.css` (food map height) | Under 768 px the Food map's height doesn't allow for the new tab bar, so its bottom edge is reached only by scrolling. Fits D3 (map placement). |
| 2026-12-11 | W1 (worker's sweep) | `js/achievements.js` (trip 🗑️ button), colour swatches in the editors | The trip delete button has no accessible name, and the colour swatches' `aria-label`s are hex codes ("#ff4f8b"). Fits D4/D5 when those screens are restyled. |
| 2026-12-11 | UX1 (worker's search) | `js/food.js:357`, `js/food.js:463`, `js/placeview.js:87` | Three non-login toasts still say "Please try again", which BRIEF.md's tone rule rules out. Left alone because UX1 covers login errors only. |
| 2026-12-11 | F09 (worker's test run) | `js/food.js:639` (`setTimeout(() => pickMap?.invalidateSize(), 120)`) | Closing the add-destination form within about 120 ms of opening it throws a Leaflet error, because the small map is resized after it was removed. Same shape as the old player-page bug fixed in B01. The F09 test waits 200 ms there. |
| 2026-12-11 | F05 (interface review) | `js/ui.js:12` (`toast(msg, ms, action)`); callers in `js/food.js` (visit Undo 5 s, status Undo 6 s) | Toasts with an **Undo** button disappear on a timer. A keyboard or screen-reader user may not reach Undo in time (WCAG 2.2.1 Timing Adjustable): a toast that carries an action should stay until it's used or dismissed, or pause while focused or hovered. Systemic (one helper); F05 used it as the alpha's Undo toasts do. |
| 2026-12-11 | F04 (Dan's answer: not in F04) | `js/food.js` (`draw`, `drawMap`, `drawList`), `css/styles.css` | On wide screens the list and the map could sit side by side, so a tap on a card moves the map without leaving the list. F04 kept the phone flow (switch to Map, then back to the scrolled list). A layout change; Dan decides whether it becomes a task. |
| 2026-12-10 | P02 (screenshots) | `js/players.js` (`#player-map`), `css/styles.css` | On a player's page, scrolling down slides the map's +/− zoom buttons over the sticky top bar (phone and desktop). Leaflet's controls have a high `z-index`; the top bar needs a higher one, or the map box needs `isolation: isolate`. The food page map may do the same. |
| 2026-12-10 | P01 | `js/food.js` (`showPlace`: the visit form) | The place popup has no Q09 "Discard changes?" question: closing it after typing a visit, or after picking photos, loses them without asking. Q09 covered the place, achievement and profile forms, not the visit form. |
| 2026-12-10 | Q03 | `js/food.js` (`pref`/`setPref`: keys `tq-food-mode`, `-sort`, `-group`, and now `-filters`) | Food page preferences are saved per browser, not per account. If two people log in on the same device, the second sees the first one's view, sort and filters. Q03 limits the harm by dropping a category or tag the current user doesn't have, but a shared device still shares the rest. A fix would add the uid to the key. Q12 (achievement tab and sort) will face the same choice. Not changed: Q03 says to save filters "the way `mode` and `sort` already are". |
| 2026-12-10 | B16 | `js/food.js` (`CATEGORIES[p.category]` ×7, `STATUSES[p.status]` ×4), `js/players.js:125,126,142`, `js/fx.js:119` and `js/achievements.js:254` (`ANIMATIONS[...]`) | Same built-in-name problem as B16, on lookups keyed by saved data. Category is free text, so typing the category `constructor` makes the pin and card emoji show `function Object() { [native code] }`. `food.js:148` also puts `STATUSES[p.status]` into the popup without `esc()`. `ANIMATIONS["constructor"]` would make `celebrate` read `.particles` of a function. A fix is to use `own()` from `ui.js` (added in B16) at each lookup. Not fixed: outside B16's scope (profiles only). |
| 2026-12-10 | B03 | `js/achievements.js` (`toggleDone`: `doneAt: Date.now()`), `js/store.js` (`defaultProfile`: `joinedAt: Date.now()`) | These two times still come from the device clock in online mode. B03 only covered `at`, `createdAt` and `updatedAt`. A wrong phone clock gives a wrong "unlocked on" or "joined" date, and B07's planned `firstUnlockedAt` would have the same issue. They don't affect feed order. |
| 2026-12-10 | T00 (SMOKE page tour) — **fixed in B01** (b356c5f): needed for B01's "no console errors" check | `js/players.js:142` | `setTimeout(() => map?.invalidateSize(), 60)` still runs after the page's cleanup has called `map.remove()`. Leaving a player page within about 60 ms of opening it throws `Cannot read properties of undefined (reading '_leaflet_pos')`. Seen on #/player/demo-maya → #/me with no pause; not seen with a 1 s pause. Probably fits with B01 (navigation race). The SMOKE page tour now pauses 700 ms per page, so this doesn't mask other errors. |
