# Taste Quest: what to test on the live site

Written 2026-12-10, after the push of `0489faf`. Use https://radarping.github.io/taste-quest/ on your iPhone in Safari, logged in to your real account. If something still looks old, pull down to reload.

Tick each box as you go. If anything is wrong, tell Claude the item's ID and what you saw.

## Must check (these tasks wait on you)

- [ ] **B19: Drop pin here (iPhone).** On Food Map & Diary, in Map view, drag the map so a spot is in the middle and tap **📍 Drop pin here** (top right of the map). The Add a food place form opens with a pin at that spot. Save it and check the pin shows on the food map. Delete the test place afterwards if you like.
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
- [ ] **B18: Keyboard.** (On a computer only.) Tab to a place card or a leaderboard row and press Enter; it opens.

## Not checked anywhere yet (known limits)

- iPhone Safari may not ask "Leave site?" when you close the tab with unsaved profile changes (Q09). The in-app question works regardless.
- With two devices, an automatic achievement (Q10) unlocks on a device when it saves a place or opens Achievements, not instantly on both.
- The Due soon number (Q13) updates on the next tap after midnight, not exactly at midnight.
