# My Watch Box: notes for Claude (keep this file to one page)

Full history of every feature and design decision: `docs/history.md`. Open it only when a task needs a detail from it (search it, don't read it whole).

## How to answer (owner's rules, Dec 2026)
- Reply in Slovak, as short as possible: no intros, pleasantries or summaries, but understandable for a non-programmer. Decide technical things yourself.
- No code in the chat. After each change: 1–2 sentences on what was done + one sentence on how to try it.
- Verify current or niche facts online and cite them; say so if you can't. End with "Istota: Vysoká/Stredná/Nízka".
- Open only the files the task really needs.
- Minimise token use: search (grep) instead of reading whole files, no extra checks or re-reads, no subagents unless needed.
- If something fails twice, stop and propose a different approach.
- Before asking for approval of a stage, always list in plain words everything it contains (Dec 24 2026).
- Keep this file short (max one page); move details to `docs/history.md`.
- After a change say: "Zavri Watch Box úplne, aj z prepínača aplikácií, a otvor ho znova z plochy." (WB Beta likewise when the beta changed.)

## What the app is
- Watch collection app for the owner's iPhone (Home Screen web app, iOS 26 / Liquid Glass look, UI in English). Single file `index.html`; offline via `sw.js`. Free on GitHub Pages: https://2dmdtvybgt-ui.github.io/My-watch-box/ ("Watch Box"). Beta copy: `beta/` ("WB Beta", own data `watchbox-beta`).
- Data only on the phone (IndexedDB `watchbox`); backups as a JSON file. Main and beta have separate storage on iOS.
- Features: Home, Collection / Wishlist / Sold lists, watch page (Overview · Specs · Journal), editor in the same three parts, Wrist log (calendar, wrist checks, Wrist time), Timegrapher (microphone, GPL port of tg, `LICENSE-tg`; atomic time, moon phase), compare, backups, import of wrist log + Journal from a backup, Recently deleted (30 days).
- Spec lookup: Cloudflare worker `worker/specs-worker.js` (https://watchbox-specs.dapacut.workers.dev) with Gemini + Google Search; a lookup never overwrites what the owner typed. Limits: 20 paid lookups a day per address, 40 for everybody (`PER_DAY`, `ALL_DAY`). No test addresses: test the worker locally with made-up AI answers.

## Hard rules
- Money: only the prepaid Gemini key ($10, $5 monthly cap, no auto-reload). Nothing else paid. Key only as Cloudflare secret `GEMINI_KEY`; never ask for keys or card details in chat. No scraping Google.
- Repo is public: never commit personal data.
- The page may reach only itself and the worker: a new outside address must be added to the Content-Security-Policy line in `index.html`.
- Work goes **straight into main** (`index.html`) since Dec 16 2026, 08:49; the beta only when the owner asks.
- Never re-add what the owner removed (list in `docs/history.md`, "Tried and removed").
- Main vs beta differ only in: IndexedDB name, `localStorage` key (`wb-accent` / `wb-beta-accent`), app name and title (BETA capsule), icon paths, backup file name.

## How to work
- `git pull` first (another chat may commit). Push to `main` = publish (Pages ~1 min, worker redeploys).
- Deploy check: `sleep 60; gh api "repos/2dmdtvybgt-ui/My-watch-box/actions/runs?per_page=1" --jq '.workflow_runs[0]|.head_sha[0:7],.status,.conclusion'`
- **Tests (`tests/`, invented data, made-up service):** `node tests/worker.mjs`, `node tests/timegrapher.mjs`, `python3 tests/app.py [name]`, `python3 tests/screens.py ["320 light"]`; `APP=folder` tests another version. Before a push run those the change touches; a new screen or feature gets its line there. GitHub runs all of them after every push: „Testy aplikácie“ must be `success` too (a failure e-mails the owner).
- No package installs; github.io and the worker can't be reached from the shell (live check: WebFetch of the worker's address with a new dummy parameter says v5 and the lookups of today and yesterday; the published app opens in the cloud browser; SPB143J1 comes from the memory for free, a new watch costs a few cents).
- Watching the service: `service-check.yml` twice a day (doesn't answer, 30 of 40 lookups used, most failing = the owner gets an e-mail from GitHub); reasons in Cloudflare → Workers → watchbox-specs → Logs (7 days). GitHub stops the daily check after 60 days without a commit.
- **Never guess, always verify** (owner, Dec 20 2026): sizes, gaps and positions are taken from `docs/design.md` or the existing app and measured in headless Chrome before pushing.
- **Design system: `docs/design.md` is mandatory for every edit/feature** (colours via vars, squircle radii 26/40/21/18, spacing 6–16px, `--ease` motion, iOS gestures: right-slide pages, swipe-left Delete, no flashes).
- New CSS: no raw vw/vh/env(safe-area) (use `var(--vw)`, `var(--sat)` etc., see design.md Orientation). New CSS goes before the last `</style>`; squircles via `-webkit-mask-box-image:var(--sq)`; one button height `--bh`; accent via `--acc` / `--accv` / `--accink`.
- **Buttons always like Profile Photo's (owner, Dec 20 2026):** filled squircle buttons `.avgrp` (height `--bh`, radius 26, accent fill, 17px semibold, side by side with 12px gap; red for destructive). Never list-style choice rows like the old Export Data sheet.
- Add one short line per change to `docs/history.md`, not here.

## Where we are (Dec 24 2026)
- QA plan done: stage 1, stage 2, stage 3 points 1, 2 and 5 ("(3.1)", "(3.2)", "(3.5)" in `git log`, one line each in `docs/history.md`). Versions before: stage 3 `fa894f8`, stage 2 `f7fe0f1`, stage 1 `5f58eb2`.
- Confirmed on the owner's iPhone (Dec 24): time and battery are readable at the top in light mode.
- Not yet confirmed on the owner's iPhone: calendar .ics via `x-safari-`, swipe-to-delete in the Journal, Timegrapher with a real watch, sticky part buttons in Safari, atomic clock swiper; Dec 20–21: scrolling inside `#scr` (tab bar fixed), tab swipe, name pencil, photo check, mic messages, 3 s offline open, field warnings, shrink-to-fit; Dec 22: no rotation, VoiceOver, "new version" notice; Dec 24: photos, Timegrapher and calendar with the Content-Security-Policy, opening without a flash, quick ✓ after a photo, bigger tap areas, the question after a planned service.

## Next
- Refused by the owner (Dec 24 2026), don't do or propose again: larger system text (3.3), computer (3.4: Escape, low window, two windows). The QA plan is closed. Open question: WB Beta, remove after the data are moved?
- Owner moves Journal data from WB Beta to Watch Box: Beta → Profile → Save backup; Watch Box → Profile → Import wrist log and Journal from a backup file.
- GitHub's alert e-mails don't reach the owner yet (Dec 24): he checks github.com/settings/notifications (Default notifications email; System → Actions → Email, only failed workflows). When he has set it, send a test: a failing run on the branch `tests-setup` (it can't be deleted from here).
- Wait for the owner's feedback on the unconfirmed items above and fix what fails.
