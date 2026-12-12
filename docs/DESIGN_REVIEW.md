# Design and wording review (2026-12-11)

Dan asked for a full style review: the visuals should be more distinctive and less generic, and a lot of the wording no longer fits the current version. This review covers every screen at 390 px (phone) and 1280 px (desktop) in demo mode. It ends in three style directions (mockup: `docs/design/style_directions.html`) and a task plan. Nothing here is built yet.

## Why it feels generic

1. **Two themes stacked on top of each other.** The original "candy" theme (pink, orange, purple, Baloo 2 and Nunito, 18 px rounded corners, a rainbow colour picker) is still underneath. A travel layer (navy, gold, Oswald, Space Mono, the airport top bar) was added over it at the end of `css/styles.css`. So pink stripes sit on logbook cards next to airport caps, and the page loads four font families.
2. **Emoji do the branding.** The logo is 🛂✈️. Every menu item, page title, button, stat, section header and empty state starts with an emoji. With no drawn marks, type or shapes of its own, the app looks like a template.
3. **Everything is the same card.** Cream card, beige border, rounded corners, for controls and content alike. Nothing is clearly the main thing on a screen.
4. **The core idea has no visual weight.** It's a passport app, but the stamps (Been there, Want to try, Common destination, No return ticket) are small grey pills.
5. **The Food page leads with controls.** On a phone there are four rows of controls (Map/Logbook, search and Filters, Add, four stats) before the map starts, about 310 px down.
6. **Navigation is hidden.** On phones every screen change is ☰, then a tap. On desktop the top bar shows ✕ the whole time the sidebar is open.
7. **The map is stock.** Default OpenStreetMap tiles with emoji in coloured drops.
8. **The sign-in screen is a centred card** with developer text at the bottom.

## Wording that no longer fits (found so far)

| Where | Now | Problem |
| --- | --- | --- |
| Sign-in, demo note (`js/app.js:34`) | "Add a Firebase config to go multiplayer (see README)." | Developer text; "multiplayer" is a game word |
| Sign-in tagline (`index.html:21`) | "food spots around town" | Word list says destination |
| Feed post for a new destination (`js/food.js:766`) | "logged a new spot:" | Saves new posts with "spot" |
| Food map hint (`js/food.js:188`) | "Right-click the map, or tap…" | Phones can't right-click |
| Logbook card, history, delete (`js/food.js` 256, 383, 534) | "0 visit(s)" | Use real plurals: "1 visit", "3 visits", "No visits yet" |
| Starter trips (`js/achievements.js` 14–17) | Spice Lord, Explorer, Home Chef, Breakfast Club | Quest-style names from the old achievements app |
| Trip categories | Food, Adventure, Health, Social, Skills, Creative, Life | Leftover from a generic goals app; a food passport needs food and travel kinds |
| Passport header | "Joined 12/11/2026" | Friends in Canberra read it as 12 November; elsewhere the app writes "Dec 9, 2026" |
| Menu vs page title | "My Passport" opens "Edit passport" | Two names for one screen, and you never see your own passport from the menu |
| Edit passport | Shows your raw email under your name | Not needed on screen |
| Page error card (`js/app.js:226`) | "Something broke loading this page." | BRIEF tone rule: name the next step |
| Toasts (`js/food.js` 357, 463; `js/placeview.js` 87) | "Please try again" | BRIEF tone rule (logged in TASKS §6) |
| Logbook card | "unrated" | Lower-case one-off next to caps labels; say nothing, or "Not rated" |

A full sweep of every visible string is part of the plan (W1), since this list only covers what the screenshots showed.

## Three style directions

Each one keeps every feature and only changes the look. See the mockup for the same Logbook screen in all three.

- **A · Stamped passport.** Cream visa pages with fine security lines, a serif with character (Fraunces), typewriter details (IBM Plex Mono), and real rubber-ink stamps for each status. Quiet and crafted.
- **B · Departures board.** Airport signage: black and signal yellow, condensed caps (Oswald), split-flap numbers (Space Mono), and each destination as a boarding pass with a tear-off stub. Loud and graphic. Closest to today's travel layer.
- **C · Luggage labels & postcards.** A vintage travel poster: teal, tangerine and maroon on warm cream, a chunky grotesque (Bricolage Grotesque), destinations as luggage tags, stats as perforated postage stamps, status as stickers. Warm and playful.

All three can add a **bottom tab bar** on phones in place of ☰. That's a separate choice from the look.

## Decision (Dan, 2026-12-11)

**A · Stamped passport**, plus: a bottom tab bar on phones, the Passport tab opens your own passport, drawn icons instead of emoji in the menu, titles and buttons, a navy dark mode, and the wording sweep first. The full task steps are in `TASKS.md` §3.1.

## Plan

| ID | Task | Depends on |
| --- | --- | --- |
| W1 | Wording sweep: every visible string checked against the word list; fix the table above | — |
| D1 | Design system: colour, type, spacing and radius tokens for the chosen direction; remove the candy layer; two or three fonts | pick |
| D2 | App shell: top bar, phone bottom tab bar (if chosen), page headers without emoji on everything, sign-in screen. Takes in UX3 (logo bob) and UX5 (page titles, hover only with a mouse) | D1 |
| D3 | Food Map and Logbook: status stamps, destination cards, a compact control bar, map tile tint and pins | D2 |
| D4 | Wishlist, Trips and Souvenirs in the new style | D2 |
| D5 | Travellers, Departures board, Passport pages and Edit passport in the new style. Takes in UX4 (320 px fixes) | D2 |
| D6 | Polish pass: motion, dark mode, 320 px and desktop checks across every screen | D3–D5 |
