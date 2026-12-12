# W1 · Every visible string

The wording sweep's inventory (TASKS.md W1). Each user-visible string in `index.html` and `js/*.js`, grouped by screen, checked against `docs/BRIEF.md` (word list and tone rule). Line numbers are after the W1 changes. Code names, CSS classes, storage keys and comments are out of scope. Strings built from data (names, notes, categories you typed) aren't listed.

Retired words checked for: place(s), player(s), profile, achievement(s), badge, steps, due, quest, XP, level, points, unlocked, leaderboard, diary, spot, multiplayer, "visit(s)", Please, "Something went wrong/broke", Firebase/README talk, numeric dates.

**331 rows: 293 kept, 38 changed.**

## Browser tab and page head (`index.html`)

| File:line | Text | Kept / Changed → new text | Why |
| --- | --- | --- | --- |
| `index.html:6` | My Town (tab title) | Kept | Fits the word list and tone rule |
| `index.html:7` | Your food passport for town: a map and logbook of destinations, stamps to collect, and friends' travels. (link previews) | Kept | Fits the word list and tone rule |

## Sign-in screen (`index.html`, `js/app.js`, `js/ui.js`, `js/store.js`)

| File:line | Text | Kept / Changed → new text | Why |
| --- | --- | --- | --- |
| `index.html:19` | Passport · Food & Drink | Changed (D2) | Dan approved "Food & Drink" for the passport cover (D2 grill, 2026-12-11) |
| `index.html:20` | My Town | Kept | Fits the word list and tone rule |
| `index.html:21` | Your passport to the food spots around town. Collect stamps, plan your next stop, and see where friends have landed. | Changed → "Your passport to the food and drink destinations around town. …" (rest kept) | "spot" → destination (DESIGN_REVIEW table) |
| `index.html:23` | Log in (tab) | Kept | Word list: Log in |
| `index.html:24` | Sign up (tab) | Kept | Word list: Sign up |
| `index.html:26` | Get your passport | Kept | Word list: sign-up tagline |
| `index.html:28` | Display name | Kept | Fits the word list and tone rule |
| `index.html:29` | Austin (name placeholder) | Kept | A sample first name |
| `index.html:31` | Email | Kept | Fits the word list and tone rule |
| `index.html:34` | Password | Kept | Fits the word list and tone rule |
| `index.html:37` | Forgot password? | Kept | Fits the word list and tone rule |
| `index.html:40` | Log in (button) | Kept | Plain verb |
| `js/app.js:43` | Create account (button on Sign up) | Kept | Plain verb; not a retired word |
| `js/app.js:34` | 🧪 Local demo mode — accounts live in this browser only. Add a Firebase config to go multiplayer (see README). | Changed → "🧪 Demo mode: accounts live in this browser only." | "multiplayer" is a game word; Firebase/README is developer talk |
| `js/app.js:35` | 🌐 Online mode — your friends will see your activity. | Kept | Fits the word list and tone rule |
| `js/app.js:72` | Type your email above first, then tap “Forgot password?”. | Kept | Names the next step |
| `js/app.js:73` | 🧪 Password reset only works in online mode. In this demo, accounts live in this browser only. | Kept | Fits the word list and tone rule |
| `js/app.js:75` | 📧 If there's an account for {email}, a reset link is on its way. Check your spam folder too. | Kept | Fits the word list and tone rule |
| `js/ui.js:66` | That email already has an account. Log in instead. | Kept | UX1 wording |
| `js/ui.js:67` | Email or password is wrong. Check both, or use Forgot password. | Kept | UX1 wording |
| `js/ui.js:68` | Use a password with at least 6 characters. | Kept | UX1 wording |
| `js/ui.js:69` | Enter an email like name@example.com. | Kept | UX1 wording |
| `js/ui.js:70` | Sign-ups are turned off right now. Try again later. | Kept | UX1 wording |
| `js/ui.js:71` | Too many tries. Wait a few minutes, then try again. | Kept | UX1 wording |
| `js/ui.js:72` | Can't reach the server. Check your connection, then try again. | Kept | UX1 wording |
| `js/ui.js:73` | This account has been turned off. Ask the site owner for help. | Kept | UX1 wording |
| `js/ui.js:83` | That didn't work ({code}). Try again in a minute. | Kept | UX1 wording |
| `js/store.js:94` | That email already has an account. Log in instead. (demo) | Kept | Fits the word list and tone rule |
| `js/store.js:108` | No account with that email here. Check it, or sign up. (demo) | Kept | Fits the word list and tone rule |
| `js/store.js:110` | Wrong password. Check it and try again. (demo) | Kept | Fits the word list and tone rule |
| `js/store.js:116` | Password reset only works in online mode. In this demo, accounts live in this browser only. (demo) | Kept | Fits the word list and tone rule |

## App shell: top bar, menu, router (`index.html`, `js/app.js`, `js/achievements.js`, `js/ui.js`)

