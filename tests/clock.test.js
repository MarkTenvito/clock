// Run: node tests/clock.test.js
// Checks the clock's own code, lifted out of index.html between its markers.
// Run it with any TZ (e.g. TZ=Asia/Tokyo) — the answers must not change.
'use strict';
const fs = require('fs');
const path = require('path');
const assert = require('assert');

const html = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');
function block(name) {
  const m = html.match(new RegExp(`/\\* ${name}:start \\*/([\\s\\S]*?)/\\* ${name}:end \\*/`));
  assert(m, `marker ${name} not found`);
  return m[1];
}

let fakeNow = 0;
class FakeDate extends Date {
  static now() { return fakeNow; }
}

const load = () => new Function('Date', block('local-time') + block('time-check') + `
  function irishTime(ms) { return wallClock(ms, europeanOffsetMs(0, ms)); }
  return { irishTime, wallClock, europeanOffsetMs, EUROPEAN_ZONES, takeSample, currentOffsetMs,
           state: () => ({ targetOffsetMs, shownOffsetMs, offsetLow, offsetHigh }) };`)(FakeDate);

let failures = 0;
function check(name, fn) {
  try { fn(); console.log('ok  ', name); } catch (e) { failures++; console.log('FAIL', name, '\n     ', e.message); }
}

// 1. Irish time against the IANA time zone database (Node's ICU), every
//    15 minutes from 2024 to 2040, and minute by minute around each change.
check('Irish time matches Europe/Dublin, 2024-2040, every 15 min', () => {
  const { irishTime } = load();
  const fmt = new Intl.DateTimeFormat('en-GB', {
    timeZone: 'Europe/Dublin', hour: '2-digit', minute: '2-digit', second: '2-digit', hourCycle: 'h23',
  });
  const want = (ms) => fmt.format(new Date(ms));
  const got = (ms) => { const t = irishTime(ms); return [t.h, t.m, t.s].map((n) => String(n).padStart(2, '0')).join(':'); };
  let n = 0;
  for (let ms = Date.UTC(2024, 0, 1); ms < Date.UTC(2041, 0, 1); ms += 15 * 60000, n++) {
    assert.strictEqual(got(ms), want(ms), new Date(ms).toISOString());
  }
  for (let year = 2024; year <= 2040; year++) {
    for (const month of [2, 9]) {
      for (let day = 24; day <= 31; day++) {
        for (let min = -90; min <= 90; min++) {
          const ms = Date.UTC(year, month, day, 1, min, 7);
          assert.strictEqual(got(ms), want(ms), new Date(ms).toISOString());
          n++;
        }
      }
    }
  }
  console.log(`      (${n} moments compared)`);
});

check('the changes happen at 01:00 UTC on the right Sundays (2026)', () => {
  const { irishTime } = load();
  const hm = (ms) => { const t = irishTime(ms); return `${t.h}:${t.m}`; };
  assert.strictEqual(hm(Date.UTC(2026, 2, 29, 0, 59)), '0:59');  // 29 Mar, still GMT
  assert.strictEqual(hm(Date.UTC(2026, 2, 29, 1, 0)), '2:0');    // clocks go forward
  assert.strictEqual(hm(Date.UTC(2026, 9, 25, 0, 59)), '1:59');  // 25 Oct, still summer
  assert.strictEqual(hm(Date.UTC(2026, 9, 25, 1, 0)), '1:0');    // clocks go back
});

check('every zone in the European list matches the time zone database, 2024-2040', () => {
  const { wallClock, europeanOffsetMs, EUROPEAN_ZONES } = load();
  const zones = Object.keys(EUROPEAN_ZONES);
  assert(zones.includes('Europe/Sarajevo') && zones.includes('Europe/Dublin'));
  let n = 0;
  for (const zone of zones) {
    const fmt = new Intl.DateTimeFormat('en-GB', {
      timeZone: zone, weekday: 'long', day: 'numeric', month: 'long',
      hour: '2-digit', minute: '2-digit', second: '2-digit', hourCycle: 'h23',
    });
    const DAYS = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];
    const MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
    const want = (ms) => {
      const p = Object.fromEntries(fmt.formatToParts(new Date(ms)).map((x) => [x.type, x.value]));
      return `${p.weekday} ${p.day} ${p.month} ${p.hour}:${p.minute}:${p.second}`;
    };
    const got = (ms) => {
      const t = wallClock(ms, europeanOffsetMs(EUROPEAN_ZONES[zone], ms));
      return `${DAYS[t.dow]} ${t.day} ${MONTHS[t.month]} ` + [t.h, t.m, t.s].map((x) => String(x).padStart(2, '0')).join(':');
    };
    const moments = [];
    for (let ms = Date.UTC(2024, 0, 1); ms < Date.UTC(2041, 0, 1); ms += 3 * 3600000 + 7 * 60000) moments.push(ms);
    for (let year = 2024; year <= 2040; year++) {
      for (const month of [2, 9]) {
        for (let day = 24; day <= 31; day++) {
          for (let min = -150; min <= 150; min += 5) moments.push(Date.UTC(year, month, day, 1, min, 3));
        }
      }
    }
    for (const ms of moments) { assert.strictEqual(got(ms), want(ms), `${zone} ${new Date(ms).toISOString()}`); n++; }
  }
  console.log(`      (${zones.length} zones, ${n} moments compared)`);
});

