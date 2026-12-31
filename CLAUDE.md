# Watch Quarter (until Dec 31 2026 My Watch Box): notes for Claude (keep this file to one page)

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
- After a change say: "Zavri appku úplne, aj z prepínača aplikácií, a otvor ju znova z plochy."

## What the app is
- Watch collection app for the owner's iPhone (Home Screen web app, iOS 26 / Liquid Glass look, UI in English). Single file `index.html`; offline via `sw.js`. Free on GitHub Pages: https://2dmdtvybgt-ui.github.io/My-watch-box/ (renamed Watch Quarter on Dec 31 2026; the address, `watchbox` in the data and the backups, and the label under the icon already on his phone stay the old ones: iOS never updates an added icon or its name). Logo: `icons/make.py`.
- Data only on the phone (IndexedDB `watchbox`). Save backup = one JSON file with **everything** the app remembers, Import brings it back in one tap (a new, empty app offers it on Home); a new setting goes into both (`exportBackup`, `importAll`), `tests/app.py everything` watches over it.
- Features: Home (with Pick today's watch), Collection / Wishlist lists (Sold opens from Collection's title; its Add watch also takes several watches from the Collection at once; a held watch opens a menu: share the photo, move, delete), watch page (Overview · Specs · Journal with the calendar of its wears and an accuracy chart), editor in the same three parts, Wrist log (calendar, wrist checks, Wrist time), Timegrapher (microphone, GPL port of tg, `LICENSE-tg`; atomic time, moon phase), warranty end, notifications (on trial; each with its own time), compare, backups, import of wrist log + Journal from a backup, Recently deleted (30 days).
- Spec lookup: Cloudflare worker `worker/specs-worker.js` (https://watchbox-specs.dapacut.workers.dev) with Gemini + Google Search; a lookup never overwrites what the owner typed. Limits: 20 paid lookups a day per address, 40 for everybody (`PER_DAY`, `ALL_DAY`). No test addresses: test the worker locally with made-up AI answers.
- Notifications: the phone plans them (`notePlan`), the worker knows only times and delivery addresses (KV `push:*`, cron every 15 min, its own keys made by the cron: never delete `push:vapid`), `sw.js` shows them. Live check: the worker's address with `?push` answers with a key.

## Hard rules
- Money: only the prepaid Gemini key ($10, $5 monthly cap, no auto-reload). Nothing else paid. Key only as Cloudflare secret `GEMINI_KEY`; never ask for keys or card details in chat. No scraping Google.
- Repo is public: never commit personal data.
- The page may reach only itself and the worker: a new outside address must be added to the Content-Security-Policy line in `index.html`.
- Work goes **straight into main** (`index.html`) since Dec 16 2026, 08:49. WB Beta (`beta/`) was removed on Dec 24 2026 at the owner's request.
- Never re-add what the owner removed (list in `docs/history.md`, "Tried and removed").

## How to work
- `git pull` first (another chat may commit). Push to `main` = publish (Pages ~1 min, worker redeploys).
- Deploy check: `sleep 60; gh api "repos/2dmdtvybgt-ui/My-watch-box/actions/runs?per_page=1" --jq '.workflow_runs[0]|.head_sha[0:7],.status,.conclusion'`
- **Tests (`tests/`, invented data, made-up service):** `node tests/worker.mjs`, `node tests/timegrapher.mjs`, `python3 tests/app.py [name]`, `python3 tests/screens.py ["320 light"]`; `APP=folder` tests another version. Before a push run those the change touches; a new screen or feature gets its line there. GitHub runs all of them after every push: „Testy aplikácie“ must be `success` too (a failure e-mails the owner).
- No package installs; github.io and the worker can't be reached from the shell (live check: WebFetch of the worker's address with a new dummy parameter says v5 and the lookups of today and yesterday; the published app opens in the cloud browser; SPB143J1 comes from the memory for free, a new watch costs a few cents).
- Watching the service: `service-check.yml` twice a day (doesn't answer, 30 of 40 lookups used, most failing = the owner gets an e-mail from GitHub); reasons in Cloudflare → Workers → watchbox-specs → Logs (7 days). GitHub stops the daily check after 60 days without a commit.
- **Never guess, always verify** (owner, Dec 20 2026): sizes, gaps and positions are taken from `docs/design.md` or the existing app and measured in headless Chrome before pushing. **The owner's iPhone is 430 × 932 (screenshots 1290 px wide), dark, blue accent: draw and measure there first**, then the other widths.
- **Margins inside a card are the same on all four sides, 16px** (owner, Dec 29 2026: "never again"; `docs/design.md`): run `tests/app.py margins` and `tests/screens.py "430 dark"` before every push that touches a layout, also for a part copied from another screen.
- **Design system: `docs/design.md` is mandatory for every edit/feature** (colours via vars, squircle radii 26/40/21/18, spacing 6–16px, `--ease` motion, iOS gestures: right-slide pages, swipe-left Delete, no flashes).
- New CSS: no raw vw/vh/env(safe-area) (use `var(--vw)`, `var(--sat)` etc., see design.md Orientation). New CSS goes before the last `</style>`; squircles via `-webkit-mask-box-image:var(--sq)`; one button height `--bh`; accent via `--acc` / `--accv` / `--accink`.
- **Buttons always like Profile Photo's (owner, Dec 20 2026):** filled squircle buttons `.avgrp` (height `--bh`, radius 26, accent fill, 17px semibold, side by side with 12px gap; red for destructive). Never list-style choice rows like the old Export Data sheet.
- Add one short line per change to `docs/history.md`, not here.

## Where we are (Dec 30 2026)
- QA plan closed (Dec 24). From the ideas of Dec 26 the owner picked 11, 7, 10B, 8, 4: all done and published Dec 27 (one line each in `docs/history.md`); the same morning he had the two-line names (11) and the new Timegrapher (4) taken back, only its chart in the Journal stays. Version before them: `b253041`. Not picked (yet): 1 accuracy on the wrist, 2 on your wrist today, 3 equal dials, 5 real size, 6 sold for, 9 colour by dial.
- The same day also **Pick today's watch** (his wish; button above the menu on Home, card with the draw, switch in Profile › Preferences; sizes in `docs/design.md`).
- Dec 29: the Wrist log's calendar is also in every watch's Journal, with only its own days (`CW`, `calHtml(all,S)`; sizes and taps in `docs/design.md`); the same day all cards got equal margins, and the buttons few kinds and sizes (`docs/design.md`, Buttons; not picked: segmented switches like the watch's parts, one answer to a press; swipe Delete must stay as it is). Dec 30: second round (main buttons 64, one grey `--btn`, on Home Wrist check is the blue one; words like Cancel and Done stay words).
- Not yet confirmed on the owner's iPhone: the menu of a held watch and moving to a new icon with one backup file (both Dec 31), the new buttons, the calendar in the Journal, **notifications (delivery is unverified there)**, Pick today's watch (above all pulling Home down), warranty in the calendar, five-icon menu, the accuracy chart in the Journal; older: calendar .ics via `x-safari-`, swipe-to-delete in the Journal, Timegrapher with a real watch, sticky part buttons in Safari, atomic clock swiper; Dec 20–24: scrolling inside `#scr`, tab swipe, name pencil, photo check, mic messages, 3 s offline open, field warnings, shrink-to-fit, no rotation, VoiceOver, "new version" notice, Content-Security-Policy, opening without a flash, quick ✓ after a photo, bigger tap areas, the question after a planned service.

## Next
- Refused by the owner (Dec 24 2026), don't do or propose again: larger system text (3.3), computer (3.4: Escape, low window, two windows). The QA plan is closed.
- If the owner misses something from WB Beta: its data stay in the phone until he deletes its icon. Bring the folder back (`git checkout 74abdff -- beta`), he saves a backup there and imports it in the app → Profile → Import; without internet the old icon opens even without the folder.
- GitHub's alert e-mails don't reach the owner yet (Dec 24): he checks github.com/settings/notifications (Default notifications email; System → Actions → Email, only failed workflows). When he has set it, send a test: a failing run on the branch `tests-setup` (it can't be deleted from here).
- Wait for the owner's feedback on the unconfirmed items above and fix what fails. Notifications don't arrive: he checks the phone's Settings → Notifications → Watch Box (its old name there), switches one off and on in Profile (a trial one comes at once); reasons in the worker's Logs (`push`, Apple's answer).
