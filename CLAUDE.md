# My Town (project instructions for Claude Code)

This folder is **My Town** (called Taste Quest until F02, 2026-12-10; the repo, URL and internal names still say taste-quest), a static site (plain HTML/CSS/JS ES modules, no build step) hosted on GitHub Pages, with an optional Firebase backend. It is not the Album Walks project described in the parent folder's CLAUDE.md, so ignore those rules here.

## The task list is TASKS.md

All current work is planned and recorded in `TASKS.md`. Every session:

1. Read `docs/HANDOFF.md` (the latest snapshot: the alpha ended 2026-12-10, beta is next), then `TASKS.md` in full before doing anything else, including section 1 ("How to work from this file").
2. Continue the task marked **In progress**; otherwise start the first **Not started** task, in table order, whose dependencies are **Done**.
3. Work on **one task at a time**, follow its steps, and stay inside its scope.
4. A task is **Done** only after every "Done when" check passes and the full test suite (`python tests/run_tests.py`) passes.
5. Record it: Progress table (status, date, commit), the task's ticked checks, and a Work log row that says how it was verified.
6. Commit per task with the task ID first in the message. **Do not push** unless Dan asks: pushing `main` updates the live site.
7. Anything that needs the Firebase console or Dan's phone → status **Needs Dan**, with exact steps in the log.

Out of scope until Dan says so: anything from the review's Brainstorm section (fog-of-war map, rarity tiers, themes, restyling, etc.).

## Running

- Local: `python -m http.server 5173`, then http://localhost:5173 (ES modules need http, not file://).
- Demo mode: set `export const FIREBASE_CONFIG = null;` in `js/config.js`, but **never commit that change**. The test harness makes its own demo copy.
