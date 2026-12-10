// ---------------------------------------------------------------
// Backend config
// ---------------------------------------------------------------
// Leave FIREBASE_CONFIG as null to run in LOCAL DEMO mode:
//   - accounts + data live in this browser's localStorage only
//   - the "players" board shows everyone who signed up on THIS browser
//
// To get real logins + a shared multiplayer board, create a free
// Firebase project (see README.md → "Turn on multiplayer") and paste
// the web-app config object here, e.g.
//
// export const FIREBASE_CONFIG = {
//   apiKey: "AIza...",
//   authDomain: "your-project.firebaseapp.com",
//   projectId: "your-project",
//   storageBucket: "your-project.appspot.com",
//   messagingSenderId: "123456789",
//   appId: "1:123456789:web:abcdef"
// };
//
// (The Firebase web config is NOT a secret — it's safe to commit.
//  Your data is protected by the Firestore security rules in README.md.)
export const FIREBASE_CONFIG = {
  apiKey: "AIzaSyAUEO1N_48AY6ygM2FOR8foJveoblKMfyg",
  authDomain: "taste-quest-744cb.firebaseapp.com",
  projectId: "taste-quest-744cb",
  storageBucket: "taste-quest-744cb.firebasestorage.app",
  messagingSenderId: "242901889960",
  appId: "1:242901889960:web:f0ff9c94eda1c84364e39d",
  measurementId: "G-VG92L6SR3X",
};

// Where the map opens before you've logged any places.
export const DEFAULT_MAP_CENTER = [30.2672, -97.7431]; // Austin, TX
export const DEFAULT_MAP_ZOOM = 12;
