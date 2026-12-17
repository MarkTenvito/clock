# Time After Time: display clock

A full-screen portrait clock for The Picture Works' signage screens, for when
there's no advertising to show. Black screen, the hour in white above the
minutes in Picture Works blue, the seconds in white below them (lined up on
the right), the day and date at the top, and the white Picture Works logo in
the bottom-right corner. The digits are tall and narrow with an even stroke,
after the iPhone's lock-screen clock, and the 1 has a small flag.

Everything, logo included, sits in one 720 × 1920 frame. On a screen of any
other size the whole frame is scaled to fit and centred.

**Addresses**

- http://clock.thepictureworks.com/ (GitHub Pages, published from this
  repository's `main` branch; the `CNAME` file sets the address)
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

- **Irish time, always.** It shows Europe/Dublin time, summer time included,
  whatever time zone the screen itself is set to.
- **Checks the time.** At start-up and every 5 minutes it compares the screen's
  clock with the clock of the server it came from (the `Date` header of a
  small request back to its own address) and corrects for any difference. If
  the server can't be reached it carries on with the screen's own clock.
- **Works offline.** With no connection it keeps running. Over https it also
  opens with no connection after one visit online (`sw.js` keeps a copy);
  browsers allow that only over https.
- **Older Android players.** Plain JavaScript and CSS that run on Android 4.4
  browsers and up.
- **Not for search engines.** The page is marked `noindex` and nothing links to
  it.

## Checking it

Add these to the end of the address:

- `?debug=1` shows whether the time check worked: TIME CHECKED, or SCREEN CLOCK
  ONLY when it couldn't reach the server.
- `?preview=21:42` shows a fixed hour and minute (the seconds keep ticking);
  `?preview=21:42:30` fixes the seconds too.

## Changing it

Small changes (12-hour clock, hiding the seconds or the date, how often it
checks the time):
edit `CONFIG` near the top of the script in `index.html`.

Design changes: edit `source/template.html`, then rebuild `index.html`:

```
python3 source/build.py
```

The build puts `source/inter-600.woff2` (Inter SemiBold, for the date),
`source/digits.woff2` (the digits) and `source/logo-white.png` into the page.
Both fonts are under the SIL Open Font License (`source/inter-LICENSE.txt`,
`source/sofia-sans-LICENSE.txt`).

The digits are their own small font, made by `source/make_digits.py` from
Sofia Sans Extra Condensed's variable font: drawn 1.84 times taller, every
digit the same width, and a 1 with a small flag and no foot. The upright
strokes come from weight 545 and the tops and bottoms from weight 300, so
after stretching they match and the digits don't look pulled. The stretch is
built into the font, so the page needs no CSS transforms. To change the
treatment (weights, stretch, the 1), rerun it with other values, then rebuild
the page:

```
pip install fonttools brotli skia-pathops
python3 source/make_digits.py "path/to/SofiaSansExtraCondensed[wght].ttf" --stretch 1.84
python3 source/build.py
```

`--one bar` gives a 1 that is a single plain stroke.

Pushing to `main` updates the GitHub address within a minute or two. To update
Render too, start a deploy of the `tenvito-clock` static site in Render: this
repository isn't linked to Render's GitHub app, so pushing alone doesn't update
it. Screens pick up the change the next time they load the page.

## Tests

```
node tests/clock.test.js
```

These tests check the Irish time against the time zone database every 15
minutes from 2024 to 2040, and minute by minute around each clock change. They
also check the time correction against a simulated server. Run them under any
`TZ`; the results must not change.
