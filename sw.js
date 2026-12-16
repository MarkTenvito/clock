/*
  Lets the clock open with no internet connection. After one visit online,
  a copy of the page is kept on the screen. The page is always fetched fresh
  when the network answers, so changes still reach screens; the kept copy is
  used when the network fails, or gives no answer within 4 seconds.

  Only page loads come through here. The clock's time checks are HEAD
  requests and always go to the network.
*/
var CACHE_PREFIX = 'clock-';
var CACHE = CACHE_PREFIX + 'v1';
var PAGE = self.registration.scope; // e.g. https://tenvito-clock.onrender.com/

function worthKeeping(response) {
  var type = (response && response.headers.get('Content-Type')) || '';
  return response && response.ok && response.type === 'basic' &&
    !response.redirected && type.indexOf('text/html') === 0;
}

function keep(response) {
  if (!worthKeeping(response)) return Promise.resolve();
  var copy = response.clone();
  return caches.open(CACHE).then(function (cache) { return cache.put(PAGE, copy); });
}

function keptPage() {
  return caches.match(PAGE).then(null, function () { return undefined; });
}

self.addEventListener('install', function (event) {
  event.waitUntil(
    fetch(PAGE, { cache: 'no-cache' }).then(keep).then(null, function () {})
      .then(function () { return self.skipWaiting(); })
  );
});

self.addEventListener('activate', function (event) {
  event.waitUntil(
    caches.keys().then(function (names) {
      // Other sites on this host keep their caches: only old clock copies go.
      return Promise.all(names.filter(function (name) {
        return name.indexOf(CACHE_PREFIX) === 0 && name !== CACHE;
      }).map(function (name) { return caches.delete(name); }));
    }).then(function () { return self.clients.claim(); })
  );
});

self.addEventListener('fetch', function (event) {
  var request = event.request;
  var accept = request.headers.get('Accept') || '';
  var isPageLoad = request.mode === 'navigate' || accept.indexOf('text/html') !== -1;
  if (request.method !== 'GET' || !isPageLoad) return;

  event.respondWith(new Promise(function (resolve) {
    var settled = false;
    function answer(response) {
      if (!settled && response) {
        settled = true;
        resolve(response);
      }
    }

    var timer = setTimeout(function () { keptPage().then(answer); }, 4000);

    fetch(request).then(function (response) {
      clearTimeout(timer);
      var saving = keep(response);
      try { event.waitUntil(saving); } catch (e) { /* older browsers: it still runs */ }
      answer(response);
    }, function () {
      clearTimeout(timer);
      keptPage().then(function (kept) { answer(kept || Response.error()); });
    });
  }));
});
