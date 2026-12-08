# My Watch Box

A small web app for keeping track of a watch collection: your collection, a wishlist and watches you've sold, with photos and full specs.

- **Private:** watches and photos are stored only on your own phone, inside the app. There is no account and no server.
- **Works like an app:** open the link in Safari, tap Share → Add to Home Screen.
- **Specs:** "Ask Claude for specs" opens Claude with a ready question. Claude searches the brand's website and trusted sources and replies with a code; paste it back and the empty fields fill in, with links to the sources.
- **Backup:** Settings → Save backup creates one file with all watches and photos. Restore it on any phone.

Everything is in `index.html` (with `sw.js` for offline use and `manifest.webmanifest` for the Home Screen icon). It is free to host on GitHub Pages.
