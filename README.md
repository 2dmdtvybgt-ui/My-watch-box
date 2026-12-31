# Watch Quarter

A small web app for keeping track of a watch collection: your collection, a wishlist and watches you've sold, with photos and full specs.

- **Private:** watches, photos, wrist log and Journal are stored only on your own phone, inside the app. There is no account.
- **What leaves the phone:**
  - Looking up specs sends that watch's brand, model, reference and photo to the app's lookup service (a small Cloudflare Worker, `worker/`), which asks Google Gemini with Google Search. A watch without a type is looked up by itself, without the photo.
  - Adding a service to the phone's calendar sends the watch's name and the date through the same service (on Android straight to Google Calendar).
  - Exchange rates and the atomic time are only downloaded.
- **Works like an app:** open the link in Safari, tap Share → Add to Home Screen.
- **Specs:** add a watch by photo, reference number or by typing the brand and model, and the empty fields are filled in from the brand's website and other trusted pages, with links to the sources. What you typed is never overwritten. The number of lookups a day is limited.
- **Backup:** Profile → Save backup creates one file with everything: watches, photos, wrist log, Journal and settings. In a new app tap Import backup and choose that file.

Everything is in `index.html` (with `sw.js` for offline use and `manifest.webmanifest` for the Home Screen icon). It is free to host on GitHub Pages.
