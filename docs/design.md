# Watch Quarter design system (follow for every edit and new feature)

Look: iOS 26 Settings / Liquid Glass. If unsure, copy what Apple does in its own apps, then reuse an existing class from `index.html` instead of inventing one.

## Colours (CSS variables only, never hex in new code)
- Page `--bg`, card `--card`, text `--ink`, secondary text `--muted`, separators `--line`, grey fills `--fill` / `--slot`.
- The phone's top bar (`theme-color`) has the page's colour: light #f2f2f7, dark #000 (Android and browsers; iOS ignores it). The start screen in `manifest.webmanifest` can have only one colour: black, so that it never dazzles at night.
- Accent `--acc` (text/icons), `--accv` (filled backgrounds), `--accink` (text on `--accv`). Light blue under a second action: `--tint` (14 % accent over `--card`, the same on the page and in a card) + `color:var(--acct)`. Grey: `--fill` inside a card or a question, `--card` on the page.
- Destructive: red fill `--del`, red text `--delt`; accent-coloured text on a tint `--acct`. Text needs at least 4.5 : 1 against its background in light and dark (large numbers and icons 3 : 1). In dialogs (`.cbox`, see-through grey) the accent text of the buttons is `--accd` and `--muted` is stronger there by itself (Dec 24 2026). Empty values („—“) are `--muted`. iOS switch on: accent `var(--accv)`.
- Everything works in light and dark (`light-dark()`).

## Shapes
- Corners are squircles: `-webkit-mask-box-image:var(--sq) 100 / Rpx` (+ `border-radius:0`). Only four sizes (Dec 22 2026): **34** cards, sections, lists, big photo; **26** buttons, search and other fields, info tiles; **21** photo tiles; **18** small things (thumbnails, calendar days). Where a mask can't be used (blur, sliders) the plain radius is R / 1.53 (34 → 22px). Sheets: top corners 26px.
- Round things (icon buttons, pills, switches): `border-radius:999px` / 50%.
- Round icon buttons: `.morebtn glass`, size `var(--bh)`, icon 24px. Button heights: 64px, `--bh` and 30px (see Buttons).
- Floating controls use `.glass` (blur 22px, 62% card, hairline border, soft shadow).

## Spacing
- Side margin of every page and sheet: `var(--mx)` (16px). Title row height `var(--th)`; the first card is 16px under the title on every page. Never raw 4vw/5vw margins.
- Page with a back button: back button and title (`.ltitle.hbt`) are two sticky rows with exactly Collection's numbers. At rest: first row 46px under the status bar, 16px to the title, 16px to the first card. Scrolled: 16px, 12px between the rows, blurred band 20px (`--sbgap`) under the title.
- Blurred band under a sticky header: if the last row holds the page title, 20px from the title's letters (baseline, `--tbl`), also with a round button beside it; if the last row is only buttons, 20px from their edge. Check every page with one measuring run after any change.
- Gaps: 6 / 8 / 10 / 12px (12 default between items). Between cards/sections 16px.
- **Margins inside a card (strict, owner Dec 29 2026): 16px on all four sides**, from the card's edge to the nearest box, picture or letter; small cards with a picture and a name (Wrist check, Save to a watch) 10px on all four sides. Every row in a card starts and ends at that same margin, so a button next to others takes its size from the same variable (the calendar sets its own `--bh` = one day). Only a list differs: its last row ends at the card's edge. Checked on every screen by `tests/screens.py` („uneven margins“) and in exact numbers for 320–440 px by `tests/app.py margins`.
- Section label above a card: 13px uppercase, `--muted`, 16px side inset (`.pghead h3`, `.bub h3`).
- Rows: min 44px tall (52px with subtitle), `.5px solid var(--line)` separator, none on the last row.

## Type
- Inter / system. Large title 34/41 bold (`.ltitle`). Body 17px. Secondary 15px. Small/labels 13px. Nothing smaller than 11px. A one-line text that could be cut on a narrow phone (320–375 px) goes into the `FIT` list in the script, which makes it just small enough.

## Motion
- Default easing `--ease` = `cubic-bezier(.32,.72,0,1)`, 0.28–0.35s. Springy pop (buttons, knobs): `cubic-bezier(.3,1.6,.5,1)`.
- Pressed buttons: `transform:scale(1.1)` on `:active`.
- Animate only transform/opacity/filter. Never animate on screen change, only on the user's action (no flashes).

