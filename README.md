# Time After Time: display clock

A full-screen portrait clock for digital signage screens.

**Address for the screens:** http://clock.thepictureworks.com/ (GitHub Pages,
published from this repository's `main` branch; the `CNAME` file sets the
address).

It's deliberately plain http. The current players (Android 5.1.1, browser
from 2018) can't open the clock over https: Render's address fails with
`ERR_SSL_VERSION_OR_CIPHER_MISMATCH`, and Let's Encrypt certificates (GitHub
Pages, tenvito.com) aren't trusted before Android 7.1.1. Plain http needs
neither. Keep "Enforce HTTPS" switched off in the repository's Pages settings.

A copy also runs at https://tenvito-clock.onrender.com/ (a free Render static
site) for newer screens.

- **Irish time, always.** It shows Europe/Dublin time, summer time included,
  whatever time zone the screen itself is set to.
- **Checks the time.** At start-up and then every 5 minutes it compares the
  screen's clock with the web host's, and corrects it. Corrections are blended
  in, so the seconds never jump or repeat. The status reads SYNC after a good
  check and LOCAL when the host can't be reached.
- **Works offline.** With no connection it keeps running from the screen's own
  clock. Over https it also opens with no connection after one visit online:
  `sw.js` keeps a copy of the page on the screen. Browsers allow that only
  over https, so at the plain http address a screen that starts up offline
  can't load the clock.
- **Older Android players.** The page runs on Android 4.4 browsers and up, with
  no modern-only CSS or JavaScript. See the address note above for why the
  screens use plain http.
- **Not for search engines.** The page is marked `noindex` and nothing links to it.

## Changing the wording

Edit `CONFIG` in `index.html` (title, sponsor, footer, 24-hour, seconds) and
push to `main`. GitHub Pages publishes it within a minute or two. To update the
Render copy too, start a deploy of the `tenvito-clock` static site in Render:
this repository isn't linked to Render's GitHub app, so pushing alone doesn't
update it. Screens pick the change up the next time they load the page.

## Tests

```
node tests/clock.test.js
```

These tests check the Irish time against the time zone database every 15
minutes from 2024 to 2040, and minute by minute around each clock change. They
also check the time correction against a simulated host. Run them under any
`TZ`; the results must not change.
