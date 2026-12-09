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
- **Specs (one tap, free):** "Fill in specs" posts brand, model, reference and a downscaled photo (≤1024 px JPEG) to the owner's free Cloudflare Worker (`worker/specs-worker.js`, URL in `SPECS_API` in `index.html`). The worker keeps the Google Gemini key (secret `GEMINI_KEY`, free AI Studio key, no billing, so it can never cost money), asks Gemini 2.5 Flash with Google Search grounding (free tier ≈500 grounded requests a day, shared by all users), falls back through other models and, when the daily limit is used up, to a model without search (marked "not checked on the web"; not cached). Grounded results are cached in KV (`CACHE`, optional) for 180 days per brand/model/ref, so popular watches never use the limit twice. Only the app's origin (and localhost) may call it. Sources are limited to sites Google actually searched. Opening the worker URL (add `?check`) shows whether the key works. The Worker is deployed by Cloudflare straight from this repo (Workers & Pages → Import a repository, root directory `worker`, config `worker/wrangler.jsonc`, name `watchbox-specs`), so pushing changes to `worker/` redeploys it; the owner couldn't paste code into Cloudflare's editor on the iPhone. A KV cache can be added later by putting the namespace id into `wrangler.jsonc` (`kv_namespaces: [{binding: "CACHE", id: …}]`). Only empty fields are filled.
- **Fallback:** under "Other ways" (and as the only option while `SPECS_API` is empty) the editor can hand the question to a free AI the person uses (`AIS`: Claude, ChatGPT, Gemini via paste, Perplexity) and "Paste answer" fills from its JSON reply. The owner wants everything free and no extra services such as Puter; scraping Google is not an option (blocked by the browser and against Google's terms).
- **Keeping users' data:** every person who opens the app gets their own private watch box on their own phone. In Safari alone (not installed) a notice asks them to Add to Home Screen, because iOS can clear Safari storage after 7 days without a visit. Installed, a notice reminds them to save a backup (from 3 watches if they never backed up, or 14 days after the last backup, when something changed; "Later" snoozes it for 7 days). The last backup date is in Profile (settings section). This state lives in `kv`/`meta`.
- **Smooth animation rules:** the droplet's animation frames only write styles (geometry is measured on touch, sync and resize); no filters on the icons; photos use `decoding="async"`. Springs are integrated in fixed 1/240 s sub-steps (stiff springs explode otherwise). A tap on a far item *glides* (the lens lifts where it is, travels lifted with a smoothed target so the start has no jolt, and lands on arrival); a drag *tracks* the finger; the spring response eases between the two modes. The page content for a newly selected tab or view is redrawn when the lens is nearly there (`select` returns the redraw; `onLand`), so the glide never drops a frame.
- **Refraction:** the lens contains a live copy of the bar (`.rep`: bar shape and cloned icons), aligned with the real bar and magnified ×1.1 around the lens centre, inside `.refr` which has an SVG filter (`#lgdefs`): a canvas-made displacement map bends the rim outward (the rim shows what is beyond it, so it reads as clear glass) with a slight red/blue split. Safari can't distort what is behind a page element (no `backdrop-filter: url()`), hence the copy. If frames get slow while the lens is up, `GlassBar.slow` switches the filter off.
- **Checking fluidity:** measure the lens position every frame in a headless browser for taps (near, far, skip one, same, rapid) and drags (slow, fast, tap-then-drag), at normal and 4× slowed CPU: no frame-to-frame acceleration spikes, lens visible for the whole glide, no stuck highlighted icon.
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

The owner wants the app to look and behave like a native iOS app (iOS 26, Liquid Glass). The native theme is the last `<style>` block in `index.html` and overrides the base styles.

- System font (SF via `-apple-system`), iOS system colours (grouped background #F2F2F7 / black, white / #1C1C1E cells, systemBlue accent), light and dark mode.
- The list pages have no big header: the toolbar sits at the top. The **Profile** tab (person-in-circle icon) holds the large title "My Watch Box", the **Collection price** cell (the sum of `paid` for Collection watches; tapping it expands each watch's price; no estimated value, no gain/loss) and counts per list (tap to open the list). When scrolled, `#navbar` is a soft blur band behind the toolbar on list pages, and a compact title bar on Profile.
- Toolbar: a blue glass round + on the left; on the right a glass view switcher (Slider / Grid / Photos) with the same droplet as the tab bar, a round glass search button (opens a search field across the toolbar) and a round glass sort button (Highest price, Newest first, Brand A–Z). Glass buttons swell when pressed. This toolbar is sticky: it stays at the top while scrolling, just under the compact title bar. Defaults on every open: Grid and Highest price.
- Cards are all the same size: white square photo area (photo fully visible, never cropped), brand and one-line model below, no price, no wear count. A "ghost" Add-watch card is always last.
- Bottom menu: Liquid Glass tab bar, icons only (Collection, Wishlist heart, Sold tag, Profile); there is no Settings tab; search lives in the top toolbar. It sits 24 px from the bottom edge and 16 px from the sides. The droplet engine (`GlassBar`, shared with the view switcher) uses spring physics: on touch it lifts into a clear glass lens (a separate `.lens` element above the icons, wider and taller than the bar, bright rim and a faint coloured edge) and glides under the finger, follows a drag with a jelly stretch, magnifies the icon beneath, and on release glides to the nearest item over about half a second while the lens slowly shrinks with an iOS-like bounce. Springs use Apple's response/damping terms via `K(response)`: glide 0.5 s / 0.8, release 0.55 s / 0.7, lift 0.4 s / 0.75, lens shrink 0.55 s / 0.62, finger follow 0.2 s / 0.9. The owner wants it to bounce like Apple's apps and found faster settings choppy and too quick. Animations run even when iOS Reduce Motion is on (the owner's choice); don't add `prefers-reduced-motion` rules back. The droplet and lens must have no CSS transitions (script moves them every frame). The bar stays full size while scrolling (the owner turned off the shrink-on-scroll). The menu must not move when switching tabs (pages are kept at least one screen tall).
- Settings (iOS Settings-style grouped list: currency, Backup save / restore, Share this app, Recently deleted) are shown inside the Profile tab, under the price and counts (`#settingsView` rendered with Profile).
- Watch page opens as a pushed screen from the right: round glass back button (chevron only) top left, glass Edit pill top right, brand above a large model title. Swiping from the left edge goes back. Specs are iOS inset grouped lists per section (Basics, Movement, Case, Strap / bracelet, My piece, Purchase, Notes, Sources): label on the left, value on the right in grey. Every field is always listed, empty ones with a light grey dash (the owner wants to see all specs).
- Edit mode: the Edit pill becomes a glass capsule with trash (red), ✕ and ✓ (blue glass; saves and returns to the watch page, no "Saved" message). It uses the same lens as the tab bar (`GlassBar` with `momentary:true`): the lens lifts over the pressed button, can slide between them, and the button under it runs on release. The back button and Edit pill swell when pressed. Fields are iOS form rows (label left, value right). A round-arrows button on the photo changes it; a red trash button removes it.
- Deleting asks in an iOS-style alert; deleted watches go to Recently deleted (restore, or delete forever with a second confirmation).
- iOS quirk: don't combine CSS masks or filters on cards inside the horizontal slider (Safari draws black blocks). Squircle masks only on the price cell, the hero photo and the alert.

**Tried and removed at the owner's request (don't re-add):** wear tracking, background removal on photos, estimated value, the "Based on" calibre field, dial description and colour fields, a background scheduled task that looked up specs.

## Working on it

Edit `index.html`, check the script parses (for example extract the last `<script>` and run `node --check`), test in a phone-sized headless browser if available, then commit and push to `main`. Tell the owner to close and reopen the Home Screen app to see the change.
