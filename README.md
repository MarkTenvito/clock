# Time After Time: display clock

A full-screen portrait clock for The Picture Works' signage screens, for when
there's no advertising to show. This is the "Precision Dial" design (approved
18 Dec 2026), on a deep blue-black background:

- the day and date at the top
- an analogue dial: a ring that fills in blue as each minute goes round, and a
  blue second hand that ticks once a second (one redraw a second, light work
  for old players)
- the time in tall digits below it, with a blue colon; the 1 is a plain stroke
- the white Picture Works logo at the bottom right, in line with the dial

Everything sits in one 720 × 1920 frame. On a screen of any other size the
whole frame is scaled to fit and centred.

**Addresses**

- http://clock.thepictureworks.com/ (GitHub Pages, published from this
  repository's `main` branch; the `CNAME` file sets the address)
- https://www.thepictureworks.com/clock/ (a copy in the TPW website's
  `public/clock/`, with an empty favicon line and its own `sw.js` page path;
  copy changes there by hand)
- https://tenvito-clock.onrender.com/ (a free Render static site, for newer
  screens)

The GitHub address is deliberately plain http. The current players (Android
5.1.1, browser from 2018) can't open Render's address
(`ERR_SSL_VERSION_OR_CIPHER_MISMATCH`), and they don't trust Let's Encrypt
certificates. Keep "Enforce HTTPS" switched off in the repository's Pages
settings.

## One file

`index.html` is the whole clock: the font and logo are built into it, and it
downloads nothing else. It can be copied to any web server, as long as the
server sends it as `text/html`.

- **Irish time by default.** It shows Europe/Dublin time, summer time included,
  whatever time zone the screen itself is set to (players on Wi-Fi often have
  the wrong one).
- **Other countries.** Add `?tz=` and a time zone to the address:
  `?tz=Europe/Sarajevo` for Bosnia and Herzegovina, `?tz=Europe/London`, and so
  on. The European zones follow the EU summer-time rule built into the page,
  so they need nothing from the player; any other zone uses the player's own
  time zone data. `?tz=device` uses whatever time zone the screen is set to.
  An unknown zone falls back to Irish time (and says so in the browser
  console).
- **Checks the time.** At start-up and every 5 minutes it compares the screen's
  clock with the clock of the server it came from (the `Date` header of a
  small request back to its own address) and corrects for any difference. If
  the server can't be reached it carries on with the screen's own clock.
- **Works offline.** With no connection it keeps running. Over https it also
  opens with no connection after one visit online (`sw.js` keeps a copy);
  browsers allow that only over https.
- **Older Android players.** Plain JavaScript (ES5) and prefixed CSS that run
  on old Android WebViews. The ring and hands are drawn on a canvas, at the
  screen's own resolution.
- **Not for search engines.** The page is marked `noindex` and nothing links to
  it.

## Checking it

Add these to the end of the address:

- `?debug=1` shows, at the bottom, whether the time check worked (TIME
  CHECKED, or SCREEN CLOCK ONLY when it couldn't reach the server) and which
  time zone is showing.
- `?preview=21:42` shows a fixed time; `?preview=21:42:30` fixes the seconds
  too. Worth checking: 00:00, 11:11, 14:11 and 23:59.

`window.TPWClock` is there for tests and for hosts with their own time:
`TPWClock.setTimeSource(function () { return epochMs; })` takes over the time
(an absolute Unix time in milliseconds; never add a time zone offset),
`TPWClock.getLocalParts(epochMs)` shows what the clock would display, and
`TPWClock.zone()` names the time zone in use.

## Changing it

How often it checks the time, and the default time zone: edit `CONFIG` near
the top of the script in `source/template.html`.

Design changes: edit `source/template.html`, then rebuild `index.html`:

```
python3 source/build.py
```

The build puts `source/clock-sans.woff2` and `source/logo-white.png` into the
page. TPW Clock Sans is TeX Gyre Heros (a Helvetica-style face, GUST Font
License, `source/clock-sans-LICENSE.txt`), cut down to the characters the
clock uses, given Helvetica Neue's line metrics so the digits sit exactly
where the design put them, and renamed as that licence asks. The players have
no Helvetica of their own, and Helvetica can't be built in.

Pushing to `main` updates the GitHub address within a minute or two. To update
Render too, start a deploy of the `tenvito-clock` static site in Render: this
repository isn't linked to Render's GitHub app, so pushing alone doesn't update
it. The TPW website copy is updated in that repository (a push to its `main`
publishes the whole site). Screens pick up the change the next time they load
the page.

## Tests

```
node tests/clock.test.js
```

These tests check the Irish time against the time zone database every 15
minutes from 2024 to 2040, and minute by minute around each clock change, and
every zone in the page's European list (Sarajevo included), date and time,
over the same years. They also check the time correction against a simulated
server. Run them under any `TZ`; the results must not change.