// 2. The time check, against a simulated host whose clock is ahead of the
//    screen's by a known amount, with random network delays.
function simulate(trueOffset, samples, delays, seed) {
  const clock = load();
  let rand = seed;
  const random = () => ((rand = (rand * 16807) % 2147483647) / 2147483647);
  fakeNow = 1_800_000_000_000 + Math.floor(random() * 1000);
  for (let i = 0; i < samples; i++) {
    const sentAt = fakeNow;
    const out = delays[0] + random() * (delays[1] - delays[0]);
    const back = delays[0] + random() * (delays[1] - delays[0]);
    const hostAtAnswer = sentAt + out + trueOffset;
    const header = new Date(Math.floor(hostAtAnswer / 1000) * 1000).toUTCString();
    const answeredAt = Math.round(sentAt + out + back);
    clock.takeSample(sentAt, answeredAt, header);
    fakeNow = answeredAt + 2700;
  }
  return clock;
}

check('one answer: within half a second plus the network delay', () => {
  for (let seed = 1; seed < 200; seed++) {
    const c = simulate(3725.4, 1, [10, 120], seed);
    assert(Math.abs(c.state().targetOffsetMs - 3725.4) <= 500 + 240, `seed ${seed}: ${c.state().targetOffsetMs}`);
  }
});

check('five quick answers: within 0.3 s on an ordinary connection', () => {
  let worst = 0;
  for (let seed = 1; seed < 500; seed++) {
    const c = simulate(-61234.5, 5, [15, 80], seed);
    worst = Math.max(worst, Math.abs(c.state().targetOffsetMs - -61234.5));
  }
  console.log(`      (worst of 499 runs: ${Math.round(worst)} ms)`);
  assert(worst <= 300, `worst ${worst}`);
});

check('slow answers (over 3 s) are ignored', () => {
  const c = load();
  assert.strictEqual(c.takeSample(0, 3001, new Date(5000).toUTCString()), false);
  assert.strictEqual(c.takeSample(0, 2999, new Date(5000).toUTCString()), true);
});

check('a bad Date header is ignored', () => {
  const c = load();
  assert.strictEqual(c.takeSample(0, 50, 'not a date'), false);
  assert.strictEqual(c.state().offsetLow, null);
});

check('a jump in the screen\'s own clock starts the estimate again', () => {
  const c = simulate(1000, 5, [20, 60], 7);
  // The screen's clock is suddenly set 1 hour back: the host now looks 1 h ahead.
  const sentAt = fakeNow - 3_600_000;
  const header = new Date(Math.floor((sentAt + 30 + 1000 + 3_600_000) / 1000) * 1000).toUTCString();
  c.takeSample(sentAt, sentAt + 60, header);
  assert(Math.abs(c.state().targetOffsetMs - 3_601_000) <= 600, `${c.state().targetOffsetMs}`);
});

check('small corrections never make a second repeat or skip', () => {
  // The estimate moves 0.9 s back, or 1.5 s forward: both under 2 s, so blended.
  for (const change of [-900, 1500]) {
    const c = load();
    // A zero-delay answer sent half-way through the host's second pins the
    // estimate at exactly `change`.
    const hostSecond = Math.floor((2_000_000_000_000 + change) / 1000) * 1000;
    const sent = hostSecond + 500 - change;
    fakeNow = sent - 1000;
    c.currentOffsetMs();
    fakeNow = sent;
    assert(c.takeSample(sent, sent, new Date(hostSecond).toUTCString()));
    assert.strictEqual(c.state().targetOffsetMs, change);
    let last = fakeNow + c.currentOffsetMs();
    let prevSecond = Math.floor(last / 1000);
    for (let i = 0; i < 200; i++) {
      fakeNow += 250;
      const shownMs = fakeNow + c.currentOffsetMs();
      assert(shownMs > last, `time went backwards by ${last - shownMs} ms`);
      const second = Math.floor(shownMs / 1000);
      assert(second - prevSecond <= 1, `skipped a second (${second - prevSecond})`);
      last = shownMs;
      prevSecond = second;
    }
    assert.strictEqual(c.state().shownOffsetMs, change, 'never caught up');
  }
});

check('a big correction (over 2 s) applies at once', () => {
  const c = load();
  fakeNow = 2_000_000_000_000;
  c.currentOffsetMs();
  c.takeSample(fakeNow, fakeNow + 40, new Date(fakeNow + 3_600_000).toUTCString());
  fakeNow += 250;
  assert(Math.abs(c.currentOffsetMs() - c.state().targetOffsetMs) < 1);
});

console.log(failures ? `\n${failures} failed` : '\nall passed');
process.exit(failures ? 1 : 0);
