# Taste Quest: Project Report

| | |
|---|---|
| **Live site** | https://radarping.github.io/taste-quest/ |
| **Repository** | https://github.com/RadarPing/taste-quest (public, branch `main`) |
| **Backend** | Firebase project `taste-quest-744cb` (Authentication + Cloud Firestore) |
| **Code snapshot in this file** | commit `bdd73de` ("Turn on Firebase online mode") |
| **Report date** | 2026-12-10 |

**Contents**

1. [The request](#1-the-request)
2. [What was built](#2-what-was-built)
3. [How it was built (timeline)](#3-how-it-was-built-timeline)
4. [How the code works](#4-how-the-code-works)
5. [Limitations and known issues](#5-limitations-and-known-issues)
6. [Running, deploying and updating](#6-running-deploying-and-updating)
7. [The full source, encoded](#7-the-full-source-encoded)

---

## 1. The request

The original brief, word for word:

> DESIGN A WEBSITE THAT I CAN HOST ON MY GITHUB . here is the mvp
>
> * two sections of the website accessible by a menu in the top left that is collapsable
> * one section is the food map and diary
> * the other section is achievements list
> * the food map and diary should be a application that allows for logging food related places such as resturants and more. it should be set up as an interactable data base with 2 views. map and list(s) with filter options. address, notes and history, pricing level, and more customization
> * on the achivements list it should be a functional todo list application with cuztomization options to create achievment icons and include fun customizable animations for the completion
> * add profiles and a login system that allows for the tracking and allow for a multiplayer board showing recent activity on all other players with viewing their accounts

Follow-up requests in the same session:

1. Set up git and push the site to GitHub.
2. Install the GitHub CLI to do that.
3. Set up Firebase so logins and the players board are shared between people.
4. Write this report.

---

## 2. What was built

### 2.1 Requirement → feature map

| Requirement | Where it's met | How |
|---|---|---|
| Hostable on GitHub | whole repo | Plain HTML/CSS/JS with ES modules. No build step and no server code. `.nojekyll` tells GitHub Pages to serve the files as they are. |
| Collapsible top-left menu | `index.html`, `app.js`, `styles.css` | The ☰ button (top left) toggles `body.menu-open`. Phones get a slide-in drawer with a dark backdrop. Screens ≥1000 px get a docked sidebar that collapses to a 72 px icon strip. The open/closed choice is remembered. |
| Two sections | `#/food`, `#/achievements` | Hash routes. The menu also links to **Players & Activity** and **My Profile**, which serve the profiles and multiplayer requirements. |
| Food map & diary as an interactive database | `food.js` | Full create, read, update and delete for places, saved to the backend. |
| Two views: map and list(s) | `food.js` | **Map**: Leaflet + OpenStreetMap with custom emoji/color pins and popups. **List**: cards that can be **grouped** by category, status, price, tag or rating. Tags act as user-defined lists. |
| Filter options | `food.js` | Free-text search (name, address, notes, tags, dishes) plus category, price, minimum rating, status, tag and favorites. Seven sort orders. A badge counts active filters. |
| Address | `food.js` | Address field, address → map search (OpenStreetMap Nominatim), map tap → address lookup, and a "Directions" link to Google Maps. |
| Notes and history | `food.js` | Notes per place, plus a **visit log** per place (date, dish, amount spent, rating, note). Totals for visits and money spent. |
| Pricing level | `food.js`, `ui.js` | $–$$$$ picker, shown in green on cards. |
| "More customization" | `food.js` | Custom categories, 4 statuses (Been there, Want to try, Regular spot, Never again), favorite flag, pin emoji, pin color, tags, website, phone, star rating. |
| Achievements as a working to-do list | `achievements.js` | Create, edit, delete and complete or re-lock. Optional steps (checking the last step completes it), points, due dates with an overdue warning, categories, search, sort, and In progress / Unlocked / All tabs. Points add up to levels (100 points per level). 5 starter templates. |
| Custom achievement icons | `achievements.js`, `fx.js` | Badge designer with 32 preset emoji or any typed emoji, 6 shapes (circle, square, hexagon, shield, star, diamond), 9 gradient presets plus free color pickers (from, to, border) and a "shiny" sweep. Live preview. Locked badges show greyed out. |
| Fun, customizable completion animations | `fx.js` | 8 animations: confetti, fireworks, emoji rain (uses the badge's own emoji), star burst, trophy spin, rainbow, shake & glow, level up. Each achievement stores its own choice, plus an optional chime. "Preview unlock" in the editor and "Replay" on unlocked cards. |
| Profiles | `app.js` (`renderMe`) | Display name, bio, avatar emoji (presets or any emoji), and color. |
| Login system | `store.js`, `app.js` | Email and password. Firebase Auth when online. A local fallback using a salted SHA-256 hash stored in the browser. |
| Activity tracking | `ctx.log()` in `app.js` | Joining, adding a place, logging a visit, setting a goal and unlocking an achievement all post to a shared `activity` feed. |
| Multiplayer board with recent activity | `players.js` | Feed of everyone's latest 60 events (filterable by type) and a leaderboard ranked by points, then places. It refreshes every 30 s while open. |
| Viewing other players' accounts | `players.js` (`renderPlayer`) | Read-only page for each player: profile, level, stats, trophy case, goals in progress, their food map, place cards with recent visits, and their activity. |

### 2.2 Extras that weren't asked for

- Light and dark themes (follows the device setting) and a mobile-first layout.
- Support for "reduce motion": animations are switched off for people who set that on their device.
- Demo mode with two pretend players (Maya and Leo) so the board isn't empty before Firebase is set up.
- Stats strips (places, visits, wishlist count, total spent; level and points).
- Confirmation dialogs before deleting, toast messages, and Escape or a backdrop click to close popups.

---

## 3. How it was built (timeline)

1. **Scoping.** The project folder was empty. The parent folder's `CLAUDE.md` describes a different project (Album Walks), so its build/learning-mode rules weren't applied here.
2. **Key design decision.** GitHub Pages only serves static files, so it can't hold shared accounts. The data layer was written as **one interface with two backends**: `LocalStore` (works immediately, single browser) and `FirebaseStore` (real accounts, shared data). Switching between them is one setting in `js/config.js`.
3. **Shell.** `index.html` plus `styles.css` (design tokens, light/dark themes, responsive sidebar), and `app.js` (auth screen, menu, hash router, profile page).
4. **Data layer.** `store.js` with both backends and the demo data.
5. **Food Map & Diary.** `food.js`.
6. **Achievements.** `achievements.js`, plus `fx.js` for icons and celebrations.
7. **Players.** `players.js`.
8. **Docs.** `README.md` with local run steps, GitHub Pages steps, Firebase setup and security rules.
9. **Browser testing (local demo mode).** Tested: signup, map, add place (map tap filled in the address), list view, place detail, visit logging (status changed from Want to try to Been there), creating from a template, the badge designer, completing (+50 pts, level bar), the celebration overlay, the players feed and leaderboard, a player page, and the phone layout. The console showed no errors.
   - **Bug found and fixed:** an open popup stayed on screen after switching sections. A `closeAllModals()` registry was added to `ui.js` and is called by the router.
   - A `var` hoisting shortcut in the map code was replaced with a proper `let`, and favorite sorting was made safe when the flag is missing.
10. **Git.** `git init -b main`, `.gitignore` (leaves out `.claude/`), first commit `a82f2ca`.
11. **GitHub.** Installed GitHub CLI 2.106.1 with `winget`. The first sign-in attempt never reached this PC, so it was rerun in the app's terminal and completed as **RadarPing**. Then `gh repo create taste-quest --public --push`, and GitHub Pages was turned on through the API (`main` branch, root folder). The first build finished in about 40 s with HTTP 200.
12. **Firebase prep (commit `5e616d7`).**
    - **Signup timing bug fixed.** Firebase's login listener fires *before* `createUserWithEmailAndPassword` returns. The app and the signup function were each writing a profile, so the chosen display name could be replaced by the first part of the email address. Now the signup function stores the name in `store.pendingName` and only the app writes the profile.
    - The same path now sets `welcomed: true`, so "joined Taste Quest" is posted only once.
    - The security rules were saved to `firestore.rules`.
13. **Firebase on (commit `bdd73de`).** The config was pasted into `js/config.js`. Locally and on the live site, the login screen showed "🌐 Online mode" with no console errors. No test account was created, because it would have been a real account in the production project.
14. **First live signup** returned `auth/operation-not-allowed`. The Email/Password sign-in method hadn't been switched on in the Firebase console. This is a console setting, not a code problem. *Whether signup works after turning it on hasn't been confirmed at the time of writing.*

---

## 4. How the code works

### 4.1 File map and sizes

| File | Lines | Bytes | Role |
|---|---:|---:|---|
| `index.html` | 77 | 3,773 | Page skeleton: auth screen, top bar, sidebar, `<main id="view">`, places for popups, toasts and the animation canvas. Loads Google Fonts, Leaflet 1.9.4 (unpkg) and `js/app.js` as a module. |
| `css/styles.css` | 383 | 22,505 | All styling: design tokens, dark theme, buttons and inputs, sidebar behavior, food cards and pins, badge shapes, popups, keyframe animations. |
| `js/config.js` | 35 | 1,465 | `FIREBASE_CONFIG` (or `null` for demo mode) and the default map center (Austin). |
| `js/store.js` | 226 | 10,646 | The data layer (`LocalStore`, `FirebaseStore`, `createStore()`, `defaultProfile()`). |
| `js/app.js` | 196 | 9,139 | Starting point: creates the store, runs login, menu, router and profile editor, and builds the shared `ctx`. |
| `js/ui.js` | 107 | 4,468 | Helpers: `esc`, `$`, `$$`, `toast`, `openModal`, `closeAllModals`, `confirmBox`, `timeAgo`, `fmtDate`, `today`, `stars`, `priceTag`, `avatar`, `ratingInput`, `priceInput`. |
| `js/food.js` | 405 | 25,967 | Food Map & Diary. |
| `js/achievements.js` | 263 | 17,024 | Achievements and the badge designer. |
| `js/fx.js` | 133 | 6,349 | Badge HTML, particle engine, chime, `celebrate()`. |
| `js/players.js` | 145 | 8,593 | Activity feed, leaderboard, player pages. |
| `README.md` | 123 | 6,355 | Setup guide. |
| `firestore.rules` | 32 | 1,197 | Security rules to paste into the Firebase console. |
| **Total** | **2,125** | **117,481** | |

### 4.2 Architecture

```
                 index.html  (loads Leaflet globally, then js/app.js as a module)
                      │
                   app.js ─────────────── creates ──► store  (store.js)
                      │                                  ├─ LocalStore    → localStorage
                      │  builds ctx = { store, user,     └─ FirebaseStore → Firebase Auth + Firestore
                      │    profile, profiles, log(), go() }       (loaded on demand from gstatic CDN)
                      │
          hash router (#/food, #/achievements, #/players, #/player/<id>, #/me)
          ┌───────────┼───────────────┬─────────────────┐
       food.js   achievements.js   players.js        renderMe (in app.js)
          │            │               │
          └──── ui.js (modals, toasts, widgets) ───────┘
                       │
                     fx.js (badges, particles, chime, celebrate)
```

Every section is a function `render…(view, ctx)`. It fills the `<main>` element and can return a **cleanup function**, which the router calls before showing the next page. That's how the Leaflet maps get destroyed and the players page's 30-second refresh timer gets stopped.

### 4.3 The data layer (`store.js`)

Both backends have the same async methods, so the rest of the app never checks which one it's using (except to show a "Local demo" or "Online" badge).

| Method | LocalStore | FirebaseStore |
|---|---|---|
| `onAuth(cb)` | Calls `cb` on the next tick and after each sign-in/sign-out | `onAuthStateChanged` |
| `signUp({email,password,name})` | Rejects duplicate emails; saves `{email, salt, pw: SHA-256(salt:pw)}`; creates the profile; sets the session | `createUserWithEmailAndPassword`; leaves `pendingName` for `app.js` |
| `signIn` / `signOut` | Compares hashes; session is the `tq-session` key in localStorage | Firebase Auth |
| `getProfile(id)` / `saveProfile(id, data)` / `listProfiles()` | In-memory object saved to localStorage | `profiles/{uid}` document, saved with `merge: true` |
| `list(col, uid)` | Filters by `uid` | `where("uid","==",uid)` |
| `listAll(col)` | Every document | Every document in the collection (used for leaderboard stats) |
| `add` / `update` / `remove` | Stamps `id`, `createdAt`, `updatedAt` | `addDoc` / `updateDoc` / `deleteDoc` with timestamps |
| `listActivity(n)` / `addActivity(e)` | Sorted by `at`, newest first | `orderBy("at","desc"), limit(n)` |

`createStore()` uses Firebase if `FIREBASE_CONFIG` is set and the Firebase SDK (v10.12.2) loads from `gstatic.com`. If loading fails, it **falls back to LocalStore** and logs an error.

LocalStore keeps everything under one localStorage key (`tq-db-v1`). On first run it adds the two demo players along with their places, achievements and activity.

**Data model** (collections → fields):

```
profiles/{uid}       id, name, avatar (emoji), color, bio, joinedAt, welcomed
places/{id}          uid, name, category, status(visited|wishlist|regular|nope), address, lat, lng,
                     emoji, color, price(0-4), rating(0-5), tags[], website, phone, notes, favorite,
                     visits[{id, date(YYYY-MM-DD), dish, spent, rating, note}], createdAt, updatedAt
achievements/{id}    uid, title, description, category, points, dueDate, steps[{text, done}],
                     icon{emoji, shape, bg1, bg2, border, shine}, animation, sound,
                     done, doneAt, createdAt, updatedAt
activity/{id}        uid, type(join|place|visit|goal|achievement), icon, text, at
```

Visits are stored **inside** their place document as an array, not as their own collection. That keeps reads cheap: one document per place.

### 4.4 App shell (`app.js`)

- **Top-level `await createStore()`.** The module waits for the backend before anything else runs.
- **`ctx`** is the one object passed to every section:
  - `user`: `{uid, email}`
  - `profile`: your own profile
  - `profiles`: every profile, keyed by ID, so the feed always shows current names and avatars
  - `refreshProfiles()`
  - `log(type, icon, text)`: posts to the activity feed and never throws
  - `go(hash)`: navigates to another page
- **Auth screen.** Log in / Sign up tabs. Firebase error codes are turned into friendly messages by `friendlyAuthError`. The note under the form explains demo vs. online mode.
- **`onAuth` handler:**
  1. If signed out, show the auth screen.
  2. If signed in, load your profile, or create one if it's missing (using `pendingName`), and post "joined Taste Quest" once.
  3. Load all profiles, show the app, and go to the current route (default `#/food`).
- **Menu.** `setMenu(open)` toggles `body.menu-open`. The CSS does the rest: on phones the sidebar slides in over a backdrop; on wide screens the sidebar widens and the page shifts over. The state is saved in `tq-menu`. On phones, tapping a link closes the drawer.
- **Router (`route()`).** Splits `location.hash` (`#/section/arg`), highlights the matching menu link, calls `closeAllModals()` and the previous page's cleanup, clears `<main>`, sets the title, and calls the section's render function. Any error shows a "Something broke" card instead of a blank page.
- **`renderMe`.** Profile form with a live avatar preview: preset emoji or a typed one, color swatches or a color picker, name and bio.

### 4.5 Food Map & Diary (`food.js`)

- **State:** `places` (your places), `mode` (`map` or `list`, remembered), and a filter object `f` (sort and grouping are remembered).
- **`filtered()`** applies every filter, then the chosen sort. Search looks at a combined text of name, address, notes, category, tags, and every visit's dish and note.
- **`draw()`** updates the view toggle, the filter-count badge and the stats strip, then calls `drawMap` or `drawList`.
- **Map view.**
  - A Leaflet map is created once, with the OpenStreetMap tile layer and a `featureGroup` for pins.
  - Each pin is an `L.divIcon`: a rotated teardrop in the place's color with its emoji inside.
  - Popups include an **Open** button. Right-click or long-press runs the add form with that location filled in.
  - The map zooms to fit all pins on first draw. Places without coordinates are counted in a note below the map.
- **List view.** The `group` setting picks a key function. Grouping by tag puts a place in **each** of its tag groups, which is what makes tags work as lists. Groups are sorted, and each one is a grid of cards.
- **Place detail popup.** Shows the info, a Directions link, notes, and the visit history (newest first) with totals. It also has a **Log visit** form. Logging a visit:
  - adds it to `visits`,
  - changes status from Want to try to Been there,
  - fills in the place rating if it had none,
  - posts to the feed,
  - reopens the detail with fresh data.
- **Add/edit form.** Includes the price and rating pickers from `ui.js`, plus a small Leaflet map for picking the location:
  - Tapping the map moves the pin and, if the address is empty, fills it in by reverse lookup.
  - **🔎 Find** looks up the address (or the name) and lists up to 5 matches; picking one sets the address and pin.
  - On save, tags are split, trimmed and lower-cased. New places post "added to their wishlist" or "logged a new spot".
- **Geocoding** uses `nominatim.openstreetmap.org` with `fetch`. Any failure just returns no results.

### 4.6 Achievements (`achievements.js`)

- **Header card.** Level = `floor(points / 100) + 1`. The progress bar shows `points % 100`, plus "x / y unlocked · N pts to level L+1".
- **Cards.** Badge (greyed out until unlocked), title, description, category, points, due date (red when overdue) or completed date, a progress bar and checklist for steps, Edit / Replay / Delete, and a round ✓ button.
- **`toggleDone(a)`.**
  - Completing marks every step done, saves `done` and `doneAt`, runs **`celebrate(a)`**, and posts "unlocked “Title” (+N pts)".
  - Clicking ✓ on an unlocked item re-locks it.
- **`toggleStep`.** Saves the step. If every step is now checked, it completes the achievement automatically, with the celebration.
- **Editor.**
  - Steps are entered one per line. On save, steps whose text didn't change keep their checked state.
  - The designer changes a local `a.icon` object, and `paint()` redraws the preview and highlights the selected options.
  - Clicking an animation plays its particles right away. **Preview unlock** runs the full celebration with the current settings.
  - Creating an achievement posts "set a new goal".
- **Templates.** Five ready-made achievements, shown when the list is empty.

### 4.7 Effects (`fx.js`)

- **`iconHTML(icon, size, locked)`.** A `<span class="ach-icon {shape}">` with CSS variables for the two gradient colors and the border.
  - Circle and square use `border-radius` with an inset border.
  - Hexagon, shield, star and diamond use `clip-path` polygons.
  - `.shine` adds an animated light sweep. `.locked` greys the badge out.
- **Particle engine.** One full-screen `<canvas>` that ignores clicks, sized for sharp screens.
  - Each particle has position, velocity, gravity, drag, spin, lifetime, kind (`rect`, `dot`, `star`, `emoji`) and color, and fades out in its last 30 frames.
  - The `requestAnimationFrame` loop runs only while particles exist.
  - Fireworks are rockets with a `burstAt` frame: at that frame they explode into 46 dots and disappear.
- **Presets.**
  - `confetti`: 160 pieces fired from both bottom corners.
  - `fireworks`: 6 staggered rockets.
  - `emoji`: 60 of the badge's emoji falling.
  - `stars`: 90 stars bursting from the center.
- **`ANIMATIONS`** pairs each preset with an optional CSS class on the "unlocked" card:
  - `anim-spin`: the badge spins.
  - `anim-rainbow`: the colors cycle.
  - `anim-shake`: the card shakes and glows.
  - `anim-levelup`: the card rises from below.
- **`chime()`.** Four triangle-wave notes (C5–E5–G5–C6), each 90 ms apart, played with the Web Audio API. No sound files are needed.
- **`celebrate(ach)`.** Adds the card, starts the particles and plays the chime (unless sound is off). After 2.6 s the card animates out, and it's removed at 3.05 s.

### 4.8 Players (`players.js`)

- **`statsFor(store)`.** Reads **all** places and achievements once and adds up places, visits, unlocked count and points for each user.
- **Players page.** The feed (latest 60, with type filters) and the leaderboard (points, then places; 🥇🥈🥉). Clicking an avatar or name opens that player's page. **Refresh** reloads, and so does a 30 s timer (stopped by the cleanup function).
- **Player page.** Loads that user's places and achievements with `list(col, id)`, and the latest 100 events filtered to them. Shows the profile header, stats, trophy case (unlocked badges), "working on" (locked badges), a Leaflet map of their pins, their place cards with their last two visits, and their recent activity.
  - Other players' pages are read-only: there are no edit controls, and the Firestore rules block writes anyway.

### 4.9 UI helpers (`ui.js`)

- **`esc()`** escapes HTML. **All** user text is passed through it before being put into the page, which prevents HTML/script injection through names, notes and so on.
- **`openModal({title, render, onClose})`.**
  - Builds the dialog and hands its body to `render(body, close)`.
  - Closes on Escape or a backdrop click.
  - Registers its `close` in a set, so `closeAllModals()` can close every open popup.
  - `close` does nothing the second time it's called.
- **`confirmBox`.** A popup that returns a promise of true or false.
- **Widgets.** `ratingInput` and `priceInput` are clickable star and dollar pickers; clicking the current value clears it.
- **Formatters.** `stars`, `priceTag`, `avatar`, `timeAgo`, `fmtDate`, `today`.

### 4.10 Styling (`styles.css`)

- **Color tokens** live in `:root`, with a dark-theme override in `@media (prefers-color-scheme: dark)`.
- **Fonts:** Baloo 2 for headings and Nunito for body text.
- **Sidebar:** fixed and off-screen on phones (`transform`). At ≥1000 px it becomes an icon strip that widens when the menu is open, and the main content's left margin follows it.
- **Popups:** slide up from the bottom on phones and are centered at ≥700 px.
- **Animations:** all `@keyframes` (pop, spin, rainbow, shake, glow, shine, and so on) are at the end of the file. A `prefers-reduced-motion` block shortens them to almost nothing.

### 4.11 Security model (online mode)

`firestore.rules`:

- **profiles:** anyone signed in can read; you can only write the document whose ID is your own user ID.
- **places / achievements:** anyone signed in can read. You can create a document only with your own `uid`. Only the owner can update (and can't change `uid`) or delete.
- **activity:** anyone signed in can read. You can only add entries with your own `uid`. Entries can't be updated or deleted.

The Firebase web config (`apiKey` and so on) is **public by design**. It identifies the project; it doesn't grant access. The rules above are what protect the data.

---

## 5. Limitations and known issues

### Not yet confirmed

- **Online signup.** The first attempt failed with `auth/operation-not-allowed` because Email/Password sign-in was off in the console. Online signup, saving data to Firestore, and two people seeing each other on the board haven't been confirmed yet.

### Privacy and accounts

- **Everything is visible to every signed-in player:** places, notes, visits, amounts spent and achievements. There's no private setting.
- **Anyone with the link can create an account.** There's no invite list, email verification, CAPTCHA or Firebase App Check.
- **No "forgot password", change email or delete account screens.** These have to be done in the Firebase console.
- **Demo-mode passwords are only lightly protected.** They're a salted SHA-256 hash stored in plain localStorage, which keeps them from being casually readable but isn't real security. Demo mode is meant for trying the site, not for real use.

### Data

- **Demo data stays in one browser.** It doesn't sync, isn't backed up, and is lost if the browser's site data is cleared. localStorage holds about 5 MB.
- **Demo data doesn't carry over to Firebase.** There's no import tool. The demo players exist only in demo mode.
- **Simultaneous edits can overwrite each other.** Visits and steps are arrays saved whole. If the same place is edited on two devices at once, the last save wins.
- **The feed can't be edited.** Entries can't be deleted, even after the place or achievement they mention is deleted. Their text is frozen when posted, so a renamed place keeps its old name in the feed. Player names and avatars *are* always current.
- **The rules check ownership, not content.** A user could write odd or oversized fields into their own documents, or post misleading feed text under their own name.

### Scale and cost

- **The leaderboard reads every place and achievement** from every user each time the Players page loads, and again every 30 s while it's open. That's fine for a friend group, but on the free Firebase plan (about 50k reads/day) it becomes the bottleneck with hundreds of active users. A fix would keep per-user totals on the profile document.
- **No live updates.** Other pages refresh only when you reload or navigate. The players page polls every 30 s.

### Maps and third-party services

- **Address search uses free OpenStreetMap Nominatim.** It allows about 1 request per second and its usage policy discourages heavy use. Results can be imprecise for small businesses.
- **Map tiles come from the public OpenStreetMap servers.** That's fine for personal use; heavy traffic should switch to a tile provider.
- **Places without coordinates don't appear on the map.** A note below the map counts them.
- **Several outside services must be reachable:** Leaflet (unpkg), Google Fonts and the Firebase SDK (gstatic). Offline, the map shows a fallback message, and online mode falls back to demo mode if Firebase can't load.

### Functional gaps and small bugs

- **Wrong default date in the evening — fixed after this snapshot.** In the archived code (`bdd73de`), `today()` uses the **UTC** date (`toISOString()`). In Austin (UTC−6) from 6 pm on, a new visit's date defaults to **tomorrow**, and achievements due today show as overdue. The fix adds `localDate()` to `ui.js`, which builds the date from local time; the demo data in `store.js` uses it too. Tested at 8:30 pm Austin time: the old code gave 2026-12-11 and the new code gives 2026-12-10.
- **Unsafe link possible in your own place details.** The website field accepts any valid URL, including `javascript:` links. It's only shown in **your own** place details, so it can only affect you, but restricting it to `http(s)` would be cleaner.
- **No photos, no offline/installable app support, no export/backup button, no automated tests.** Everything was tested by hand in the browser.
- **Unused `measurementId`.** It's in the config, but Analytics isn't loaded.
- **Leaflet loads as a regular script before the app module.** If the CDN is slow, the first map draw waits for it.

---

## 6. Running, deploying and updating

**Run locally.** ES modules need http, so opening the file by double-clicking won't work. From the project folder:

```powershell
python -m http.server 5173
```

Then open http://localhost:5173.

**Publish a change.** GitHub Pages rebuilds automatically in about a minute:

```powershell
git add .; git commit -m "describe the change"; git push
```

**Switch back to demo mode.** Set `export const FIREBASE_CONFIG = null;` in `js/config.js`.

**Firebase console checklist** (project `taste-quest-744cb`):

1. Authentication → Sign-in method → **Email/Password: Enabled**.
2. Authentication → Settings → Authorized domains: **`radarping.github.io`** (`localhost` is there by default).
3. Firestore → Rules: paste in `firestore.rules` and click **Publish**.

---

## 7. The full source, encoded

The complete repository at commit `bdd73de` is packed below to keep this report small. That's 14 files: the 12 in §4.1 plus `.gitignore` and `.nojekyll`. Unpacking gives files identical, byte for byte, to that commit (with Unix line endings).

| Step | Size |
|---|---:|
| Original source files | 117,481 bytes |
| `tar` + `gzip -9` (made with `git archive`) | 34,766 bytes (**≈30%**) |
| Base64 text below | 46,356 characters (wrapped at 100 per line) |

- **SHA-256 of the `.tar.gz`:** `b00ef0c19721aa7e8192e31d2721c0f360f7e20a283199aee4fc95ffaad34e74`
- **Why gzip and not xz:** xz would have been about 4 KB smaller, but Windows' built-in `tar` reliably opens `.tar.gz`. This archive needs no extra tools on Windows 10/11, macOS or Linux.
- **It's the real source, not minified,** so the unpacked files are exactly the code explained above.

### Unpack on Windows (PowerShell)

Run these in the folder that contains this `PROJECT_REPORT.md`:

```powershell
$md  = Get-Content -Raw .\PROJECT_REPORT.md
$b64 = [regex]::Match($md, '(?ms)^-----BEGIN TASTE-QUEST ARCHIVE-----(.*?)^-----END TASTE-QUEST ARCHIVE-----').Groups[1].Value -replace '\s', ''
[IO.File]::WriteAllBytes("$PWD\taste-quest.tar.gz", [Convert]::FromBase64String($b64))
(Get-FileHash .\taste-quest.tar.gz -Algorithm SHA256).Hash   # should match the hash above
New-Item -ItemType Directory -Force taste-quest | Out-Null
tar -xzf .\taste-quest.tar.gz -C taste-quest
```

### Unpack on macOS / Linux / Git Bash

```bash
sed -n '/^-----BEGIN TASTE-QUEST ARCHIVE-----/,/^-----END TASTE-QUEST ARCHIVE-----/p' PROJECT_REPORT.md \
  | sed '1d;$d' | tr -d ' \r\n' | base64 -d > taste-quest.tar.gz
sha256sum taste-quest.tar.gz     # macOS: shasum -a 256 taste-quest.tar.gz
mkdir -p taste-quest && tar -xzf taste-quest.tar.gz -C taste-quest
```

### Archive

```text
-----BEGIN TASTE-QUEST ARCHIVE-----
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
-----END TASTE-QUEST ARCHIVE-----
```
