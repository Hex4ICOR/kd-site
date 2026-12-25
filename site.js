// knuckledown.app: opening and closing the rooms, the sample schedule, the venues, the taster and the emails.
// Every step changes at once, inside change() or step(). motion/site.js then plays the move, and may be missing.
(() => {
  const { live, sample, card, signUp, calendar, save, postcode, esc, lon } = window.KDVenues;
  const $ = id => document.getElementById(id), main = document.querySelector('main'), door = $('door');
  const { change, step } = window.KDMotion || { change: fn => fn(), step: fn => fn() };

  // ---- rooms ---------------------------------------------------------------------
  // A row or a small button opens its room. Back, and "Back to start", put it away in the same row again.
  // history.state: deep is how many rooms in from the front screen, at is the room it was in, y is how far down that room.
  history.scrollRestoration = 'manual';
  const starts = id => ($(id) || main).offsetTop;
  let place = { at: 'start', y: 0 }, from = starts('start'), wide = innerWidth;         // where you are, where that room starts on the page, and how wide the page is
  const mark = id => { main.dataset.at = id; $('home').hidden = id === 'start'; $('city').hidden = id !== 'start'; from = starts(id); wide = innerWidth; place = { at: id, y: scrollY - from }; };
  const back = to => scrollTo(0, starts(to.at) + to.y), pin = () => history.replaceState({ ...history.state, ...place }, '');
  const note = () => { if (door.hidden) { follow(); pin(); } };
  function open(id, was) {
    const el = $(id)?.matches('main > *') ? $(id) : $('start'), at = main.dataset.at;
    change(() => { shut(); was?.at ? back(was) : el.id === 'start' ? scrollTo(0, 0) : el.scrollIntoView(); mark(el.id); pin(); });
    (el.querySelector(`a[href="#${at}"]`) || el).focus({ preventScroll: true });                // the keyboard follows: into the room, and back to its row
  }
  // Whichever room crosses a line a third of the way down is the one you are in. The typeface or the venues can come in late
  // and move it. Then the page moves along, unless the browser has done so, and you see the same as before.
  // When a phone turns on its side, the page goes back to your place in the room.
  function follow() {
    if (main.hidden) return;
    const start = starts(place.at), line = innerHeight / 3;
    if (innerWidth !== wide) back(place); else if (start !== from && Math.abs(scrollY - start - place.y) >= 1) scrollBy(0, start - from);
    mark([...main.children].find(x => { const r = x.getBoundingClientRect(); return r.top <= line && r.bottom > line; })?.id || place.at);
  }
  document.addEventListener('click', e => {
    const a = e.target.closest('a[href^="#"]'); if (!a || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    const id = a.hash.slice(1), deep = history.state?.deep;
    e.preventDefault(); note();
    if (!door.hidden) { stop(); return change(() => { shut(); back(place); mark(place.at); }); }
    if (id === 'start' && deep) return history.go(-deep);
    history.pushState(id === 'start' ? { deep: 0 } : { deep: deep >= 0 ? deep + 1 : null }, '', id === 'start' ? location.pathname + location.search : a.hash);
    open(id);
  });
  addEventListener('popstate', e => open(location.hash.slice(1) || 'start', e.state));
  let rest = 0; addEventListener('scroll', () => { follow(); clearTimeout(rest); rest = setTimeout(note, 250); }, { passive: true });
  new ResizeObserver(follow).observe(main);

  // ---- the sample schedule, with made-up names -------------------------------------
  // Tap a free time to go on the list. Finish moves everyone up, as on the iPad.
  const day = ['11:00', '11:20', '11:40', '12:00', '12:20', '12:40', '13:00'], start = { '11:00': 'RB', '11:20': 'MK', '12:00': 'JD', '12:40': 'AS' };
  let list = { ...start }, now = '11:00';
  function seats() {
    const booked = day.filter(t => list[t] && t >= now), free = day.filter(t => !list[t] && t > now);
    $('rows').innerHTML = ['Now', 'Next', 'Then'].map((name, i) => { const t = booked[i];
      return `<div class="seat ${name.toLowerCase()}"><span class="label">${name}</span>${t ? `<span class="time" data-fly="t ${t}">${t}</span><b class="who" data-fly="p ${t}">${list[t]}</b>` : `<span class="time">${i ? '' : 'All done'}</span>`}</div>`; }).join('');
    $('free').innerHTML = `<span>${!booked.length ? 'Everyone has had their 15 minutes.' : free.length ? 'Free. Tap one to go on the list.' : 'Every time is taken.'}</span>` +
      (booked.length ? free : []).map(t => `<button type="button" data-t="${t}" data-fly="c ${t}"><span>${t}</span></button>`).join('');
    $('finish').textContent = booked.length ? 'Finish · show next' : 'Start again';
  }
  $('free').onclick = e => { const b = e.target.closest('button'); if (b) step(() => { list[b.dataset.t] = 'YOU'; seats(); if (!e.detail) $('finish').focus({ preventScroll: true }); }); };
  $('finish').onclick = () => step(() => {
    const left = day.filter(t => list[t] && t >= now);
    if (left.length) now = left[1] || '~'; else { list = { ...start }; now = day[0]; }
    seats();
  });
  seats();

  // ---- on to book.knuckledown.app ----------------------------------------------------
  // This page turns into the first frame of the page it opens, so the two feel like one. The markup is theirs (v.html and taster.html).
  // It turns back when the visitor comes back, or calls it off.
  const calm = matchMedia('(prefers-reduced-motion: reduce)'), foot = document.querySelector('body > footer');
  let going = 0;
  function leave(to, frame, other = '') {
    note();
    change(() => { door.innerHTML = frame; door.hidden = false; main.hidden = foot.hidden = true;
      $('home').textContent = other; $('home').hidden = !other; $('city').hidden = true; scrollTo(0, 0); });
    going = setTimeout(() => location.assign(to), window.KDMotion && !calm.matches ? 300 : 0);
  }
  function shut() { clearTimeout(going); if (door.hidden) return; door.hidden = true; main.hidden = foot.hidden = false; $('home').textContent = 'Back to start'; }

  // ---- away and back again --------------------------------------------------------------
  // While you are away, the browser keeps your place too. If it has to load the page again, your room is the first thing it draws.
  // If it kept the page, you come back to the same place in the same room. Safari on a Mac moves the page once more by itself, so a moment later it is put right.
  let left = place;
  addEventListener('pagehide', () => { left = place; history.scrollRestoration = 'auto'; });
  addEventListener('pageshow', e => {
    history.scrollRestoration = 'manual'; if (!e.persisted) return;
    const home = () => { back(left); mark(left.at); };
    if (!door.hidden) change(() => { shut(); home(); });
    requestAnimationFrame(home);
  });

  // ---- venues -------------------------------------------------------------------------
  const db = new URLSearchParams(location.search).get('demo') === '1' ? sample() : live, BOOK = $('all-venues').href;
  const link = v => { const u = new URL(BOOK); u.searchParams.set('v', v.slug); u.hash = encodeURIComponent(v.name); return u.href; };
  const short = d => new Date(d + 'T12:00:00Z').toLocaleDateString('en-GB', { weekday: 'short', day: 'numeric', month: 'short', timeZone: 'UTC' });
  async function venues() {
    let V; try { V = await db.list(); } catch (_) { return; }                         // the plain link stays
    const v = V.venues.find(x => x.days.length), d = v?.days[0];
    $('places').innerHTML = V.venues.map(x => card(x, V, link(x))).join('');
    $('places-msg').hidden = V.venues.length > 0;
    if (!V.venues.length) $('places-msg').textContent = 'No venues are open for booking just now. Check back soon.';
    $('next').textContent = !d ? 'Pick your venue, then a time' : `${d.day === V.today ? 'Today' : 'Next: ' + short(d.day)}, ${v.name}`;
  }
  $('places').onclick = e => { const a = e.target.closest('a'); if (!a || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    e.preventDefault(); const name = a.querySelector('b');
    leave(a.href, `<h1><small>Chair massage at </small><span data-fly="${esc(name.dataset.fly)}">${name.innerHTML}</span></h1><p>Loading…</p>`); };
  venues(); document.addEventListener('visibilitychange', () => { if (!document.hidden && door.hidden) venues(); });

  // ---- the free taster ------------------------------------------------------------------
  $('pc').oninput = $('pc').onblur = () => { $('pc-typed').textContent = $('pc').value.toUpperCase(); };
  $('office').onsubmit = e => {
    e.preventDefault();
    const at = postcode($('pc').value); $('pc-msg').textContent = at ? '' : 'Type the full postcode, like G2 1AL.';
    if (!at) return $('pc').focus();
    $('pc').value = at; $('pc').blur(); $('pc-typed').textContent = at;
    leave(e.target.action + '#' + encodeURIComponent(at), `<h1>Book a free taster</h1><section class="box"><div class="site"><b class="code" data-fly="at">${at}</b><span>Finding your times…</span></div><div></div><p></p></section>
      <footer class="fine"><p>Allow an hour in all. That covers setting up, two sessions, and packing away.</p><p>${foot.innerHTML}</p></footer>`, 'Change office');
  };
  // A reminder at 10:00 on the next working day, leaving out Christmas and New Year.
  const next = (() => { const d = new Date(lon().today + 'T12:00:00Z'); let day, n = 0; do { d.setUTCDate(d.getUTCDate() + 1); day = d.toISOString().slice(0, 10); n++; }
    while ([0, 6].includes(d.getUTCDay()) || /-12-2[5-8]$|-01-0[1-4]$/.test(day)); return { day, says: n === 1 ? 'tomorrow' : 'on ' + d.toLocaleDateString('en-GB', { weekday: 'long', timeZone: 'UTC' }) }; })();
  $('remind').textContent = 'Remind me ' + next.says;
  $('remind').onclick = () => calendar({ id: 'reminder', day: next.day, time: '10:00', minutes: 15, title: 'Book the free KnuckleDown taster', where: $('office').action,
    note: 'Two of your staff, 15 minutes each. Book at ' + $('office').action, ahead: 0 });

  // ---- a follow-up email, and our details -------------------------------------------------
  $('write').onclick = () => { const open = $('follow').hidden; $('follow').hidden = !open; mark(place.at); $('write').setAttribute('aria-expanded', open); if (open) $('mail').focus(); };
  $('follow').onsubmit = async e => {
    e.preventDefault();
    const email = $('mail').value.trim(), say = text => { $('mail-msg').textContent = text; };
    if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email)) { say('Check the email address.'); return $('mail').focus(); }
    if (!$('mail-on').checked) { say('Tick the box so we can email you.'); return $('mail-on').focus(); }
    const go = e.submitter || $('follow').querySelector('button'); go.disabled = true; say('Saving…');
    try {
      await signUp(email, $('mail-on').parentElement.textContent.replace(/\s+/g, ' ').trim(), 'knuckledown.app/#taster', document.referrer.slice(0, 300));
      $('follow').reset(); say(''); $('follow').hidden = true; $('write').hidden = true; $('sent').textContent = `Thanks. We will write to ${email}.`;
    } catch (_) { say('That did not save. Try again, or write to info@knuckledown.app.'); }
    finally { go.disabled = false; }
  };
  $('keep').onclick = () => save('KnuckleDown.vcf', 'text/vcard', ['BEGIN:VCARD', 'VERSION:3.0', 'N:;;;;', 'FN:KnuckleDown', 'ORG:KnuckleDown', 'X-ABSHOWAS:COMPANY', 'TITLE:On-site workplace massage',
    'TEL;TYPE=WORK,VOICE:+447413957414', 'EMAIL;TYPE=WORK:info@knuckledown.app', 'URL:https://knuckledown.app', 'END:VCARD'].join('\r\n'));

  // ---- where this page was left, or the room in its address, now that all of it is drawn ----
  if (history.state?.at) back(history.state); else if (location.hash) $(location.hash.slice(1))?.scrollIntoView(); else history.replaceState({ deep: 0 }, '');
  note();
})();
