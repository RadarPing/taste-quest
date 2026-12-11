# My Town: what to test on the live site

Written 2026-12-10 after the push of `0489faf`; updated at the end of the alpha (live `main` = `4924002`). My Town was called Taste Quest until F02; the web address is unchanged. Use https://radarping.github.io/taste-quest/ on your iPhone in Safari, logged in to your real account. If something still looks old, pull down to reload.

Tick each box as you go. If anything is wrong, tell Claude the item's ID and what you saw.

## Must check (these tasks wait on you)

- [x] **B19: Drop pin here (iPhone).** Confirmed by Dan on 2026-12-10.
- [ ] **B12: the Firestore index (Firebase console).** Firestore Database → Indexes → Composite → Create index: collection `activity`, fields `uid` Ascending and `at` Descending, query scope Collection. When it shows **Enabled**, a player's page shows their recent posts instead of "Recent activity couldn't load right now". (The one-click link is under B12 in TASKS.md.)
- [ ] **P01: Photos.** On your iPhone, log a visit with **📷 Add photo** (take one or pick one). It shows on the visit; tap it to see it big. Ask a friend to open your page and that place: they see the photo too. Delete the visit, tap **Undo**: the photo comes back.
- [ ] **P02: Friends' accounts.** From Players, open a friend's page and tap one of their places: every visit and photo shows, with no Edit or Delete. Tap **📌 Want to try**: it's on your Food Map as a place you want to try. Try the search box on their places and **Find a player by name**.
- [ ] **Q15: 🔥 reactions.** On Players, tap a grey 🔥: it turns orange with a 1 and stays after a reload. A friend's 🔥 on the same post makes it 2 for both. Tapping yours again takes it back.
- [ ] **Q16: Live feed.** Keep Players open on the phone while someone (or you, on a computer) adds a place or logs a visit. The post appears within a few seconds, without a reload.
- [ ] **Q17: Only me.** Edit one of your places, tick **🔒 Only me**, save. You still see your notes and $ amounts. A friend opening that place sees no notes and no $ amounts.
- [ ] **Q19: Offline.** With signal, open Food, Achievements and Players once. Turn on Airplane mode, close the tab and open the site again: your places and achievements show. Log a visit: after a few seconds "📶 Saved on this device…" shows. Turn signal back on: the visit reaches a computer or a friend's phone.
- [ ] **Q14: Forgot password.** Log out. On the Log in tab, type your email and tap **Forgot password?**. The message "📧 If there's an account for … a reset link is on its way" shows. An email from Firebase arrives within a few minutes (check spam). Open its link, set a new password, and log in with it.

## Worth a quick look (all have automatic tests; this is the real phone and real data)

**Food map and diary**
- [ ] **Q04: Near me.** On the map, tap **🧭 Near me**. Safari asks for your location the first time; allow it. The map jumps to where you are. In the Add place form, **🧭 Near me** sets the pin to your spot.
- [ ] **Q02: Log visit from a pin.** Tap a pin on the map, then **＋ Log visit** in its popup. The place opens with "What did you have?" ready for typing.
- [ ] **Q01: Undo a deleted visit.** Delete a visit, then tap **Undo** on the message at the bottom within 5 seconds. The visit comes back.
- [ ] **Q08: Edit a visit.** In a place, tap ✏️ on a visit, change the dish, and tap **💾 Save visit**. It's updated, with no new post in the feed.
- [ ] **Q05: Clear pin.** Edit a place, tap **✕ Clear pin**, and save. The place leaves the map but keeps its address.
- [ ] **Q03: Filters are remembered.** Set a filter (for example a category), reload the page. The filter is still set. **Clear filters** resets it.
- [ ] **Q06: Categories.** Add a place with category typed as "food truck" or "FOODTRUCK". It's saved as "Food truck".
- [ ] **Q07: Stats on the phone.** The four numbers at the top of the food page sit in one row.
- [ ] **Q09: Unsaved changes.** Type in a place form, then tap outside it or ✕. It asks "Discard changes?". The same happens on My Profile if you tap another page in the menu after changing something.

**Achievements**
- [ ] **Q10: Automatic achievements.** Make a new achievement, tick **🔄 Track automatically from my food diary**, choose Tag or Category, pick one, and set a goal. The card shows "n / goal places". Mark one more matching place as Been there; when the goal is reached it unlocks with the celebration and one feed post.
- [ ] **Q11: Steps.** Edit an achievement's steps: one box per step, ✕ to remove, ＋ Add step. Rewording a ticked step keeps its tick.
- [ ] **Q12: Tab and sort are remembered.** Pick the Unlocked tab and a sort, leave the page, come back. They're still chosen.
- [ ] **Q13: Due soon.** Give an achievement a due date within 3 days. A pink number appears on 🏆 in the menu, and the **⏰ Due soon** tab lists it.
- [ ] **B20: Unlocked sort.** On the Unlocked tab, sorting A–Z puts them in A–Z order.

**Everywhere**
- [ ] **F01: My Profile.** My Profile in the menu (and your avatar, top right) opens your public page; **✏️ Edit profile** there opens the form.
- [ ] **F02: New look.** The site is called My Town and has the passport and airport look (navy and gold, yellow signs, boarding-pass cards), on both phone and computer. Nothing hard to read, including in dark mode.
- [ ] **Q18: Loading.** On a slow connection, pages show grey placeholder cards for a moment instead of a blank screen.
- [ ] **B18: Keyboard.** (On a computer only.) Tab to a place card or a leaderboard row and press Enter; it opens.

## Not checked anywhere yet (known limits)

- iPhone Safari may not ask "Leave site?" when you close the tab with unsaved profile changes (Q09). The in-app question works regardless.
- With two devices, an automatic achievement (Q10) unlocks on a device when it saves a place or opens Achievements, not instantly on both.
- The Due soon number (Q13) updates on the next tap after midnight, not exactly at midnight.
