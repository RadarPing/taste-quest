# 🍜🏆 Taste Quest

A colorful, mobile-friendly website with two sections behind a collapsible top-left menu:

- **🗺️ Food Map & Diary**: log restaurants, food trucks, cafés and so on. You can switch between a **Map** view and a **List** view. Filters cover category, price, rating, status, tag and favorites. The list can be sorted and grouped by category, status, price, tag or rating. Each place has an address (with address search), a map pin, price level, rating, tags, notes, website and phone, plus a **visit history** (date, dish, cost, rating, note).
- **🏆 Achievements**: a to-do list where every item is a badge you design yourself (emoji, shape, gradient, border, shine). Each badge can have optional steps, points, a due date and category. Pick a **completion animation** (confetti, fireworks, emoji rain, star burst, trophy spin, rainbow, shake & glow, level up) and an optional chime. Points add up to levels.
- **👥 Players & Activity**: everyone's recent activity in one feed, a leaderboard, and a read-only page for each player showing their trophy case, food map and visits.
- **🙂 Profiles & login**: email/password accounts with a custom avatar, color and bio.

It's plain HTML, CSS and JS with no build step, so it runs straight from GitHub Pages.

---

## 1. Try it locally

ES modules need to be served over http, so opening `index.html` by double-clicking won't work. From this folder:

```powershell
npx serve .
```
or
```powershell
python -m http.server 8000
```

Then open the URL it prints.

Out of the box it runs in **🧪 Local demo mode**. Accounts and data are saved in your browser's localStorage, and two pretend friends (Maya and Leo) fill the players board. Each browser keeps its own data, so **other people can't see you yet**. Turn on multiplayer (step 3) for that.

## 2. Host it on GitHub Pages

1. Create a new repo on GitHub, for example `taste-quest`.
2. Upload everything in this folder: `index.html`, `css/`, `js/`, `README.md` and `.nojekyll`.
   ```powershell
   git init; git add .; git commit -m "Taste Quest"; git branch -M main
   ```
   ```powershell
   git remote add origin https://github.com/YOUR-NAME/taste-quest.git; git push -u origin main
   ```
3. On GitHub, go to the repo's **Settings → Pages → Build and deployment**. Set Source to **Deploy from a branch** and Branch to `main` / `(root)`, then click **Save**.
4. About a minute later the site is live at `https://YOUR-NAME.github.io/taste-quest/`.

## 3. Turn on multiplayer (free Firebase)

GitHub Pages only serves static files, so real accounts and a shared feed need a small backend. Firebase's free "Spark" plan covers this.

1. Go to <https://console.firebase.google.com>, click **Add project** and follow the steps (Analytics is optional).
2. **Build → Authentication → Get started → Sign-in method**: enable **Email/Password**.
3. **Build → Firestore Database → Create database**: choose **production mode** and any region.
4. In Firestore, open the **Rules** tab, paste the rules below and click **Publish**.
5. Go to **Project settings (⚙️) → Your apps → `</>` Web**, register an app and copy the `firebaseConfig` object.
6. Paste it into `js/config.js` in place of `export const FIREBASE_CONFIG = null;`. Then commit and push.
7. **Authentication → Settings → Authorized domains**: add `YOUR-NAME.github.io`.

The login screen will now say "🌐 Online mode". Everyone who signs up shows up on the players board.

### Firestore security rules

```
rules_version = '2';
service cloud.firestore {
  match /databases/{db}/documents {
    function signedIn() { return request.auth != null; }
    function owns()     { return signedIn() && resource.data.uid == request.auth.uid; }
    function creating() { return signedIn() && request.resource.data.uid == request.auth.uid; }

    // Profiles: anyone logged in can view; you can only write your own.
    match /profiles/{userId} {
      allow read: if signedIn();
      allow write: if signedIn() && request.auth.uid == userId;
    }
    // Places & achievements: viewable by players; only the owner edits.
    match /places/{id} {
      allow read: if signedIn();
      allow create: if creating();
      allow update: if owns() && request.resource.data.uid == request.auth.uid;
      allow delete: if owns();
    }
    match /achievements/{id} {
      allow read: if signedIn();
      allow create: if creating();
      allow update: if owns() && request.resource.data.uid == request.auth.uid;
      allow delete: if owns();
    }
    // Activity feed: append-only, posts only as yourself.
    match /activity/{id} {
      allow read: if signedIn();
      allow create: if creating();
    }
  }
}
```

> The Firebase web config isn't a secret. It's meant to ship in front-end code, and the rules above are what protect your data.

---

## File map

| File | What it does |
|---|---|
| `index.html` | Page shell: login screen, top bar, collapsible sidebar |
| `css/styles.css` | All styling, including light and dark themes and animations |
| `js/config.js` | **Your Firebase config** and the default map center (Austin) |
| `js/store.js` | Data layer: `LocalStore` (demo) and `FirebaseStore` (online) |
| `js/app.js` | Login, menu, routing (`#/food`, `#/achievements`, `#/players`, `#/player/<id>`, `#/me`) |
| `js/food.js` | Food Map & Diary |
| `js/achievements.js` | Achievements and the badge designer |
| `js/fx.js` | Celebration particles, the unlock card and the chime |
| `js/players.js` | Activity feed, leaderboard and player pages |
| `js/ui.js` | Shared helpers (modals, toasts, star and price widgets) |

## Customizing

- **Map start location**: set `DEFAULT_MAP_CENTER` in `js/config.js`.
- **Food categories and emoji**: edit `CATEGORIES` in `js/food.js`.
- **Badge emoji and colors, starter templates**: edit `EMOJIS`, `GRADIENTS` and `TEMPLATES` in `js/achievements.js`.
- **New celebration animation**: add an entry to `ANIMATIONS` in `js/fx.js`.
- **Theme colors**: edit the `:root` variables at the top of `css/styles.css`.

## Credits

Map tiles © OpenStreetMap contributors via Leaflet. Address search uses OpenStreetMap Nominatim, which is free but rate-limited, so please search gently.