| File:line | Text | Kept / Changed → new text | Why |
| --- | --- | --- | --- |
| `index.html:49` | Toggle menu (aria-label) | Kept | Fits the word list and tone rule |
| `index.html:52` | My Town (default page title) | Kept | Fits the word list and tone rule |
| `index.html:53` | My passport (avatar button aria-label) | Kept | Word list: Passport |
| `index.html:58` | 🛂 My Town (menu brand) | Kept | Fits the word list and tone rule |
| `index.html:60` | 🗺️ Food Map | Kept | Word list |
| `index.html:61` | ✈️ Wishlist | Kept | Word list |
| `index.html:62` | 🧳 Trips | Kept | Word list |
| `index.html:63` | 👥 Travellers | Kept | Word list |
| `index.html:64` | 🛂 My Passport | Kept | Word list (D2 decides where it opens) |
| `index.html:67` | Log out | Kept | Plain verb |
| `js/app.js:112` | 🧪 Local demo / 🌐 Online (menu badge) | Kept | Fits the word list and tone rule |
| `js/achievements.js:93` | {n} landing soon (Trips badge tooltip) | Kept | Word list: Landing time |
| `js/app.js:212` | 🗺️ Food Map · ✈️ Wishlist · 🧳 Trips · 👥 Travellers · ✏️ Edit passport (page titles) | Kept | Word list |
| `js/app.js:142` | 🛂 My Passport (your passport's title) | Kept | Word list |
| `js/app.js:144` | 🛂 {Name}'s Passport / 🛂 Passport | Kept | Word list |
| `js/app.js:210` | Boarding… (page loader) | Kept | Word list: loading |
| `js/app.js:226` | 😵 Something broke loading this page. {error} | Changed → "This page didn't load. Reload, or go back and try again." (error text kept below it) | Tone rule: never "Something broke"; name the next step |
| `js/app.js:169` | 📶 Saved on this device. It'll sync when you're back online. | Kept | Fits the word list and tone rule |
| `js/app.js:171` | ⚠️ A change you made offline couldn't be saved. Please check it and try again. | Changed → "… couldn't be saved. Check it, then make the change again." | Tone rule: no "Please" |
| `js/app.js:246` | Discard changes? / Discard | Kept | Fits the word list and tone rule |
| `js/ui.js:172` | Are you sure? (every confirm box title) | Kept | Fits the word list and tone rule |
| `js/ui.js:176` | Cancel / {Delete} (confirm box buttons) | Kept | Plain verbs |
| `js/ui.js:133` | Close (popup ✕ aria-label) | Kept | Fits the word list and tone rule |
| `js/ui.js:186` | just now / {n}m ago / {n}h ago / {n}d ago | Kept | Fits the word list and tone rule |
| `js/ui.js:190` | Older than 30 days: 12/11/2026 (toLocaleDateString) | Changed → "Dec 11, 2026" | Dates use month names (Canberra reads 12/11 as 12 Nov) |
| `js/ui.js:203` | unrated (when a destination has no rating) | Changed → nothing shown | Lower-case one-off next to caps labels; the price tag already fills the line |
| `js/ui.js:203` | {n} / 5 (stars tooltip) | Kept | Fits the word list and tone rule |
| `js/ui.js:205` | Price {n} of 4 (tooltip) / $? (no price) | Kept | Fits the word list and tone rule |
| `js/ui.js:218` | {n} stars (rating buttons aria-label) | Kept | Fits the word list and tone rule |

## Edit passport, `#/me` (`js/app.js`)

| File:line | Text | Kept / Changed → new text | Why |
| --- | --- | --- | --- |
| `js/app.js:272` | {your email} under your name | Changed → removed | Not needed on screen (DESIGN_REVIEW) |
| `js/app.js:275` | Display name · "Can't be blank" (tooltip) | Kept | Fits the word list and tone rule |
| `js/app.js:276` | Bio · "Favorite food? Hot takes?" (placeholder) | Kept | Fits the word list and tone rule |
| `js/app.js:277` | Avatar · "…or type/paste any emoji" (placeholder) | Kept | Fits the word list and tone rule |
| `js/app.js:281` | Color (swatch aria-labels are the hex codes) | Kept | Not a wording issue; D5 can give them names |
| `js/app.js:286` | View my passport | Kept | Word list |
| `js/app.js:287` | Save | Kept | Plain verb |
| `js/app.js:312` | Your display name can't be blank | Kept | Fits the word list and tone rule |
| `js/app.js:318` | Passport saved ✨ | Kept | Fits the word list and tone rule |
| `js/store.js:435` | Player (name when there's no name or email) | Changed → "Traveller" | Retired word player → traveller |

## Food Map: toolbar, filters, stats, map (`js/food.js`)

| File:line | Text | Kept / Changed → new text | Why |
| --- | --- | --- | --- |
| `js/food.js:15` | ✅ Been there · 📌 Want to try · 🏠 Common destination · 🚫 No return ticket | Kept | Word list |
| `js/food.js:10` | Categories: Restaurant, Food truck, Café, Bakery, BBQ, Tacos, Pizza, Sushi, Ramen, Burgers, Dessert, Bar, Brewery, Market, Other | Kept | Fits the word list and tone rule |
| `js/food.js:79` | 🗺️ Map | Kept | Fits the word list and tone rule |
| `js/food.js:80` | 📒 Logbook | Kept | Word list |
| `js/food.js:82` | Search destinations (aria-label) · Search name, address, notes, dishes… (placeholder) | Kept | Fits the word list and tone rule |
| `js/food.js:83` | ⚙️ Filters | Kept | Fits the word list and tone rule |
| `js/food.js:84` | ＋ Add a destination | Kept | Word list |
| `js/food.js:87` | Category · Any | Kept | Fits the word list and tone rule |
| `js/food.js:88` | Price · Any · $ … $$$$ · Unknown | Kept | Fits the word list and tone rule |
| `js/food.js:89` | Min rating · Any · ★★★+ · ★★★★+ · ★★★★★ | Kept | Fits the word list and tone rule |
| `js/food.js:90` | Status · Any | Kept | Fits the word list and tone rule |
| `js/food.js:91` | Tag · Any | Kept | Fits the word list and tone rule |
| `js/food.js:93` | Sort: Recently updated, Name A–Z, Highest rated, Most visited, Last visited, Cheapest, Priciest | Kept | Fits the word list and tone rule |
| `js/food.js:96` | Group list by: No grouping, Category, Status, Price, Tag, Rating | Kept | Fits the word list and tone rule |
| `js/food.js:99` | 💖 Favorites only | Kept | Fits the word list and tone rule |
| `js/food.js:100` | Clear filters | Kept | Fits the word list and tone rule |
| `js/food.js:175` | {n} destination / destinations (stat) | Kept | Real plural already |
| `js/food.js:176` | {n} visits logged (stat, also for 1) | Changed → "1 visit logged" / "{n} visits logged" | Real plurals |
| `js/food.js:177` | {n} on wishlist (stat) | Kept | Fits the word list and tone rule |
| `js/food.js:178` | ${n} spent (stat) | Kept | Fits the word list and tone rule |
| `js/food.js:190` | Right-click the map, or tap 📍 Drop pin here, to add a destination (map hint) | Changed → mouse: "Click 📍 Drop pin here, or right-click the map, to add a destination"; touch: "Tap 📍 Drop pin here to add a destination" | Phones can't right-click (CSS hover media query picks the line) |
| `js/food.js:190` | 🧭 Near me | Kept | Fits the word list and tone rule |
| `js/food.js:190` | 📍 Drop pin here | Kept | Fits the word list and tone rule |
| `js/food.js:191` | Map library couldn't load (offline?). Try the Logbook. | Kept | Names the next step |
| `js/food.js:193` | © OpenStreetMap (map credit) | Kept | Required credit |
| `js/food.js:246` | 📍 {n} destination has / destinations have no map location — edit it/them to add one, or check the Logbook. | Kept | Fits the word list and tone rule |
| `js/food.js:64` | Your private notes couldn't load right now | Kept | Fits the word list and tone rule |

## Food Map: pin popup and Logbook cards (`js/food.js`)

| File:line | Text | Kept / Changed → new text | Why |
| --- | --- | --- | --- |
| `js/food.js:216` | {price} · unrated (popup) | Changed → "{price}" alone when not rated, "{price} · ★★★☆☆" when rated | No dangling dot once "unrated" is gone |
| `js/food.js:219` | Open | Kept | Fits the word list and tone rule |
| `js/food.js:220` | ＋ Log visit | Kept | Word list: Log a visit |
| `js/food.js:221` | ✏️ Fix details | Kept | Fits the word list and tone rule |
| `js/food.js:301` | Status (status buttons group aria-label) | Kept | Fits the word list and tone rule |
| `js/food.js:258` | {n} visit(s) · last {date} (card) | Changed → "No visits yet" / "1 visit · last Dec 1, 2026" / "3 visits · last …" | Real plurals |
| `js/food.js:264` | No destinations yet. Add your first food spot! | Changed → "No destinations yet. Add your first one!" | "spot" → destination |
| `js/food.js:264` | ＋ Add a destination (empty Logbook) | Kept | Fits the word list and tone rule |
| `js/food.js:268` | Nothing matches those filters. | Kept | Fits the word list and tone rule |
| `js/food.js:272` | Uncategorized (group) | Kept | Fits the word list and tone rule |
| `js/food.js:273` | No status (group) | Kept | Fits the word list and tone rule |
| `js/food.js:274` | Price unknown (group) | Kept | Fits the word list and tone rule |
| `js/food.js:275` | No tags (group) | Kept | Fits the word list and tone rule |
| `js/food.js:276` | Unrated (group) | Changed → "Not rated" | Matches the card change (no "unrated") |
| `js/food.js:325` | Marked {status} · Undo | Kept | Fits the word list and tone rule |
| `js/food.js:326` | Status put back ↩️ | Kept | Fits the word list and tone rule |
| `js/food.js:330` | Couldn't save the status. Try again. | Kept | Plain, names the step |

## Destination details popup (`js/food.js`)

| File:line | Text | Kept / Changed → new text | Why |
| --- | --- | --- | --- |
| `js/food.js:376` | 💖 Favorite (chip) | Kept | Fits the word list and tone rule |
| `js/food.js:379` | Directions ↗ | Kept | Fits the word list and tone rule |
| `js/food.js:383` | 📝 Notes | Kept | Fits the word list and tone rule |
| `js/food.js:384` | 🔒 Only me: your notes and amounts spent here are private. | Kept | Fits the word list and tone rule |
| `js/food.js:385` | 📖 History · {n} visit(s) · ${spent} | Changed → "0 visits · $0" / "1 visit · $12" / "3 visits · $40" | Real plurals |
| `js/food.js:388` | Date | Kept | Fits the word list and tone rule |
| `js/food.js:389` | Spent ($) · 0 (placeholder) | Kept | Fits the word list and tone rule |
| `js/food.js:391` | What did you have? · Brisket, 2 tacos al pastor… (placeholder) | Kept | Fits the word list and tone rule |
| `js/food.js:392` | Notes · Vibe, who you went with, would you go back? (placeholder) | Kept | Fits the word list and tone rule |
| `js/food.js:393` | Rating this visit | Kept | Fits the word list and tone rule |
| `js/food.js:394` | Photos (up to 4) | Kept | Fits the word list and tone rule |
| `js/food.js:397` | 📷 Add photo | Kept | Fits the word list and tone rule |
| `js/food.js:399` | ＋ Log visit / 💾 Save visit | Kept | Fits the word list and tone rule |
| `js/food.js:400` | Cancel edit | Kept | Fits the word list and tone rule |
| `js/food.js:405` | Edit visit (tooltip, aria-label) | Kept | Fits the word list and tone rule |
| `js/food.js:406` | Delete visit (tooltip) | Kept | Fits the word list and tone rule |
| `js/food.js:410` | No visits logged yet. | Kept | Fits the word list and tone rule |
| `js/food.js:413` | Delete | Kept | Plain verb |
| `js/food.js:414` | ✏️ Fix details | Kept | Fits the word list and tone rule |
| `js/food.js:441` | Up to 4 photos per visit | Kept | Fits the word list and tone rule |
| `js/food.js:444` | Couldn't read that photo. Try a JPEG or PNG. | Kept | Names the next step |
| `js/food.js:465` | Couldn't save a photo. Please try again. | Changed → "Couldn't save a photo. Check your connection, then edit the visit to add it again." | Tone rule: no "Please"; the visit itself is saved |
| `js/store.js:167` | The demo's storage in this browser is full, so the photo wasn't saved. Photos have room to spare in online mode. | Kept | Fits the word list and tone rule |
| `js/food.js:499` | That visit was deleted | Kept | Fits the word list and tone rule |
| `js/food.js:503` | Visit updated ✏️ | Kept | Fits the word list and tone rule |
| `js/food.js:515` | Visit logged 🍴 | Kept | Fits the word list and tone rule |
| `js/food.js:532` | Visit deleted · Undo | Kept | Fits the word list and tone rule |
| `js/food.js:350` | That destination was deleted, so the visit can't come back | Kept | Fits the word list and tone rule |
| `js/food.js:354` | Visit restored ↩️ | Kept | Fits the word list and tone rule |
| `js/food.js:359` | Couldn't undo. Please try again. | Changed → "Couldn't bring the visit back. Check your connection, then log it again." | Tone rule: no "Please"; Undo is gone by then |
| `js/food.js:536` | Delete “X” and its {n} visit(s)? | Changed → "Delete “X” and its 3 visits?" / "…and its 1 visit?" / "Delete “X”?" | Real plurals |
| `js/food.js:539` | Deleted | Kept | Fits the word list and tone rule |

## Add / edit destination form (`js/food.js`)

| File:line | Text | Kept / Changed → new text | Why |
| --- | --- | --- | --- |
| `js/food.js:571` | Edit destination / Add a destination | Kept | Word list |
| `js/food.js:577` | Name · Can't be blank (tooltip) · Joe's Tacos (placeholder) | Kept | Fits the word list and tone rule |
| `js/food.js:579` | 🔎 Find address | Kept | Fits the word list and tone rule |
| `js/food.js:583` | Category | Kept | Fits the word list and tone rule |
| `js/food.js:585` | Status | Kept | Fits the word list and tone rule |
| `js/food.js:589` | Price · Your rating | Kept | Fits the word list and tone rule |
| `js/food.js:592` | Address · 123 Main St, Austin TX (placeholder) | Kept | Fits the word list and tone rule |
| `js/food.js:593` | 🔎 Find | Kept | Fits the word list and tone rule |
| `js/food.js:596` | Map pin — tap the map to drop / move it | Kept | Fits the word list and tone rule |
| `js/food.js:598` | ✕ Clear pin | Kept | Fits the word list and tone rule |
| `js/food.js:599` | 🧭 Near me | Kept | Fits the word list and tone rule |
| `js/food.js:603` | Pin emoji | Kept | Fits the word list and tone rule |
| `js/food.js:604` | Pin color | Kept | Fits the word list and tone rule |
| `js/food.js:606` | Tags (comma separated — they become your lists) · date night, cheap eats, patio | Kept | Fits the word list and tone rule |
| `js/food.js:608` | Website · https:// | Kept | Fits the word list and tone rule |
| `js/food.js:609` | Phone | Kept | Fits the word list and tone rule |
| `js/food.js:611` | Notes · Must-order dishes, parking tips, secret menu… | Kept | Fits the word list and tone rule |
| `js/food.js:612` | 💖 Favorite | Kept | Fits the word list and tone rule |
| `js/food.js:613` | 🔒 Only me: keep my notes and amounts spent private | Kept | Fits the word list and tone rule |
| `js/food.js:614` | Cancel · Save / Add | Kept | Plain verbs |
| `js/food.js:648` | Map unavailable offline. | Kept | Fits the word list and tone rule |
| `js/food.js:679` | Searching… | Kept | Fits the word list and tone rule |
| `js/food.js:698` | Type the destination's name first | Kept | Fits the word list and tone rule |
| `js/food.js:707` | Nothing called “X” in this map area. Zoom the small map out, or tap it to drop the pin. | Kept | Fits the word list and tone rule |
| `js/food.js:726` | Type an address or name first | Kept | Fits the word list and tone rule |
| `js/food.js:731` | No matches. Tap the map instead. | Kept | Fits the word list and tone rule |
| `js/food.js:813` | Couldn't reach the address search. Check your connection, or tap the small map to drop the pin. | Kept | Fits the word list and tone rule |
| `js/food.js:750` | Give the destination a name first | Kept | Fits the word list and tone rule |
| `js/food.js:761` | Website left out: use a normal web address like example.com | Kept | Fits the word list and tone rule |
| `js/food.js:764` | Saved ✨ | Kept | Fits the word list and tone rule |
| `js/food.js:770` | Destination added 🎉 | Kept | Fits the word list and tone rule |
| `js/food.js:798` | This browser can't share your location | Kept | Fits the word list and tone rule |
| `js/food.js:803` | Location is blocked. Allow it for this site in your browser settings to use Near me. | Kept | Fits the word list and tone rule |
| `js/food.js:804` | Finding your location took too long. Try again. | Kept | Fits the word list and tone rule |
| `js/food.js:805` | Couldn't find your location right now. | Kept | Fits the word list and tone rule |

## Departures board posts (saved feed text; `js/food.js`, `js/achievements.js`, `js/app.js`, `js/placeview.js`, `js/players.js`)

| File:line | Text | Kept / Changed → new text | Why |
| --- | --- | --- | --- |
| `js/app.js:104` | joined My Town | Kept | Fits the word list and tone rule |
| `js/food.js:513` | visited X (and had Y) | Kept | Fits the word list and tone rule |
| `js/food.js:768` | added to their wishlist: X / logged a new spot: X | Changed → "added a destination: X" (wishlist wording kept) | "spot" → destination; saved posts keep their text |
| `js/players.js:15` | Old saved posts "logged a new spot: X" | Changed → shown as "added a destination: X" (OLD_POSTS) | Saved text is untouched; only how it reads |
| `js/players.js:12` | Old saved posts "unlocked “X” (+N pts)" → completed the trip “X” ✈️ | Kept | F09 rewrite |
| `js/players.js:13` | Old saved posts "set a new goal: “X”" → planned a new trip: “X” | Kept | F09 rewrite |
| `js/players.js:14` | Old saved posts "joined Taste Quest" → joined My Town | Kept | F09 rewrite |
| `js/achievements.js:56` | completed the trip “X” ✈️ | Kept | Word list |
| `js/achievements.js:432` | planned a new trip: “X” | Kept | Word list |
| `js/placeview.js:83` | added to their wishlist: X | Kept | Fits the word list and tone rule |

## Wishlist (`js/wishlist.js`)

| File:line | Text | Kept / Changed → new text | Why |
| --- | --- | --- | --- |
| `js/wishlist.js:26` | a friend (sender with no name) | Kept | Fits the word list and tone rule |
| `js/wishlist.js:31` | From {name} | Kept | Fits the word list and tone rule |
| `js/wishlist.js:32` | Added by you | Kept | Fits the word list and tone rule |
| `js/wishlist.js:34` | 🗺️ Show on map / No map pin yet | Kept | Fits the word list and tone rule |
| `js/wishlist.js:35` | ✅ Been there | Kept | Word list |
| `js/wishlist.js:36` | 🗑️ Remove | Kept | Fits the word list and tone rule |
| `js/wishlist.js:54` | Your Wishlist is empty. Mark a destination Want to try on the Food Map, or copy one from a friend's Passport. · 🗺️ Go to the Food Map | Kept | Fits the word list and tone rule |
| `js/wishlist.js:57` | {n} destination / destinations you want to try | Kept | Fits the word list and tone rule |
| `js/wishlist.js:81` | Marked ✅ Been there · Undo | Kept | Fits the word list and tone rule |
| `js/wishlist.js:82` | Couldn't save that. Check your connection and tap Been there again. | Kept | Fits the word list and tone rule |
| `js/wishlist.js:95` | Put back on your Wishlist ↩️ | Kept | Fits the word list and tone rule |
| `js/wishlist.js:96` | Couldn't put it back. Mark it Want to try on the Food Map. | Kept | Fits the word list and tone rule |
| `js/wishlist.js:101` | Remove “X” from your Wishlist? · button: Delete | Changed → button "Remove" (question kept) | The button now matches the question and the row's 🗑️ Remove |
| `js/wishlist.js:106` | Removed from your Wishlist | Kept | Fits the word list and tone rule |
| `js/wishlist.js:107` | Couldn't remove it. Check your connection and tap Remove again. | Kept | Fits the word list and tone rule |
| `js/wishlist.js:15` | Your private notes couldn't load right now | Kept | Fits the word list and tone rule |

## Trips (`js/achievements.js`, `js/fx.js`)

| File:line | Text | Kept / Changed → new text | Why |
| --- | --- | --- | --- |
| `js/achievements.js:13` | Categories: Food, Adventure, Health, Social, Skills, Creative, Life | Changed → Food, Drinks & coffee, Explore, With friends, Cook at home, Other (old categories on saved trips stay and are still offered) | Dan approved; a food passport needs food and travel kinds |
| `js/achievements.js:16` | 🌮 Taco Tour — Try 10 different taco spots. | Changed → 🌮 Taco Trail — Try 10 different taco destinations. | Dan approved; "spot" → destination |
| `js/achievements.js:17` | 🌶️ Spice Lord — Finish the hottest thing on a menu. | Changed → 🌶️ Hot Route (description kept) | Dan approved; quest-style name |
| `js/achievements.js:18` | 🍳 Breakfast Club — Log 5 breakfast spots. | Changed → 🍳 Early Departure — Log 5 breakfast destinations. | Dan approved |
| `js/achievements.js:19` | 🗺️ Explorer — Eat in 3 different neighborhoods in one week. (legs Neighborhood 1–3, category Adventure) | Changed → 🗺️ Neighbourhood Hop — Eat in 3 neighbourhoods in one week. (legs Neighbourhood 1/2/3, category Explore) | Dan approved |
| `js/achievements.js:20` | 🧑‍🍳 Home Chef — Cook a dish you've only had at a restaurant. (category Skills) | Changed → 🧑‍🍳 Home Port (category Cook at home) | Dan approved |
| `js/achievements.js:153` | ✈️ {done} of {n} trip(s) complete / ✈️ No trips planned yet | Kept | Word list |
| `js/achievements.js:121` | 🎯 In progress | Kept | Fits the word list and tone rule |
| `js/achievements.js:122` | ✈️ Complete | Kept | Word list |
| `js/achievements.js:123` | 🛬 Landing soon | Kept | Word list |
| `js/achievements.js:124` | All | Kept | Fits the word list and tone rule |
| `js/achievements.js:126` | Search trips… (placeholder) | Kept | Fits the word list and tone rule |
| `js/achievements.js:148` | All categories | Kept | Fits the word list and tone rule |
| `js/achievements.js:129` | Newest · Landing time · A–Z · Completed date | Kept | Word list |
| `js/achievements.js:132` | ＋ New trip | Kept | Fits the word list and tone rule |
| `js/achievements.js:172` | No trips yet. Plan one, or grab a starter: | Kept | Fits the word list and tone rule |
| `js/achievements.js:178` | No trips complete yet. Pick one and go! · All caught up! Every trip is complete. · Nothing landing in the next 3 days. · No matches. | Kept | Fits the word list and tone rule |
| `js/achievements.js:187` | Delete “X”? · Deleted | Kept | Fits the word list and tone rule |
| `js/achievements.js:207` | ✅ 12/11/2026 (completed date chip) | Changed → "✅ Dec 11, 2026" | Dates use month names |
| `js/achievements.js:208` | 📅 Dec 11, 2026 (landing time chip) | Kept | Already month-name |
| `js/achievements.js:212` | 🔄 {n} / {goal} destination(s) in {category} / tagged #{tag} | Kept | Fits the word list and tone rule |
| `js/achievements.js:217` | ✏️ Edit | Kept | Fits the word list and tone rule |
| `js/achievements.js:218` | 🎉 Replay | Kept | Fits the word list and tone rule |
| `js/achievements.js:219` | 🗑️ (delete; no text or aria-label) | Kept | Not a wording issue; noted for D4 (needs an accessible name) |
| `js/achievements.js:223` | Completes by itself from your Logbook · Trip complete / Completes by itself (aria) | Kept | Fits the word list and tone rule |
| `js/achievements.js:224` | Mark as not done · Complete! / Complete | Kept | Fits the word list and tone rule |
| `js/achievements.js:246` | Back in progress ↩️ | Kept | Fits the word list and tone rule |
| `js/achievements.js:289` | Edit trip / New trip | Kept | Fits the word list and tone rule |
| `js/achievements.js:294` | Title · Eat at 5 food trucks | Kept | Fits the word list and tone rule |
| `js/achievements.js:295` | Description · What does it take to complete? | Kept | Fits the word list and tone rule |
| `js/achievements.js:297` | Category (suggestions: the new list plus categories your trips already use) | Changed (suggestion list only) | An old category stays in the box and in the list |
| `js/achievements.js:298` | Landing time | Kept | Word list |
| `js/achievements.js:301` | 🔄 Track automatically from my Logbook | Kept | Fits the word list and tone rule |
| `js/achievements.js:304` | Count destinations by · Tag / Category · Which one · patio, Tacos… · Goal | Kept | Fits the word list and tone rule |
| `js/achievements.js:310` | Counts destinations marked ✅ Been there or 🏠 Common destination. It completes by itself when the goal is reached. | Kept | Fits the word list and tone rule |
| `js/achievements.js:313` | Legs (optional — finishing all of them completes the trip) | Kept | Word list: legs |
| `js/achievements.js:315` | ＋ Add a leg | Kept | Word list |
| `js/achievements.js:284` | A leg (placeholder) · Leg / Remove leg (aria-labels) | Kept | Word list |
| `js/achievements.js:317` | 🎨 Design the patch | Kept | Word list: patch |
| `js/achievements.js:319` | ▶ Preview | Kept | Fits the word list and tone rule |
| `js/achievements.js:321` | Emoji · …or type/paste any emoji or 1–2 letters | Kept | Fits the word list and tone rule |
| `js/achievements.js:325` | Shape (tooltips: circle, square, hexagon, shield, star, diamond) | Kept | Fits the word list and tone rule |
| `js/achievements.js:326` | Colors · From · To · Border | Kept | Fits the word list and tone rule |
| `js/achievements.js:334` | ✨ Shiny | Kept | Fits the word list and tone rule |
| `js/achievements.js:338` | 🎬 Completion animation | Kept | Fits the word list and tone rule |
| `js/fx.js:7` | 🎉 Confetti · 🎆 Fireworks · 🌧️ Emoji rain · ✨ Star burst · 🌈 Rainbow · ⚡ Shake & glow · 🚀 Takeoff | Kept | Fits the word list and tone rule |
| `js/fx.js:11` | 🌀 Trophy spin | Changed → "🌀 Patch spin" | Word list: the badge is a patch |
| `js/achievements.js:340` | 🔔 Play a chime | Kept | Fits the word list and tone rule |
| `js/achievements.js:342` | Cancel · Save / Create | Kept | Plain verbs |
| `js/achievements.js:369` | Your trip (preview title) | Kept | Fits the word list and tone rule |
| `js/achievements.js:406` | Give the trip a title first | Kept | Fits the word list and tone rule |
| `js/achievements.js:418` | Pick a tag or category to count | Kept | Fits the word list and tone rule |
| `js/achievements.js:429` | Saved ✨ | Kept | Fits the word list and tone rule |
| `js/achievements.js:433` | Trip planned 🧳 | Kept | Fits the word list and tone rule |
| `js/fx.js:123` | ✈️ Trip complete (celebration) | Kept | Word list |

## Travellers and the Departures board (`js/players.js`)

| File:line | Text | Kept / Changed → new text | Why |
| --- | --- | --- | --- |
| `js/players.js:32` | 🛫 Departures board | Kept | Word list |
| `js/players.js:33` | 🔄 Refresh | Kept | Fits the word list and tone rule |
| `js/players.js:36` | All · 📍 Destinations · 🍴 Visits · ✈️ Trips · 🧳 Planned | Kept | Fits the word list and tone rule |
| `js/players.js:39` | Boarding… (feed and list loading) | Kept | Word list |
| `js/players.js:42` | 🧳 Find a traveller | Kept | Word list |
| `js/players.js:43` | Find a traveller by name… (placeholder, aria-label) | Kept | Word list |
| `js/players.js:45` | No traveller by that name. | Kept | Fits the word list and tone rule |
| `js/players.js:62` | Someone (post by a deleted traveller) | Kept | Fits the word list and tone rule |
| `js/players.js:56` | 🔥 Give a fire / Remove your fire ({n}) (aria-label) | Kept | Fits the word list and tone rule |
| `js/players.js:69` | Nothing here yet. | Kept | Fits the word list and tone rule |
| `js/players.js:72` | Open {name}'s passport (avatar aria-label) | Kept | Word list |
| `js/players.js:87` | Couldn't save your 🔥. Try again. | Kept | Fits the word list and tone rule |
| `js/players.js:151` | Couldn't refresh. Try again. | Kept | Fits the word list and tone rule |
| `js/players.js:128` | (you) · demo (badge) | Kept | Fits the word list and tone rule |

## A traveller's Passport, `#/player/…` (`js/players.js`)

| File:line | Text | Kept / Changed → new text | Why |
| --- | --- | --- | --- |
| `js/players.js:164` | 🤷 Traveller not found. · Back | Kept | Word list |
| `js/players.js:178` | ← All travellers | Kept | Word list |
| `js/players.js:184` | Joined 12/11/2026 | Changed → "Joined Dec 11, 2026" | Canberra reads 12/11 as 12 November |
| `js/players.js:186` | ✏️ Edit passport | Kept | Word list |
| `js/players.js:189` | {n} trip complete / trips complete (stat) | Kept | Fits the word list and tone rule |
| `js/players.js:190` | {n} destination / destinations (stat) | Kept | Fits the word list and tone rule |
| `js/players.js:191` | {n} visits (stat, also for 1) | Changed → "1 visit" / "{n} visits" | Real plurals |
| `js/players.js:194` | 🎒 Souvenirs · No patches yet. | Kept | Word list |
| `js/players.js:197` | 🎯 Working on | Kept | Fits the word list and tone rule |
| `js/players.js:200` | 🗺️ Food map (section) | Kept | Section heading, not the page name |
| `js/players.js:202` | 📍 Destinations {n} / {shown} of {n} | Kept | Word list |
| `js/players.js:204` | Search name, address, tags, dishes… · Search destinations (aria) | Kept | Fits the word list and tone rule |
| `js/players.js:205` | All categories · Category (aria) | Kept | Fits the word list and tone rule |
| `js/players.js:206` | Any status · Status (aria) | Kept | Fits the word list and tone rule |
| `js/players.js:207` | Favorites, then top rated · Recently visited · Most visits · A–Z · Sort (aria) | Kept | Fits the word list and tone rule |
| `js/players.js:211` | 🛫 Recent departures | Kept | Word list |
| `js/players.js:212` | Recent departures couldn't load right now. | Kept | Fits the word list and tone rule |
| `js/players.js:213` | No departures yet. | Kept | Fits the word list and tone rule |
| `js/players.js:247` | No destinations match. / No destinations logged yet. | Kept | Fits the word list and tone rule |
| `js/players.js:252` | Open {name} / Open destination (card aria-label) | Kept | Fits the word list and tone rule |
| `js/players.js:272` | No description. | Kept | Fits the word list and tone rule |
| `js/players.js:273` | ✈️ Trip complete 12/11/2026 (patch popup) | Changed → "✈️ Trip complete Dec 11, 2026" | Dates use month names |
| `js/players.js:273` | Not complete yet | Kept | Fits the word list and tone rule |
| `js/players.js:276` | About {trip} / About patch (aria-label) | Kept | Word list |
| `js/players.js:288` | Open (map popup) | Kept | Fits the word list and tone rule |

## A friend's destination, read-only (`js/placeview.js`)

| File:line | Text | Kept / Changed → new text | Why |
| --- | --- | --- | --- |
| `js/placeview.js:43` | Your destination, as friends see it. / From {name}'s Logbook. | Kept | Word list |
| `js/placeview.js:43` | a traveller (owner with no name) | Kept | Fits the word list and tone rule |
| `js/placeview.js:46` | 💖 Favorite | Kept | Fits the word list and tone rule |
| `js/placeview.js:48` | Directions ↗ | Kept | Fits the word list and tone rule |
| `js/placeview.js:52` | 📝 Notes | Kept | Fits the word list and tone rule |
| `js/placeview.js:53` | 📖 History · {n} visit(s) · ${spent} | Changed → "1 visit · $12" / "4 visits · $40" | Real plurals |
| `js/placeview.js:60` | No visits logged yet. | Kept | Fits the word list and tone rule |
| `js/placeview.js:62` | 📌 Want to try | Kept | Word list |
| `js/placeview.js:75` | ✓ In your Logbook | Kept | Word list |
| `js/placeview.js:80` | Already in your Logbook | Kept | Fits the word list and tone rule |
| `js/placeview.js:84` | Added to your Wishlist 📌 | Kept | Fits the word list and tone rule |
| `js/placeview.js:87` | Couldn't add it. Please try again. | Changed → "Couldn't add it. Check your connection, then tap Want to try again." | Tone rule: no "Please" |
| `js/placeview.js:20` | Place (name of a copied destination with no name) | Changed → "Destination" | Retired word place → destination |

## Photos (`js/photos.js`)

| File:line | Text | Kept / Changed → new text | Why |
| --- | --- | --- | --- |
| `js/photos.js:63` | Open photo (aria-label) · Visit photo (alt) | Kept | Fits the word list and tone rule |
| `js/photos.js:65` | Remove photo (aria-label) | Kept | Fits the word list and tone rule |
| `js/photos.js:72` | 📷 Photo (popup title) | Kept | Fits the word list and tone rule |
| `js/photos.js:79` | Couldn't load the full photo | Kept | Fits the word list and tone rule |

## Demo seed data (`js/store.js`, demo mode only)

| File:line | Text | Kept / Changed → new text | Why |
| --- | --- | --- | --- |
| `js/store.js:229` | Maya 🦊 — Taco truck cartographer. | Kept | Fits the word list and tone rule |
| `js/store.js:230` | Leo 🐙 — Will drive 40 minutes for ramen. | Kept | Fits the word list and tone rule |
| `js/store.js:234` | Veracruz All Natural — Migas taco. That's it. That's the note. (visit: Migas x2) | Kept | Fits the word list and tone rule |
| `js/store.js:235` | Franklin Barbecue — Bring a chair. Get there at 7. | Kept | Fits the word list and tone rule |
| `js/store.js:236` | Ramen Tatsu-Ya — Tonkotsu original + bomb. (visit: Ol' Skool bowl) | Kept | Fits the word list and tone rule |
| `js/store.js:238` | Maya's trip: Taco Tour — Try 10 different taco trucks. | Changed → "Taco Trail" (description kept) | Matches the approved starter name |
| `js/store.js:239` | Leo's trip: Spice Lord — Finish a 10-pepper spicy bowl. | Changed → Hot Route | Matches the renamed starter |
| `js/store.js:241` | Maya's post: completed the trip “Taco Tour” ✈️ | Changed → “Taco Trail” | Matches her trip |
| `js/store.js:242` | Leo's post: visited Ramen Tatsu-Ya | Kept | Fits the word list and tone rule |
| `js/store.js:243` | Maya's post: added Franklin Barbecue to their wishlist | Kept | Fits the word list and tone rule |
| `js/store.js:194` | Log in first. (should never show) | Kept | Fits the word list and tone rule |

## Open questions

- ~~Leo's demo trip Spice Lord~~ renamed **Hot Route** in review.
