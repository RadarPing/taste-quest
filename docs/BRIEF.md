# My Town: brief and word list

Approved by Dan on 2026-12-11 (F03). Every screen, toast, feed post and test uses these words. If a later task needs a new word, add it here first and ask Dan.

## What My Town is

**My Town is a travel passport for your own town.** Collect stamps for the food and drink destinations you've been to, keep a wishlist of where to go next, plan trips, and see your friends' stamps, whether they're across town or across the world. No levels, no points, no leaderboard. Food and drink is the first chapter; more kinds of places join later, all on one map.

## Who it's for

Dan and a small group of friends who know each other: mostly in Austin, plus friends in Atlanta, Virginia Beach and Canberra. It isn't for strangers or the public, so the words can be warm and a bit playful. "Your own town" means each traveller's town, not only Austin.

## The four things you do

1. **Stamp:** stamp the destinations you've been to. Your top 3 are your **Best stamps**; a few special stamps and unlimited basic stamps go on the rest.
2. **Wish:** keep a **Wishlist** of destinations you want to try, your own or copied from a friend.
3. **Plan trips:** a **Trip** is a goal with legs and a landing time ("try 5 taco trucks by March"). Finishing one earns a **patch** for your **Souvenirs**.
4. **See friends:** the **Departures board** shows what friends are up to, and each traveller's **Passport** shows their stamps and destinations.

## Map data

- Real restaurant data comes from an OpenStreetMap snapshot, saved in the repo, one per friend city: **Austin**, **Atlanta and surrounding towns**, **Virginia Beach**, and **Canberra and surrounding towns** (Queanbeyan and the like).
- Adding or refreshing a city is repeatable: a city list in the repo plus one command (R01, R05).
- The app never queries Overpass live: the public server discourages use by websites and apps.
- Everywhere else, name search (F06, Nominatim) still finds an address and a pin anywhere in the world.

## Not yet

- Places beyond food and drink (later modules, then one combined map).
- Live map data, and paid place services (Google Places, Foursquare).
- The rest of the old Brainstorm list (fog-of-war map, rarity tiers, taste duels, and so on).

## Tone

The theme sits in the **nouns you see all the time**, with a little extra spice. **Buttons use plain verbs** ("Add", "Save", "Edit", "Log in"). **Errors and save messages are plain** and name the next step ("Email or password is wrong. Check both, or use Forgot password."). Never "Something went wrong" or "Please".

## Word list

| Today | My Town word | Example |
| --- | --- | --- |
| place | **destination** | "Add a destination", "Find a destination", "Maya has been to 12 destinations" |
| visit | **visit** (unchanged) | "Log a visit" |
| top 3 / rarest stays | **Best stamps** | "Your Best stamps" |
| player | **traveller** | "Find a traveller" |
| Players page | **Travellers** | |
| My Profile / player page | **Passport** | "My passport", "Maya's passport" |
| activity feed | **Departures board** | |
| list view / diary | **Logbook** | |
| Food Map & Diary (page title) | **Food Map** | |
| Achievements | **Trips** | |
| steps | **legs** | "Leg 2 of 5" |
| due date | **Landing time** | |
| done / unlocked | **Trip complete** ✈️ | |
| achievement badge | **patch**, kept in your **Souvenirs** | Separate from stamps (F13) |
| Want to try list | **Wishlist** | "Your Wishlist: destinations you want to try" |
| status: Been there | **Been there** | |
| status: Want to try | **Want to try** | |
| status: Regular spot | **Common destination** 🏠 | |
| status: Never again | **No return ticket** 🚫 | |
| loading | **Boarding…** | F10's airplane loader |
| log in / sign up | **Log in** / **Sign up** | Sign-up tagline: "Get your passport" |
| levels, points, XP, quest, unlocked | **(retired)** | Not shown anywhere (F09) |

## Trips and points (open question a)

Achievements become **Trips**. Points and "unlocked" are gone from the screen. Stored points stay in the data, unused, so F09 needs no rules change. The badge designer stays, and its badge is now the trip's **patch**.