## Gestures (all like iOS)
- Pushed page (Profile, Timegrapher Guide behind the round ? button): slides in from the right, Back button top-left, swipe from the left edge (≤24px) goes back.
- Sheets: slide up, grabber, swipe down / Done / tap above closes.
- Held watch (owner, Dec 31 2026; `#hold`, 0.4 s, moving 8px cancels): in Collection, Wishlist and Sold (cards and photos), on Home (cards, search results). The rest dims (.55 dark, .28 light), a copy of the card grows by 24px where it is (it moves only when the menu wouldn't fit), the menu (`.addmenu` look, 250px, rows 48px) stands 10px under it, over it when there is no room, on the side of the finger: Share photo, Move to the two other lists, Delete in `--delt`; among the photos the watch's name 13px above them. A move happens at once with Undo, Delete asks like everywhere. Not on rows of the Wrist log: Delete there would be unclear.
- Delete in lists: swipe row left → red rounded Delete button (`.jrow` / `.jin` / `.jdel`), row content slides to the card edge (clip on the card/list, not the row), cut by the card's round corners, Delete is 16px from the card's right side and as far from its bottom (and top) edge, tap Delete = delete at once + Undo toast.
- Tab pages: swipe left/right anywhere (except areas with their own sideways gesture) moves to the next/previous tab-bar item; page follows the finger, rubber-bands at the ends.
- Nothing in the app zooms, except a photo in the full-screen viewer (pinch up to 5x, double tap 2.5x, like iPhone Photos).
- Bulk delete: Edit → tick circles → red "Delete N" button; always asks first.
- Sideways sliders: own pointer swipe (not CSS scroll-snap, it sticks on iPhone); finger moves 1:1, release keeps velocity.
- Every change gets a toast; destructive ones offer Undo.

## Controls
- Switch: iOS 51×31 track, 27px white knob (`.mtsw`). Selects show as tiles with a chevron. 
- UI text in English, short, sentence case.
- **Buttons: as few kinds and sizes as possible (owner, Dec 29 2026).** `tests/screens.py` fails for a button of no kind or with another height, font or shape; a new class goes into its lists.
  - **Button** (owner rule since Dec 20): filled squircle, radius 26, 17px/600, side by side with a 12px gap, never list-style choice rows. 64px high for the main pair on a screen (Home, lists with the price, Timegrapher, bottom of a watch; owner, Dec 30 2026), otherwise `--bh`. Fills: accent (`--accv` + `--accink`) = the main action, light blue (`--tint` + `--acct`) = the second one, grey (`--btn` + `--ink`, one see-through grey for all, always a step lighter than what it lies on) = calm, red (`--del`) = deleting; Sold stays light. On Home Wrist check is the accent one, Add watch light blue (owner). An icon alone is a square of the same with a 22px icon (Sort, arrows, Today, + in Wrist check). Words that do something are buttons, not text (Clear positions, Delete photos, Keep as it is).
  - **Question** (`.cbtns`): Cancel grey on the left, the answer filled (accent, or red when it deletes).
  - **Chip**: capsule 30px, 15px/600, 11px at the sides; off = `--btn`, on = accent, + Add dashed; the field it opens (New type) is a chip too: no fill, 1.5px accent edge, grows with the text, font 16px drawn as 15px (`scale`), because under 16px the iPhone zooms in.
  - **Glass** = everything that floats (top bar, over a photo), `--bh` high: a circle with an icon or a capsule with a word (17px/600), one recipe for all; accent glass only for ✓. The camera's ✕ and Library are glass too, always dark. Compare and Add in the top right corner are ordinary filled Buttons (owner, Dec 29 2026).
  - **Text** 17px: 600 confirms (Done), 400 cancels, opens or is a row. Cancel, Done, Choose, Select all and Undo stay words (owner, Dec 30 2026: no icons instead of them).
  - Left as they were by the owner: swipe Delete (36px, radius 12, 16px/600), Month/Year and Most/Least worn (segmented control, 15px/600) and how each button answers to a press.
- Sticky bars: the blurred band ends 20px under the lowest button/title on every screen (one var `--sbgap:20px`, owner Dec 20 2026). At rest nothing on the page may lie under that band: a watch's photo starts exactly where it ends (owner, Dec 29 2026).
- Scrolling: the page itself never scrolls; `#scr` (fixed, wraps `<main>`) is the scroller, so the tab bar stays fixed (iOS 26 viewport bugs). Use `SCR.scrollTop` / `SCR.scrollTo`, never `window.scrollY` / `scrollTo`.
- Field warnings: red 13px note under the row (`.fwarn`), shown after leaving the field, hidden while typing; never blocks Save.
- Orientation: the app never turns. Phone in landscape (`max-height:500px`): `html.rot90/rot270` turns `body` back by 90° at portrait size; CSS uses `var(--vw/--vh/--lvh/--dvh)` instead of vw/vh and `var(--sat/--sab/--sal/--sar)` instead of `env(safe-area-inset-*)`; the first script maps touches, clicks, rects and innerWidth/innerHeight to the upright app and scrolls by itself while turned. Never write raw vw/vh/env() in new CSS.

## Accessibility (Dec 22 2026)
- Everything tappable reaches about 44px; a smaller-looking one gets the rest from an invisible `::after` (`--tp` = half of what `--bh` lacks to 44px; put a new button into the list at the end of the CSS). It must not reach into a neighbour.
- A question (`.confirm`, z-index 800) lies above everything, a message (`.toast`) above the pages and sheets of Profile; a test that opens one over a page checks with `a.seen(css)` that it can really be seen, because a tap in a test gets through (Dec 31 2026).
- A new sheet, dialog or page needs `role="dialog"` + a label and its open selector in `LAYERS` (index.html), so VoiceOver reads only the top one.
- Focus frame only with a keyboard (`html.kbd`). Animations always run (owner's choice): no `prefers-reduced-motion` rules.

## Tab bar and lists (Dec 27 2026, owner's pick 10B)
- Five icons, no labels: Home, Collection, Wishlist, Wrist log, Timegrapher. Sold is a list of Collection: title + chevron (`.lsw`, .56em, `--muted`) opens the menu `.vmenu.lsm` right under it (95% card, it lies over the price).
- Lists with ticks (Compare, Sold › Add watch › From Collection): `tickRow` in a `.cpick` card, circle 24px on the left, photo 56px, the action as a `.cgo` Button in the top right corner with the number of ticks; ticks stay while searching.
- Names on cards: always one line, a longer one ends with three dots (two lines were tried and removed). Text gaps in every watch card (Home and the lists): 12px top, 16px sides, 14px bottom, i.e. about 17px from the letters to the left and bottom edge, so the text sits well inside the rounded corner (owner, Dec 27 2026).

## Notifications and warranty (Dec 27 2026)
- Logo (owner's pick „D7“ of about 300 drawings, Dec 31 2026): a white bezel with W at 12 and Q at 6, two marks, the hour hand at 12, the minute hand at 3 (a quarter), a seconds hand, on #0063CF; made by `icons/make.py` (`logo.svg`, PNGs for the 8 accents = the light-mode fill of the accent and its ink). A watch without a photo shows the logo alive (`dial()`, `svg.dial`), 60 % of the tile, `--ink` on `--card`: white on dark, black on white like the phone, never in the accent (owner): all three hands show the phone's time and sweep smoothly, the bezel stands still (owner).
- Notes of the sections in Profile (owner, Dec 31 2026): never under the card. An ⓘ (`infoI`, `.ibtn`, 20px, `--acct`, 44px to tap) stands on the line of the section's heading, its right edge where the card's content ends (16px); it opens the text in a bubble (`.inote`: 300px wide, padding 16, radius 22, 15px, #2C2C2E dark / white light) 7px under it, above the heading when there is no room; a tap anywhere or a scroll closes it. Pages without a section heading (Import, the Export sheet) keep their note under the button.
- Profile › Notifications (owner, picked from ten drawings and three films, Dec 27 2026): one row for each kind, `.nrow` with its time (or Off) and a chevron, so a time always stands beside the name it belongs to. A tap opens the sheet of that one (`#nsheet`, the Wrist check sheet's look, as high as its content): grabber, title 28px (22px under 375px) + Done, a card with the switch (Every day / Before it’s due / When one is due), 12px, a card with the wheel. Wheel: numbers 24px, rows 38px, bar 38px with radius 12, hours and quarters of an hour; dimmed to 28% while it is off. A message lies above the sheet's top edge, never on the wheel. Texts: title up to 30 characters, one short sentence, watch by its model only.
- Reminder card on Home (`.notice.nwar`): photo 64px (radius 18), title 17px bold, text 15px, two `.avgrp` buttons (accent + grey `.avno`). One card at a time: install → Import backup (only while the app is empty) → warranty → backup.
- Chips under a date field (`.wyrs`): 30px high, one of them on = accent; the second row belongs to the field above (no line between them).

## Planned service (Dec 23 2026)
- Photo badge `.svcb` (Home, Collection, both views): dark capsule 28px (24px on photo tiles), 8px from the top left corner, wrench + `12 Jan`; almost a year away or more `Jan 2028`; on the day `Today`. Only watches in Collection.
- Wrist log calendar: service day = 22% accent tint + dot, not faded; rows `.svcr` under the month open the watch's Journal. Forward arrow and swipe work up to the last planned service.
- The day after, the app asks „Was the service done?“ (`svcAsk`, once a day until answered, only when nothing is open): Done = Last service, Not yet = a new date. Until then the Journal says „Service (planned)“ and nothing counts it as done (`svcDue`).

## Calendar on a watch's page (Dec 29 2026, owner)
- Order in the Journal: Wear (tiles, calendar), Accuracy, Notes, Timeline (or its empty card), the buttons Add entry / Add service date 16px under it (owner, Dec 31 2026); 48px from them to Sold / Delete watch.
- Journal › Wear: the two tiles, 10px, then the Wrist log's calendar, the same card and sizes, with only this watch's days and „N wears“. Today is filled only when the watch was worn today, else just its number is in the accent. Planned services stay in the Timeline.
- First tap on a day = +, the second one logs this watch at once. A worn day shows the row „Wrist check“ (swipe left = Delete), a second tap lets it go; the page goes up by itself so that 16px + the safe area stay free under the card. A sold watch opens on the last month it was worn; days after its sale are faded.
- After a wrist check only the tiles and the calendar are drawn again (`wearOnly`), so the title above doesn't blink. A planned service (from the Wrist log or a notification) opens the Journal scrolled to its row (`showSvc`).

## Accuracy chart (Dec 27 2026)
- One accent line 2.2px with 9px dots (2px ring in the card's colour), green wash 17% = the maker's range with its name in a free corner of the green (else under the chart), dashed ink line „Service“, at most 5 grid lines with numbers on the right, 12px texts. The number and date above it follow a tap.

## Timegrapher rate scale (Dec 23 2026, owner's pick 12A2)
- `.tgtrack`: five outlined pieces, all 5.5px high with a 1px outline and 4px gaps (beyond, ±15, ±5, ±15, beyond; grey, yellow, green); only the piece with the result is filled (`.on`); the marker is a 3 × 17px bar with a 2.75px cut-out. Number to scale 21px, scale to labels 27px (centre to baseline).
- The owner found 9–14px pieces too thick: keep it thin.

## Pick today's watch (Dec 27 2026, owner's pick)
- Button `#pkTab` (owner's pick of 50 drawings, Dec 31 2026): a glass pill in the middle, 12px above the menu (bottom 100px), `--bh` high (44px to tap); left part `.pkgo` (opens the card anywhere) = shuffle icon 21px in `--acct` + „Today’s watch“ 17px/600 in `--ink` + `.pkb` „Pick“ like a chip that is on (30px, 15px/600, accent; „Release“ while Home is pulled far enough); 20px from the left edge, 9 and 14px between them, 11px before the hairline; never a chosen watch in it (owner), right part `.pkno` 49px wide = ✕ 20px in `--muted` behind a hairline 20px high: hides it until tomorrow, with Undo in the message; a thicker glass than the menu's (.88 light, .9 dark), so the text is readable over any photo. Only on Home; it fades while Home is scrolled by 8px, searched or swiped away. Its own finger: up opens, down (behind the menu) hides it until tomorrow; pulling Home down 80px opens it too. Messages stand 12px above it (`body.in-home .toast`).
- Card `.pkc`: stands where the button was (bottom 100px), **solid background** #F2F2F7 / #1C1C1E (owner), as wide as everything on Home (16px from the display's edges), radius 34 (plain). The photo is the square of the watch page (70% of that width, at most 294px, mask 34), so 15% is left on each side of it (`--pkg`, 53.7px on a 390px phone); **the same gap is above the photo, beside it and under the buttons** (owner). Under the photo after 16px brand 15px, model 30px (a long one down to 20px, then two lines with three dots), the last time 15px, after 16px two `.avgrp` buttons as wide as the photo together.
- Motion: the card grows out of the button in .46s and shrinks back into it in .36s; the photos run 1.9s (Another 1.5s) and slow down; after Wear today the button shows the watch with a tick for 1.3s and leaves downwards.
