# My Watch Box: notes for Claude

The owner is a hobbyist, not a developer, and writes in Slovak: reply in Slovak, in plain words, and decide technical things for them. They never want to pay for anything (no Apple developer account, no paid APIs or services).

## What this is

A watch collection web app hosted free on GitHub Pages at https://2dmdtvybgt-ui.github.io/My-watch-box/ and installed on the owner's iPhone from Safari (Share → Add to Home Screen). Pushing to `main` publishes it; GitHub Pages updates in about a minute.

- `index.html`: the whole app (styles, layout, script). The UI text is in English.
- `sw.js`: offline support. Same-origin files are network-first, so updates show on the next open; bump `V` only if the cached file list changes.
- `manifest.webmanifest`, `icon-192.png`, `icon-512.png`, `apple-touch-icon.png`: Home Screen app.

## How it works

- **Storage is on the phone only:** IndexedDB database `watchbox` with stores `watches` (key = watch id), `photos` (key = photo id, value = image Blob) and `kv` (`prefs` = `{currency}`). A small shim (`localDb`, `localAssets`) mimics the old Claude artifact API, so the rest of the code calls `db.collection('watches').doc(id).set(...)` and `assets.upload(blob)`. Unused photos are removed by `cleanPhotos()`.
- **The Home Screen app and Safari have separate storage on iOS.** Restores must be done inside the Home Screen app.
- **Backup:** Settings → Save backup writes one JSON file `{app:'watchbox', v:2, prefs, watches, photos:{id: dataURL}}` (shared via the iOS share sheet). Restore from a backup file reads the same format (v1 files without photos also work).
- **Specs:** there is no AI inside the app (it would need a paid API key). "Ask Claude for specs" opens `claude.ai/new?q=…` with a ready question (also copied to the clipboard). Claude searches the brand's site and trusted sources and answers with a JSON code block; "Paste answer" reads the clipboard (or a paste box) and fills only empty fields, saving `specSources`, `specNote` and `specCheckedAt`.
- **Never commit personal data:** the repo is public. The owner's collection lives only on their phone and in their own backup file.

## Data fields per watch

- Basics: brand, model, ref, status (`collection` | `wishlist` | `sold` | `deleted`), produced
- Movement: caliber, movement (Automatic, Manual wind, Quartz, Solar, Spring Drive, Kinetic, Smartwatch), powerReserve (h), frequency (vph), hz (kept in sync: vph = Hz × 7200), jewels, functions
- Case: caseSize, thickness, lugWidth (mm), material, bezel, crystal, caseBack, waterResistance (m)
- Strap / bracelet: strap, clasp
- My piece: year, serial, condition, boxPapers, lastService
- Purchase: acquired, source, paid
- Other: notes, photo (photo id), created, updated; deleted watches also have prevStatus and deletedAt
- Sources: specNote, specSources (https URLs), specCheckedAt, shown in a "Sources" box on the watch page

## Design decisions the owner made (keep these)

- Inter font only. Dark graphite header titled "My Watch Box", centred, with a **Collection price** box: the sum of `paid` for Collection watches; tapping it expands each watch's price. No estimated value, no gain/loss.
- Under the header: a blue round + (#007AFF / #0A84FF) on the left; on the right a pill with Slider / Grid / Photos view icons and a round sort button (Highest price, Newest first, Brand A–Z). Defaults on every open: Grid and Highest price.
- Cards are all the same size: white square photo area (photo fully visible, never cropped), brand and one-line model below, no price, no wear count. A borderless "ghost" Add-watch card is always last.
- Bottom menu: a floating frosted-glass capsule, icons only (Collection, Wishlist heart, Sold tag, Settings gear) with a sliding highlight, plus a separate round search button. It sits 16 px from the bottom edge, the same as from the left and right.
- Settings tab: currency, Backup (save / restore), Share this app, Recently deleted.
- Watch page opens as a pushed screen from the right: small grey "‹ Collection" back button with a divider under it, brand and model, and an Edit pill. Swiping from the left edge goes back. Specs sit in dark rounded "bubbles" per category (Basics, Movement, Case, Strap / bracelet, My piece, Purchase, Notes) with 24 px padding.
- Edit mode keeps the header; the Edit pill becomes trash (red), ✕ and ✓ (save, back to the watch page, no "Saved" message). A round-arrows button on the photo changes it; a red trash button removes it.
- Deleting asks in a custom pop-up; deleted watches go to Recently deleted (restore, or delete forever with a second confirmation).
- iOS quirk: don't combine CSS masks or filters on cards inside the horizontal slider (Safari draws black blocks). Squircle masks only on the spec bubbles, the price box, the hero photo and the delete pop-up.

**Tried and removed at the owner's request (don't re-add):** wear tracking, background removal on photos, estimated value, the "Based on" calibre field, dial description and colour fields, a background scheduled task that looked up specs.

## Working on it

Edit `index.html`, check the script parses (for example extract the last `<script>` and run `node --check`), test in a phone-sized headless browser if available, then commit and push to `main`. Tell the owner to close and reopen the Home Screen app to see the change.
