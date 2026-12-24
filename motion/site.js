// Screen changes for the website (knuckledown.app), so it moves like the iPad app: a row or a small button grows into the
// room it leads to, its words travel to where they now belong, and going back puts the room away in the same row.
// A venue, or an office postcode, does the same into the first frame of book.knuckledown.app.
// site.js moves the page first, in one go. This file compares before and after and plays the difference,
// so nothing waits for a move, and the page works the same if these files are missing.
if (window.KDStage) window.KDMotion = (() => {
  const { ms, px, run, settle, come, go, see, reshape, travellers, arrive, watch } = window.KDStage;
  const main = document.querySelector('main'), sample = document.getElementById('sample'), page = 'page';
  const seen = el => { const r = el.getBoundingClientRect(); return r.width > 0 && r.bottom > 0 && r.top < innerHeight; };

  // What is on screen: the places, the ways into a room or a page by where they lead, and whatever could travel.
  function look(keep) {
    const all = q => [...document.querySelectorAll(q)].filter(seen), s = { at: main.hidden ? 'door' : main.dataset.at, ways: new Map(), people: new Map() };
    s.places = all('#start h1, #start a, .room, #door > *').map(el => see(el, keep));
    all('main a[href^="#"], .place[data-v], #office').forEach(el => s.ways.set(el.hash?.slice(1) && !el.dataset.v ? el.hash.slice(1) : el.dataset.v ? 'v ' + el.dataset.v : 'at',
      s.places.find(p => p.el === el) || see(el, keep)));
    all('[data-fly]').forEach(el => s.people.set(el.dataset.fly, see(el, keep)));
    return s;
  }
  // The whole screen as a panel, for a page that has none.
  const whole = () => { const shape = { left: '0px', top: '0px', width: px(innerWidth), height: px(innerHeight), backgroundColor: getComputedStyle(document.body).backgroundColor, borderRadius: '0px' };
    return { el: document.getElementById('door'), shape, show: () => { const g = document.createElement('div'); g.className = 'kd-ghost'; Object.assign(g.style, shape); document.body.prepend(g); return g; } }; };

  function play(was) {
    const now = look(); if (was.at === now.at) return;
    settle(page);
    // near is the side with the row or button on it, far is the side with the room.
    const lead = s => s.at === 'door' ? [...s.people.keys()].find(k => k !== 'kd') : s.at;
    const opens = was.ways.has(lead(now)), [near, far] = opens ? [was, now] : [now, was], key = lead(far), way = near.ways.get(key);
    const room = way && (far.at === 'door' ? far.places.find(p => p.el.matches('.box')) || whole() : far.places.find(p => p.el.id === key));
    const going = travellers(page, was, now), y = opens ? 14 : -14, [from, to] = opens ? [way, room] : [room, way];
    if (room) reshape(page, from, to);
    if (from?.ghost) {
      [[from.ghost, 1], [to.el, 0]].forEach(([el, offset]) => run(page, el, { borderColor: ['transparent'], offset: [offset] }, { duration: ms('screen'), fill: 'both' }));   // a small button's outline
      from.ghost.querySelectorAll('[data-fly]').forEach(x => { if (now.people.has(x.dataset.fly)) x.style.visibility = 'hidden'; });
    }
    was.places.forEach(p => { if (p !== from) go(page, p.show(), `translateY(${-y}px)`); });
    const parts = room ? [...to.el.children].filter(seen) : [];
    let beats = parts.reduce((n, el) => arrive(page, el, going, n, `translateY(${y}px)`), room ? 7 : 2);
    now.places.forEach(p => { if (p !== to && !parts.includes(p.el) && !p.el.contains(to?.el)) beats = arrive(page, p.el, going, Math.min(beats, 8), `translateY(${y}px)`); });
  }

  // The sample schedule: people and times travel to their new rows, whoever has finished leaves, and anyone new comes in.
  function look2(keep) {
    const s = { places: [], people: new Map() };
    sample.querySelectorAll('.seat [data-fly], #free button').forEach(el => s.people.set(el.dataset.fly, see(el, keep)));
    if (keep) sample.querySelectorAll('#free button').forEach(el => s.people.set('t ' + el.dataset.t, see(el.firstChild, keep)));
    return s;
  }
  function play2(was) {
    settle('seats');
    const now = look2(), going = travellers('seats', was, now);
    now.people.forEach(p => { if (!going.has(p.el)) come('seats', p.el, 3); });
    was.people.forEach((p, key) => { if (!now.people.has(key) && p.el.closest('.seat')) go('seats', p.show(sample), 'translateY(-14px)'); });
  }
  return { change: watch(look, play), step: watch(look2, play2) };
})();
