/* Walk every live surface against a running server (127.0.0.1:8177 serving the built
   app), assert the load-bearing honesty affordances, and screenshot each surface for
   eyeball review against the mockup. Run: node e2e/walk.mjs */
import { createRequire } from 'node:module';
const require = createRequire(import.meta.url);
let chromium;
try { ({ chromium } = require('playwright')); }
catch { ({ chromium } = require('/opt/node22/lib/node_modules/playwright')); }
import { existsSync, mkdirSync, readFileSync } from 'node:fs';
// The pane table, so this file is not a second authority over numbers the store owns —
// which is the sin `--rail-left` was deleted for. The width table and the floor beside it
// (WP-14.30) for the same reason: which pages reflow is the store's answer, not this file's.
import { PANES, SURFACE_WIDTH, MAIN_FLOOR_PX } from '../src/state/layout.js';
import { routeCite, DOSSIER_SECTIONS } from '../src/citations.js';
// The router's own table, for the same reason: an address this walk visits, and the surface a
// rail item reaches, are judged by the module that writes them rather than by a list here.
import { SURFACE_PATHS, parseHash, formatHash } from '../src/router.js';
// The site map and the trail, for the same reason again (WP-14.13): which places the rail
// offers, in what order, and what the crumbs say are the pure modules' answers, read here
// rather than written here.
import { navModel, flatItems, inHandFrom } from '../src/nav/navModel.js';
// The sidebar's own reshaping of the site map (Phase 17): which rows it draws as links.
import { sidebarView, drawnItems } from '../src/nav/sidebar.js';
import { barView } from '../src/journey/bar.js';
import { PAGE_KINDS, RECORD_KINDS } from '../src/record/kinds.js';
import { indexTerms } from '../src/glossary/lookup.js';
import { KNOWN_UNJUDGED, splitUnjudged } from './knownUnjudged.mjs';
// The faces and the nativity words, from the modules the surfaces read them from (WP-14.27).
import { FACES } from '../src/surfaces/drawingFaces.js';
import { NATIVITY_TERMS } from '../src/candidateOrder.js';
import { COAST_COARSE } from '../src/data/coastlines.js';
import { JOURNEY_WORDS, journeyState } from '../src/journey/journey.js';

const BASE = process.env.WB_URL || 'http://127.0.0.1:8177';
const SHOTS = new URL('./shots/', import.meta.url).pathname;
mkdirSync(SHOTS, { recursive: true });

// CHROMIUM if it is set, the pre-installed browser if this machine has one, otherwise
// Playwright's own — which is what a CI runner has after `playwright install chromium`.
// Naming a path that does not exist is how this refuses to run anywhere but here.
const EXEC = process.env.CHROMIUM
  || (existsSync('/opt/pw-browsers/chromium') ? '/opt/pw-browsers/chromium' : undefined);
const browser = await chromium.launch(EXEC ? { executablePath: EXEC } : {});
const page = await browser.newPage({ viewport: { width: 1680, height: 1000 } });
const failures = [];
/* COULD NOT EVALUATE, KEPT APART FROM BOTH VERDICTS (WP-13.4). A check whose PRECONDITION the
   server does not meet is not a pass and is not a failure: it is the third state this project
   names first, and collapsing it into either is the fake-pass or the false-accusation. The run
   exits 3 for it, which is the convention the rate limiter already uses at the foot of this
   file -- "an unjudged walk is not a green one". */
const unjudged = [];
const check = (name, cond) => { if (!cond) failures.push(name); console.log(cond ? ' ok ' : 'FAIL', name); };

/* A SURFACE IS REACHED BY ITS ADDRESS, NOT BY THE WORDS ON A RAIL BUTTON (WP-14.7).

   Every block below used to arrive by clicking the rail by its LABEL -- fourteen clicks
   spelling "The Kit", "Style Record", "Drawing Set" and the rest -- so renaming a rail item
   broke the walk in fourteen places that were never about the rail, and a label shared with a
   second button anywhere on the page made Playwright refuse the click. A place in this app IS
   a URL (WP-5.6: `router.js` writes it, `nav.go` pushes it), so this sets the hash exactly as
   `nav.go(surface)` would for a surface with no selection and lets the app take it from there.
   Whether the rail reaches every surface is still asserted -- once, by itself, in the loop
   after the Overview block -- rather than fourteen times as a side effect of getting somewhere.

   The address must be one the router WRITES: `parseHash` sends anything it cannot read to the
   Overview, so a mistyped path here would put a whole block on the wrong surface with nothing
   saying so. A malformed address is a FAIL, printed only when it happens. */
async function visit(hash) {
  const p = parseHash(hash);
  if (!SURFACE_PATHS[p.surface] || formatHash(p.surface, p.selection, p.params) !== hash) {
    const name = `visit(${hash}) names an address the router writes`;
    failures.push(name); console.log('FAIL', name);
  }
  // Wait for the hashchange the app listens to, then a frame, so the store has emitted and the
  // surface has rendered before the block reads it. Setting the hash it already holds is a
  // no-op, as `nav.go` to the place you are on is.
  await page.evaluate((h) => new Promise((resolve) => {
    if (location.hash === h) { resolve(); return; }
    const done = () => requestAnimationFrame(() => resolve());
    window.addEventListener('hashchange', done, { once: true });
    setTimeout(resolve, 3000);
    location.hash = h;
  }), hash);
  // The rail click waited for the shell it clicked in; this waits for the shell's surface pane.
  await page.waitForSelector('main', { timeout: 30000 }).catch(() => {});
}

/* A SCREENSHOT, AT THE WIDTH THE WALK OPENS AT OR AT SEVERAL (WP-14.7).

   `shot(name)` writes `<name>.png` at the launch viewport, which is the file every call wrote
   before this helper existed. `shot(name, [1280, 1440, 1680])` also writes `<name>-1280.png`
   and `<name>-1440.png`, resizing for each and putting the window back afterwards, so a
   package reading the shell at narrower widths does not change what any other block sees.
   The launch width keeps its unsuffixed name deliberately: widening a call never renames the
   file an earlier review was held against. */
const SHOT_WIDTH = page.viewportSize().width;
async function shot(name, widths = [SHOT_WIDTH]) {
  const vp = page.viewportSize();
  for (const w of widths) {
    if (w !== page.viewportSize().width) {
      await page.setViewportSize({ width: w, height: vp.height });
      await page.evaluate(() => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r))));
      await page.waitForTimeout(300);
    }
    await page.screenshot({ path: SHOTS + (w === SHOT_WIDTH ? `${name}.png` : `${name}-${w}.png`) });
  }
  if (page.viewportSize().width !== vp.width) {
    await page.setViewportSize(vp);
    await page.evaluate(() => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r))));
  }
}

/* A 429 must announce itself, not surface as a selector timeout thirty seconds later.

   The server allows 60 composing/checking calls an hour PER IDENTITY (HEAVY_CALLS_PER_HOUR
   in workbench/server/limits.py), and this walk spends several of them — so running it
   repeatedly against one server, which is exactly what iterating on it looks like,
   eventually exhausts the budget. What that looked like was `waitForSelector('svg[role=
   "img"]')` timing out on the Plan Workbench: a failure that reads as a broken sheet and is
   a spent quota. The limiter already says so honestly in its response body; nothing was
   listening. Restarting the server resets the window. */
let limited = null;
// THE PLACEMENT THE PAGE WAS SERVED, which is not the one the walk's own evaluate places (WP-14.4).
// An explicit solve on the bench runs the corrective rounds before it surfaces the sheet (WP-13.9),
// and the walk's probe posts a bare evaluate, which runs none -- so the two are different
// placements of one record, and a count read off one and held against the other measures the
// difference between them. The first version of the wall check did exactly that: 34 bodies drawn
// against 28 "served", every one of the 34 drawn from what the page was served.
let pageEvaluate = null;
page.on('response', (r) => {
  if (r.url().includes('/api/plan/evaluate') && r.status() === 200) {
    r.json().then((j) => { if (j && j.placement) pageEvaluate = j; }).catch(() => {});
  }
  if (r.status() === 429 && !limited) {
    limited = r.url();
    console.log('\nRATE LIMITED by the workbench server at ' + limited);
    console.log('  This walk is not failing on the code. The server allows 60 heavy calls');
    console.log('  an hour per identity and this run has spent them — restart the server');
    console.log('  (or wait for the window) and run again.\n');
  }
});

await page.goto(BASE, { waitUntil: 'networkidle' });
const overview = await (await fetch(BASE + '/api/overview')).json();

// The rail is addressed by its accessible name, and every read of it is scoped to it: since
// WP-5.6 the Overview offers doors carrying the same labels, so an unscoped getByRole would
// match two elements and Playwright would refuse both. The walk no longer CLICKS it to get
// anywhere (WP-14.7, `visit` above); the loop after the Overview block clicks every item once.
await page.waitForSelector('nav[aria-label="surfaces"]', { timeout: 15000 });
const rail = page.locator('nav[aria-label="surfaces"]');
/* THE RAIL IS THE SITE MAP (WP-14.13, PRD §F). It used to be asserted by its words —
   /Overview/, /Drawing Set/ — which is a second copy of labels the app wrote; the labels are
   glossary records' terms now and the places are `nav/navModel.js`'s. So the walk asks the
   same module what the rail must hold, from the glossary and the counts the server serves,
   and holds the rendered anchors to it: every place, in order, each an anchor to its own
   address, each labelled by its record, the style count the API's. */
const GLOSSARY_BODY = await (await fetch(BASE + '/api/glossary')).json().catch(() => null);
const LOOKUP = GLOSSARY_BODY && Array.isArray(GLOSSARY_BODY.terms) ? indexTerms(GLOSSARY_BODY) : null;
const TERM = (id) => (LOOKUP ? LOOKUP.term(id).term : undefined);
const INDEX = await (await fetch(BASE + '/api/search/index')).json().catch(() => ({ entries: [] }));
const NAME_OF = (cite) => ((INDEX.entries || []).find((e) => e.cite === cite) || {}).name || null;
// the sidebar's shape on a cold load (Phase 17), read again by the front door's block below
let VIEW0 = null;
await page.waitForFunction(() => {
  const n = document.querySelector('nav[aria-label="surfaces"]');
  return n && n.getAttribute('aria-busy') !== 'true' && n.querySelector('a[data-nav]');
}, null, { timeout: 15000 }).catch(() => {});
{
  /* Phase 17: the sidebar draws the site map reshaped (`nav/sidebar.js`) -- the front door as the
     wordmark, the house as stations whose blocked steps are words and not links, and Styles'
     own places only while the reader is among them -- so the expected anchors are that module's
     answer on a cold load, with no plan and no compose. */
  const model0 = navModel({
    lookup: LOOKUP, counts: overview.counts, glossaryCount: LOOKUP ? LOOKUP.count : null,
    inHand: inHandFrom(null, LOOKUP, (id) => NAME_OF(`style:${id}`)), place: { surface: 'overview', selection: {} },
  });
  const cold = journeyState({});
  const view0 = sidebarView(model0, { bar: barView(cold, { surface: 'overview' }), resume: cold.resume, surface: 'overview' });
  VIEW0 = view0;
  const expected = drawnItems(view0);
  const rendered = await rail.locator('a[data-nav]').evaluateAll((as) => as.map((a) => ({
    id: a.getAttribute('data-nav'), href: a.getAttribute('href'),
    label: (a.querySelector('span > span:not([data-step-n]):not([data-meta])') || a).textContent.trim(),
  })));
  check(`the glossary answered, so the rail's words can be judged (${LOOKUP ? LOOKUP.count : 'no'} records)`,
    Boolean(LOOKUP));
  check(`every place the site map names is in the rail, in its order (${rendered.length})`,
    rendered.length > 0 && JSON.stringify(rendered.map((r) => r.id)) === JSON.stringify(expected.map((e) => e.id)));
  const wrong = [];
  for (const e of expected) {
    const r = rendered.find((x) => x.id === e.id);
    if (!r) continue;
    if (r.href !== e.href) wrong.push(`${e.id} links ${r.href}, not ${e.href}`);
    // the front door is drawn as the wordmark, which names the product and not the page
    if (view0.home && e.id === view0.home.id) continue;
    if (e.termId && e.label && r.label !== e.label) wrong.push(`${e.id} reads "${r.label}", its record says "${e.label}"`);
    if (e.href && formatHash(parseHash(e.href).surface, parseHash(e.href).selection, {}) !== e.href) wrong.push(`${e.href} is not an address the router writes`);
  }
  check('each rail anchor links its own address and reads its own record' + (wrong.length ? ' -- ' + wrong.join('; ') : ''),
    wrong.length === 0);
}
const railText = await rail.innerText();
check('left rail shows live style count',
  (await rail.locator('a[data-nav="style"] [data-meta]').first().textContent().catch(() => '')).trim()
    === String(overview.counts.styles));
// The work-package numerals are gone: they read as an ordering while meaning build order,
// went 2,3,4,9,10,5… and two surfaces both wore ⑧. Nor may build history leak in as an id.
check('no work-package numerals or ids in the rail', !/[②③④⑤⑥⑦⑧⑨⑩⑪]/.test(railText)
  && !/\bWP-\d|\bOQ\s?\d|\boq\//.test(railText));

/* ⓪ THE FRONT DOOR (WP-14.14, PRD §J.1). Every sentence on it is a glossary record's and every
   figure is `/api/overview`'s, so every expectation below is READ from those two routes and none
   is typed here: the definition, the three readers and the five things it is not are
   `about-tdl`'s; the worked example and where it stops are `guided-example`'s; the inventory is
   `counts.by_rank`, row for row. `what_this_is` is still SERVED by the API -- other readers take
   it -- and is no longer the landing's paragraph, which is the half of the old check that
   moved. The map is held to `nav/navModel.js`'s own table here and in both directions in
   `src/frontDoor.test.mjs`; this block asks the page the one thing a node test cannot, that the
   drawn links are addresses the router writes. */
check('a cold load lands on the Overview', new URL(page.url()).hash === '' || /#\/$/.test(page.url()));
const termOf = async (id) => fetch(`${BASE}/api/glossary/${id}`)
  .then((r) => (r.ok ? r.json() : null)).then((b) => (b && b.term) || null).catch(() => null);
const aboutRec = await termOf('about-tdl');
const guidedRec = await termOf('guided-example');
await page.waitForSelector('main [data-about-definition], main [data-about] [data-missing]', { timeout: 30000 })
  .catch(() => {});
await page.waitForSelector('main [data-inventory] [data-rank]', { timeout: 30000 }).catch(() => {});
const ovText = await page.locator('main').innerText();
const front = await page.evaluate(() => {
  const m = document.querySelector('main');
  const q = (s) => m.querySelector(s);
  const qa = (s) => [...m.querySelectorAll(s)];
  const txt = (e) => (e ? e.textContent.replace(/\s+/g, ' ').trim() : null);
  return {
    definition: txt(q('[data-about-definition]')),
    readers: qa('[data-reader]').map(txt),
    isNot: qa('[data-is-not] li').map(txt),
    ranks: qa('[data-inventory] [data-rank]').map((d) => [d.dataset.rank, txt(d.querySelector('[data-figure]'))]),
    versionAttr: q('[data-ontology-version]')?.getAttribute('data-ontology-version') || null,
    versionText: txt(q('[data-ontology-version]')),
    guidedDef: txt(q('[data-guided-definition]')),
    guidedStop: txt(q('[data-guided-stop]')),
    guidedCites: qa('[data-guided-example] a[data-cite]').map((a) => a.getAttribute('data-cite')),
    stations: qa('[data-station]').map((d) => [d.getAttribute('data-station'),
      d.querySelector('[data-station-link]')?.getAttribute('href') || null]),
    cards: qa('[data-library-card]').map((d) => d.getAttribute('data-library-card')),
    hero: q('[data-hero]')?.getAttribute('data-hero') ?? null,
    entrances: qa('[data-entrance-link]').map((a) => [a.getAttribute('data-entrance-link'), a.getAttribute('href')]),
    // WP-14.17: the two lower sections' headings, as the term each h2 draws
    heads: ['data-inventory', 'data-is-not-section'].map((attr) => {
      const t = q(`[${attr}] h2 [data-term]`);
      return [attr, t ? t.getAttribute('data-term') : null, txt(t)];
    }),
  };
});
if (!aboutRec) {
  unjudged.push('the front door says what this is — GET /api/glossary/about-tdl did not answer, so '
    + 'the definition, the readers and what it is not have no record to be judged against');
} else {
  check('the front door says what this is in about-tdl\'s own definition', front.definition === aboutRec.definition);
  // Phase 17 (ruled 29 Oct 2026): the readers' paragraphs were marketing copy on an instrument and
  // the reader is one of them; they stay `about-tdl`'s, and the page no longer prints them
  check(`the readers' paragraphs are gone from the front door (${front.readers.length})`, front.readers.length === 0);
  check(`what it is not is about-tdl's is_not (${front.isNot.length})`,
    (aboutRec.is_not || []).length > 0
    && JSON.stringify(front.isNot) === JSON.stringify(aboutRec.is_not.map((s) => s.replace(/\s+/g, ' ').trim())));
}
const byRank = (overview.counts && overview.counts.by_rank) || {};
// the denominator first: an empty by_rank would make the equality below vacuous
check(`the inventory has rank rows to compare (${Object.keys(byRank).length})`, Object.keys(byRank).length > 0);
check('the inventory figures are counts.by_rank, row for row',
  front.ranks.length === Object.keys(byRank).length
  && front.ranks.every(([k, v]) => k in byRank && v === String(byRank[k])));
// WP-14.17: each lower section is headed by its record's own word, read from the API and not
// written here -- an absent record is unjudged, never a pass
for (const [attr, id] of [['data-inventory', 'front-door-holds'], ['data-is-not-section', 'front-door-is-not']]) {
  const want = await termOf(id);
  const got = front.heads.find((h) => h[0] === attr) || [];
  if (!want) unjudged.push(`the ${attr} heading — GET /api/glossary/${id} did not answer`);
  else check(`the ${attr} section is headed by ${id}'s word (${got[2]})`, got[1] === id && got[2] === want.term);
}
check(`the ontology version stays in main (${overview.ontology_version})`,
  front.versionAttr === overview.ontology_version && (front.versionText || '').includes(overview.ontology_version));
check('the search invitation stays in main',
  await page.locator('main').getByRole('button', { name: /Search the corpus/ }).count() > 0);
check('what_this_is is still served by the API and is no longer the landing\'s paragraph',
  typeof overview.what_this_is === 'string' && overview.what_this_is.length > 60
  && !ovText.includes(overview.what_this_is.slice(0, 60)));
if (!guidedRec) {
  unjudged.push('the worked example — GET /api/glossary/guided-example did not answer, so the '
    + 'example and where it stops have no record to be judged against');
} else {
  check('the worked example is guided-example\'s definition', front.guidedDef === guidedRec.definition);
  check('the worked example says where it stops, in the record\'s words (no tour past it)',
    typeof guidedRec.more === 'string' && front.guidedStop === guidedRec.more.replace(/\s+/g, ' ').trim());
  check(`the worked example links every record it cites (${front.guidedCites.join(', ')})`,
    (guidedRec.see || []).length > 0 && guidedRec.see.every((c) => front.guidedCites.includes(c)));
}
{
  /* Phase 17: the two-spine map is retired -- the sidebar is the map -- and the page draws the
     journey as five stations and the library as five cards, each held to the pure module that
     writes it: the stations to the journey's steps (a blocked one is not a link), the cards to the
     sidebar's own library rows. */
  const { JOURNEY } = await import('../src/journey/journey.js');
  check(`the stations are the journey's five steps, in order (${front.stations.map(([id]) => id).join(', ')})`,
    JSON.stringify(front.stations.map(([id]) => id)) === JSON.stringify(JOURNEY.map((j) => j.id)));
  const badStation = front.stations.filter(([, h]) => h && formatHash(parseHash(h).surface, parseHash(h).selection, parseHash(h).params) !== h);
  check('every station link is an address the router writes', badStation.length === 0);
  check(`the library cards are the sidebar's five library rows (${front.cards.join(', ')})`,
    JSON.stringify(front.cards) === JSON.stringify((VIEW0 ? VIEW0.library.rows : []).map((r) => r.id)) && front.cards.length > 0);
  check(`the hero plate is drawn, or refused by name, never assumed (${front.hero})`,
    front.hero !== null && front.hero !== 'failed');
  const door = Object.fromEntries(front.entrances);
  check('the two entrances go to reading a style and writing a house',
    parseHash(door.style || '').surface === 'style' && parseHash(door.brief || '').surface === 'brief');
  check('the style in hand is offered as a link, not opened',
    !!door['in-hand'] && parseHash(door['in-hand']).surface === 'style' && new URL(page.url()).hash.replace(/^#\/?$/, '') === '');
}
check('the front door remembers it was seen (prefs.seen["front-door"])',
  await page.evaluate(() => {
    try { return JSON.parse(localStorage.getItem('tdl-workbench-prefs') || 'null')?.seen?.['front-door'] === true; }
    catch { return false; }
  }));
await shot('overview', [1280, 1440, SHOT_WIDTH]);
{
  /* A LAPTOP IS 1280 px WIDE AND THE FRONT DOOR MUST FIT IT (PRD §I.12). The SHELL marks a page
     that reflows with `#root[data-reflow]`, from `state/layout.js`'s table since WP-14.30 (the
     shell's 1380 px floor that attribute used to release is gone; the width block at the foot of
     this file holds every surface to the table). Where the attribute is there, the page is judged
     as a reader meets it. Where it is not, the front door's OWN content is measured with the mark
     simulated, and the reader-facing half is reported unjudged by name rather than passed. */
  const vp = page.viewportSize();
  await page.setViewportSize({ width: 1280, height: vp.height });
  await page.waitForTimeout(400);
  const fit = await page.evaluate(() => {
    const root = document.getElementById('root');
    const released = root.hasAttribute('data-reflow');
    const measure = () => {
      const fd = document.querySelector('[data-front-door]');
      return {
        sideways: document.scrollingElement.scrollWidth - document.scrollingElement.clientWidth,
        own: fd ? fd.scrollWidth - fd.clientWidth : null,
      };
    };
    if (released) return { released, ...measure() };
    root.setAttribute('data-reflow', '');
    const m = measure();
    root.removeAttribute('data-reflow');
    return { released, ...m };
  });
  check(`the front door's own content fits 1280 px (${fit.own} px over, page ${fit.sideways} px over${fit.released ? '' : ', release simulated'})`,
    fit.own !== null && fit.own <= 1 && fit.sideways <= 1);
  if (!fit.released) {
    unjudged.push('the front door at 1280 px as a reader meets it — #root carries no data-reflow on '
      + 'the Overview on this tree, so the shell has not marked it a reflow page; '
      + 'the mark is the shell\'s (WP-14.30), and the content itself fits with it simulated');
  }
  await page.setViewportSize(vp);
}

/* EVERY RAIL ITEM REACHES ITS OWN SURFACE (WP-14.7). This is the rail's half of what the
   fourteen label clicks used to test in passing, and it is tested here on its own: each item
   rendered under nav[aria-label="surfaces"] is clicked once, in rendered order, and must move
   the address to one the router writes, be the one item the rail then marks current, and
   land somewhere no earlier item landed.

   WHICH SURFACE IS "ITS OWN" IS READ OFF THE ITEM, NOT OFF A LIST HERE. `Chrome.jsx` binds
   `aria-current` to `current === it.id` with the same `it.id` its onClick hands to `onGo`, and
   `current` is the surface `nav` parsed out of the hash -- so "this item and no other is
   current" says the hash parses to this item's surface. `Chrome.jsx` cannot be imported here
   (it is JSX over React), and a table of labels written into this file is the dependence this
   package removes. The distinct-address half does not read `aria-current` at all, so an item
   whose id lands on another item's surface fails whatever the marking says.

   The item already current proves nothing by being clicked -- a dead onClick on it passes --
   so the walk first moves to another surface the router knows and then clicks. It sits after
   the Overview block rather than inside the rail block above, because the Overview checks
   read the COLD LOAD and would otherwise read an address this loop had set. Nothing heavy
   mounts: no plan is loaded yet, so the bench and the Drawing Set fetch nothing but schema. */
{
  /* Re-cut at WP-14.13: the items are ANCHORS carrying `data-nav` now, and each is judged by
     its id and its own `href` rather than by its position — the style in hand grows its
     dossier's sections as children once its dossier is the page, so an index would point at a
     different item after that click. The one allowance is exactly that: on the in-hand style's
     own dossier the rail marks the section shown (`in-hand:identify`) rather than the style. */
  const ITEMS = 'nav[aria-label="surfaces"] a[data-nav]';
  const ids = await page.locator(ITEMS).evaluateAll((as) => as.map((a) => a.getAttribute('data-nav')));
  // the denominator first: an empty selection would make every assertion below vacuous
  check(`the rail offers surfaces to reach (${ids.length})`, ids.length > 0);
  const reached = new Map();
  // a station of the house is marked current as a STEP of the journey, every other place as a page
  const marked = () => page.locator(ITEMS).evaluateAll((as) =>
    as.filter((a) => ['page', 'step'].includes(a.getAttribute('aria-current'))).map((a) => a.getAttribute('data-nav')));
  for (const id of ids) {
    const item = page.locator(`${ITEMS}[data-nav="${id}"]`).first();
    if (['page', 'step'].includes(await item.getAttribute('aria-current'))) {
      const here = parseHash(await page.evaluate(() => location.hash)).surface;
      await visit(formatHash(Object.keys(SURFACE_PATHS).find((s) => s !== here && s !== 'style' && s !== 'kit'), {}, {}));
    }
    const wasCurrent = ['page', 'step'].includes(await item.getAttribute('aria-current'));
    const href = await item.getAttribute('href');
    const before = await page.evaluate(() => location.hash);
    await item.click();
    await page.waitForFunction((h) => location.hash !== h, before, { timeout: 5000 }).catch(() => {});
    await page.waitForFunction(([sel, k]) => [...document.querySelectorAll(sel)].some((a) =>
      ['page', 'step'].includes(a.getAttribute('aria-current'))
        && (a.getAttribute('data-nav') === k || a.getAttribute('data-nav') === `${k}:identify`)),
    [ITEMS, id], { timeout: 5000 }).catch(() => {});
    const after = await page.evaluate(() => location.hash);
    const got = parseHash(after);
    const on = await marked();
    const why = [];
    if (wasCurrent) why.push('it was current before the click, so the click could not be judged');
    if (after === before) why.push(`the address did not move from ${before || '(none)'}`);
    if (after !== href) why.push(`it links ${href} and landed on ${after || '(none)'}`);
    if (!SURFACE_PATHS[got.surface] || formatHash(got.surface, got.selection, got.params) !== after) {
      why.push(`${after || '(none)'} is not an address the router writes`);
    }
    if (on.length !== 1 || (on[0] !== id && on[0] !== `${id}:identify`)) {
      why.push(`the rail marks ${on.map((k) => `"${k}"`).join(', ') || 'nothing'} current`);
    }
    if (reached.has(after)) why.push(`"${reached.get(after)}" already reached ${after}`);
    reached.set(after, id);
    check(`the rail item "${id}" reaches its own surface (${after})`
      + (why.length ? ' -- ' + why.join('; ') : ''), why.length === 0);
  }
  // back where the old walk stood when it went to the bench: the Overview
  await visit(formatHash('overview', {}, {}));
}

// ⑦ Plan Workbench: load an example, wait for evaluation
// The walk used to land here on page load, so this surface was already mounted by the
// time it was addressed. It is reached by its address now, and only the surface in view is
// constructed — so wait for its own furniture before reaching for it.
await visit('#/workbench');
const example = page.getByRole('button', { name: 'tidewater-georgian-careful' });
await example.waitFor({ state: 'visible', timeout: 15000 }).catch(() => {});
if (await example.count()) await example.click();

/* THE EXAMPLE THE BENCH OFFERS DRAWS NOTHING, AND THIS WALK SPENT TWELVE DAYS DYING ON IT
   (found WP-13.9's second pass, 19 Sep 2026).

   WP-13.4 ruled that a placement breaking a hard fact of the type is REFUSED and not drawn:
   `/api/plan/evaluate` answers `placement_refused` with no `placement`, `drawable` is false,
   and the conflict set stands where the plate would be. WP-13.5's container edit then made
   the shipped Tidewater record one of those -- and MEASURED at that second pass, so is the
   other shipped plan, and ELEVEN of the sixteen records in `plans/`:

       refused on `auto`: both shipped plans, bad-01, bad-03, bad-04, bad-05,
                          good-02, good-04, good-05, good-06, good-07
       drawable:          bad-02, bad-06, bad-07, good-01, good-03

   RE-MEASURED at the audit of that package, and it is THREE: `bad-02`, `bad-06`, `good-03`.
   `bad-07` and `good-01` are borderline -- CP-SAT under a wall clock is not reproducible, so
   which side of the budget a record lands on is a property of the machine and the day, and the
   drawable set has to be re-derived rather than quoted. All three are ONE LEVEL, none carries
   a hearth, and none places an entrance stoop, so the stack and stoop checks below have no
   subject on any drawable record in this corpus and report COULD NOT EVALUATE by name.

   Both of the two records the bench offers as EXAMPLES are in the first list. So the line
   below this block -- `waitForSelector('svg[role="img"]')` -- was waiting for a plate the
   contract forbids, throwing a TimeoutError at the top level, and taking every check after
   it with it. The walk was reporting eight checks of about a hundred and ninety, and the
   refusal contract's OWN assertions at the foot of this file (the ones `refusal.test.mjs`
   says in its docstring are "e2e/walk.mjs's") were among the ones never reached.

   So the refusal is asserted HERE, where the reader meets it, and the sheet section below
   is given a subject that draws. */
{
  /* WAIT FOR THE PANEL, NOT FOR A CLOCK. The first version of this block slept 1500 ms and
     then read the panel -- and an example chip is an EXPLICIT solve now, so the click runs a
     25 s placement and a corrective round on top of it. The panel was reliably absent, four
     of the five checks below failed for the wrong reason, and the fifth PASSED, because
     `!/fresh solve/.test('')` is true of an empty string: a negative assertion over a locator
     that missed cannot tell "the solve panel correctly omits this phrase" from "there is no
     panel". So the panel is waited for, and its presence is asserted BEFORE any negative
     reading is taken from it. */
  await page.waitForSelector('[data-panel="revision"]', { timeout: 150000 }).catch(() => {});
  const shown = await page.locator('svg[role="img"]').count();
  const refusedAttr = await page.locator('[data-placement-refused]').first()
    .getAttribute('data-placement-refused').catch(() => null);
  const panel = await page.locator('[data-panel="revision"]').innerText().catch(() => '');
  // the contract, from the screen rather than from the API: no plate, and the conflict set
  // in its place. Asserted on the record a reader actually clicks.
  check(`the bench's own example is refused and draws no plate (kind ${refusedAttr || 'none'})`,
    !!refusedAttr);
  check('and the conflict set stands where the plate would be',
    (await page.locator('[data-conflict-set]').count()) > 0
    || /conflict|refused/i.test(await page.locator('main').innerText()));
  check('a refused record draws no sheet at all', shown === 0);
  /* WP-13.9: THE ROUNDS RAN BEFORE THE PLAN WAS SURFACED, WITH NO CHIP CLICKED. Nothing has
     been clicked between the example chip and here, so a revision panel on the page is the
     SOLVE's own. It renders on a refused record -- the panel is not the plate -- which is
     why these five sit here rather than below the sheet wait. */
  check('the corrective rounds ran on the solve, with no chip clicked', !!panel);
  check('the panel says the rounds ran on the solve', /revised on solve/i.test(panel));
  // the NOUN differs by whether the placement may be drawn -- "the sheet above" on a drawable
  // one, "the findings above" on a refused one, because a panel may not promise a plate the
  // reader is looking at a conflict set instead of. The claim they share is the one to assert.
  check('and claims what is above it is the placement its key was measured on',
    /the placement this key was measured on/i.test(panel));
  // the promise the OTHER path makes, and this path must not make it: nothing here was
  // re-solved, so "a fresh solve ... the two can differ" would be false of it
  // the promise the OTHER path makes, and this path must not make it. The premise is
  // asserted first: a negative reading of an empty string is not a verdict about the panel.
  check('a solve-path panel does not claim the sheet is a fresh solve',
    !!panel && !/fresh solve/i.test(panel));
  check('the panel names its round count', /\d+ rounds?\b/i.test(panel));
  check('and a refused placement is stated beside the key',
    /still refused|may not be drawn/i.test(panel));
  /* WP-14.10 (PRD §J.1): AND THE HOUSE JOURNEY SAYS WHAT THE MISSING PLATE MEANS. A refused house
     has no drawings and no export to go on to, so both steps read "blocked: refused" and neither
     is a link a reader could follow to a plate the contract forbids. The bar sits above <main>,
     so nothing any check above reads out of `main` includes it. */
  const jb = await journeyRead();
  check('the house journey is on the bench, above the surface rather than inside it', !!jb && !jb.inMain);
  for (const id of ['drawings', 'export']) {
    const st = jb && jb.steps[id];
    check(`and it reads the ${id} step as blocked: refused, and not as a link (${st ? `${st.tag}, ${st.blocked}, "${st.words}"` : 'absent'})`,
      !!st && st.tag === 'span' && st.blocked === 'refused' && !st.href);
  }
  check(`and the plan step's Next is its reason, not a link (${jb && jb.next ? jb.next.text : 'absent'})`,
    !!jb && !!jb.next && jb.next.tag !== 'a');
}

/* AND NOW A SUBJECT THAT DRAWS, because everything below measures a DRAWING: labels inside
   their rooms, the stair, the hearths, the door swings, the poche, the scale bar, the loupe,
   the wall handle. `good-03-parlor-drawing-room-house` is the drawable record whose rooms
   best match what this walk reaches for -- it carries a Drawing Room, a Stair Hall, a Porch,
   a Library, a Kitchen and a Dining Room -- and it is loaded through localStorage and a
   reload, which is the path the refusal section at the foot of this file already uses: no
   route, no app change, and the store's own boot path proved on the way through.

   IT IS ONE LEVEL WHERE THE TIDEWATER RECORD IS TWO. Every drawable record in this corpus is
   (measured), so a check that needs a second storey has no subject here and says so by name
   rather than passing over an absence. */
const DRAWABLE = 'good-03-parlor-drawing-room-house';
/* THE SUBJECT IS READ ONCE AND EVERY EXPECTATION BELOW IS DERIVED FROM IT. Every drawing check
   in this file was written against the Tidewater record and carried ITS numbers as literals --
   thirteen rooms, ten door marks, the word "tidewater" in the plate title. Those checks have
   not run since WP-13.5 made that record refused, so the literals were never wrong, only
   unreachable; the moment the walk was given a subject that draws, five of them convicted the
   surface of not being a house it was never looking at. A count derived from the record is a
   claim about the DRAWING; a count copied from one particular record is a claim about that
   record, and it goes stale the first time the subject moves. */
const rec = JSON.parse(readFileSync(
  new URL(`../../../plans/reference/${DRAWABLE}.json`, import.meta.url).pathname, 'utf8'));
/* Which face the front is decides which axon the Round opens on, which chip carries the
   entrance-front suffix, and which face chip on the Drawing Set is a CHANGE rather than a
   no-op. All three were written as the Tidewater record's answer (south) and none of them
   was about that record. */
const FRONT = String((rec.context || {}).entrance_faces || 'S').toUpperCase().slice(0, 1);
const FACE_WORD = { S: 'SOUTH', W: 'WEST', N: 'NORTH', E: 'EAST' };
const OPPOSITE = { S: 'N', N: 'S', E: 'W', W: 'E' };
const NOT_FRONT = OPPOSITE[FRONT] || 'N';
{
  await page.evaluate((plan) => {
    localStorage.setItem('tdl-workbench-plan', JSON.stringify(plan));
  }, rec);
  /* RELOAD, NEVER `goto` THE HASH WE ARE ALREADY ON. A navigation whose only difference is
     the fragment is a SAME-DOCUMENT navigation: the browser fires `hashchange` and does not
     re-run the app, so `planDoc` never re-boots and the bench goes on showing the record it
     already had. The walk sat on the refused Tidewater plan and timed out on a plate the
     contract forbids -- a 150 s death that looked exactly like a slow solve. The block at the
     foot of this file does the same thing correctly only because it arrives from another
     route. `reload()` is the honest spelling of what this wants. */
  /* `load`, NOT `networkidle`, AND THE WAIT BELOW IS THE ONE THAT MEANS SOMETHING (19 Nov 2026).
     A reload of the bench boots an evaluate, and that request is CP-SAT at the interactive
     budget -- measured here at 28.1 s before the sheet arrives, more on a CI runner -- so
     `networkidle` (no request for 500 ms, inside Playwright's default 30 s) raced the solve and
     lost twice running on PR #45's runner, dying here and reading like a broken surface. The
     page is loaded when the document is; the sheet is waited for by its own selector below,
     with the budget the solve needs. */
  await page.reload({ waitUntil: 'load' });
  // AND THEN IDLE, WITH THE SOLVE'S BUDGET (19 Nov 2026, the second correction). `load` alone let
  // the walk click on while the bench's follow-up requests (the critique beside the evaluate) were
  // still in flight, so the panel and the sheet below counted findings from two evaluations
  // (PR #45's runner: 78 against 74). What broke before was `networkidle`'s 30 s default, not
  // the idle condition, so the idle condition stays, with the timeout the solve needs.
  await page.waitForLoadState('networkidle', { timeout: 150000 }).catch(() => {});
}
// The sheet arrives AFTER the evaluate, and the evaluate runs CP-SAT at the interactive
// budget (`BUDGET_INTERACTIVE_S`, 25 s) before it can fall back -- measured here at 28.1 s
// from the click to the first `svg[role="img"]` on a quiet 4-core box (WP-13.2's lead pass,
// probed with a pageerror listener: no error, just late). A 30 s wait was one CPU hiccup from
// a TimeoutError that reads like a broken surface, and CI's runner is slower than this box.
// 90 s is the critique panel's wait below, for the same reason.
//
// WP-13.9 RAISED IT TO 150 s AND THE REASON IS MEASURED, NOT PRECAUTIONARY. An example chip
// is an EXPLICIT solve now, so this click runs the corrective rounds before the sheet is
// drawn: measured on this plan at `engine="auto"`, the solve is 25.9 s and one round on the
// resulting CP placement is 36.4 s, so the click-to-sheet path is about 62 s on a quiet box
// before any page overhead. 90 s was already one CPU hiccup from a TimeoutError that reads
// like a broken surface; against a 62 s path on a runner slower than this box it would be a
// failing check about nothing.
await page.waitForSelector('svg[role="img"]', { timeout: 150000 });
/* AND THE SAME PANEL ON A DRAWABLE RECORD, where the noun it chooses is the OTHER one.
   The block above asserted it on a refused placement ("the findings above"); this one is the
   case the wording exists for, and having both is what makes the choice a behaviour rather
   than a constant. */
{
  /* A BOOT LOAD IS NOT AN EXPLICIT SOLVE, AND THE FIRST VERSION OF THIS BLOCK ASSERTED IT WAS.
     The rounds run on a re-solve, a load and a paste -- acts a person waits on deliberately --
     and NOT on a refresh, because a record reaching the bench from localStorage at boot is the
     reader coming back to what they had, and revising it would change a document nobody asked
     to change. This record arrives by exactly that path, so the panel is correctly absent
     until something asks. Press the chip the reader would press. */
  await page.getByRole('button', { name: /re-solve/i }).first().click();
  await page.waitForSelector('[data-panel="revision"]', { timeout: 150000 }).catch(() => {});
  // and for the bench to settle: the panel can land before the critique and the sheet it sits
  // beside, and the counts below read all three (the second correction above, same reason).
  await page.waitForLoadState('networkidle', { timeout: 150000 }).catch(() => {});
  const panel = await page.locator('[data-panel="revision"]').innerText().catch(() => '');
  check('re-solve runs the corrective rounds on a drawable record', !!panel);
  check('and on a record that draws, the panel claims the SHEET above it',
    /the sheet above is the placement this key was measured on/i.test(panel));
  check('and does not say the placement is refused', !!panel && !/still refused/i.test(panel));
  // the sheet the panel is talking about has to be back on the page before anything below
  // measures a drawing: the re-solve replaced it.
  await page.waitForSelector('svg[role="img"]', { timeout: 150000 }).catch(() => {});
}
const body = await page.locator('main').innerText();
/* WP-14.31: THE PANEL IS GROUPED BY MARK AND EACH COUNT IS ITS ROWS. It was one heading, "could
   not evaluate · N of this style's constraints", over rows in three states, and N counted one of
   them; this check matched the heading's words and so passed over exactly that. It reads the
   groups now: every group is headed by its own mark's record, and its count is the rows drawn
   under it plus the ones it says it did not list. */
{
  const groups = await page.$$eval('main [data-judgment-group]', (gs) => gs.map((g) => ({
    mark: g.getAttribute('data-judgment-group'), n: Number(g.getAttribute('data-count')),
    rows: Number(g.getAttribute('data-rows')), more: Number(g.getAttribute('data-more')),
    drawn: g.querySelectorAll('[data-judgment-row]').length,
    term: g.querySelector('[data-term]') ? g.querySelector('[data-term]').getAttribute('data-term') : null })));
  check(`the three-state panel is grouped by mark, each count its rows (${groups.map((g) => `${g.mark} ${g.n}`).join(', ') || 'none'})`,
    groups.length > 0 && groups.every((g) => g.term === `judgment-${g.mark}`
      && g.n === g.rows + g.more && g.drawn === g.rows));
  /* ONE WORD, TWO POPULATIONS. The masthead's unjudged count is the check's constraint summary,
     the style's constraints alone; the panel's unjudged group holds those AND the corpus's
     faults. Read side by side, "4 unjudged" over "unjudged · 125" is a contradiction unless the
     panel names its parts, so the constraint part must be the masthead's number and the two
     parts must make the group's. */
  // The parts are read as the reader sees them -- each span's own record and the figure printed
  // beside it -- and not off the group's attributes, which a second expression could keep right
  // while the printed line said something else.
  const split = await page.$eval('main [data-judgment-group="unjudged"]', (g) => {
    const part = { constraint: 0, fault: 0 };
    for (const s of g.querySelectorAll('[data-judgment-split] > span')) {
      const t = s.querySelector('[data-term]');
      const m = /(\d+)\s*$/.exec(s.innerText);
      if (t && m && t.getAttribute('data-term') in part) part[t.getAttribute('data-term')] = Number(m[1]);
    }
    return { c: part.constraint, f: part.fault, n: Number(g.getAttribute('data-count')) };
  }).catch(() => null);
  const mast = await page.locator('[data-bench-counts] [data-count="judgment-unjudged"]').first()
    .innerText().catch(() => '');
  const mastN = /^\s*\d+\s*$/.test(mast) ? Number(mast) : null;
  if (split && mastN != null) {
    check(`the panel's unjudged constraints are the masthead's unjudged count, and the faults are counted apart (${split.c} + ${split.f} = ${split.n}; masthead ${mastN})`,
      split.c === mastN && split.c + split.f === split.n);
  } else {
    unjudged.push(`the panel's unjudged constraints are the masthead's unjudged count — ${split ? 'the masthead states no unjudged count for this plan' : 'this plan has no unjudged group'}, so there are not two figures to hold together`);
  }
}
check('hill-climb honesty line present', /hill-climb/i.test(body));
check('the proof is offered, not just the search', /prove placement/i.test(body));
// …and the caption names the engine that ACTUALLY DREW THIS SHEET, and claims a proof only
// where the record carries one. Until WP-6.3 flipped the default it said flatly that every
// edit re-scores on the hill-climb and that nothing drawn asserts feasibility was proved —
// true then, false the moment `auto` became the default, and false in the direction that
// matters: a reader could not tell a proof from a search.
//
// WP-13.2 FOUND THIS CHECK ITSELF STALE, AND THE CAPTION IT GUARDED WRONG. It matched two
// PHRASES — `was proved, not searched` and `came from the fast search` — and WP-11.8 had
// reworded the first to "proved feasible" without this line noticing, so main's CI was red on
// a wording. And the wording it was red on said "proved" over ANY CP-SAT solve, FEASIBLE
// included: a placement found inside the budget with optimality never established, captioned
// as a proof — the bench half of *a green PLACEMENT PROVED over a FEASIBLE truncation*.
//
// THE CONTRACT IS STATED HERE FROM THE API'S OWN SOLVER BLOCK, never from a phrase:
//   * the caption names the engine the record names;
//   * "proved" is claimed only where the status begins with OPTIMAL AND the objective ran — a
//     FEASIBLE truncation, an `OPTIMAL (hard-only)` with a null objective and a hill-climb are
//     not proofs (the plate's rule, `build/disclosures.py::engine_line`);
//   * a CP-SAT record with no objective says its composition was not evaluated;
//   * a fallback quotes the solver's own reason.
// The POST below was said to hit "the same solve-cache key as the bench's own evaluate, so the
// report read here IS the sheet's". It is not: the bench's solve runs the corrective rounds and
// the cache does not hold an undecided CP answer, so the two are separate solves. The caption is
// held to the page's own response (`pageEvaluate`) since 30 Nov 2026; the critique block further
// down still rests on the old reading. `sheet/engineClaim.js` is the app's one spelling of the verdict
// and publishes it on the paragraph as `data-engine-claim`; that attribute is read AND the
// words are read, because the attribute is what the app decided and the words are what a
// reader sees, and the two can disagree.
let apiPlacement = null;   // the evaluate's own placement, read again by the stacks check below
{
  /* THE HOUSE ON THE SCREEN, AND NOT A DIFFERENT ONE. This probe fetched
     `tidewater-georgian-careful` by name while the bench was showing the drawable subject
     above, so the engine caption, the stack census and the stoop census were all measured
     against a record the plate is not of -- WP-6.4's "one drawing set is one building" broken
     inside the instrument that checks it. It also meant the caption check reported COULD NOT
     EVALUATE for a reason that is correct and irrelevant: the Tidewater evaluate is REFUSED,
     so it reports no solver, and the sheet beside it was drawn by one. */
  const solved = await fetch(BASE + '/api/plan/evaluate', {
    method: 'POST', headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ plan: rec, place: true }),
  }).then((r) => r.json()).catch(() => null);
  apiPlacement = solved?.placement || null;
  /* THE CAPTION IS HELD TO THE SOLVE THE PAGE DREW, NOT TO THIS PROBE'S (30 Nov 2026). The probe
     above is a SEPARATE evaluate, and CP-SAT under a wall clock is not reproducible: on CI's
     runner the page's solve and the probe's can land on different engines, and four checks below
     went red on `39d4de0` reading "searched vs not-proved" -- a page telling the truth about its
     own solve, convicted on another's. They passed on the same code walked alone here. The
     comment two blocks down records the same defect, fixed for the fallback reason only.
     `pageEvaluate` is the response the page was served (recorded at the top of this file for
     exactly this, WP-14.4); with none recorded the contract cannot be judged and says so. */
  const solver = pageEvaluate?.placement?.geometry_report?.solver;
  const eng = solver?.engine;
  if (!pageEvaluate) {
    unjudged.push('the caption names the engine that drew the sheet — no evaluate response was '
      + 'recorded for the page, so there is no solver block of its own to hold the caption to');
  } else if (!eng) {
    check('the caption names the engine that drew the sheet — COULD NOT EVALUATE '
      + '(the API did not report one)', false);
  } else {
    const status = typeof solver.status === 'string' ? solver.status : '';
    const cp = eng === 'cp-sat';
    const objectiveRan = !cp || (solver.objective !== null && solver.objective !== undefined);
    const mayClaimProof = cp && /^OPTIMAL\b/.test(status) && objectiveRan;
    const fellBack = !cp && !!solver.reason && solver.reason !== 'requested';
    // R11 (30 Oct 2026): a carried placement's claim is withheld by the server, and the caption
    // says `carried`, never a proof -- the leaf reads the boolean before the engine name
    const expectVerdict = solver.carried === true ? 'carried'
      : cp ? (mayClaimProof ? 'proved' : 'not-proved') : 'searched';
    const head = status ? status.split('—')[0].trim() : '(no status)';
    const cap = await page.evaluate(() => {
      const p = document.querySelector('[data-engine-claim]');
      return p ? { verdict: p.getAttribute('data-engine-claim'),
                   engine: p.getAttribute('data-engine-name'),
                   text: p.textContent.replace(/\s+/g, ' ').trim() } : null;
    });
    const text = cap ? cap.text : '';
    const saysProved = /\bproved feasible\b/i.test(text);
    const saysNotProved = /\bnot proved\b/i.test(text);
    check('the caption paragraph is on the page and publishes its claim', !!cap);
    check(`the caption names the engine that drew the sheet (${eng}, ${head})`,
      !!cap && cap.engine === eng
        && (cp ? /CP-SAT/.test(text) && !/came from the fast search/i.test(text)
               : /came from the fast search/i.test(text) && !/by CP-SAT/i.test(text)));
    check(`the caption claims a proof only where the record carries one (${head} → ${expectVerdict})`,
      mayClaimProof ? (saysProved && !saysNotProved)
                    : (!saysProved && (cp ? saysNotProved : true)));
    check(`the caption's published verdict agrees with the API (${cap?.verdict} vs ${expectVerdict})`,
      !!cap && cap.verdict === expectVerdict);
    if (cp && !objectiveRan) {
      check('a CP-SAT sheet whose objective did not run says its composition was not evaluated',
        /composition was not evaluated/i.test(text));
    }
    /* THE PAGE'S OWN SOLVE, NOT THIS PROBE'S. This compared the page's prose against the
       `reason` string of a SEPARATE evaluate of the same record -- and CP-SAT under a wall
       clock is not reproducible, so the two solves can fall back for differently-worded
       reasons and the check convicts a page that is telling the truth about its own solve.
       WP-6.4's one-building rule, inside the instrument. What holds on any solve is that a
       page reporting a fallback NAMES why: the claim is the reason's presence, read from the
       page, with the probe's own reason quoted in the message as corroboration. */
    /* THE PAGE'S OWN SOLVE, NOT THIS PROBE'S. This compared the page's prose against the
       `reason` string of a SEPARATE evaluate of the same record -- and CP-SAT under a wall
       clock is not reproducible, so two solves can fall back with differently-worded reasons
       and the check convicts a page telling the truth about its own. WP-6.4's one-building
       rule, inside the instrument. What holds on any solve is that a page reporting a
       fallback SAYS SO and NAMES the reason: the sentence is asserted, and the reason is then
       held against the probe's only where the two solves agree enough to be compared. A
       disagreement is COULD NOT EVALUATE -- two instruments, not a defect. */
    /* READ FROM THE PAGE, AND THE PROBE IS CORROBORATION RATHER THAN THE CLAIM. This compared
       the page's prose against the `reason` of a SEPARATE evaluate of the same record, and the
       two are not the same act: since WP-13.9 an explicit solve runs the corrective rounds,
       and the loop re-places on the engine that placed ASKED FOR BY NAME -- so the record the
       sheet is drawn from carries no fallback reason, while a bare `auto` probe of the same
       document does. The page was telling the truth about its own placement and the check
       convicted it on another's. WP-6.4's one-building rule, inside the instrument.

       THE DISCLOSURE THAT IS LOST IS A REAL ONE and is named rather than asserted away: after
       the rounds the caption no longer says a proof was attempted and did not answer, because
       on the placement it describes none was. Reported here as COULD NOT EVALUATE, which is
       what it is. (30 Nov 2026: the solver block is the page's own response now, not the
       probe's, so a fallback it records is the page's own and is judged, not unjudged.) */
    const said = /the proof was attempted and did not answer\s*[—-]\s*(.+?)\./i.exec(text);
    if (said) {
      check(`a fallback says so and names a reason ("${said[1].trim().slice(0, 44)}")`,
        !!said[1].trim());
    } else if (fellBack) {
      // `solver` is the page's own solve now (above), so a fallback it records and the page does
      // not name is the page withholding a reason about its OWN placement: a failure, not two acts
      const mine = String(solver.reason || '').replace(/\s+/g, ' ').trim();
      check(`a fallback says so and names a reason (the page's solve fell back: "${mine.slice(0, 44)}")`,
        false);
    }
    // …and the PLATE says it too, not only the page prose beside it. WP-6.3 put the
    // disclosure one level out, which is the one place it cannot travel: a printed or
    // exported plate leaves the prose behind and a reader cannot tell a proof from a
    // search. Measured on the plate's own caption element, and held to the SAME contract:
    // the plate names the engine, and prints "proved" only where the record carries a proof.
    const plate = await page.evaluate(() => {
      const n = document.querySelector('[data-plate-note]');
      return n ? n.textContent.replace(/\s+/g, ' ').trim() : '';
    });
    check(`the plate's own caption names the engine (${eng})`,
      cp ? /CP-SAT/.test(plate) : /searched, not proved/i.test(plate));
    check(`the plate claims a proof only where the record carries one (${head} → ${expectVerdict})`,
      mayClaimProof ? /\bproved\b/i.test(plate) && !/not proved/i.test(plate)
                    : !/placement proved/i.test(plate));
  }
}
check('relaxations counted', /cut\(s\) off the bay line/i.test(body));
// WP-9.3: the analyst and the loop reach the bench. The solver fold renders its children
// only when open (FilterGroup, defaultOpen false) — the /prove placement/ check above passes
// on the page PROSE — so open it and count the chips as the denominator before clicking.
{
  await page.getByRole('button', { name: /^solver/ }).click();
  const chips = page.locator('button', { hasText: /^(critique|revise \(search\)|revise \(proof\))/ });
  const nChips = await chips.count();
  check('the analyst and both revise acts are offered once the solver fold is open (3 chips)', nChips === 3);
  if (nChips === 3) {
    await page.getByRole('button', { name: /^critique/ }).click();
    await page.waitForSelector('[data-panel="critique"]', { timeout: 90000 }).catch(() => {});
    const sums = await page.evaluate(() => {
      const p = document.querySelector('[data-panel="critique"]');
      if (!p) return null;
      return { text: p.textContent, classified: +p.getAttribute('data-classified'),
        findings: +p.getAttribute('data-findings'), of: p.getAttribute('data-critique-of'),
        own: p.getAttribute('data-critique-findings') };
    });
    check('the critique names every class', !!sums && /by class/i.test(sums.text));
    /* CORRECTED 30 Nov 2026. This compared the critique's class counts (from /api/plan/critique)
       with the non-info findings the sheet shows (from /api/plan/evaluate) on the comment's word
       that the solve cache made them one placement. They need not be: the bench posts the
       declared record and the critique places it again, an undecided CP answer is not cached,
       and an explicit solve runs corrective rounds the critique does not. CI read 81 against 79
       on 86fd925, and the panel was presenting another house's counts beside the sheet without
       saying so -- a defect on the page, not in the instrument. Both routes now name the
       placement they judged (`rooms_digest`) and the panel says which it is (critiqueOf.js). */
    // on EVERY run: the critique classes every finding of its own check (one route, one house)
    const own = sums && sums.own !== '' && sums.own != null ? +sums.own : null;
    check(`the class counts sum to the critique's own findings (${sums?.classified} of ${own})`,
      !!sums && own != null && own > 0 && sums.classified === own);
    if (sums?.of === 'same') {
      // one placement: the critique and the sheet must agree, and every row carry its class
      // (WP-9.4: nothing asserted the tags, so dropping them from the row left every check green)
      check(`the class counts sum to the findings the sheet shows (${sums.classified} of ${sums.findings})`,
        sums.findings > 0 && sums.classified === sums.findings);
      const tagged = await page.locator('[data-class-tag]').count();
      check(`every classified finding row carries its class tag (${tagged} of ${sums.classified})`,
        tagged === sums.classified);
    } else if (sums?.of === 'other') {
      // two placements: the panel must say its counts are not the sheet's
      check('a critique of another placement says so beside its counts',
        /not the one the sheet draws/.test(sums.text));
    } else {
      unjudged.push('the class counts sum to the findings the sheet shows — the panel cannot '
        + `tell whether the critique judged the sheet's placement (data-critique-of: ${sums?.of})`);
    }
    const drawn = await page.locator('[data-layer="drawn"]').count();
    if (!drawn) {
      check('every drawn finding carries the engine that placed it — COULD NOT EVALUATE '
        + '(no drawn finding on this sheet)', false);
    } else {
      const tagged = await page.locator('[data-layer="drawn"] [data-engine-tag]').count();
      check(`every drawn finding carries the engine that placed it (${tagged} of ${drawn})`, tagged === drawn);
    }
    // the fast loop: rounds 6, budget 60 s on the chip, so the poll and the promise agree.
    //
    // WP-13.9: THE PANEL IS ALREADY ON THE PAGE WHEN THIS CLICK HAPPENS, because the solve
    // above ran its own rounds -- so waiting for `/stopped:|converged/` alone would match the
    // SOLVE's panel on the first tick and this block would assert nothing about the chip at
    // all. The discriminator is the sentence each path makes: the chip's record is stripped
    // and re-solved, so its panel says "fresh solve" and the solve's says the opposite.
    await page.getByRole('button', { name: /^revise \(search\)/ }).click();
    let panel = '';
    for (let i = 0; i < 120; i++) {
      await page.waitForTimeout(1000);
      panel = await page.locator('[data-panel="revision"]').innerText().catch(() => '');
      if (/fresh solve/i.test(panel) && /stopped:|converged/i.test(panel)) break;
    }
    check('the chip\'s own loop replaced the solve\'s panel', /fresh solve/i.test(panel));
    check('the revision panel names why the loop stopped', /stopped:|converged/i.test(panel));
    check('the revision panel names its round count', /\d+ rounds?\b/i.test(panel));
    check('the panel says the sheet is a fresh solve of the revised record', /fresh solve/i.test(panel));
    /* ONE UNDO STEP, AND WHAT IT LANDS ON IS NO LONGER NOTHING (WP-13.9). This asserted the
       panel VANISHES, which was true while the solve ran no rounds: the chip's load was the
       only revision on the stack. The solve revises now, so one undo lands on the SOLVE's own
       revised record -- which correctly still has a panel. The claim that survives is the one
       the step was ever about: the chip's revision is gone. Its panel is the only one that
       says "fresh solve", because only the chip path strips and re-solves. */
    await page.getByRole('button', { name: 'undo' }).click();
    await page.waitForTimeout(400);
    const after = await page.locator('[data-panel="revision"]').innerText().catch(() => '');
    check('undo takes the CHIP\'s revision away — the loop loaded one undo step',
      !/fresh solve/i.test(after));
    // the critique was of the evaluation BEFORE the revise; two evaluations have landed
    // since, so the panel must say so and its tags must be gone -- the one moment the
    // staleness path fires, and the walk used to step over it (WP-9.4).
    // POLLED, NOT SLEPT: the restored record is re-evaluated behind a 400 ms debounce and the
    // solve itself is tens of seconds on this corpus, so a fixed 2.5 s wait was measuring the
    // machine. A check that reads an empty panel because it arrived early is indistinguishable
    // from one that reads an empty panel because the app never wrote it.
    let stale = '';
    for (let i = 0; i < 90; i++) {
      await page.waitForTimeout(1000);
      stale = await page.locator('[data-panel="critique"]').innerText().catch(() => '');
      if (/earlier evaluation/i.test(stale)) break;
    }
    check('a critique of an earlier evaluation says so after the record changed', /earlier evaluation/i.test(stale));
    const tagsAfter = await page.locator('[data-class-tag]').count();
    check('and no finding row still wears a class from the earlier evaluation', tagsAfter === 0);
  }
}
// WP-5.7: every surface's index panel pulls, not just the shell's rails. The findings
// column was 430px written into the JSX and chosen against one window.
{
  const sep = page.locator('[role="separator"][aria-label="resize the findings"]');
  check('the findings column has a pullable margin', await sep.count() === 1);
  const box = await sep.boundingBox();
  await page.mouse.move(box.x + 5, box.y + 200);
  await page.mouse.down();
  await page.mouse.move(box.x + 95, box.y + 200, { steps: 10 });
  await page.mouse.up();
  await page.waitForTimeout(250);
  const moved = (await sep.boundingBox()).x - box.x;
  check(`pulling the findings column widens it (${Math.round(moved)}px)`, moved > 60);
  /* And it must NOT fold: a Plan Workbench with its findings folded away is not a
     decluttered workbench, it is a broken one.

     MEASURED BY WIDTH, because that is the only thing that differs. `PullPane` never reads
     `collapsed`, so a folded pane renders a byte-identical DOM — the separator is still
     there and "could not evaluate" is still there — and the original version of this check,
     which asserted exactly those two things, stayed green with BOTH foldable guards deleted.
     Folded leaves the width where it was; clamped puts it at the pane's floor. */
  const findingsW = () => page.evaluate(() => {
    const s = document.querySelector('[role="separator"][aria-label="resize the findings"]');
    return s.parentElement.previousElementSibling.getBoundingClientRect().width;
  });
  const wide = await findingsW();
  const grab = await sep.boundingBox();               // re-measured: the pane just moved
  await page.mouse.move(grab.x + grab.width / 2, grab.y + 200);
  await page.mouse.down();
  await page.mouse.move(grab.x - 500, grab.y + 200, { steps: 14 });
  await page.mouse.up();
  await page.waitForTimeout(250);
  const narrow = await findingsW();
  check(`a surface's own index clamps at its floor rather than folding `
    + `(${Math.round(wide)} → ${Math.round(narrow)}, floor ${PANES.workbench.min})`,
    Math.abs(narrow - PANES.workbench.min) < 3);
  await sep.dblclick();
  await page.waitForTimeout(250);
  check('and double-click puts it back',
    Math.abs(await findingsW() - PANES.workbench.def) < 3);
}
// Not "a toolbar rendered": the loupe has to make the drawing bigger. Measured on the
// sheet's own SVG, before and after two steps of the ladder.
const sheetBox = () => page.evaluate(() => {
  const s = document.querySelector('main svg[role="img"]');
  return s ? s.getBoundingClientRect().width : 0;
});
// THE LOUPE IS ON THE SHEET, SO WAIT FOR THE SHEET (19 Nov 2026). The re-solve above runs the
// corrective rounds -- about 62 s on a quiet box -- and its panel can arrive before the sheet it
// redraws, so on PR #45's runner the default 30 s click timed out on a `+` that had not been
// drawn yet. The sheet's own wait uses the budget the solve needs, as the wait after the reload
// above does.
//
// AND WHEN IT DOES NOT COME, SAY WHAT THE BENCH SHOWED INSTEAD OF DYING (19 Nov 2026). On PR #45's
// runner this wait ran its full 150 s with no sheet, twice, on good-03 -- a record drawable on
// every engine here, whose re-solve with the rounds takes 33 to 57 s on both trees measured -- and
// an uncaught TimeoutError printed nothing about what was on the page. It is a FAIL, never a
// pass, and it carries the bench's own state so the next run says why.
const sheetCame = await page.waitForSelector('svg[role="img"]', { timeout: 150000 })
  .then(() => true).catch(() => false);
if (!sheetCame) {
  const seen = await page.evaluate(() => ({
    hash: location.hash,
    refused: !!document.querySelector('[data-conflict-set]'),
    busy: [...document.querySelectorAll('[aria-busy="true"], [data-placing]')].length,
    main: ((document.querySelector('main') || {}).innerText || '').replace(/\s+/g, ' ').slice(0, 700),
  })).catch((e) => ({ error: String(e) }));
  check(`the bench draws its sheet after the re-solve -- none in 150 s; the bench showed ${JSON.stringify(seen)}`,
    false);
}
const wFit = sheetCame ? await sheetBox() : 0;
if (sheetCame) {
  await page.getByRole('button', { name: '+', exact: true }).first().click();
  await page.getByRole('button', { name: '+', exact: true }).first().click();
  await page.waitForTimeout(500);
}
const wBig = await sheetBox();
check(`the loupe magnifies the sheet (${Math.round(wFit)}px → ${Math.round(wBig)}px)`,
  wFit > 50 && wBig > wFit * 1.2);
const canPanNow = await page.evaluate(() => {
  const d = [...document.querySelectorAll('div')]
    .find((e) => e.style.overflow === 'auto' && e.scrollHeight > e.clientHeight + 1);
  return !!d;
});
check('magnified, the plate can be panned', canPanNow);

// Every room label must stay inside the room it names. The sheet fits each name by
// measuring it, so the guarantee can be checked the same way — and this is the assertion
// that would have caught BUTLER'S PANTRY drawn eleven feet long in a seven-foot room.
const measureLabels = () => page.evaluate(() => {
  const out = { rooms: 0, labelled: 0, over: [] };
  // A ROOM IS `[data-room]`, NOT "a group whose first child is a title and which holds a
  // rect". That heuristic was the population this check measured until WP-11.3, and it was
  // never a description of a room -- it was a description of the markup a room HAPPENED to
  // have. The moment furniture arrived, drawn as <g data-furniture><title/><rect/></g>, the
  // room count went 13 -> 44 and the check failed for counting chairs as rooms. Fifth
  // instance in this file of a guard selecting on incidental shape rather than on identity,
  // and the third repaired in this package.
  for (const g of document.querySelectorAll('svg g[data-room]')) {
    const ttl = g.firstElementChild;
    if (!ttl || ttl.tagName !== 'title') continue;
    const rect = g.querySelector('rect');
    if (!rect) continue;
    out.rooms += 1;
    if (g.querySelectorAll('text').length) out.labelled += 1;
    const room = rect.getBoundingClientRect();
    for (const t of g.querySelectorAll('text')) {
      const b = t.getBoundingClientRect();
      if (b.width < 0.5) continue;
      if (b.left < room.left - 1 || b.right > room.right + 1
          || b.top < room.top - 1 || b.bottom > room.bottom + 1) {
        out.over.push(`${ttl.textContent}: ${t.textContent}`);
      }
    }
  }
  return out;
});
const spill = await measureLabels();
// a selector that matched nothing would pass this vacuously, which is the one way an
// honesty check can lie: the room count is asserted first
/* DERIVED FROM THE RECORD ON SCREEN, not from the house this check was written for. The
   floor was a literal 13 -- the Tidewater ground and upper levels together -- and it is the
   count of rooms the SUBJECT declares on the levels a plate is drawn for. */
const declaredRooms = (rec.levels || [])
  .filter((l) => (l.index ?? 0) >= 0)
  .reduce((n, l) => n + (l.rooms || []).length, 0);
check(`the sheet draws the record's rooms (${spill.rooms} of ${declaredRooms} declared)`,
  declaredRooms > 0 && spill.rooms >= declaredRooms - 2);
// and the spill check above passes vacuously on a sheet with no labels at all, so the
// labels are counted before their containment is asserted
check(`every room is lettered (${spill.labelled}/${spill.rooms})`,
  spill.rooms > 0 && spill.labelled === spill.rooms);
check(`no room label leaves the room it names (${spill.rooms} rooms)`
  + (spill.over.length ? ' — ' + spill.over.join('; ') : ''), spill.over.length === 0);
// and on the UPPER level, which is where the small rooms are: a closet and a linen press
// are exactly where the size floor stops being able to hold a name, and level 0 has none
await page.getByRole('button', { name: /^level 1$/ }).click().catch(() => {});
await page.waitForTimeout(2500);
const upper = await measureLabels();
check(`upper level: every room is lettered (${upper.labelled}/${upper.rooms})`,
  upper.rooms >= 8 && upper.labelled === upper.rooms);
check(`upper level: no room label leaves its room (${upper.rooms} rooms)`
  + (upper.over.length ? ' — ' + upper.over.join('; ') : ''), upper.over.length === 0);
await page.getByRole('button', { name: /^level 0$/ }).click().catch(() => {});
await page.waitForTimeout(2000);

// WP-6.1 — the sheet's openings say what they are, and the sheet owns up to what it
// could not draw. Every assertion here is against something the page computed from the
// record, never against a number written down twice.
const openings = await page.evaluate(() => {
  const marks = [...document.querySelectorAll('[data-door-type]')];
  const note = document.querySelector('[data-plate-note]');
  const title = document.querySelector('[data-plate-title]');
  return {
    total: marks.length,
    types: [...new Set(marks.map((m) => m.getAttribute('data-door-type')))].sort(),
    rooms: [...document.querySelectorAll('[data-room]')].map((g) => g.getAttribute('data-room')),
    note: note ? note.textContent.replace(/\s+/g, ' ').trim() : '',
    legend: !!document.querySelector('[data-legend="relaxation"]'),
    titleText: title ? title.textContent : '',
    diverged: document.querySelectorAll('[data-diverged]').length,
  };
});
// vacuity first, as everywhere else in this walk: a selector that matches nothing must
// not be able to pass the assertions that follow
/* AND SO IS THIS ONE. Ten was the Tidewater plate's count; the claim is that a sheet of a
   house with declared doors draws marks for them, and the record says how many it declares. */
const declaredDoors = (rec.levels || [])
  .reduce((n, l) => n + (l.rooms || []).reduce((m, r) => m + ((r.doors || []).length), 0), 0);
check(`the sheet draws door marks (${openings.total} of ${declaredDoors} declared)`,
  declaredDoors > 0 && openings.total > 0);
// the 5 ft pair between drawing room and dining room, and the 6 ft cased opening into the
// stair hall, were BOTH drawn as one giant hinged leaf until this package, because no
// renderer read `type` at all
check(`door marks carry their type (${openings.types.join(', ')})`,
  openings.types.includes('double') && (openings.types.includes('open')
    || openings.types.includes('cased-opening')));
// the undrawable disclosure: it must name pairs, and every room it names must be a room
// this sheet actually drew — a caption naming phantoms would be a new kind of lie
const undrawn = openings.note.match(/(\d+) declared door\(s\) without a drawable opening[^:]*:([^.]*)\./i);
/* Corrected 30 Nov 2026. This asserted `!!undrawn` unconditionally, which presumes the house it
   is shown has a door it cannot draw. On most draws it has none, the note rightly carries no such
   line, and the check FAILED a sheet for telling the truth -- the walk's one local failure that was
   not the porch label. The claim is that the sheet owns up to what the PLACEMENT gave up, so it is
   held to the placement the page was served: the line is there exactly when a level-0 room's door
   carries openings.place's `unplaced` reason. Where the page's evaluate was not recorded the
   check cannot be judged, and says so. */
const unplacedDoors = pageEvaluate
  ? ((pageEvaluate.placement && pageEvaluate.placement.rooms) || [])
      .filter((r) => (r.level ?? 0) === 0)
      .reduce((n, r) => n + (r.doors || []).filter((d) => d && d.unplaced).length, 0)
  : null;
if (unplacedDoors == null) {
  unjudged.push('the sheet states the doors it could not draw — the page\'s evaluate was not recorded');
} else {
  check(`the sheet states the doors it could not draw (${unplacedDoors} unplaced on level 0 by the`
    + ` served placement; the note ${undrawn ? 'names ' + undrawn[1] : 'names none'})`,
    !!undrawn === unplacedDoors > 0);
}
if (undrawn) {
  const named = undrawn[2].split(',').map((s) => s.trim()).filter(Boolean);
  const ids = new Set([...openings.rooms, 'exterior']);
  // ONE end must be a room this sheet drew, not both: "the other room is not placed on
  // this level" is itself one of the reasons a door cannot be drawn, and the Tidewater
  // record's breakfast-room door to the terrace is exactly that case. Requiring both ends
  // would make the sheet unable to name the very doors it most needs to name.
  const phantom = named.filter((p) => !p.split('–').some((r) => ids.has(r.trim())));
  check(`the undrawable list names ${undrawn[1]} door(s), each touching a room on this sheet`
    + (phantom.length ? ' — phantom: ' + phantom.join('; ') : ''),
    Number(undrawn[1]) === named.length && phantom.length === 0);
}
// the △ is defined on the sheet that uses it, not only in the running prose of a caption
check('the relaxation mark carries a legend', openings.legend || !/cut\(s\) off the bay line/i.test(openings.note));
// …and it sits on a wall. A CP mark carries no from/to extent, and the sheet used to drop
// it at the MIDDLE OF THE PLAN: on this very placement that put a tick and a triangle
// inside the drawing room, on a line with no wall near it, which is what was reported as
// arrows that "seem to point to anything and everything". Measured, not asserted from the
// record: each △'s own drawn centre against each drawn room rectangle.
const rx = await page.evaluate(() => {
  const tris = [...document.querySelectorAll('svg path')].filter((p) => {
    const t = p.parentElement && p.parentElement.querySelector('title');
    return t && /off the bay line/.test(t.textContent);
  });
  const rooms = [...document.querySelectorAll('[data-room]')]
    .map((g) => ({ id: g.getAttribute('data-room'), b: g.querySelector('rect').getBoundingClientRect() }));
  const adrift = [];
  for (const p of tris) {
    const b = p.getBoundingClientRect();
    const cx = b.x + b.width / 2, cy = b.y + b.height / 2;
    for (const r of rooms) {
      if (cx <= r.b.left || cx >= r.b.right || cy <= r.b.top || cy >= r.b.bottom) continue;
      // inside this room: how far from the nearest wall of it, in screen px
      const d = Math.min(cx - r.b.left, r.b.right - cx, cy - r.b.top, r.b.bottom - cy);
      if (d > 12) adrift.push(`${r.id} (${Math.round(d)}px in)`);
    }
  }
  return { tris: tris.length, adrift };
});
check(`every △ is drawn on a wall, none adrift in a room (${rx.tris} mark(s))`
  + (rx.adrift.length ? ' — ' + rx.adrift.join(', ') : ''),
  rx.tris > 0 && rx.adrift.length === 0);
// a room drawn at a size its record does not declare says so, in the caption and on itself
const divergedClaim = openings.note.match(/(\d+) room\(s\) are drawn at a size the record does not declare/i);
check('rooms drawn off their declaration are marked and counted',
  !divergedClaim || Number(divergedClaim[1]) === openings.diverged);
// and the plate title survives its own line-wrapping: stripped of the interpuncts and the
// zero-width spaces that let it fold, it must still be the whole name. Folded badly, this
// title read 'WATER GEORGIAN, FIVE CAREFULLY PLANNED' — a different house.
const flat = openings.titleText.replace(/[·​]/g, ' ').replace(/\s+/g, ' ').trim().toLowerCase();
/* THE TITLE IS THE RECORD'S OWN, word for word. This asserted the words "tidewater" and
   "georgian" -- true of one house and of nothing else -- where the property is that the plate
   title survives its own line-wrapping. The two longest words of the subject's own title are
   what the fold would break. */
const titleWords = String(rec.title || rec.name || '').toLowerCase()
  .split(/[^a-z0-9]+/).filter((w) => w.length >= 5).slice(0, 3);
check(`the plate title is whole ("${flat.slice(0, 48)}"; wants ${titleWords.join(', ')})`,
  titleWords.length > 0 && titleWords.every((w) => flat.includes(w)));

// WP-6.2 — the stair and the fixtures, both drawn ONLY from the record. There has never
// been a line of stair-drawing code in this system, and a stair hall was an empty rectangle
// with lettering in it. Either the flights are on the sheet, or the sheet says why not:
// what must never happen is an empty stair hall presented as a finished drawing.
const built = await page.evaluate(() => ({
  stair: document.querySelectorAll('[data-stair]').length,
  refused: !!document.querySelector('[data-stair="refused"]'),
  // WP-11.3: BY WHAT IT IS, not by the dash it happens to be drawn with. This counted
  // `svg rect` whose stroke-dasharray ATTRIBUTE started "1.4" -- a selector that the pen
  // ladder would have emptied the moment the dash moved into `style`, and that furniture
  // drawn with any similar dash would have silently inflated. It asserts `> 0`, so either
  // failure reads as a pass. Fourth instance of the class in this file.
  fixtures: document.querySelectorAll('[data-fixture]').length,
  furniture: document.querySelectorAll('[data-furniture]').length,
  furnitureSymbols: new Set([...document.querySelectorAll('[data-furniture]')]
    .map((g) => g.getAttribute('data-furniture'))).size,
  // WP-11.4. The stoop and the gable-end stacks. Counted by what they ARE and measured
  // against the PLATE, because the failure this catches is not a missing mark: it is a mark
  // drawn outside the viewBox, where nothing errors and nothing is seen.
  stacks: [...document.querySelectorAll('[data-stack]')].map((r) => ({
    x: +r.getAttribute('x'), w: +r.getAttribute('width'), wall: r.getAttribute('data-stack'),
  })),
  stoops: [...document.querySelectorAll('[data-threshold] rect')].map((r) => ({
    x: +r.getAttribute('x'), y: +r.getAttribute('y'),
    w: +r.getAttribute('width'), h: +r.getAttribute('height'),
  })),
  vb: (document.querySelector('svg[role="img"]') || document.querySelector('svg'))
    ?.getAttribute('viewBox'),
}));
check(`the stair is drawn or its absence is stated (${built.stair} mark(s), refused=${built.refused})`,
  built.stair > 0);
check(`wet-room fixtures are drawn from the record (${built.fixtures})`, built.fixtures > 0);
// WP-11.3 — the dry rooms are furnished, from the record's own marks and from nothing else.
// The count and the SYMBOL VARIETY are both asserted: a sheet that drew every item as the
// default outline would satisfy a bare count while saying nothing, which is the vacuous-pass
// shape this file has been caught by four times.
check(`dry-room furniture is drawn from the record (${built.furniture} items, `
      + `${built.furnitureSymbols} distinct symbols)`,
  built.furniture > 10 && built.furnitureSymbols > 2);
// WP-11.4 — the stoop and the stacks, from plan.threshold and plan.hearths. Both stand
// OUTSIDE the block, so the plate has to have grown for them; a stack drawn at x = -3.1 on a
// viewBox starting at -11 is invisible and raises nothing, which is why the extent is
// asserted here and not only the count.
// THE COUNT IS THE RECORD'S, NOT A PIN OF TWO (WP-13.2, the lead's pass). This asserted
// `=== 2` -- the paired gable ends -- and went red the day the hearth slice made the breast a
// judged thing: on the bench's own placement (OPTIMAL hard-only at 25 s) both west fires stand
// 18 and 24 ft inboard of the gable, so the west stack is REFUSED with a reason and only the
// east one is drawn. One stack is the honest sheet there. What is asserted is that the sheet
// draws every stack the record placed, all of them on the plate, and that a stack the record
// refused is NAMED on the page rather than silently one short -- which is the line the
// disclosure strip carries now (`disclosures.fires_not_drawn`).
{
  const vb = (built.vb || '').split(/\s+/).map(Number);
  const hearths = apiPlacement?.hearths || {};
  const placedStacks = (hearths.stacks || []).filter((s) => s.x_ft !== undefined && s.x_ft !== null);
  const refusedFlues = (hearths.unplaced || []).filter((u) => u.flue).map((u) => u.flue);
  const inside = built.stacks.every((s) => s.x >= vb[0] && s.x + s.w <= vb[0] + vb[2]);
  /* NO SUBJECT IS NOT A FAILURE, AND IT IS NOT A PASS EITHER. The record on the bench may
     state no fire at all -- most drawable records in this corpus do -- and a check that
     convicts the sheet of not drawing a chimney the house does not have is a false positive
     of exactly the kind this corpus names first. The three-state rule applies to the walk as
     much as to a checker: judged, failed, or COULD NOT EVALUATE with the reason. */
  if (placedStacks.length + refusedFlues.length === 0) {
    unjudged.push(`the gable-end stacks are drawn and lie on the plate — ${DRAWABLE} places `
                  + 'no stack and refuses none, so there is nothing to draw or to name');
  } else {
    check(`the gable-end stacks are drawn and lie on the plate (${built.stacks.length} drawn of `
          + `${placedStacks.length} placed, ${refusedFlues.length} refused; `
          + `walls ${built.stacks.map((s) => s.wall).join('/')}, viewBox ${built.vb})`,
      built.stacks.length === placedStacks.length && inside);
  }
  if (refusedFlues.length) {
    const main = await page.locator('main').innerText();
    check(`a stack the record refused is named on the page (${refusedFlues.join(', ')})`,
      refusedFlues.every((f) => main.toUpperCase().includes(f.toUpperCase())));
  }
  // COUNTED AS A PROPERTY AND NOT AS A NUMBER. The first version asserted exactly one, and
  // the walk answered TWO: on CP-SAT the placement puts the KITCHEN's exterior door on the
  // entrance front as well, so the count is the engine's and not the record's. What must hold
  // on any engine is that every mark of the flight lies on the plate.
  const onPlate = built.stoops.length > 0 && built.stoops.every(
    (r) => r.x >= vb[0] && r.x + r.w <= vb[0] + vb[2]
        && r.y >= vb[1] && r.y + r.h <= vb[1] + vb[3]);
  // the same three states. A record whose threshold pass placed no flight has no stoop to
  // draw, and `build/threshold.py` refuses one BY NAME where it cannot derive it.
  const thr = apiPlacement?.threshold || {};
  if (built.stoops.length === 0 && !(thr.flight || thr.platform)) {
    unjudged.push(`the entrance stoop is drawn from the record — ${DRAWABLE}'s threshold pass `
                  + 'placed no flight and no platform, so there is no stoop to draw');
  } else {
    check(`the entrance stoop is drawn from the record and lies on the plate `
          + `(${built.stoops.length} mark(s))`, onPlate);
  }
}

// WP-14.4 -- THE SHEET DRAWS THE PLATE'S OWN WALLS, and says where its scale starts. The bench
// drew one ring round the footprint from its own derivation; it draws `placement.walls` now,
// the bands `render_plan.wall_bodies` gives the printed plate. Counted against the API's own
// list for the level on screen, so a sheet quietly drawing its old ring fails here.
{
  const sheetWalls = await page.evaluate(() => {
    const svg = document.querySelector('svg[role="img"]');
    return svg ? {
      bodies: svg.querySelectorAll('rect[data-wall]').length,
      derived: !!svg.querySelector('[data-walls="derived"]'),
      bar: (svg.querySelector('[data-scale-bar]') || { getAttribute: () => null }).getAttribute('transform'),
      // Where the bar's ticks and figures LAND in the sheet's own units (feet from the clear face),
      // composed through every transform above them -- not the attribute on the group, which a
      // tick offset inside the group would leave true (WP-14.6).
      ticks: (() => {
        const g = svg.querySelector('[data-scale-bar]');
        if (!g) return null;
        // The element's matrix FIRST, then the root's undone: S^-1 . E, as the plate reader below
        // composes `toSvg.multiply(el.getScreenCTM())`. It read E . S^-1 until WP-14.6's second
        // audit, which is the same map only while the group's x translation is 0 (or the root's
        // scale is 1), so it agreed with the bar as drawn and would misplace a tick the day the bar
        // moved -- the reading this check exists to make exactly.
        const at = (el, x, y) => {
          const p = svg.createSVGPoint(); p.x = x; p.y = y;
          return p.matrixTransform(svg.getCTM().inverse().multiply(el.getCTM())).x;
        };
        return {
          lines: [...g.querySelectorAll('line')].map((l) => at(l, +l.getAttribute('x1'), 0)),
          figures: [...g.querySelectorAll('text')].map((t) => [t.textContent, at(t, +t.getAttribute('x'), 0)]),
        };
      })(),
      flights: svg.querySelectorAll('[data-stair] > g > rect').length,
      arrow: svg.querySelectorAll('[data-stair-arrow]').length,
    } : null;
  });
  // Held against the walls THE PAGE was served for the level on screen, never the probe's.
  const served = ((pageEvaluate?.placement?.walls) || []).find((w) => (w.level ?? 0) === 0);
  const probe = ((apiPlacement?.walls) || []).find((w) => (w.level ?? 0) === 0);
  if (!served) {
    check('the sheet draws the wall bodies the server serves — the page was served none', false);
  } else {
    check(`the sheet draws the plate's own walls (${sheetWalls?.bodies} bodies drawn of `
          + `${served.bands.length} served to the page, the derived ring `
          + `${sheetWalls?.derived ? 'DRAWN' : 'not drawn'}; the walk's own evaluate, without the `
          + `corrective rounds, serves ${probe ? probe.bands.length : 'none'})`,
      sheetWalls && sheetWalls.bodies === served.bands.length && !sheetWalls.derived);
  }
  check(`the scale bar's zero stands on the clear face x = 0 (${sheetWalls?.bar})`,
    !!sheetWalls && /^translate\(0,/.test(sheetWalls.bar || ''));
  {
    // and its marks say what its figures say: every figure stands on a tick, at the distance it
    // names from the tick that says 0, and that tick is on x = 0
    const t = sheetWalls?.ticks;
    const fig = (t?.figures || []).map(([s, x]) => [parseFloat(s), x]).filter(([n]) => Number.isFinite(n));
    const zero = fig.find(([n]) => n === 0);
    const onTick = (x) => (t?.lines || []).some((lx) => Math.abs(lx - x) < 1e-3);
    check(`the scale bar's figures stand on its ticks at the feet they name, from a zero on x = 0 `
          + `(figures ${JSON.stringify(fig.map(([n, x]) => [n, +x.toFixed(3)]))}, `
          + `ticks ${JSON.stringify((t?.lines || []).map((x) => +x.toFixed(3)))})`,
      !!zero && fig.length >= 3 && Math.abs(zero[1]) < 1e-3
      && fig.every(([n, x]) => onTick(x) && Math.abs((x - zero[1]) - n) < 1e-3));
  }
  if (!sheetWalls || !sheetWalls.flights) {
    unjudged.push(`the stair's arrow says which way is up — ${DRAWABLE} draws no flight on this `
                  + 'level, so there is no stair to point');
  } else {
    check(`the stair's arrow says which way is up (${sheetWalls.arrow} arrow(s) over `
          + `${sheetWalls.flights} flight(s))`, sheetWalls.arrow === 1);
  }
}

// the loupe's scroller, and one room's drawn dimensions, read the same way twice
const scrollPos = () => page.evaluate(() => {
  const d = [...document.querySelectorAll('div')]
    .find((e) => e.style.overflow === 'auto'
      && (e.scrollWidth > e.clientWidth + 1 || e.scrollHeight > e.clientHeight + 1));
  return d ? { l: d.scrollLeft, t: d.scrollTop } : null;
});
const roomLabel = (name) => page.evaluate((n) => {
  for (const g of document.querySelectorAll('svg g')) {
    const t = g.firstElementChild;
    if (t && t.tagName === 'title' && t.textContent.startsWith(n)) return t.textContent;
  }
  return null;
}, name);

// The caption offers a wall drag; until 26 Aug 2026 the handle was drawn with the rooms
// and the partition on that very wall line covered it, so the gesture could not be
// started. Press, raise the preview, come back and release — asserting the affordance
// exists without leaving the record changed for the checks below.
const handleLive = await (async () => {
  //
  // SCROLLED INTO VIEW BEFORE IT IS MEASURED, AND THE REASON IS A MEASUREMENT (7 Sep 2026).
  // `page.mouse.click` takes VIEWPORT coordinates, and this read the rect where it happened to
  // sit. WP-11.1 put a "what this placement gave up" panel above the sheet -- on this record it
  // carries two lines and a paragraph -- and the Drawing Room went to **y = 1020.98 in a
  // viewport 1000 tall**. Twenty-one pixels below the fold: the click landed outside the window,
  // nothing was selected, `[data-nopan]` stayed at 0, and this block returned null, so all four
  // checks below reported `undefined` and named nothing.
  //
  // That is the SECOND time these same four have gone red as a block for a reason that was not
  // the wall handle -- CLAUDE.md records the first, where an annotation swallowed the click and
  // it was misdiagnosed as CP latency for a week. The checks are about whether a handle can be
  // grasped and what the drag does, not about where the page happens to have scrolled to, so
  // scrolling the room into view restores what they were written to ask. Anything added above
  // the sheet from now on moves the plate and not this test.
  const room = await page.evaluate(() => {
    for (const g of document.querySelectorAll('svg g')) {
      const t = g.firstElementChild;
      if (t && t.tagName === 'title' && /Drawing Room/.test(t.textContent)) {
        g.scrollIntoView({ block: 'center' });          // synchronous: the rect below is post-scroll
        const b = g.querySelector('rect').getBoundingClientRect();
        return { x: b.x + b.width / 2, y: b.y + b.height / 2,
                 onScreen: b.y >= 0 && b.y + b.height <= window.innerHeight };
      }
    } return null;
  });
  if (!room) return { reason: 'the sheet drew no Drawing Room to click' };
  const before = await roomLabel('Drawing Room');
  await page.mouse.click(room.x, room.y);
  await page.waitForTimeout(400);
  // Captured whatever happens next, so a failure below can NAME its cause instead of four
  // `undefined`s. A room that did not select raises no handle, and that is a different defect
  // from a handle that cannot be grasped.
  const handles = await page.evaluate(() => document.querySelectorAll('[data-nopan]').length);
  const scroll0 = await scrollPos();
  const h = await page.evaluate(() => {
    const rs = [...document.querySelectorAll('[data-nopan]')].map((e) => e.getBoundingClientRect());
    if (!rs.length) return null;
    const r = rs.sort((a, b) => b.x - a.x)[0];
    return { x: r.x + r.width / 2, y: r.y + r.height / 2 };
  });
  if (!h) return { handles, room, reason: 'clicking the room raised no wall handle' };
  await page.mouse.move(h.x, h.y);
  await page.mouse.down();
  await page.mouse.move(h.x + 30, h.y, { steps: 6 });
  // COMPUTED STYLE, NOT THE ATTRIBUTE. The sheet's stroke widths moved onto the pen ladder
  // (`sheet/pen.js`), and `var(--lw-cut)` does not resolve inside an SVG presentation
  // attribute -- so every mark states its weight and its ink in `style=` now and
  // `getAttribute('stroke')` returns null on all of them. Reading the attribute here would
  // have made this check count zero previews on a working drag: a guard that reads a
  // selector rather than a property is this repository's most-repeated way of going blind,
  // and the pen check thirty lines below carries the same lesson in its own comment.
  const preview = await page.evaluate(() => {
    const toRGB = (hex) => {
      const h = hex.replace('#', '');
      const n = parseInt(h.length === 3 ? h.split('').map(c => c + c).join('') : h, 16);
      return `rgb(${(n >> 16) & 255}, ${(n >> 8) & 255}, ${n & 255})`;
    };
    const gilt = toRGB(getComputedStyle(document.documentElement)
      .getPropertyValue('--gilt-deep').trim());
    return [...document.querySelectorAll('line')]
      .filter((l) => getComputedStyle(l).stroke === gilt
        && l.getAttribute('stroke-dasharray')).length;
  });
  const panned = await scrollPos();
  await page.mouse.move(h.x, h.y, { steps: 4 });
  await page.mouse.up();
  await page.waitForTimeout(1600);
  /* THE WORKING BANNER, READ WHILE THE SKETCH IS ON SCREEN (WP-13.4).
     A wall drag is the ONE path that still returns a placement the type's facts may refuse: it
     asks for the hill-climb BY NAME because a gesture cannot wait for a proof, and
     `workbench/server/evaluate.py` marks what comes back `placement.sketch`. The plate says so
     ITSELF rather than only the prose beside it, for WP-6.4's reason -- a printed or exported
     plate leaves the prose behind.
     It is captured HERE, inside the drag, because the `undo` two statements below loads the
     record again and the next evaluate is not a drag: read afterwards this would be zero on a
     working sketch and a check reading zero for the wrong reason is indistinguishable from one
     reading zero because nothing was drawn (WP-12.4). */
  const sketchBanner = await page.evaluate(() => {
    const b = document.querySelector('[data-working-sketch]');
    const note = document.querySelector('[data-plate-note]');
    return { present: !!b, text: b ? b.textContent.replace(/\s+/g, ' ').trim() : '',
      plate: note ? note.textContent.replace(/\s+/g, ' ').trim() : '' };
  });
  // A drag and return is still a DRAG, and committing it is correct. The record it left
  // is put back before the separate no-movement test below, so that one measures the
  // thing it names.
  await page.getByRole('button', { name: 'undo' }).click();
  await page.waitForTimeout(1800);
  const restored = await roomLabel('Drawing Room');
  // now a real click: press and release on the handle without moving at all
  const h2 = await page.evaluate(() => {
    const rs = [...document.querySelectorAll('[data-nopan]')].map((e) => e.getBoundingClientRect());
    if (!rs.length) return null;
    const r = rs.sort((a, b) => b.x - a.x)[0];
    return { x: r.x + r.width / 2, y: r.y + r.height / 2 };
  });
  if (h2) {
    await page.mouse.move(h2.x, h2.y);
    await page.mouse.down();
    await page.mouse.up();
    await page.waitForTimeout(1800);
  }
  const after = await roomLabel('Drawing Room');
  return { preview, panned, scroll0, before, restored, after, clicked: !!h2, handles, room,
    sketchBanner };
})();
// THE STEP BEFORE THE HANDLE, so this block can no longer fail four times saying `undefined`.
// It reports what actually broke: the room was not drawn, or the click did not select it.
check(`clicking a room raises its wall handles (${handleLive?.handles ?? 'n/a'}${
  handleLive?.reason ? ' — ' + handleLive.reason : ''})`, (handleLive?.handles ?? 0) > 0);
check('the room the drag needs is on screen to be clicked',
  handleLive?.room ? handleLive.room.onScreen === true : false);
check('a wall handle can still be grasped through the loupe', handleLive?.preview > 0);
// data-nopan: the handle's drag must not become a pan. The pane is magnified above, so
// there IS something to pan — without that this asserts nothing, because a fitted pane
// cannot scroll and the guard is never reached.
check('the handle keeps its drag: the loupe did not pan instead',
  handleLive && handleLive.panned && handleLive.scroll0
    && handleLive.panned.l === handleLive.scroll0.l
    && handleLive.panned.t === handleLive.scroll0.t);
// and a release with no movement is not a resize. It used to commit anyway — quantising
// the dimension to the half-foot and snapping up to 0.75 ft to a bay line, from a gesture
// nobody made, straight into the record and localStorage.
check('the wall drag reaches the record', handleLive && typeof handleLive.restored === 'string');
// A CLICK IS NOT A RESIZE. A zero-movement release used to commit anyway: quantising the
// dimension to the half-foot and snapping up to 0.75 ft to a bay line from a gesture
// nobody made, onto the DECLARED record, and into localStorage. It never fired while the
// handle was painted over by its own partition; making the handle reachable made it live.
check(`a click on the handle is not a silent resize (${handleLive?.restored} → ${handleLive?.after})`,
  handleLive && handleLive.clicked && handleLive.restored === handleLive.after);
/* AND THE SHEET THE DRAG LEFT SAYS IT IS A SKETCH (WP-13.4). Read from the API's own response
   first, so this cannot pass by asserting a banner over a placement the server never marked:
   the drag's evaluate is the one path the contract lets return a placement on a refusal, and it
   returns it marked `placement.sketch = {working, refused, reason}`. Until the server slice lands
   that key is absent, and this is COULD NOT EVALUATE -- never a pass. */
{
  const dragEval = await fetch(BASE + '/api/plans/examples/tidewater-georgian-careful')
    .then((r) => r.json())
    .then((p) => fetch(BASE + '/api/plan/evaluate', {
      method: 'POST', headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ plan: p.plan || p, place: true, engine: 'heuristic' }),
    }))
    .then((r) => r.json())
    .catch(() => null);
  const marked = dragEval?.placement?.sketch?.working === true;
  if (!marked) {
    unjudged.push('the wall drag draws a WORKING banner — the evaluate marks no placement.sketch');
    console.log('N/EV the wall drag draws a WORKING banner '
      + '— COULD NOT EVALUATE: this server marks no placement.sketch on an engine-by-name evaluate');
  } else {
    check('a wall drag draws a WORKING banner on the plate',
      handleLive?.sketchBanner?.present === true);
    check('and the banner says it may not be exported',
      /may not be exported/i.test(handleLive?.sketchBanner?.text || ''));
    // the plate's own caption carries it too, so an exported or printed plate still says so
    check("and the plate's own caption calls it a working sketch",
      /WORKING SKETCH/i.test(handleLive?.sketchBanner?.plate || ''));
  }
}
await shot('workbench');

// style switch: same plan, different rules.
// Driven through the combobox that replaced the 164-option <select> in WP-5.6 — typing a
// few letters, which is the whole reason it replaced it.
const pickStyle = async (name) => {
  const box = page.locator('main').getByRole('combobox', { name: /different style/i });
  await box.click();
  await box.fill(name);
  await page.waitForTimeout(400);
  await page.locator('[role="option"]').first().click();
};
await pickStyle('craftsman');
await page.waitForTimeout(2500);
const after = await page.locator('main').innerText();
check('style switch re-scores', (after.match(/serious\s+(\d+)/) || [])[1] !== undefined);
check('no 164-option select survives on the bench', await page.locator('main select').count() === 0);
await shot('workbench-craftsman');
await pickStyle('tidewater-georgian');
await page.waitForTimeout(1500);

// ② Phylogeny
await visit('#/phylogeny');
// Scoped to <main> (WP-14.13): the shell's page head sits ABOVE main and carries the glossary's
// own words about this page, folded after the first visit -- its hidden "How to read" line
// mentions the compressed axis and, first in DOM order, is what a global text= wait resolved to.
await page.waitForSelector('main >> text=compressed', { timeout: 15000 });
const phylo = await page.locator('main').innerText();
check('phylogeny names the missing trunks', /missing peer trunks/i.test(phylo));
/* THE TRUNKS THE TREE HOLDS ARE ITS OWN, AND THE ONES IT LACKS ARE A RECORD (WP-14.33, ruled 26
   Sep 2026: a sentence stating a corpus fact is derived or recorded). The block under the tree
   typed the absent traditions and cape-dutch's unnamed strand into the JSX. The trunks it holds
   are read off the graph now, so the page must list exactly the tradition-rank taxa
   `/api/phylogeny` states -- the expectation read from the API and never named here -- and the
   absence is the `missing-peer-trunks` record's definition. */
{
  const ph = await (await fetch(BASE + '/api/phylogeny')).json();
  const want = (ph.taxa || []).filter((t) => t.rank === 'tradition').map((t) => t.id).sort();
  const drew = (await page.$$eval('main [data-present-trunks] [data-trunk]',
    (els) => els.map((e) => e.getAttribute('data-trunk')))).sort();
  check(`the trunks listed under the tree are its tradition-rank taxa (${drew.length} drawn, ${want.length} stated)`,
    want.length > 0 && JSON.stringify(drew) === JSON.stringify(want));
  // Its TEXT, and a definition with something in it (WP-14.33's audit: a count of one element
  // passed over an empty paragraph, and `includes('')` is true).
  const trunksRec = await termOf('missing-peer-trunks');
  const trunksEl = page.locator('main [data-term-definition="missing-peer-trunks"]');
  const trunksText = (await trunksEl.count()) === 1 ? (await trunksEl.innerText()).replace(/\s+/g, ' ').trim() : '';
  check('the absent trunks are the missing-peer-trunks record, shown as its definition',
    !!trunksRec && typeof trunksRec.definition === 'string' && trunksRec.definition.trim().length > 20
    && trunksText === trunksRec.definition.replace(/\s+/g, ' ').trim());
}
await shot('phylogeny');

/* NO TAXON IS SHOWN THAT THE ADDRESS DOES NOT NAME, AND EVERY PICK IS AN ADDRESS (WP-14.27).
   A bare #/phylogeny drew `tidewater-georgian`'s record beside the tree, typed into the component
   as its default; and the descent list under a record chose a taxon without writing it anywhere,
   so Back skipped it and a reload lost it. The bare page draws the tree and says no record is
   chosen, in the `no-record-chosen` record's word. Then a taxon is picked from the tree -- one
   with something descending from it, read from `/api/phylogeny` and never named here -- and a
   descent from its record, and each pick is read back off the hash, a reload keeps the second,
   and Back returns to the first. */
{
  const rec = await termOf('no-record-chosen');
  await page.waitForSelector('main [data-no-record="phylogeny"] [data-term="no-record-chosen"]', { timeout: 15000 })
    .catch(() => {});
  const shown = await page.locator('main [data-taxon-record]').count();
  const word = await page.locator('main [data-no-record="phylogeny"] [data-term="no-record-chosen"]').first()
    .innerText().catch(() => '');
  check(`a bare #/phylogeny draws no taxon's record (${shown}) and says none is chosen in its record's word ("${word.trim()}")`,
    shown === 0 && !!rec && word.trim().toLowerCase() === String(rec.term).toLowerCase());
  const phyl0 = await (await fetch(BASE + '/api/phylogeny')).json();
  const names = new Map();
  for (const t of phyl0.taxa) names.set(t.name, (names.get(t.name) || 0) + 1);
  const from = phyl0.taxa.map((t) => t.id).sort().find((id) => {
    const t = phyl0.taxa.find((x) => x.id === id);
    return names.get(t.name) === 1 && phyl0.edges.some((e) => e.to === id);
  });
  if (!from) {
    unjudged.push('phylogeny picks -- the graph holds no uniquely named taxon with a descent to pick');
  } else {
    const t = phyl0.taxa.find((x) => x.id === from);
    await page.locator('main').getByRole('button', { name: t.name, exact: true }).first().click().catch(() => {});
    await page.waitForSelector(`main [data-taxon-record="${from}"]`, { timeout: 15000 }).catch(() => {});
    const at1 = parseHash(await page.evaluate(() => location.hash));
    check(`picking a taxon in the tree writes it to the address (${from} → ${at1.selection.style})`,
      at1.surface === 'phylogeny' && at1.selection.style === from
      && await page.locator(`main [data-taxon-record="${from}"]`).count() === 1);
    const d = page.locator('main [data-descent]').first();
    const to = await d.getAttribute('data-descent').catch(() => null);
    await d.click().catch(() => {});
    await page.waitForSelector(`main [data-taxon-record="${to}"]`, { timeout: 15000 }).catch(() => {});
    const at2 = parseHash(await page.evaluate(() => location.hash));
    check(`a descent is a pick too: it writes the taxon it names (${to} → ${at2.selection.style})`,
      !!to && at2.selection.style === to && await page.locator(`main [data-taxon-record="${to}"]`).count() === 1);
    await page.reload({ waitUntil: 'networkidle' });
    await page.waitForSelector(`main [data-taxon-record="${to}"]`, { timeout: 20000 }).catch(() => {});
    check(`and a reload keeps it (${to})`, await page.locator(`main [data-taxon-record="${to}"]`).count() === 1);
    await page.goBack().catch(() => {});
    await page.waitForSelector(`main [data-taxon-record="${from}"]`, { timeout: 15000 }).catch(() => {});
    check(`and Back returns to the taxon it descended from (${from})`,
      parseHash(await page.evaluate(() => location.hash)).selection.style === from
      && await page.locator(`main [data-taxon-record="${from}"]`).count() === 1);
  }
}

/* WHAT AN EDGE CARRIES IS THE SERVED FLAG, READ PER EDGE (WP-14.11, PRD §I.13, §K).

   The panel's lineage and the tree's strokes used a table of TYPES (`CARRIES = { descends_from,
   regional_of }`, in EdgeGlyph.jsx and again in the Phylogeny), which captioned every kit-carrying
   `hybridizes_with` edge "carries nothing", listed it under "claims only" and drew it light; and
   EdgeGlyph printed "browsing only — carries no inheritance" under filing, which `build/build.py`
   has falsified since WP-4.2. This block holds what the page PRINTS to what `/api/phylogeny` STATES,
   edge by edge. Its reading of the flag is deliberately a SECOND one, written here and not imported
   from `lineage/carry.js`: a walk that asked the app's own rule would agree with any defect in it.
   The taxa it reads are chosen from the payload, never named: one with a kit-carrying co-parent
   beside a claim, and one whose edge carries only the slots it names. Restoring the table in any of
   the three places -- the glyph's caption, the panel's grouping, the tree's weight -- fails here. */
{
  const phyl = await (await fetch(BASE + '/api/phylogeny')).json();
  const gl = await (await fetch(BASE + '/api/glossary')).json().catch(() => ({}));
  const wordOf = Object.fromEntries((gl.terms || []).map((t) => [t.id, t.term]));
  const flagWord = (e) => (e.inherits_kit === true
    ? (Array.isArray(e.slots) && e.slots.length ? 'carries-named-slots' : 'carries-the-kit')
    : 'carries-nothing');
  const byId = Object.fromEntries(phyl.taxa.map((t) => [t.id, t]));
  const out = (id) => phyl.edges.filter((e) => e.from === id);
  const kitCoParent = (e) => e.type === 'hybridizes_with' && e.inherits_kit === true;
  const ids = phyl.taxa.map((t) => t.id).sort();
  const mixed = ids.find((id) => out(id).some(kitCoParent) && out(id).some((e) => e.inherits_kit !== true)
    && byId[id].member_of);
  const scoped = ids.find((id) => out(id).some((e) => e.inherits_kit === true && Array.isArray(e.slots) && e.slots.length));
  check(`lineage: the payload offers a kit-carrying co-parent beside a claim (${mixed}) and a scoped edge (${scoped})`,
    Boolean(mixed && scoped));
  for (const id of [mixed, scoped].filter(Boolean)) {
    await visit('#/phylogeny/' + id);
    await page.waitForSelector(`[data-lineage-of="${id}"] [data-edge-carry] button.tdl-term`, { timeout: 20000 })
      .catch(() => {});
    const drawn = await page.$$eval(`[data-lineage-of="${id}"] [data-edge]`, (els) => els.map((el) => {
      const t = el.querySelector('[data-edge-carry] [data-term]');
      const g = el.closest('[data-carry-group]');
      return {
        type: el.getAttribute('data-edge'), target: el.getAttribute('data-edge-target'),
        term: t ? t.getAttribute('data-term') : null, word: t ? t.innerText : '',
        group: g ? g.getAttribute('data-carry-group') : null, text: el.innerText,
      };
    }));
    const want = out(id).map((e) => ({ type: e.type, target: e.to, term: flagWord(e) }));
    if (byId[id].member_of) want.push({ type: 'member_of', target: byId[id].member_of, term: 'member-of' });
    const key = (x) => `${x.type}>${x.target}:${x.term}`;
    check(`lineage (${id}): every edge drawn once, captioned with the carry its served flag states (${drawn.length})`,
      drawn.length > 0 && JSON.stringify(drawn.map(key).sort()) === JSON.stringify(want.map(key).sort()));
    check(`lineage (${id}): each edge sits in the group of its own carry word`,
      drawn.length > 0 && drawn.every((d) => d.term && d.group === d.term));
    check(`lineage (${id}): a co-parent that carries the kit is never captioned carries nothing, nor grouped with the claims`,
      out(id).filter(kitCoParent).every((e) => drawn.some((d) => d.type === e.type && d.target === e.to
        && d.term && d.term !== 'carries-nothing' && d.group !== 'carries-nothing')));
    check(`lineage (${id}): every carry word is the glossary record's own word`,
      drawn.length > 0 && drawn.every((d) => d.term && wordOf[d.term]
        && d.word.trim().toLowerCase() === wordOf[d.term].toLowerCase()));
    const filing = drawn.find((d) => d.type === 'member_of');
    check(`lineage (${id}): filing reads "${wordOf['member-of']}", and never browsing only or carries nothing`,
      Boolean(filing) && filing.term === 'member-of'
        && !/browsing only|carries no inheritance|carries nothing/i.test(filing.text));
    const paths = await page.$$eval('main svg path[data-edge-from]', (els) => els.map((el) => ({
      from: el.getAttribute('data-edge-from'), to: el.getAttribute('data-edge-to'),
      type: el.getAttribute('data-edge-type'), w: Number(el.getAttribute('stroke-width')) })));
    const mine = paths.filter((pp) => pp.from === id);
    check(`lineage (${id}): the tree draws each of its edges at the weight its flag states (${mine.length} of ${out(id).length})`,
      mine.length === out(id).length && mine.every((pp) => {
        const e = out(id).find((x) => x.to === pp.to && x.type === pp.type);
        return e && ((e.inherits_kit === true) === (pp.w > 1));
      }));
  }
  await shot('phylogeny-lineage');
}

// ④ Kit -- a SECTION of the style's dossier since WP-14.12 (PRD §D.1, §J.1). `#/kit` is an
// alias the router canonicalises (the refresh block below drives it); this block goes to the
// canonical address, naming the style it reads, because the bare `#/kit` that used to show
// Tidewater's kit showed a default the URL never said.
// Wait for the CLAIM being asserted, not for a heading that renders before it: the note is the
// glossary's `thin-kit` record and arrives a round trip after the surface mounts. A wait that
// does not wait for the thing under test is a flake with a plausible-looking line number.
// The expectation is that record's own definition, asked of the API -- the phrase this block
// used to type ("thin kit is correct") was a copy of the corpus -- and the count beside the
// table is the kit payload's own.
await visit('#/style/tidewater-georgian/kit');
await page.waitForSelector('[data-term-definition="thin-kit"]', { timeout: 20000 });
{
  const gl = await (await fetch(`${BASE}/api/glossary/thin-kit`)).json();
  const kitApi = await (await fetch(`${BASE}/api/kit/tidewater-georgian?only_specified=true`)).json();
  const note = (await page.locator('[data-term-definition="thin-kit"]').innerText()).trim();
  const want = ((gl && gl.term && gl.term.definition) || '').trim();
  check('kit: the thin-kit note is the glossary\'s own definition', want !== '' && note === want);
  await page.waitForSelector('[data-kit-shown]', { timeout: 20000 });
  const n = await page.locator('[data-kit-shown]').evaluate((e) =>
    ({ shown: Number(e.dataset.kitShown), total: Number(e.dataset.kitTotal) }));
  check(`kit: the count beside the table is the payload's (${n.shown} of ${n.total})`,
    (kitApi.slots || []).length > 0 && n.shown === kitApi.slots.length && n.total === kitApi.slots_total);
}
await shot('kit');

// ③ The Style Dossier (WP-14.12, PRD §D, §J.1). The Style Record was one long page reached by
// a bare `#/style` that opened Tidewater Georgian by default; the bare address is the Styles
// index now (W5 below), so this block names its record. Every expectation is read off the API
// the page reads -- the tells are the record's own list, the strip is the dossier payload's own
// sections at its own counts -- and never off a phrase typed here, which is how the old checks
// ("diagnostic tells", "refuses to invent") could pass on a page that drew something else.
await visit('#/style/tidewater-georgian');
await page.waitForSelector('[data-dossier-head="tidewater-georgian"]', { timeout: 20000 });
await page.waitForSelector('[data-tell]', { timeout: 20000 }).catch(() => {});
{
  const dos = await (await fetch(`${BASE}/api/styles/tidewater-georgian/dossier`)).json();
  const ch = await (await fetch(`${BASE}/api/styles/tidewater-georgian?sections=characteristics`)).json();
  const want = (ch.diagnostic_tells || []).length;
  const tells = await page.locator('[data-tell]').count();
  check(`dossier: every diagnostic tell the record states is drawn (${tells} of ${want})`,
    want > 0 && tells === want);
  const strip = await page.locator('[data-section-strip] [data-section]').evaluateAll((as) =>
    as.map((a) => [a.dataset.section, a.dataset.count === undefined ? null : a.dataset.count]));
  const served = (dos.sections || []).filter((s) => s.id === 'identify' || s.count > 0)
    .map((s) => [s.id, s.count == null ? null : String(s.count)]);
  const key = (rows) => JSON.stringify(rows.map((r) => r.join(':')).sort());
  check(`dossier: the strip is the payload's sections at the payload's counts (${strip.length})`,
    strip.length > 1 && key(strip) === key(served));
  check('dossier: no section is offered at zero', strip.every(([, n]) => n !== '0'));

  /* THE PERIOD BAR IS ON THE PAGE, AND ITS INK CAN BE SEEN (26 Nov 2026). WP-17.9 drew it from a
     `period` no route served, so it was drawn for no style, and nothing read the rendered page for
     it. The dossier route serves the record's own block now. Counted first, then held to the
     record: one segment for the floruit, at the record's own years, and filled in an ink that
     differs from the paint behind it -- its first ink was `--paper`, which is no ink on a page. */
  const period = dos.period || null;
  if (!period || period.floruit_start == null || period.floruit_end == null) {
    unjudged.push('dossier: the period bar -- the dossier route states no floruit for tidewater-georgian, '
      + 'so there is no period for a bar to be held to');
  } else {
    const bar = await page.evaluate(() => {
      const box = document.querySelector('[data-period-bar]');
      if (!box) return null;
      const seg = box.querySelector('[data-period-segment="floruit"]');
      const rect = seg ? seg.querySelector('rect') : null;
      const paint = (el) => { for (let e = el; e; e = e.parentElement) { const c = getComputedStyle(e).backgroundColor;
        if (c && c !== 'rgba(0, 0, 0, 0)' && c !== 'transparent') return c; } return null; };
      return { bars: document.querySelectorAll('[data-period-bar]').length,
        floruit: box.querySelectorAll('[data-period-segment="floruit"]').length,
        years: seg ? [...seg.parentElement.querySelectorAll('text')].map((t) => t.textContent.trim()) : [],
        fill: rect ? getComputedStyle(rect).fill : null, ground: paint(box),
        width: rect ? rect.getBoundingClientRect().width : 0 };
    });
    check(`dossier: the period bar is drawn, once, with its floruit (${bar ? bar.bars : 0} bar, ${bar ? bar.floruit : 0} floruit)`,
      !!bar && bar.bars === 1 && bar.floruit === 1 && bar.width > 0);
    check(`dossier: and its years are the record's (${period.floruit_start}–${period.floruit_end} in ${JSON.stringify(bar ? bar.years : [])})`,
      !!bar && bar.years.includes(String(period.floruit_start)) && bar.years.includes(String(period.floruit_end)));
    check(`dossier: and the floruit is drawn in an ink the page does not paint behind it (${bar ? bar.fill : null} on ${bar ? bar.ground : null})`,
      !!bar && !!bar.fill && !!bar.ground && bar.fill !== bar.ground);
  }
}
await shot('style-record');

// The constraints section: every constraint a row in its one state, and a `?constraint=`
// citation opening on the row it names. Craftsman is read because its record states a judgment
// constraint; on a style whose constraints are all executable the judgment count would be
// 0 === 0 and prove nothing, so that premise is asserted before the count is.
await visit('#/style/craftsman/rules');
await page.waitForSelector('[data-constraint]', { timeout: 20000 });
{
  const rec = await (await fetch(`${BASE}/api/styles/craftsman?sections=constraints`)).json();
  const cs = rec.constraints || [];
  const judged = cs.filter((c) => c.scope === 'judgment' && (c.test === undefined || c.test === null));
  check(`dossier rules: the record states a judgment to offer back (${judged.length})`, judged.length > 0);
  const rows = await page.locator('[data-constraint]').count();
  const yours = await page.locator('[data-constraint][data-constraint-state="judgment-yours-to-judge"]').count();
  check(`dossier rules: every constraint is a row (${rows} of ${cs.length})`, cs.length > 0 && rows === cs.length);
  check(`dossier rules: judgment rows offered back (${yours} of ${judged.length})`, yours === judged.length);
  if (judged.length) {
    const id = judged[0].id;
    await visit(formatHash('style', { style: 'craftsman', section: 'rules', constraint: id }, {}));
    await page.waitForSelector(`[data-constraint="${id}"][data-selected]`, { timeout: 10000 }).catch(() => {});
    check('dossier rules: a constraint citation opens on the row it names',
      await page.locator(`[data-constraint="${id}"][data-selected]`).count() === 1
      && await page.locator('[data-constraint][data-selected]').count() === 1);
  }
}

// What is filed under a tradition: its members and the buildable styles under it, each counted
// against the dossier payload the section reads.
await visit('#/style/north-american/members');
await page.waitForSelector('[data-dossier-section="members"] [data-member]', { timeout: 20000 }).catch(() => {});
{
  const dos = await (await fetch(`${BASE}/api/styles/north-american/dossier`)).json();
  const m = await page.locator('[data-dossier-section="members"] [data-member]').count();
  const b = await page.locator('[data-dossier-section="members"] [data-buildable]').count();
  check(`dossier members: what is filed under a tradition is listed (${m} members, ${b} buildable)`,
    m > 0 && m === (dos.members || []).length && b === (dos.buildable_at || []).length);
}

// ⑩ Proportions (WP-14.9: plates first, and every figure the page prints is the API's).
// A bare #/proportions is the INDEX: it draws no pack, and its kind headings are the glossary's
// own words for `pack.kind`, read off /api/glossary rather than typed here -- the retired check
// read "material modules" and "five authorities" out of JSX, which is two counts and a label
// the app wrote for itself (the PRD's own list of copy the app may not write).
const { feetInches16: fmtIn } = await import('../src/fmt.js');
const propGlossary = await (await fetch(`${BASE}/api/glossary`)).json();
const propTermWord = Object.fromEntries((propGlossary.terms || []).map((t) => [t.id, t.term]));
const propKindWord = (k) => propTermWord[((propGlossary.by_field || {})['pack.kind'] || {})[k]];
await visit('#/proportions');
await page.waitForSelector('main [data-pack-list] [data-kind-heading]', { timeout: 20000 });
await page.waitForFunction(() => [...document.querySelectorAll('main [data-kind-heading]')]
  .every((h) => h.innerText.trim()), null, { timeout: 15000 }).catch(() => {});
const propHeads = await page.$$eval('main [data-kind-heading]',
  (hs) => hs.map((h) => [h.getAttribute('data-kind-heading'), h.innerText.trim()]));
check(`⑩ the index draws no pack (${propHeads.length} kinds listed)`,
  propHeads.length > 0 && !(await page.$('main [data-pack-page]')));
check('⑩ material modules lead the index', propHeads.length > 0 && propHeads[0][0] === 'module-system');
const propBadHeads = propHeads.filter(([k, w]) => !propKindWord(k) || w.toLowerCase() !== propKindWord(k).toLowerCase());
check(`⑩ every kind heading is the glossary's word for that kind (${propBadHeads.map((h) => h.join('≠')).join(', ') || 'all'})`,
  propHeads.length > 0 && propBadHeads.length === 0);

// The authorities heading states the ROWS the route returns, and the conflicts heading the
// payload's conflicts: composite has fewer authorities than the other orders, which is how a
// literal "five" was caught being false.
for (const [pack, order] of [['gibbs-doric', 'doric'], ['vignola-composite', 'composite']]) {
  await visit(`#/proportions/${pack}`);
  const got = await page.waitForSelector(`main [data-pack-page="${pack}"] [data-authorities-count]`, { timeout: 30000 })
    .then(() => true).catch(() => false);
  const rows = (await (await fetch(`${BASE}/api/authorities/${order}?column_diameter=12`)).json()).authorities || [];
  const shown = got ? await page.$eval('main [data-authorities-count]', (h) => [h.getAttribute('data-authorities-count'), h.innerText]) : null;
  check(`⑩ ${pack}: the authorities heading counts the route's rows (${shown && shown[0]} of ${rows.length})`,
    Boolean(shown) && rows.length > 0 && Number(shown[0]) === rows.length
      && new RegExp(`\\b${rows.length}\\b`).test(shown[1]));
  const payload = await (await fetch(`${BASE}/api/proportions/${pack}?members=true&column_diameter=12`)).json();
  const cc = await page.$eval('main [data-conflicts-count]', (h) => Number(h.getAttribute('data-conflicts-count'))).catch(() => null);
  const cards = await page.$$eval('main [data-section="conflicts"] [data-conflict]', (cs) => cs.length);
  check(`⑩ ${pack}: the conflicts heading and cards are the payload's (${cc}, ${cards} of ${(payload.conflicts || []).length})`,
    cc === (payload.conflicts || []).length && cards === cc);
}

// The order is ONE stack. Until 26 Aug 2026 the plate added each assembly's base to
// member positions that were already absolute, so the base floated clear of the plinth
// and the cornice left the frame; both faults are gaps in the drawn column, and both
// are caught by asking whether the bands cover their own extent without a hole in it.
// Measured in MODEL INCHES off getBBox, not in screen pixels: the plate is fitted to its
// pane, so a real gap at a small fit factor can read as under a two-pixel tolerance and
// slip through. The frame is compared against the engine's own stated stack height rather
// than against the drawn extent — a frame derived from the bands can never be smaller
// than the bands, which is what made the first version of this check a tautology.
// A pack is reached the way a reader reaches it: its link in the list, `[data-cite="pack:…"]`,
// and the address it writes is asserted (WP-14.9) -- a pack click used to be local state, so
// the URL fell behind the screen. `readPlate(null)` is the address itself.
async function readPlate(pack) {
  const id = pack || 'gibbs-doric';
  if (pack) {
    const a = page.locator(`main [data-cite="pack:${pack}"]`).first();
    if (!(await a.count())) return { missing: 'no link for ' + pack };
    await a.click();
    const hash = await page.evaluate(() => location.hash);
    check(`⑩ a pack click writes its address (${hash})`, parseHash(hash).selection.pack === pack
      && parseHash(hash).surface === 'proportions');
  } else {
    await visit('#/proportions/gibbs-doric');
  }
  await page.waitForSelector(`main [data-pack-page="${id}"] [data-section="plate"] svg[role="img"]`, { timeout: 30000 })
    .catch(() => {});
  return page.evaluate((pid) => {
    const svg = document.querySelector(`main [data-pack-page="${pid}"] [data-section="plate"] svg[role="img"]`);
    if (!svg) return { missing: 'no plate' };
    const bands = [...svg.querySelectorAll('path[data-asm]')];
    if (!bands.length) return { missing: 'no bands' };
    /* IN THE PLATE'S OWN COORDINATES (WP-14.2). A band drawn from served geometry sits inside a
       <g transform> that flips y and scales the module, and getBBox() is in the path's LOCAL
       space -- model inches, y up. It read right only because the corpus serves the geometry at
       the module the plate draws (f = 1) and the flip is symmetric about the frame. Each corner
       is taken into the SVG's OWN user space, which is the viewBox's inches: the band's screen
       matrix, undone by the root's. `getCTM()` alone was the first version and it is not that --
       it ends in the root's VIEWPORT, which is CSS pixels, so every pack read about 600" tall
       (the height of the pane the plate is fitted to) against a stated 108 to 192. That version
       shipped unrun in WP-14.2 step 6, and its first run was red on 77 checks: three on each
       of the 25 packs with a stack, and two capitals. */
    const pt = svg.createSVGPoint();
    const toSvg = svg.getScreenCTM().inverse();
    const box = (el) => {
      const b = el.getBBox(), m = toSvg.multiply(el.getScreenCTM());
      const xs = [], ys = [];
      for (const [x, y] of [[b.x, b.y], [b.x + b.width, b.y], [b.x, b.y + b.height],
                            [b.x + b.width, b.y + b.height]]) {
        pt.x = x; pt.y = y;
        const q = pt.matrixTransform(m);
        xs.push(q.x); ys.push(q.y);
      }
      return { x0: Math.min(...xs), x1: Math.max(...xs), y0: Math.min(...ys), y1: Math.max(...ys) };
    };
    const spans = [], out = { bands: bands.length, gap: 0, shaftMax: 0, capMax: 0, maxX: 0 };
    for (const p of bands) {
      const b = box(p);
      out.maxX = Math.max(out.maxX, b.x1);
      if (p.dataset.asm === 'shaft') out.shaftMax = Math.max(out.shaftMax, b.x1);
      if (p.dataset.asm === 'capital') out.capMax = Math.max(out.capMax, b.x1);
      if (b.y1 - b.y0 < 0.001) continue;
      spans.push([b.y0, b.y1]);
    }
    spans.sort((a, b) => a[0] - b[0]);
    let end = spans.length ? spans[0][1] : 0;
    for (const [t, b] of spans) { out.gap = Math.max(out.gap, t - end); end = Math.max(end, b); }
    const vb = svg.getAttribute('viewBox').split(/\s+/).map(Number);
    out.frameTop = vb[1]; out.frameBottom = vb[1] + vb[3]; out.frameRight = vb[0] + vb[2];
    // the gutter is not frame: ink may reach the dimension line, never into the gutter it opens
    const dim = svg.querySelector('[data-mark="stack-dimension"]');
    out.dimX = dim ? Number(dim.getAttribute('x1')) : null;
    out.drawnTop = Math.min(...spans.map((s) => s[0]));
    out.drawnBottom = Math.max(...spans.map((s) => s[1]));
    return out;
  }, id);
}
/* EVERY ORDER PACK, not three (WP-14.2). One pack of each reading (OQ 65) was the old sample --
   gibbs-doric, vignola-ionic and palladio-corinthian -- and checking only the default pack is how
   a datum wrong on twelve packs shipped green; checking three is how a frame narrower than its own
   ink shipped green on twelve. The list is the API's, so a new pack is walked without an edit. */
const orderPacks = ((await (await fetch(`${BASE}/api/proportions`)).json()).packs || [])
  .filter((p) => p.kind === 'order-system').map((p) => p.id);
check(`⑩ the walk reaches every order pack the API lists (${orderPacks.length})`, orderPacks.length >= 26);
for (const id of orderPacks) {
  const dia = 12;
  const api = await (await fetch(`${BASE}/api/proportions/${id}?members=true&column_diameter=${dia}`)).json();
  const members = api.assemblies.reduce((a, x) => a + (x.members || []).length, 0);
  const plate = await readPlate(id);
  if (api.drawing !== 'stack') {
    /* NOT A STACK, SO NOT THIS LOOP'S PLATE (the merge of the two Phase 14s, 27 Sep 2026). The page
       draws a pack by its served `drawing` (`page.js::plateKind`): a stack with `OrderPlate`, anything
       else with the wall-datum plate or a refusal. After the merge the server serves `moorish-arch`,
       the one order pack with no column stack, as assemblies, and this loop read the wall-datum
       plate's first frame as a stack -- four reds about a drawing no reader is shown. ⑩b walks the
       wall-datum plate; this holds only that the page drew the plate the payload asks for. */
    const drawnAs = await page.evaluate((pid) => {
      const sec = document.querySelector(`main [data-pack-page="${pid}"] [data-section="plate"]`);
      if (!sec) return 'no plate section';
      if (sec.querySelector('[data-plate-at]')) return 'assemblies';
      if (sec.querySelector('[data-refused="no-assemblies"]')) return 'none';
      return 'something else';
    }, id);
    const want = api.drawing === 'assemblies' ? 'assemblies' : 'none';
    check(`⑩ ${id}: served as ${api.drawing}, the page draws ${drawnAs} (${members} members)`,
      drawnAs === want && (want === 'none' || members > 0));
    continue;
  }
  if (plate.missing) { check(`⑩ ${id}: a plate is drawn (${plate.missing})`, false); continue; }
  const r0 = (api.totals?.lower_diameter_in || 0) / 2;
  const stack = api.totals?.stack_height_in || 0;
  check(`⑩ ${id}: the plate draws every member the engine emitted (${plate.bands})`,
    plate.bands >= members);
  check(`⑩ ${id}: the order stands as one stack — no gap (worst ${plate.gap.toFixed(2)}″)`,
    plate.gap < 0.25);
  check(`⑩ ${id}: the stack is drawn to its stated height (${(plate.drawnBottom - plate.drawnTop).toFixed(1)}″ of ${stack}″)`,
    Math.abs((plate.drawnBottom - plate.drawnTop) - stack) < 0.25);
  check(`⑩ ${id}: nothing is drawn outside the frame, and no ink reaches the dimension gutter (${plate.maxX.toFixed(2)}″ against the line at ${plate.dimX == null ? '—' : plate.dimX.toFixed(2)}″)`,
    plate.drawnTop >= plate.frameTop - 0.01 && plate.drawnBottom <= plate.frameBottom + 0.01
      && plate.dimX != null && plate.maxX <= plate.dimX + 0.01);
  // the datum. A shaft moulding never stands a whole radius clear of the shaft; adding a
  // naked to a figure that was already a radius drew exactly that, on twelve packs.
  check(`⑩ ${id}: the shaft is a column and not a stick (${plate.shaftMax.toFixed(2)}″ against r ${r0}″)`,
    plate.shaftMax > r0 * 0.8 && plate.shaftMax < r0 * 1.35);
  /* A CAPITAL WHOSE RECORD PUBLISHES NO PROJECTION IS UNJUDGED, NOT NARROW (WP-14.2). Palladio's
     Doric and Tuscan capitals state no projection for any member, so since step 2 the plate
     draws each at its naked, dashed, and says so. How far that capital stands out is not a fact
     the record holds, and reading its ghosts as the capital's width convicted both. */
  const capMembers = (api.assemblies.find((a) => a.id === 'capital') || {}).members || [];
  if (capMembers.length && capMembers.every((m) => m.projection_parts == null)) {
    unjudged.push(`⑩ ${id}: the capital stands clear of the shaft — its record publishes no `
      + `projection for any of its ${capMembers.length} members, which the plate draws at the `
      + 'naked, dashed');
  } else {
    check(`⑩ ${id}: the capital stands clear of the shaft`, plate.capMax >= plate.shaftMax - 0.01);
  }
}
await shot('proportions-order');

// ⑩b THE WALL-DATUM PLATE (WP-14.9, PRD §I.6) -- the page Lucas read on `trim-classical`.
// Every figure is the served payload's: the band count is the served faces, the baseboard row
// is the served rule, and `?ceiling=108` must move BOTH, because a plate and a table that answer
// the same address differently are two buildings on one page (WP-6.4's rule, on this surface).
const plateRead = (pid) => page.evaluate((p) => {
  const root = document.querySelector(`main [data-pack-page="${p}"]`);
  if (!root) return null;
  const svgs = [...root.querySelectorAll('svg[data-plate]')];
  const bands = [...root.querySelectorAll('path[data-asm]')].map((b) => {
    const bb = b.getBBox();
    return { key: `${b.dataset.asm}.${b.dataset.member}`, x: bb.x, h: bb.height, d: b.getAttribute('d') };
  });
  const text = [];
  for (const svg of svgs) {
    const vb = svg.viewBox.baseVal;
    const boxes = [...svg.querySelectorAll('[data-label-text], [data-title], [data-legend] text, [data-scale-bar] text')]
      .map((t) => { const b = t.getBBox(); return [b.x, b.y, b.x + b.width, b.y + b.height]; });
    let outside = 0, overlap = 0;
    for (const [x0, y0, x1, y1] of boxes) if (x0 < -0.5 || y0 < -0.5 || x1 > vb.width + 0.5 || y1 > vb.height + 0.5) outside += 1;
    for (let i = 0; i < boxes.length; i++) for (let j = i + 1; j < boxes.length; j++) {
      const a = boxes[i], b = boxes[j];
      if (Math.min(a[2], b[2]) - Math.max(a[0], b[0]) > 0.5 && Math.min(a[3], b[3]) - Math.max(a[1], b[1]) > 0.5) overlap += 1;
    }
    text.push({ plate: svg.getAttribute('data-plate'), labels: boxes.length, outside, overlap });
  }
  const order = [...root.querySelectorAll('[data-section]')].map((s) => s.getAttribute('data-section'));
  const base = root.querySelector('[data-rule="baseboard.height"] [data-figure]');
  return { plates: svgs.length, bands, text, order, baseboard: base ? base.textContent.trim() : null,
    proofOpen: Boolean(root.querySelector('[data-proof]')), tally: Boolean(root.querySelector('[data-proof-tally]')) };
}, pid);

await visit('#/proportions/trim-classical');
await page.waitForSelector('main [data-pack-page="trim-classical"] svg[data-plate]', { timeout: 30000 }).catch(() => {});
const trimApi = await (await fetch(`${BASE}/api/proportions/trim-classical?members=true`)).json();
const trimFaces = (trimApi.assemblies || []).reduce((n, a) => n + ((a.geometry && a.geometry.faces) || []).length, 0);
const trimMembers = (trimApi.assemblies || []).reduce((n, a) => n + (a.members || []).length, 0);
const trim = await plateRead('trim-classical');
check(`⑩ trim-classical: the payload asks for the wall-datum plate (${trimApi.drawing})`, trimApi.drawing === 'assemblies');
check(`⑩ trim-classical: one band per served face (${trim && trim.bands.length} of ${trimFaces})`,
  Boolean(trim) && trimFaces > 0 && trim.bands.length === trimFaces);
check(`⑩ trim-classical: the bands are the served members (${trimMembers})`, Boolean(trim) && trim.bands.length === trimMembers);
check(`⑩ trim-classical: the plate precedes the proof (${trim && trim.order.join(' · ')})`,
  Boolean(trim) && trim.order.indexOf('plate') >= 0 && trim.order.indexOf('plate') < trim.order.indexOf('proof'));
check('⑩ trim-classical: how it was checked is folded, and still counted', Boolean(trim) && !trim.proofOpen && trim.tally);
check(`⑩ trim-classical: every label inside its frame and none on another (${trim && JSON.stringify(trim.text)})`,
  Boolean(trim) && trim.text.length > 0 && trim.text.every((t) => t.labels > 0 && t.outside === 0 && t.overlap === 0));
const trimBase = (trimApi.derived_rules || []).find((r) => r.target_slot === 'baseboard' && r.dimension === 'height');
check(`⑩ trim-classical: the baseboard row is the served rule (${trim && trim.baseboard})`,
  Boolean(trim && trimBase) && trim.baseboard === fmtIn(trimBase.value));
/* THE PLATE IS PAINTED WHERE ITS GEOMETRY SAYS (WP-14.15). Every check above reads getBBox, and
   so did the one that passed while this was broken. The loupe lays the plate out before the pane
   is measured, then gives the stage its width and its fitted scale in one commit, and Chromium went
   on PAINTING the text from the first layout while every geometry call reported the second. At
   1440 px the labels were painted 1.2x out from the plate's edge, clear of their leaders and off
   the frame. So this compares PIXELS: the plate at its first fit against the same plate after 1:1
   and fit again, which lays it out fresh. They must be the same picture. Driven: without the
   stage's key on the pane width, 2 of 2 runs differ. */
{
  const pf = page.locator('main [data-pack-page="trim-classical"] [data-assembly-frame]').first();
  const psvg = pf.locator('svg[data-plate]');
  await visit('#/proportions/trim-classical');
  await page.waitForSelector('main [data-pack-page="trim-classical"] svg[data-plate]', { timeout: 30000 }).catch(() => {});
  await psvg.scrollIntoViewIfNeeded().catch(() => {});
  await page.waitForTimeout(800);
  const b1 = await psvg.boundingBox().catch(() => null);
  const c1 = b1 && { x: Math.max(0, b1.x), y: Math.max(0, b1.y), width: Math.min(b1.width, 720), height: Math.min(b1.height, 320) };
  const first = c1 ? await page.screenshot({ clip: c1 }) : null;
  await pf.getByRole('button', { name: '1:1' }).click().catch(() => {});
  await page.waitForTimeout(500);
  await pf.getByRole('button', { name: 'fit' }).click().catch(() => {});
  await page.waitForTimeout(800);
  await psvg.scrollIntoViewIfNeeded().catch(() => {});
  await page.waitForTimeout(300);
  const b2 = await psvg.boundingBox().catch(() => null);
  const c2 = b2 && c1 && { x: Math.max(0, b2.x), y: Math.max(0, b2.y), width: c1.width, height: c1.height };
  const again = c2 ? await page.screenshot({ clip: c2 }) : null;
  check('⑩ trim-classical: the plate is painted as it is laid out -- its first fit and a fresh fit are one picture',
    Boolean(first && again) && Math.abs(b1.width - b2.width) < 0.5 && first.equals(again));
}
await shot('proportions-trim', [1440, 1280]);

// ?ceiling=108: the module is the ceiling, so the drawing and the baseboard row move TOGETHER.
const trimAt = (trimApi.at && trimApi.at.ceiling_height) || trimApi.module_in;
const trim108Api = await (await fetch(`${BASE}/api/proportions/trim-classical?members=true&ceiling_height=108`)).json();
const base108 = fmtIn(((trim108Api.derived_rules || []).find((r) => r.target_slot === 'baseboard' && r.dimension === 'height') || {}).value);
await visit('#/proportions/trim-classical?ceiling=108');
await page.waitForFunction((want) => {
  const f = document.querySelector('main [data-pack-page="trim-classical"] [data-rule="baseboard.height"] [data-figure]');
  return f && f.textContent.trim() === want;
}, base108, { timeout: 30000 }).catch(() => {});
const trim108 = await plateRead('trim-classical');
check(`⑩ ?ceiling=108 moves the baseboard row (${trim && trim.baseboard} → ${trim108 && trim108.baseboard}, served ${base108})`,
  Boolean(trim && trim108) && trim108.baseboard === base108 && trim108.baseboard !== trim.baseboard);
const ratio = trim && trim108 && trim.bands.length && trim108.bands.length
  ? trim108.bands[0].h / trim.bands[0].h : null;
check(`⑩ ?ceiling=108 moves the plate with it (${ratio && ratio.toFixed(4)} against ${(108 / trimAt).toFixed(4)})`,
  ratio !== null && Math.abs(ratio - 108 / trimAt) < 0.002 && trim108.bands[0].d !== trim.bands[0].d);

// Every pack the payload says has assemblies is drawn, band for served face, and no band stands
// behind the wall plane -- with ONE stated exception, WP-14.4's (`tests/test_profiles.py`): a
// half round whose recorded face is less than half its height springs behind the plane, and the
// member walked from it starts there. `facade-portada`'s estípite baluster and the capital walked
// from it, and `jetty-overhang`'s drop pendant. Named here BY MEMBER and asserted EXERCISED, so it
// cannot quietly become an exemption for anything else. A pack with no assemblies says so.
const BEHIND_THE_PLANE = new Set([
  'facade-portada/estipite.baluster', 'facade-portada/estipite.capital', 'jetty-overhang/framed_jetty.drop_pendant',
]);
const packList = (await (await fetch(`${BASE}/api/proportions`)).json()).packs || [];
const exercised = new Set();
const behind = [], short = [], refusedMissing = [], textBad = [];
let assemblyPacks = 0;
for (const p of packList) {
  const payload = await (await fetch(`${BASE}/api/proportions/${p.id}?members=true`)).json();
  if (payload.drawing === 'stack') continue;
  await visit(`#/proportions/${p.id}`);
  if (payload.drawing !== 'assemblies') {
    const said = await page.waitForSelector(`main [data-pack-page="${p.id}"] [data-refused="no-assemblies"]`, { timeout: 30000 })
      .then(() => true).catch(() => false);
    const drew = await page.$(`main [data-pack-page="${p.id}"] [data-section="plate"] svg`);
    if (!said || drew) refusedMissing.push(p.id);
    continue;
  }
  assemblyPacks += 1;
  await page.waitForSelector(`main [data-pack-page="${p.id}"] svg[data-plate]`, { timeout: 30000 }).catch(() => {});
  const r = await plateRead(p.id);
  const faces = (payload.assemblies || []).reduce((n, a) => n + ((a.geometry && a.geometry.faces) || []).length, 0);
  if (!r || r.bands.length !== faces) short.push(`${p.id} ${r ? r.bands.length : 0}/${faces}`);
  for (const b of (r ? r.bands : [])) {
    const key = `${p.id}/${b.key}`;
    if (b.x < -1e-3) { if (BEHIND_THE_PLANE.has(key)) exercised.add(key); else behind.push(`${key} ${b.x.toFixed(2)}`); }
  }
  for (const t of (r ? r.text : [])) if (t.outside || t.overlap) textBad.push(`${p.id}#${t.plate} out ${t.outside} over ${t.overlap}`);
}
check(`⑩ every pack with assemblies is drawn band for served face (${assemblyPacks} packs; ${short.join(', ') || 'none short'})`,
  assemblyPacks > 0 && short.length === 0);
check(`⑩ no band stands behind the wall plane but WP-14.4's named half rounds (${behind.join(', ') || 'none'})`,
  behind.length === 0);
check(`⑩ the half-round exemption is exercised, member by member (${[...exercised].join(', ')})`,
  exercised.size === BEHIND_THE_PLANE.size);
check(`⑩ every wall-datum plate keeps its labels inside and apart (${textBad.join('; ') || 'all'})`, textBad.length === 0);
check(`⑩ a pack with no assemblies says so and draws nothing (${refusedMissing.join(', ') || 'all'})`,
  refusedMissing.length === 0);

// ⑩c PLATES AT THE PACK'S WORD (WP-14.24, PRD tranche 2 §C.9). Axis and zones are the pack's data
// (Lucas, 25 Sep): a casing measured ACROSS from the jamb is drawn turned, an assembly the record
// divides into zones carries its zone string, and a pack whose module IS a building dimension is
// worked at the reader's figure for it. Every expectation below is read off the served payload --
// which assemblies turn, which carry zones, what the string says -- so no count or id of a turned
// or zoned assembly is written here. What this can see is geometry (the drawn boxes, the text a
// plate prints); the paint half is WP-14.15's pixel guard in ⑩b, which must still pass.
{
  const tcApi = await (await fetch(`${BASE}/api/proportions/trim-classical?members=true`)).json();
  const tcAsm = tcApi.assemblies || [];
  const turnedIds = tcAsm.filter((a) => a.axis === 'across-from-the-jamb').map((a) => a.id);
  const uprightIds = tcAsm.filter((a) => a.axis !== 'across-from-the-jamb').map((a) => a.id);
  const zoneWant = Object.fromEntries(tcAsm.filter((a) => (a.zones || []).length).map((a) => {
    const to = a.zones.map((z) => z.to_parts);
    const diffs = to.map((t, i) => t - (i ? to[i - 1] : 0));
    return [a.id, { parts: diffs.map(String).join(' + '),
      inches: diffs.map((d) => fmtIn(d * tcApi.part_in)).join(' + ') }];
  }));
  await visit('#/proportions/trim-classical');
  await page.waitForSelector('main [data-pack-page="trim-classical"] [data-bands]', { timeout: 30000 }).catch(() => {});
  const tc = await page.evaluate(() => {
    const root = document.querySelector('main [data-pack-page="trim-classical"]');
    if (!root) return null;
    const box = (el) => { const r = el.getBoundingClientRect(); return { w: r.width, h: r.height }; };
    const items = {};
    for (const it of root.querySelectorAll('svg[data-plate] [data-item]')) {
      const g = it.querySelector('[data-bands]');
      const zs = it.closest('svg').querySelector(`[data-zones="${it.getAttribute('data-item')}"]`);
      items[it.getAttribute('data-item')] = {
        axis: it.getAttribute('data-axis'), box: g ? box(g) : null,
        string: zs && zs.querySelector('[data-zone-string]') ? zs.querySelector('[data-zone-string]').textContent.trim() : null,
        inches: zs && zs.querySelector('[data-zone-inches]') ? zs.querySelector('[data-zone-inches]').textContent.trim() : null,
      };
    }
    // the zone text, held to the frame and apart from every other text the plate prints --
    // ⑩b's label check reads the plate's own labels and does not know these exist
    const zoneText = [];
    for (const svg of root.querySelectorAll('svg[data-plate]')) {
      const vb = svg.viewBox.baseVal;
      const bb = (t) => { const b = t.getBBox(); return [b.x, b.y, b.x + b.width, b.y + b.height]; };
      const zones = [...svg.querySelectorAll('[data-zone-figure], [data-zone-string], [data-zone-inches]')].map(bb);
      const others = [...svg.querySelectorAll('[data-label-text], [data-title], [data-legend] text, [data-scale-bar] text')].map(bb);
      let outside = 0, overlap = 0;
      for (const [x0, y0, x1, y1] of zones) if (x0 < -0.5 || y0 < -0.5 || x1 > vb.width + 0.5 || y1 > vb.height + 0.5) outside += 1;
      const hit = (a, b) => Math.min(a[2], b[2]) - Math.max(a[0], b[0]) > 0.5 && Math.min(a[3], b[3]) - Math.max(a[1], b[1]) > 0.5;
      for (let i = 0; i < zones.length; i++) {
        for (let j = i + 1; j < zones.length; j++) if (hit(zones[i], zones[j])) overlap += 1;
        for (const o of others) if (hit(zones[i], o)) overlap += 1;
      }
      zoneText.push({ plate: svg.getAttribute('data-plate'), zones: zones.length, outside, overlap });
    }
    const note = root.querySelector('[data-zones-note]');
    const drawn = note && note.querySelector('[data-zones-drawn]');
    const refused = note && note.querySelector('[data-refused="zones"]');
    const feet = [...root.querySelectorAll('[data-foot]')].map((f) => ({
      captions: f.getAttribute('data-captions'),
      upright: Boolean(f.querySelector('[data-term="figure-drawn-upright"], [data-cite="term:figure-drawn-upright"]')),
      turned: Boolean(f.querySelector('[data-term="figure-drawn-turned"], [data-cite="term:figure-drawn-turned"]')),
    }));
    return { items, zoneText, feet,
      drawnIds: drawn ? drawn.getAttribute('data-zones-drawn').split(' ').filter(Boolean) : [],
      refusedIds: refused ? refused.getAttribute('data-assemblies').split(' ').filter(Boolean) : [] };
  });
  const tcItems = tc ? tc.items : {};
  const notTurned = turnedIds.filter((id) => !(tcItems[id] && tcItems[id].axis === 'turned' && tcItems[id].box
    && tcItems[id].box.w > tcItems[id].box.h));
  check(`⑩c trim-classical: every assembly the record turns is drawn turned, wider than tall (${turnedIds.map((id) => `${id} ${tcItems[id] && tcItems[id].box ? `${tcItems[id].box.w.toFixed(0)}×${tcItems[id].box.h.toFixed(0)}` : '—'}`).join(', ')})`,
    turnedIds.length > 0 && notTurned.length === 0);
  const notUpright = uprightIds.filter((id) => !(tcItems[id] && tcItems[id].axis === 'upright' && tcItems[id].box
    && tcItems[id].box.h > tcItems[id].box.w));
  check(`⑩c trim-classical: every other assembly stands upright, taller than wide (${notUpright.join(', ') || 'all'})`,
    uprightIds.length > 0 && notUpright.length === 0);
  const zoneIds = Object.keys(zoneWant);
  const zoneBad = zoneIds.filter((id) => !(tcItems[id] && tcItems[id].string === zoneWant[id].parts
    && tcItems[id].inches === zoneWant[id].inches));
  check(`⑩c trim-classical: each zoned assembly prints the differences of its served to_parts (${zoneIds.map((id) => `${id} "${tcItems[id] && tcItems[id].string}" of "${zoneWant[id].parts}"`).join(', ')})`,
    zoneIds.length > 0 && zoneBad.length === 0);
  const strayZones = Object.keys(tcItems).filter((id) => !zoneWant[id] && tcItems[id].string !== null);
  check(`⑩c trim-classical: an assembly the record gives no zones prints no zone string (${strayZones.join(', ') || 'none'})`,
    strayZones.length === 0 && Object.keys(tcItems).length > zoneIds.length);
  const sameSet = (a, b) => a.length === b.length && a.every((x) => b.includes(x));
  check(`⑩c trim-classical: the zones note names the zoned and the unzoned as the payload does (${tc && tc.drawnIds.join(' ')} | ${tc && tc.refusedIds.join(' ')})`,
    Boolean(tc) && sameSet(tc.drawnIds, zoneIds) && sameSet(tc.refusedIds, tcAsm.map((a) => a.id).filter((id) => !zoneWant[id])));
  check(`⑩c trim-classical: the zone text stays inside its frame and clear of every other text (${tc && JSON.stringify(tc.zoneText)})`,
    Boolean(tc) && tc.zoneText.some((t) => t.zones > 0) && tc.zoneText.every((t) => t.outside === 0 && t.overlap === 0));
  // the caption says which way each frame is drawn, and only the way it IS drawn
  const footBad = tc ? tc.feet.filter((f) => {
    const cs = (f.captions || '').split(' ').filter(Boolean);
    return f.upright !== cs.includes('upright') || f.turned !== cs.includes('turned') || !cs.length;
  }) : [null];
  check(`⑩c trim-classical: each frame's foot captions the orientation it draws, and no other (${tc && tc.feet.map((f) => f.captions).join(' / ')})`,
    Boolean(tc) && tc.feet.length > 0 && footBad.length === 0
      && tc.feet.some((f) => f.turned) && tc.feet.some((f) => f.upright));

  // THE CLASS-A SLIDER: a pack whose module IS a building dimension is worked at the reader's
  // figure for it. The pack is FOUND from the list's `module_bound_to`, not named; the head's
  // module figure and a served rule must both move to the payload's values at two widths.
  const listed = (await (await fetch(`${BASE}/api/proportions`)).json()).packs || [];
  const bound = listed.find((p) => p.module_bound_to === 'room_width');
  if (!bound) {
    unjudged.push('⑩c a class-A slider moves its pack — no listed pack binds its module to room_width');
    console.log(' N/EV ⑩c no listed pack binds its module to room_width');
  } else {
    // the sliders live in the strip's folded "at" group: open it, then read what it offers. A
    // slider absent from a group nobody opened is absent from every page, which is how a
    // no-slider check passes vacuously -- so the ceiling slider's presence is read as the premise
    const openSliders = async () => {
      const at = page.locator('button[aria-expanded="false"][title="Show the at filters"]').first();
      if (await at.count()) { await at.click(); await page.waitForTimeout(200); }
      return page.evaluate(() => ({
        ceiling: Boolean(document.querySelector('input[type=range][aria-label="ceiling height, inches"]')),
        classA: [...document.querySelectorAll('[data-class-a]')].map((e) => ({
          dim: e.getAttribute('data-class-a'), value: (e.querySelector('input[type=range]') || {}).value ?? null })),
      }));
    };
    const readAt = async (w) => {
      const api = await (await fetch(`${BASE}/api/proportions/${bound.id}?members=true&room_width=${w}`)).json();
      await visit(`#/proportions/${bound.id}?room_width=${w}`);
      const want = fmtIn(api.module_in);
      await page.waitForFunction(([pid, m]) => {
        const el = document.querySelector(`main [data-pack-page="${pid}"] [data-module]`);
        return el && el.textContent.includes(m);
      }, [bound.id, want], { timeout: 30000 }).catch(() => {});
      const byKey = {};
      for (const r of api.derived_rules || []) (byKey[`${r.target_slot}.${r.dimension}`] ||= []).push(r);
      const shown = await page.evaluate((pid) => {
        const root = document.querySelector(`main [data-pack-page="${pid}"]`);
        if (!root) return null;
        const rules = {};
        for (const tr of root.querySelectorAll('[data-rule]')) {
          const f = tr.querySelector('[data-figure]');
          (rules[tr.getAttribute('data-rule')] ||= []).push(f ? f.textContent.trim() : null);
        }
        const m = root.querySelector('[data-module]');
        return { module: m ? m.textContent : '', rules };
      }, bound.id);
      return { api, want, byKey, shown, sliders: await openSliders() };
    };
    const at192 = await readAt(192);
    const at288 = await readAt(288);
    // the rows whose served value moves with the width -- those are the ones that prove it
    const moving = Object.keys(at192.byKey).filter((k) => at288.byKey[k] && at192.byKey[k].length === 1
      && at288.byKey[k].length === 1 && at192.byKey[k][0].units === 'in'
      && at192.byKey[k][0].value !== at288.byKey[k][0].value);
    const rowsAgree = (at) => moving.every((k) => at.shown && (at.shown.rules[k] || []).includes(fmtIn(at.byKey[k][0].value)));
    check(`⑩c ${bound.id}: ?room_width= moves the module to the served figure (${at192.want} → ${at288.want})`,
      Boolean(at192.shown && at288.shown) && at192.want !== at288.want
        && at192.shown.module.includes(at192.want) && at288.shown.module.includes(at288.want));
    check(`⑩c ${bound.id}: ?room_width= moves the rules to the served figures (${moving.length} rows that move)`,
      moving.length > 0 && rowsAgree(at192) && rowsAgree(at288));
    const offered = at288.sliders.classA;
    check(`⑩c ${bound.id}: the page offers its class-A slider, resting at the address's width (${JSON.stringify(offered)})`,
      at288.sliders.ceiling && offered.length === 1 && offered[0].dim === 'room_width' && offered[0].value === '288');
    // and moving it writes the address, the way ?ceiling= is written -- the URL decides
    const want240 = fmtIn((await (await fetch(`${BASE}/api/proportions/${bound.id}?members=true&room_width=240`)).json()).module_in);
    await page.evaluate(() => {
      const el = document.querySelector('[data-class-a="room_width"] input[type=range]');
      if (!el) return;
      Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set.call(el, '240');
      el.dispatchEvent(new Event('input', { bubbles: true }));
    });
    await page.waitForFunction(([pid, m]) => {
      const el = document.querySelector(`main [data-pack-page="${pid}"] [data-module]`);
      return /room_width=240\b/.test(location.hash) && el && el.textContent.includes(m);
    }, [bound.id, want240], { timeout: 30000 }).catch(() => {});
    const moved = await page.evaluate((pid) => ({ hash: location.hash,
      module: (document.querySelector(`main [data-pack-page="${pid}"] [data-module]`) || {}).textContent || '' }), bound.id);
    check(`⑩c ${bound.id}: moving the slider writes ?room_width= and re-dimensions the pack (${moved.hash}, ${want240})`,
      /room_width=240\b/.test(moved.hash) && moved.module.includes(want240) && want240 !== at288.want);
    // and no other pack offers one: a pack whose module is bound to nothing, and a pack whose
    // module is bound to a dimension every pack already has a slider for (the ceiling)
    const others = [listed.find((p) => !p.module_bound_to && p.drawing === 'assemblies'),
      listed.find((p) => p.module_bound_to && p.module_bound_to !== 'room_width')].filter(Boolean);
    for (const o of others) {
      await visit(`#/proportions/${o.id}?room_width=288`);
      await page.waitForSelector(`main [data-pack-page="${o.id}"] [data-module]`, { timeout: 30000 }).catch(() => {});
      const sl = await openSliders();
      check(`⑩c ${o.id}: a pack whose module is ${o.module_bound_to || 'bound to nothing'} offers no class-A slider, whatever the address carries (${sl.classA.map((c) => c.dim).join(', ') || 'none'})`,
        sl.ceiling && sl.classA.length === 0);
    }
    check(`⑩c the no-slider half has both of its cases (${others.map((o) => o.id).join(', ')})`, others.length === 2);
  }

  // THE INDEX THUMBNAILS: one per pack the list serves a thumbnail for, drawn member for served
  // face, and none -- a stated blank -- for a pack with no assemblies or a stacked order.
  await visit('#/proportions');
  await page.waitForSelector('main [data-pack-list] [data-pack-row]', { timeout: 20000 }).catch(() => {});
  const idx = await page.evaluate(() => {
    const out = {};
    for (const row of document.querySelectorAll('main [data-pack-list] [data-pack-row]')) {
      const svg = row.querySelector('svg[data-thumb]');
      const none = row.querySelector('[data-thumb-none]');
      out[row.getAttribute('data-pack-row')] = {
        thumb: svg ? svg.getAttribute('data-thumb') : null,
        assembly: svg ? svg.getAttribute('data-thumb-assembly') : null,
        members: svg ? svg.querySelectorAll('[data-thumb-member]').length : 0,
        none: none ? none.getAttribute('data-thumb-none') : null,
      };
    }
    return out;
  });
  const thumbBad = [], thumbStray = [];
  for (const p of listed) {
    const row = idx[p.id];
    if (!row) { thumbBad.push(`${p.id} not listed`); continue; }
    if (p.thumb) {
      if (row.thumb !== p.id || row.assembly !== p.thumb.assembly || row.members !== (p.thumb.geometry.faces || []).length)
        thumbBad.push(`${p.id} ${row.members}/${(p.thumb.geometry.faces || []).length}`);
    } else if (row.thumb || row.none === null) thumbStray.push(`${p.id} (${p.drawing || 'no assemblies'})`);
  }
  check(`⑩c the index draws each served thumbnail, member for served face (${listed.filter((p) => p.thumb).length} packs; ${thumbBad.join(', ') || 'none short'})`,
    listed.some((p) => p.thumb) && thumbBad.length === 0);
  check(`⑩c a pack with no assemblies, or a stacked order, draws no thumbnail and says which (${thumbStray.join(', ') || 'none drawn'})`,
    listed.some((p) => !p.drawing) && thumbStray.length === 0
      && listed.filter((p) => !p.thumb).every((p) => idx[p.id] && idx[p.id].none === (p.drawing || 'none')));
}
await shot('proportions-plates-at-the-packs-word', [1440, 1280]);

// ⑨ Fault Corpus
await visit('#/faults');
await page.waitForSelector('text=solecisms', { timeout: 15000 });
/* A BARE ADDRESS NAMES NO FAULT, SO NO FAULT IS SHOWN (WP-14.27, PRD §C.12). This block used to
   wait for the card of `porch-too-shallow-to-inhabit`, which the surface drew under a bare
   #/faults because it was typed into the component as the default -- a record the address never
   named. The bare page now lists the corpus and says no record is chosen, in the words of the
   `no-record-chosen` record; a fault is shown only once it is PICKED, and a pick is an address:
   it is read back off the hash, survives a reload, and Back returns to the bare page with the card
   gone. The fault picked is the list's first, read off the page and never named here. */
let faultPicked = null;
let faultsVoice = null;   // read on the opening pane, inside the block below
{
  await page.waitForSelector('main [data-no-record="faults"] [data-term="no-record-chosen"]', { timeout: 15000 })
    .catch(() => {});
  const rec = await termOf('no-record-chosen');
  const cards = await page.locator('main article[data-fault]').count();
  const word = await page.locator('main [data-no-record="faults"] [data-term="no-record-chosen"]').first()
    .innerText().catch(() => '');
  check(`a bare #/faults shows no fault card (${cards}) and says no record is chosen in its record's word ("${word.trim()}")`,
    cards === 0 && !!rec && word.trim().toLowerCase() === String(rec.term).toLowerCase());
  const row = page.locator('main [data-fault-row]').first();
  faultPicked = await row.getAttribute('data-fault-row').catch(() => null);
  await row.click().catch(() => {});
  await page.waitForSelector(`main article[data-fault="${faultPicked}"]`, { timeout: 15000 }).catch(() => {});
  const placeAfter = parseHash(await page.evaluate(() => location.hash));
  check(`picking a fault writes it to the address (${faultPicked} → ${placeAfter.selection.fault})`,
    !!faultPicked && placeAfter.surface === 'faults' && placeAfter.selection.fault === faultPicked);
  await page.reload({ waitUntil: 'networkidle' });
  await page.waitForSelector(`main article[data-fault="${faultPicked}"]`, { timeout: 15000 }).catch(() => {});
  check(`and a reload keeps the fault it named (${faultPicked})`,
    await page.locator(`main article[data-fault="${faultPicked}"]`).count() === 1
    && await page.locator('main [data-no-record="faults"]').count() === 0);
  await page.goBack().catch(() => {});
  await page.waitForSelector('main [data-no-record="faults"]', { timeout: 15000 }).catch(() => {});
  check('and Back to the bare address takes the card away with it',
    parseHash(await page.evaluate(() => location.hash)).selection.fault === undefined
    && await page.locator('main article[data-fault]').count() === 0
    && await page.locator('main [data-no-record="faults"]').count() === 1);
  /* THE VOICE LINE STANDS ON THE OPENING PANE (26 Nov 2026, the two rooms). It was in the head of
     the fault LIST, in small type over the rows, so this check read it with a fault open. It is
     part of what the page opens on now -- its own line at display size, the three severity
     figures, then this sentence -- and a fault chosen is set as an article with nothing above it.
     So it is read here, at the bare address, where the walk already stands; reading it below with
     a card open would assert the old layout. */
  faultsVoice = /explaining an economy/i.test(await page.locator('main').innerText());
  await page.goForward().catch(() => {});
  await page.waitForSelector(`main article[data-fault="${faultPicked}"]`, { timeout: 15000 }).catch(() => {});
}
await page.waitForSelector('main >> text=dishonest', { timeout: 15000 }).catch(() => {});
const faults = await page.locator('main').innerText();
if (faultsVoice === null) unjudged.push('the fault corpus voice line -- no fault row was drawn to pick, so the walk never stood on the opening pane it is read from');
else check('fault corpus voice line present on the opening pane', faultsVoice);
check('fix tiers named plainly', /dishonest/i.test(faults));
/* THE CARD ANSWERS FIRST (WP-14.11). Every fault record carries `correct_practice` (the right way)
   and `detection` (how to spot it), and the card rendered neither. They lead now, read here in
   DOCUMENT ORDER off the card, and each is held to the record the API serves for the fault on
   screen -- whichever one that is, read off the card rather than named. */
{
  await page.waitForSelector('main article[data-fault] [data-fault-section]', { timeout: 15000 }).catch(() => {});
  const fid = await page.locator('main article[data-fault]').first().getAttribute('data-fault').catch(() => null);
  const order = await page.$$eval('main article[data-fault] [data-fault-section]',
    (els) => els.map((el) => el.getAttribute('data-fault-section')));
  check(`the fault card answers first: the right way, then how to spot it, then the rest (${order.join(' · ')})`,
    order[0] === 'correct_practice' && order[1] === 'detection' && order.length > 2);
  const rec = fid ? await (await fetch(`${BASE}/api/faults/${fid}`)).json() : {};
  const flat = (x) => String(x || '').replace(/\s+/g, ' ').trim();
  const cp = await page.locator('main [data-fault-section="correct_practice"] p').first().innerText().catch(() => '');
  const dt = await page.locator('main [data-fault-section="detection"] p').first().innerText().catch(() => '');
  check(`and both are the record's own words (${fid})`, Boolean(rec.correct_practice) && Boolean(rec.detection)
    && flat(cp) === flat(rec.correct_practice) && flat(dt) === flat(rec.detection));
}
await shot('faults');

/* THE CORPUS READ FOR ONE STYLE, IN THE DOSSIER'S THREE GROUPS (WP-14.27). The dossier's "N more,
   written for every house" link lands here with `?style=`, and the list used to run every fault
   the style reads in one undivided column. Held to the dossier's OWN partition, fetched here from
   the same route the page reads -- the order, the counts and each heading's record -- so the page
   cannot be passed by re-deriving the partition the way the walk did. */
{
  const sid = 'tidewater-georgian';
  const part = await fetch(`${BASE}/api/styles/${sid}/dossier`).then((r) => (r.ok ? r.json() : null))
    .then((d) => (d && d.faults) || null).catch(() => null);
  await visit(formatHash('faults', {}, { style: sid }));
  await page.waitForSelector('main [data-fault-group], main [data-fault-groups-unjudged]', { timeout: 30000 })
    .catch(() => {});
  const groups = await page.$$eval('main [data-fault-group]', (gs) => gs.map((g) => ({
    id: g.getAttribute('data-fault-group'), n: Number(g.getAttribute('data-fault-group-count')),
    rows: g.querySelectorAll('[data-fault-row]').length,
    term: g.querySelector('[data-term]') ? g.querySelector('[data-term]').getAttribute('data-term') : null,
    word: g.querySelector('[data-term]') ? g.querySelector('[data-term]').innerText.trim() : null })));
  const unj = await page.locator('main [data-fault-groups-unjudged]').count();
  if (!part) {
    unjudged.push(`the Fault Corpus's style groups -- the ${sid} dossier served no fault partition`);
  } else {
    const want = [['here', (part.verdict_here || []).length], ['lineage', (part.lineage || []).length],
      ['universal', part.universal_count]].filter(([, n]) => n > 0);
    check(`the Fault Corpus read for ${sid} groups its list as the dossier does (${groups.map((g) => `${g.id} ${g.n}`).join(', ') || (unj ? 'unjudged' : 'none')})`,
      unj === 0 && JSON.stringify(groups.map((g) => [g.id, g.n])) === JSON.stringify(want)
      && groups.every((g) => g.rows === g.n));
    const words = await Promise.all(groups.map((g) => termOf(`fault-group-${g.id}`)));
    // the eyebrow sets its words in capitals, and `innerText` returns them as painted
    const lc = (x) => String(x || '').toLowerCase();
    check(`and each group is headed by its own record (${groups.map((g) => `${g.term}: "${g.word}"`).join('; ')})`,
      groups.length > 0 && groups.every((g, i) => g.term === `fault-group-${g.id}` && !!words[i]
        && lc(g.word) === lc(words[i].term)));
  }
  await shot('faults-grouped');
}

// ⑤ Brief Intake
await visit('#/brief');
await page.waitForSelector('text=feasibility', { timeout: 15000 });
const brief = await page.locator('main').innerText();
check('silences are named as decisions', /becomes a composer decision/i.test(brief));
// WP-2.3 landed; the panel now says WHERE the conflict set is named (the bench, on a plan)
// rather than that it does not exist. The assertion moved with the claim.
/* WP-14.31: the pointer's words are two records' and its sentence the conflict set's definition,
   so they are held to those records rather than to a phrase this file remembers. */
{
  const [csRec, benchRec] = await Promise.all([termOf('conflict-set'), termOf('on-the-bench')]);
  const link = page.locator('main [data-conflict-link]').first();
  const linkText = (await link.innerText().catch(() => '')).replace(/\s+/g, ' ').trim();
  const href = await link.getAttribute('href').catch(() => null);
  const defText = (await page.locator('main [data-conflict-definition]').first().innerText().catch(() => ''))
    .replace(/\s+/g, ' ').trim();
  if (!csRec || !benchRec) {
    unjudged.push('the brief\'s conflict-set pointer -- GET /api/glossary/conflict-set or on-the-bench did not answer');
  } else {
    check(`conflict set located, not promised (${linkText})`,
      linkText.toLowerCase() === `${csRec.term} · ${benchRec.term}`.toLowerCase()
      && !!href && parseHash(href).surface === 'workbench');
    check('feasibility still advisory, and the conflict set is a plan\'s, never a brief\'s',
      /feasibility\s*·\s*advisory/i.test(brief) && defText === csRec.definition.replace(/\s+/g, ' ').trim());
  }
}
/* WP-14.10 (PRD §J.1): EVERY BUDGET OPTION IS ONE THE BRIEF SCHEMA ADMITS, AND THEY ARE ALL OF
   THEM. The form offered `entry`, `move-up`, `custom` and `estate` against a schema admitting
   `value`, `mid`, `custom` and `unlimited`, so three of the four a reader could pick refused the
   whole brief at compose. Read against the schema the server serves, not against a list here --
   a list here would be a third spelling of the enum. The count of options is asserted first, so
   a selector matching nothing cannot make "every option is admitted" true of no options. */
{
  const sch = await fetch(BASE + '/api/schema/brief').then((r) => (r.ok ? r.json() : null)).catch(() => null);
  const tiers = sch && sch.schema && sch.schema.properties && sch.schema.properties.context
    && sch.schema.properties.context.properties && sch.schema.properties.context.properties.budget_tier
    && sch.schema.properties.context.properties.budget_tier.enum;
  if (!Array.isArray(tiers) || !tiers.length) {
    unjudged.push('the budget tiers -- GET /api/schema/brief states no budget_tier enum to hold them to');
  } else {
    await page.waitForFunction(() =>
      document.querySelectorAll('select[data-field="budget_tier"] option[data-tier]').length > 0,
    null, { timeout: 15000 }).catch(() => {});
    const opts = await page.$$eval('select[data-field="budget_tier"] option',
      (os) => os.map((o) => o.value).filter(Boolean));
    const off = opts.filter((o) => !tiers.includes(o));
    check(`the budget offers tiers to be judged (${opts.length})`, opts.length > 0);
    check(`every budget option is one the brief schema admits (${off.length ? 'off it: ' + off.join(', ') : 'none off it'})`,
      opts.length > 0 && off.length === 0);
    check(`and the options are the schema's, all of them (${opts.length} of ${tiers.length})`,
      opts.length === tiers.length);
  }
  // an act is a button, not a filter chip announcing itself as a toggle
  const compose = await page.evaluate(() => {
    const b = document.querySelector('main button[data-compose]');
    return b ? { pressed: b.getAttribute('aria-pressed'), text: b.textContent.trim() } : null;
  });
  check(`Compose is a real button, not a toggle (${compose ? compose.text : 'absent'})`,
    !!compose && compose.pressed === null && /compose/i.test(compose.text));
}
await shot('brief');

/* `?style=` SEEDS THE BRIEF AND `?example=` LOADS ONE (WP-14.10, PRD §E). The style is read back
   from the picker by the style's NAME, which is what the reader sees, against the name the API
   gives that id; the example by its own `name` field, and the address must lose `example` once it
   has done its work, so a refresh keeps a reader's edits rather than loading the example over them. */
{
  const seed = 'craftsman';
  const rec = await fetch(`${BASE}/api/styles/${seed}`).then((r) => (r.ok ? r.json() : null)).catch(() => null);
  const want = rec && (rec.name || (rec.summary && rec.summary.name));
  await visit(`#/brief?style=${seed}`);
  await page.waitForFunction((w) => {
    const i = document.querySelector('main input[role="combobox"]');
    return i && w && i.value === w;
  }, want, { timeout: 15000 }).catch(() => {});
  const shown = await page.evaluate(() => document.querySelector('main input[role="combobox"]')?.value || null);
  check(`?style= seeds the brief's style, shown by name (${shown} against ${want})`, !!want && shown === want);

  const ex = await fetch(`${BASE}/api/briefs/examples/family-georgian`).then((r) => (r.ok ? r.json() : null)).catch(() => null);
  if (!ex || !ex.name) {
    unjudged.push('?example= -- the server serves no family-georgian example brief to load');
  } else {
    await visit('#/brief?example=family-georgian');
    await page.waitForFunction((n) => [...document.querySelectorAll('main input')].some((i) => i.value === n),
      ex.name, { timeout: 15000 }).catch(() => {});
    const loaded = await page.evaluate((n) => [...document.querySelectorAll('main input')].some((i) => i.value === n), ex.name);
    const hash = await page.evaluate(() => location.hash);
    check(`?example= loads the shipped brief by its name (${ex.name})`, loaded);
    check(`and leaves the address naming its style rather than the example (${hash})`,
      !/example=/.test(hash) && parseHash(hash).selection.style === ex.style);
  }
}

/* A PLAN TYPE STARTS THE BRIEF THAT NAMES IT, AND THE CANDIDATE SAYS SO (WP-14.25, PRD §C.5).
   Ruled 25 Sep 2026: a brief may name a parti and the composer guarantees it a place among the
   candidates. The plan type is READ off the dossier the server serves, preferring a lineage one
   where the style has one: the composer's own ranking is the least likely to return it, so it is
   the guarantee and not the ranking that puts it among the candidates. The compose is posted by
   the form itself, and the walk adds ONE field to that post, `revise: false`, because the placed
   revision loop runs for minutes on the proving engine and the flag this block reads is written by
   the composer before any round runs. The brief the form posted is read back off that same post,
   so the parti is asserted on what left the browser and not on what the page shows. */
{
  const sid = 'tidewater-georgian';
  const dos = await fetch(`${BASE}/api/styles/${sid}/dossier`).then((r) => (r.ok ? r.json() : null)).catch(() => null);
  const pts = (dos && dos.plan_types && dos.plan_types.partis) || [];
  const target = pts.find((p) => p.nativity === 'lineage') || pts[0];
  // the walk's own reader of a record (`termOf`, above): the route wraps the record in `term`
  const rec = await termOf('start-a-brief-from-a-plan-type');
  const flagRec = await termOf('named-by-the-brief');
  if (!target) {
    unjudged.push(`the plan-type link -- the ${sid} dossier lists no plan type to start a brief from`);
  } else {
    await visit(formatHash('style', { style: sid, section: 'plans' }, {}));
    const link = page.locator(`main a[data-start-brief="${target.id}"]`);
    await link.first().waitFor({ timeout: 15000 }).catch(() => {});
    const n = await link.count();
    check(`the plan type ${target.id} (${target.nativity}) offers to start a brief (${n} link)`, n === 1);
    const word = n ? (await link.first().innerText()).trim() : '';
    check(`and the link is worded by its glossary record ("${word}")`, !!rec && !!rec.term && word === rec.term);
    if (n) {
      await link.first().click();
      await page.waitForFunction(() => location.hash.startsWith('#/brief'), null, { timeout: 15000 }).catch(() => {});
    }
    const hash = await page.evaluate(() => location.hash);
    const sel = parseHash(hash).selection;
    check(`the link lands on Brief Intake naming the style and the parti (${hash})`,
      parseHash(hash).surface === 'brief' && sel.style === sid && sel.parti === target.id);
    await page.waitForFunction((id) => {
      const s = document.querySelector('main select[data-field="parti"]');
      return s && s.value === id;
    }, target.id, { timeout: 20000 }).catch(() => {});
    const shown = await page.evaluate(() => {
      const s = document.querySelector('main select[data-field="parti"]');
      const o = s && s.selectedOptions[0];
      return s ? { value: s.value, nativity: o ? o.getAttribute('data-nativity') : null,
        group: o && o.parentElement && o.parentElement.tagName === 'OPTGROUP' ? o.parentElement.label : null } : null;
    });
    check(`the parti select shows the plan type the link named (${shown ? shown.value : 'no select'})`,
      !!shown && shown.value === target.id);
    check(`and files it under the nativity the server stated (${shown && shown.nativity} in "${shown && shown.group}")`,
      !!shown && shown.nativity === target.nativity);
    await shot('brief-parti', [1440]);

    // one candidate asked for, so a named parti the ranking passes over is APPENDED rather than returned
    await page.locator('main div:has(> span:text-is("candidates")) > input').first().fill('1').catch(() => {});
    let posted = null;
    const route = '**/api/compose';
    await page.route(route, async (r) => {
      let body = {};
      try { body = JSON.parse(r.request().postData() || '{}'); } catch { body = {}; }
      posted = body;
      await r.continue({ postData: JSON.stringify({ ...body, revise: false }),
        headers: { ...r.request().headers(), 'content-type': 'application/json' } });
    });
    const accepted = page.waitForResponse((r) => r.url().endsWith('/api/compose') && r.request().method() === 'POST',
      { timeout: 30000 }).catch(() => null);
    await page.locator('main button[data-compose]').click().catch(() => {});
    const resp = await accepted;
    await page.unroute(route);
    const jobId = resp && resp.ok() ? (await resp.json().catch(() => ({}))).job_id : null;
    check(`the brief the form posted names the parti (${posted && posted.brief ? posted.brief.parti : 'nothing posted'})`,
      !!posted && !!posted.brief && posted.brief.parti === target.id);
    check(`and the composer accepted it (${resp ? resp.status() : 'no response'})`, !!jobId);
    if (jobId) {
      await page.waitForSelector(`main [data-named-by-brief="${target.id}"]`, { timeout: 240000 }).catch(() => {});
      const flag = await page.evaluate((id) => {
        const f = document.querySelector(`main [data-named-by-brief="${id}"]`);
        return f ? f.innerText.trim() : null;
      }, target.id);
      check(`the candidate composed from it is marked named by the brief ("${flag}")`,
        !!flag && !!flagRec && flag === flagRec.term);
      const job = await fetch(`${BASE}/api/jobs/${jobId}`).then((r) => (r.ok ? r.json() : null)).catch(() => null);
      const np = job && job.result && job.result.named_parti;
      const cand = job && job.result && (job.result.candidates || []).find((c) => c.parti === target.id);
      check(`and the job says the same: named_parti ${np ? JSON.stringify({ returned: np.returned, appended: np.appended, nativity: np.nativity }) : 'absent'}`,
        !!np && np.parti === target.id && np.returned === true && np.nativity === target.nativity
        && !!cand && cand.named_by_brief === true);
      const flagged = await page.$$eval('main [data-named-by-brief]', (fs) => fs.length);
      check(`and only that candidate carries the flag (${flagged})`, flagged === 1);

      /* WP-14.27: the strip above the columns counts the SET and names the appended one apart.
         It printed `returned {candidates.length} of {asked}`, so asking for one with a named
         parti the ranking passed over read "returned 2 of 1 asked for" -- a count true of
         nothing. Held to the job's own `named_parti` rather than to a literal. */
      const strip = await page.evaluate(() => {
        const s = document.querySelector('main [data-set-size]');
        const a = s && s.querySelector('[data-named-appended]');
        return s ? { own: Number(s.getAttribute('data-set-size')), asked: Number(s.getAttribute('data-set-asked')),
          appended: a ? a.getAttribute('data-named-appended') : null, text: s.innerText.trim(),
          word: a && a.querySelector('[data-term]') ? a.querySelector('[data-term]').innerText.trim() : null } : null;
      });
      const total = ((job && job.result && job.result.candidates) || []).length;
      const wantAppended = !!np && np.returned === true && np.appended === true;
      check(`the strip counts the set and not the appendage (${strip ? strip.text : 'no strip'})`,
        !!strip && strip.own <= strip.asked && strip.own === total - (wantAppended ? 1 : 0)
        && new RegExp(`returned ${strip.own} of ${strip.asked} asked for`).test(strip.text));
      check(`and names the appended candidate apart, by its record (${strip && strip.appended} / "${strip && strip.word}")`,
        !!strip && (wantAppended
          ? strip.appended === target.id && !!flagRec && strip.word === flagRec.term
          : strip.appended === null));

      /* WP-14.27: a column words its nativity from the SERVED nativity, by its record. A lineage
         diagram used to read "NOT native to this style -- native to an ancestor ...", which
         contradicts itself in one line. */
      if (cand && cand.nativity) {
        const natRec = await termOf(NATIVITY_TERMS[cand.nativity]);
        const nat = await page.evaluate((id) => {
          const p = document.querySelector(`main [data-candidate="${id}"] [data-nativity]`);
          const t = p && p.querySelector('[data-term]');
          return p ? { nativity: p.getAttribute('data-nativity'), term: t ? t.getAttribute('data-term') : null,
            word: t ? t.innerText.trim() : null, text: p.innerText } : null;
        }, target.id);
        check(`the column words the served nativity (${cand.nativity}) by its record ("${nat && nat.word}")`,
          !!nat && nat.nativity === cand.nativity && nat.term === NATIVITY_TERMS[cand.nativity]
          && !!natRec && nat.word === natRec.term
          && (cand.nativity === 'borrowed' || !/NOT native/i.test(nat.text)));
      } else {
        unjudged.push('the column nativity -- the job served no nativity on the named candidate');
      }

      /* WP-14.27: picking a column writes the numeric `candidate` key and survives a reload. */
      const n = ((job && job.result && job.result.candidates) || []).findIndex((c) => c.parti === target.id);
      await page.locator(`main [data-candidate="${target.id}"] h3`).first().click().catch(() => {});
      await page.waitForFunction((want) => location.hash.startsWith(`#/candidates/${want}`),
        n, { timeout: 10000 }).catch(() => {});
      const pickHash = await page.evaluate(() => location.hash);
      const picked = parseHash(pickHash).selection.candidate;
      const selNow = async () => page.evaluate((id) =>
        !!document.querySelector(`main [data-candidate="${id}"][data-selected]`), target.id);
      /* The address is written FIRST and the column is marked a frame later: `nav.select` pushes
         with `location.hash = …`, and the render follows the asynchronous `hashchange`. Read once
         the moment the hash matched, the mark was absent in 15 of 16 picks on a probe (about
         20 ms late every time, never missing), so this check went red on WP-14.33's walk over
         code nothing had touched. It waits for the mark now, bounded; a column that is never
         marked still fails, five seconds later. */
      await page.waitForFunction((id) =>
        !!document.querySelector(`main [data-candidate="${id}"][data-selected]`), target.id,
      { timeout: 5000 }).catch(() => {});
      check(`picking a candidate's column writes it in the address (candidate=${picked}, the server's index ${n})`,
        n >= 0 && picked === n && await selNow());
      await page.reload();
      await page.waitForSelector(`main [data-candidate="${target.id}"]`, { timeout: 60000 }).catch(() => {});
      check('and the picked column is still the chosen one after a reload', await selNow());

      /* THE STRIP SAYS WHAT THE PICK CAN DO (15 Oct 2026). A click selects and loads nothing, so
         the strip's act is the visible way on to the bench, and it must agree with what the type's
         facts have been asked of that candidate in the job the server served: a link for a refused
         candidate offers an act that does nothing, a refusal worn by a drawable one takes the way
         on away, and a candidate nobody judged must not read as one the bench will draw. The
         expectation is read off the SERVED job's raw fields and never off the app's own reader of
         them. The strip must be PRESENT first -- a selector that matches nothing reads the same as
         a set with nothing refused. This block composes with the loop off (`revise: false`), so
         every candidate here is one nobody judged; the refused and placed branches are driven
         against a rewritten job just below, because whether a real compose is refused is not ours
         to choose. */
      const servedSet = (job && job.result && job.result.candidates) || [];
      const served = servedSet[n];
      const servedStanding = (c) => (c && c.refused ? 'refused'
        : c && c.revision && typeof c.revision === 'object'
          && c.revision.stop_reason !== 'placement-could-not-be-evaluated' ? 'open' : 'unjudged');
      const act = await page.evaluate(() => {
        const a = document.querySelector('[data-selection-action]');
        return a ? { state: a.getAttribute('data-selection-action'), tag: a.tagName.toLowerCase() } : null;
      });
      const want = servedStanding(served);
      check(`the strip's act on the picked column agrees with what its job served (want ${want}, read ${act && act.state})`,
        !!served && !!act && act.state === want && (want === 'refused' ? act.tag !== 'button' : act.tag === 'button'));
      const tally = await page.evaluate(() => {
        const num = (sel, attr) => { const t = document.querySelector(sel); return t ? Number(t.getAttribute(attr)) : 0; };
        return { refused: num('[data-set-refused]', 'data-set-refused'), unjudged: num('[data-set-unjudged]', 'data-set-unjudged') };
      });
      const servedTally = {
        refused: servedSet.filter((c) => servedStanding(c) === 'refused').length,
        unjudged: servedSet.filter((c) => servedStanding(c) === 'unjudged').length,
      };
      check(`the set's tally is the job's own count (served ${JSON.stringify(servedTally)}, read ${JSON.stringify(tally)})`,
        !!act && tally.refused === servedTally.refused && tally.unjudged === servedTally.unjudged);

      /* THE REFUSED BRANCH, AND THE WAY ON TO THE BENCH, DRIVEN (15 Oct 2026). The job is rewritten
         on its way to the page so that one candidate is refused by the type's own facts (with no
         fatal finding on it: the two measures are independent) and the next was placed and not
         turned down. The walk's real compose cannot be made to refuse, and a check whose branch
         it never reaches reads green over nothing -- the audit of this change found the refused
         strip, the tally above zero and the refused column line driven by no check. Then:
           - a stale EXAMPLE is put on the bench, which is the state that sent a reader to a screen
             that would not draw their pick, and Next must not lead to it;
           - the strip says the refused pick cannot be drawn and offers no link;
           - the placed pick offers a link, the link loads THAT candidate, and only then is Next on;
           - and Next follows the pick: pick the other candidate and it is held again. */
      if (servedSet.length >= 2) {
        const STUB = { kind: 'type-fact-downgraded', facts: ['stacks', 'tiling'], conflicts: [],
          lines: ['the walk rewrote this job: a declared stack is drawn clear of the room it names'] };
        const jobPath = `/api/jobs/${jobId}`;
        const matchJob = (u) => u.pathname === jobPath;
        // what this block found on the bench and in the address, put back at the end so the blocks
        // after it meet the bench they always did
        const before = await page.evaluate(() => ({ plan: localStorage.getItem('tdl-workbench-plan'),
          session: localStorage.getItem('tdl-workbench-session'), hash: location.hash }));
        await page.route(matchJob, async (r) => {
          if (r.request().method() !== 'GET') { await r.continue(); return; }
          const real = await r.fetch();
          const body = await real.json();
          const cs = (body.result && body.result.candidates) || [];
          cs[0] = { ...cs[0], refused: STUB, revision: null };
          cs[1] = { ...cs[1], refused: null, revision: { stop_reason: 'converged', summary: { rounds: 0, moves_applied: 0 } } };
          await r.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(body) });
        });
        const example = await fetch(`${BASE}/api/plans/examples/tidewater-georgian-careful`)
          .then((r) => (r.ok ? r.json() : null)).catch(() => null);
        if (!example) {
          unjudged.push('the refused strip and Next-follows-the-pick -- the example record to leave on the bench was not served');
        } else {
          await page.evaluate((plan) => {
            localStorage.setItem('tdl-workbench-plan', JSON.stringify(plan));
            const cur = JSON.parse(localStorage.getItem('tdl-workbench-session') || '{}');
            localStorage.setItem('tdl-workbench-session',
              JSON.stringify({ ...cur, planFrom: { kind: 'example', planId: plan.id } }));
          }, example);
          const read = async () => page.evaluate(() => {
            const a = document.querySelector('[data-selection-action]');
            const next = document.querySelector('[data-next]');
            const num = (sel, attr) => { const t = document.querySelector(sel); return t ? Number(t.getAttribute(attr)) : 0; };
            return {
              act: a ? { state: a.getAttribute('data-selection-action'), tag: a.tagName.toLowerCase(),
                text: a.textContent.trim(), disabled: a.hasAttribute('disabled') } : null,
              next: next ? { id: next.getAttribute('data-next'), link: next.tagName === 'A',
                blocked: next.hasAttribute('data-next-blocked'), text: next.textContent.trim() } : null,
              tally: { refused: num('[data-set-refused]', 'data-set-refused'), unjudged: num('[data-set-unjudged]', 'data-set-unjudged') },
              mark: document.querySelectorAll('[data-candidate-n="0"] [data-candidate-refused-mark]').length,
              markOther: document.querySelectorAll('[data-candidate-n="1"] [data-candidate-refused-mark]').length,
              line: document.querySelectorAll('[data-candidate-n="0"] [data-candidate-refused]').length,
              planFrom: (JSON.parse(localStorage.getItem('tdl-workbench-session') || '{}')).planFrom || null,
              hash: location.hash,
            };
          });
          const settle = async () => { await page.waitForSelector('[data-candidate-n="1"]', { timeout: 60000 }).catch(() => {}); await page.waitForTimeout(300); };
          await page.evaluate(() => { location.hash = '#/candidates'; });
          await page.reload();
          await settle();
          let st = await read();
          check(`with an example left on the bench and nothing picked, Next from the candidates is held (not a link; "${st.next && st.next.text}")`,
            !!st.next && st.next.blocked && !st.next.link && /open a candidate/.test(st.next.text));
          await page.evaluate(() => { location.hash = '#/candidates/0'; });
          await page.waitForFunction(() => !!document.querySelector('[data-selection-action]'), null, { timeout: 10000 }).catch(() => {});
          await page.waitForTimeout(300);
          st = await read();
          check(`the refused pick says it cannot be drawn and offers no link ("${st.act && st.act.text}")`,
            !!st.act && st.act.state === 'refused' && st.act.tag !== 'button'
            && /is refused, so it cannot be drawn/.test(st.act.text) && /stacks, tiling not held/.test(st.act.text));
          check(`and the set tallies it (${JSON.stringify(st.tally)}), marks the column on its counts line (${st.mark}) and says so at its foot (${st.line})`,
            st.tally.refused === 1 && st.mark === 1 && st.markOther === 0 && st.line === 1);
          // the refused pick holds Next for its own reason too: "open it" cannot be followed for it
          check(`Next holds for a refused pick in words that can be followed ("${st.next && st.next.text}")`,
            !!st.next && /refused/.test(st.next.text));
          await shot('candidates-refused', [1440]);

          /* THE TALLY NAMES ITS POPULATION, AND THE STRIP IS HEARD (audit follow-up, 16 Oct 2026).
             "N refused" beside "returned X of Y asked for" counted columns the second leaves out
             (the diagram the brief named, appended after the set), so the count is "N of M" over
             the columns on screen. The strip is a polite live region: picking a column is answered
             aloud, and the error stays a separate alert outside it. */
          const popul = await page.evaluate(() => ({
            columns: document.querySelectorAll('main [data-candidate-n]').length,
            text: (document.querySelector('[data-set-refused]') || { textContent: '' }).textContent.replace(/\s+/g, ' ').trim(),
            live: (() => {
              const r = document.querySelector('[data-selection-live]');
              const a = document.querySelector('[data-selection-action]');
              return !!r && r.getAttribute('role') === 'status' && r.getAttribute('aria-live') === 'polite' && !!a && r.contains(a);
            })(),
          }));
          check(`the tally is over the columns on screen ("${popul.text}", ${popul.columns} columns)`,
            popul.columns >= 2 && new RegExp(`(^|\\s)1 of ${popul.columns}\\s`).test(popul.text + ' '));
          check('and the strip is a polite live region holding the act', popul.live);

          /* A COLUMN IS SELECTED FROM THE KEYBOARD. The click handler sat on the <section>, which no
             key reaches; the title is a real button now. Focus it and press Enter, as a keyboard
             reader would: the address must record the pick and the button must say it is pressed. */
          /* BY A REAL TAB TRAVERSAL, not by focusing the target: `page.focus` reaches an element no
             key can, which is the defect this check exists to catch. Start at a neighbouring
             column's title, in whichever direction the document order puts column 1, and press
             Tab (or Shift+Tab) until focus lands on it. */
          const titleOrder = await page.evaluate(() => [...document.querySelectorAll('main [data-candidate-select]')]
            .map((b) => b.getAttribute('data-candidate-select')));
          const at1 = titleOrder.indexOf('1');
          const startFrom = at1 > 0 ? titleOrder[0] : titleOrder[titleOrder.length - 1];
          const toward = at1 > 0 ? 'Tab' : 'Shift+Tab';
          await page.focus(`[data-candidate-select="${startFrom}"]`);
          let presses = 0;
          let reached = false;
          while (presses < 80 && !reached) {
            await page.keyboard.press(toward);
            presses += 1;
            reached = await page.evaluate(() => document.activeElement?.getAttribute('data-candidate-select') === '1');
          }
          check(`column 1's title is reached by ${toward} from column ${startFrom}'s (${presses} presses, order ${titleOrder.join(',')})`,
            at1 !== -1 && reached);
          if (reached) await page.keyboard.press('Enter');
          else await page.focus('[data-candidate-select="1"]').then(() => page.keyboard.press('Enter'));
          await page.waitForFunction(() => location.hash.startsWith('#/candidates/1'), null, { timeout: 10000 }).catch(() => {});
          await page.waitForFunction(() => document.querySelector('[data-candidate-select="1"]')?.getAttribute('aria-pressed') === 'true',
            null, { timeout: 5000 }).catch(() => {});
          const kb = await page.evaluate(() => ({
            hash: location.hash,
            one: document.querySelector('[data-candidate-select="1"]')?.getAttribute('aria-pressed') ?? null,
            zero: document.querySelector('[data-candidate-select="0"]')?.getAttribute('aria-pressed') ?? null,
            tag: document.querySelector('[data-candidate-select="1"]')?.tagName.toLowerCase() ?? null,
          }));
          check(`a column is picked with the keyboard alone (${kb.hash}; pressed ${kb.one}/${kb.zero})`,
            kb.hash.startsWith('#/candidates/1') && kb.one === 'true' && kb.zero === 'false' && kb.tag === 'button');

          /* THE GRID DOES NOT MOVE WHEN THE PICK CHANGES. The strip is a wrapping row and the act's
             words differ between a refused pick, an open one and none; a row gained or lost shifted
             the columns under the reader's pointer at 1280 px and below. Measured at the walk's
             width and at 1100, picking each of the two in turn. */
          const vp = page.viewportSize();
          const gridTop = async () => page.evaluate(() => {
            const g = document.querySelector('main [data-candidate-n="0"]');
            return g ? Math.round(g.getBoundingClientRect().top * 10) / 10 : null;
          });
          const pickHash = async (n) => {
            await page.evaluate((k) => { location.hash = `#/candidates/${k}`; }, n);
            await page.waitForFunction((k) => !!document.querySelector(`[data-candidate-select="${k}"][aria-pressed="true"]`), n, { timeout: 10000 }).catch(() => {});
            await page.waitForTimeout(250);
          };
          const tops = {};
          for (const w of [vp.width, 1100]) {
            await page.setViewportSize({ width: w, height: vp.height });
            await page.waitForTimeout(250);
            tops[w] = [];
            for (const k of [0, 1, 0]) { await pickHash(k); tops[w].push(await gridTop()); }
          }
          await page.setViewportSize(vp);
          check(`the columns stay put as the pick changes between a refused and an open one (${JSON.stringify(tops)})`,
            Object.values(tops).every((t) => t.every((x) => x !== null && Math.abs(x - t[0]) <= 1)));

          await page.locator('[data-candidate-n="1"] h3').first().click();
          await page.waitForFunction(() => location.hash.startsWith('#/candidates/1'), null, { timeout: 10000 }).catch(() => {});
          await page.waitForFunction(() => !!document.querySelector('[data-selection-action="open"]'), null, { timeout: 5000 }).catch(() => {});
          st = await read();
          check(`the placed pick offers a link (${st.act && st.act.state}/${st.act && st.act.tag}), and Next is still held until it is opened ("${st.next && st.next.text}")`,
            !!st.act && st.act.state === 'open' && st.act.tag === 'button' && !!st.next && st.next.blocked && !st.next.link);
          /* THE OPEN CAN FAIL, AND SAYS SO. The server keeps a compose for a while and then forgets
             it, while the candidates in hand stay on screen; the click then did nothing at all, with
             no message, which is the symptom this whole change exists to remove. The candidate's
             plan route is answered 404 after a beat here, so the in-flight state can be read too:
             the act is held while the request is out (a second click would load twice and push two
             undo entries), the failure is said on the surface that asked, and the act is offered
             again. */
          const planPath = `/api/jobs/${jobId}/candidates/1/plan`;
          const failOpen = (u) => u.pathname === planPath;
          await page.route(failOpen, async (r) => {
            await new Promise((res) => setTimeout(res, 700));
            await r.fulfill({ status: 404, contentType: 'application/json',
              body: JSON.stringify({ detail: { error: 'unknown job or candidate' } }) });
          });
          await page.locator('[data-selection-action="open"]').click();
          /* HELD WITHOUT LEAVING THE TAB ORDER: `aria-disabled`, never `disabled`, so the focus the
             press was made with stays on the control and a screen reader says it is unavailable. */
          const busy = await page.evaluate(() => {
            const a = document.querySelector('[data-selection-action]');
            return !!a && a.getAttribute('aria-disabled') === 'true' && !a.hasAttribute('disabled')
              && document.activeElement === a;
          });
          await page.waitForSelector('[data-selection-error]', { timeout: 10000 }).catch(() => {});
          const failed = await page.evaluate(() => {
            const e = document.querySelector('[data-selection-error]');
            const a = document.querySelector('[data-selection-action]');
            const live = document.querySelector('[data-selection-live]');
            return { text: e ? e.textContent.trim() : null, hash: location.hash,
              again: !!a && a.getAttribute('aria-disabled') !== 'true',
              // the alert is its own region: inside the polite one it would be announced twice
              apart: !!e && !!live && !live.contains(e) && !e.closest('[data-selection-live]')
                && !live.textContent.includes(e.textContent.trim()) };
          });
          check(`the failure is an alert of its own, outside the polite region (${failed.apart})`, failed.apart);
          check(`while the open is in flight the act is held, and keeps the focus (${busy})`, busy);
          check(`a failed open is said where it was asked, in the table's words ("${failed.text}"), and the act is offered again`,
            failed.text === JOURNEY_WORDS.selection.gone && failed.hash.startsWith('#/candidates') && failed.again);
          await page.unroute(failOpen);
          await page.locator('[data-selection-action="open"]').click();
          await page.waitForFunction(() => location.hash.startsWith('#/workbench'), null, { timeout: 30000 }).catch(() => {});
          await page.waitForTimeout(500);
          st = await read();
          check(`opening it records the candidate of THIS compose (${JSON.stringify(st.planFrom)})`,
            !!st.planFrom && st.planFrom.kind === 'candidate' && st.planFrom.jobId === jobId && st.planFrom.n === 1);
          await page.evaluate(() => { location.hash = '#/candidates/1'; });
          await page.waitForFunction(() => !!document.querySelector('[data-candidate-n="1"]'), null, { timeout: 30000 }).catch(() => {});
          await page.waitForTimeout(300);
          st = await read();
          check(`and now Next from the pick leads on to the plan ("${st.next && st.next.text}")`,
            !!st.next && st.next.link && !st.next.blocked && st.next.id === 'plan');
          await page.evaluate(() => { location.hash = '#/candidates/0'; });
          await page.waitForTimeout(400);
          st = await read();
          check(`but picking the other candidate holds it again: Next follows the pick ("${st.next && st.next.text}")`,
            !!st.next && st.next.blocked && !st.next.link);
          /* A LATER COMPOSE'S CANDIDATE IS NOT READ AS ALREADY EVALUATED (audit follow-up, 16 Oct
             2026; ruled app-side). A composed plan's id is `{parti}-{briefId}`, so the same parti
             from a second compose is a different house with the same id, and the verdict of the
             first sat beside it until the next solve replaced it. The evaluation of the candidate
             just opened is waited for, the brief is composed AGAIN, the same candidate is opened
             from the new job, and the Plan step -- read a moment after it lands -- must say it has
             not been evaluated, not show the earlier house's counts. Then the new house's own
             evaluation must land and be believed, which is what an over-strict key would break. */
          await page.evaluate(() => { location.hash = '#/workbench'; });
          await page.waitForSelector('[data-step-words="plan"]', { timeout: 30000 }).catch(() => {});
          const planStep = async () => page.evaluate(() => {
            const e = document.querySelector('[data-step-words="plan"]');
            return e ? { state: e.getAttribute('data-state'), text: e.textContent.trim() } : null;
          });
          const judgedNow = () => ['evaluated', 'refused'].includes(document.querySelector('[data-step-words="plan"]')?.getAttribute('data-state'));
          await page.waitForFunction(judgedNow, null, { timeout: 150000 }).catch(() => {});
          const firstVerdict = await planStep();
          const firstOpenedId = await page.evaluate(() => {
            try { return JSON.parse(localStorage.getItem('tdl-workbench-plan') || '{}').id || null; } catch { return null; }
          });
          if (!firstVerdict || !['evaluated', 'refused'].includes(firstVerdict.state)) {
            unjudged.push('a later compose is not read as already evaluated -- the first candidate\'s own evaluation did not land in 150 s');
          } else {
            await visit(formatHash('brief', { style: sid, parti: target.id }, {}));
            await page.locator('main div:has(> span:text-is("candidates")) > input').first().fill('1').catch(() => {});
            const route2 = '**/api/compose';
            await page.route(route2, async (r) => {
              let body = {};
              try { body = JSON.parse(r.request().postData() || '{}'); } catch { body = {}; }
              await r.continue({ postData: JSON.stringify({ ...body, revise: false }),
                headers: { ...r.request().headers(), 'content-type': 'application/json' } });
            });
            const accepted2 = page.waitForResponse((r) => r.url().endsWith('/api/compose') && r.request().method() === 'POST',
              { timeout: 30000 }).catch(() => null);
            await page.locator('main button[data-compose]').click().catch(() => {});
            const resp2 = await accepted2;
            await page.unroute(route2);
            const jobB = resp2 && resp2.ok() ? (await resp2.json().catch(() => ({}))).job_id : null;
            if (!jobB || jobB === jobId) {
              unjudged.push(`a later compose is not read as already evaluated -- the second compose was not accepted as a new job (${jobB})`);
            } else {
              await page.waitForSelector(`main [data-candidate="${target.id}"]`, { timeout: 240000 }).catch(() => {});
              const jobBody = await fetch(`${BASE}/api/jobs/${jobB}`).then((r) => (r.ok ? r.json() : null)).catch(() => null);
              const nB = ((jobBody && jobBody.result && jobBody.result.candidates) || []).findIndex((c) => c.parti === target.id);
              const idOnBench = () => page.evaluate(() => {
                try { return JSON.parse(localStorage.getItem('tdl-workbench-plan') || '{}').id || null; } catch { return null; }
              });
              const firstId = firstOpenedId;
              if (nB < 0) {
                unjudged.push(`a later compose is not read as already evaluated -- the second job does not hold ${target.id}`);
              } else {
              await page.evaluate((k) => { location.hash = `#/candidates/${k}`; }, nB);
              await page.waitForSelector('button[data-selection-action]', { timeout: 20000 }).catch(() => {});
              await page.locator('button[data-selection-action]').click().catch(() => {});
              await page.waitForFunction(() => location.hash.startsWith('#/workbench'), null, { timeout: 30000 }).catch(() => {});
              await page.waitForSelector('[data-step-words="plan"]', { timeout: 10000 }).catch(() => {});
              await page.waitForTimeout(150);
              const early = await planStep();
              // the bench's own caption is the other reader of the shell's evaluation: it must not
              // be showing the first house's engine verdict beside the second house's record
              /* BOTH ATTRIBUTES, because the first house's verdict is a REFUSAL on a brief the prover
                 refuses and a refusal carries no engine: the first version of this check read the
                 engine alone and stayed green on a build that handed the bench the stale verdict. */
              const benchVerdict = await page.evaluate(() => {
                const p = document.querySelector('[data-engine-claim]');
                return p ? { engine: p.getAttribute('data-engine-name') || '',
                  refused: p.getAttribute('data-placement-refused') || '' } : null;
              });
              const sameId = await idOnBench();
              if (!firstId || sameId !== firstId) {
                // the premise is a collision: without it this check is about two different houses
                unjudged.push(`a later compose is not read as already evaluated -- the two opens did not share a plan id (${firstId} / ${sameId})`);
              } else {
                check(`the same parti from a LATER compose is not read as evaluated (same plan id ${sameId}; the Plan step reads "${early && early.state}")`,
                  !!early && early.state === 'unevaluated');
                check(`and the bench does not caption it with the first house's verdict (${JSON.stringify(benchVerdict)})`,
                  benchVerdict === null || (benchVerdict.engine === '' && benchVerdict.refused === ''));
              }
              await page.waitForFunction(judgedNow, null, { timeout: 150000 }).catch(() => {});
              const second = await planStep();
              check(`and its own evaluation then lands and is believed ("${second && second.state}")`,
                !!second && ['evaluated', 'refused'].includes(second.state));
              // the front door says where the house on hand came from, in the journey's words
              await visit('#/');
              await page.waitForSelector('[data-front-door]', { timeout: 30000 }).catch(() => {});
              const origin = await page.evaluate(() => {
                const o = document.querySelector('[data-resume-origin]');
                return o ? o.textContent.replace(/\s+/g, ' ').trim() : null;
              });
              check(`the front door says where the house on hand came from ("${origin}")`,
                !!origin && origin.includes(JOURNEY_WORDS.origin.candidate(nB)));
              }
            }
          }
        }
        await page.unroute(matchJob).catch(() => {});
        await page.evaluate((b) => {
          for (const [k, v] of [['tdl-workbench-plan', b.plan], ['tdl-workbench-session', b.session]]) {
            if (v === null) localStorage.removeItem(k); else localStorage.setItem(k, v);
          }
          location.hash = b.hash;
        }, before);
        await page.reload();
        await page.waitForSelector('main', { timeout: 30000 }).catch(() => {});
      } else {
        unjudged.push('the refused strip and Next-follows-the-pick -- the job served fewer than two candidates to rewrite');
      }

      // the flag sits below the column's scores, so bring it into the picture before shooting
      await page.evaluate((id) => {
        const f = document.querySelector(`main [data-named-by-brief="${id}"]`);
        if (f) f.scrollIntoView({ block: 'center' });
      }, target.id);
      await shot('candidates-named', [1440]);
    }

    /* A parti nobody holds is refused by the composer, by name, before a job exists -- and the
       form shows the server's sentence rather than one of its own. No job, so no cost. */
    const bogus = 'no-such-plan-diagram';
    await visit(formatHash('brief', { style: sid, parti: bogus }, {}));
    await page.waitForFunction((id) => {
      const s = document.querySelector('main select[data-field="parti"]');
      return s && s.value === id;
    }, bogus, { timeout: 20000 }).catch(() => {});
    const off = await page.evaluate((id) => !!document.querySelector(`main option[data-off-list="${id}"]`), bogus);
    check('a parti no group holds is shown as itself, not dropped', off);
    await page.locator('main button[data-compose]').click().catch(() => {});
    await page.waitForSelector('main [data-brief-refused]', { timeout: 30000 }).catch(() => {});
    const refusal = await page.evaluate(() => document.querySelector('main [data-brief-refused]')?.innerText || '');
    check(`and composing it is refused in the composer's own words (${refusal.slice(0, 90)}…)`,
      refusal.includes(bogus) && /no parti has that id/.test(refusal));
    await page.selectOption('main select[data-field="parti"]', '').catch(() => {});
  }
}

// ⑥ Candidate Set (empty state without a run)
await visit('#/candidates');
await page.waitForTimeout(500);
await shot('candidates');

// (8) Drawing Set - the elevation with its disclosure
// By its address (WP-14.7). The label click this replaced had to be scoped to the rail, since
// WP-5.6's Overview doors carry the same words; an address has no second match to refuse.
await visit('#/drawings');

/* ⑧a — THE ROUND (WP-12.4). The model is the surface's FIRST plate now, so it is what a reader
   arriving here sees; the five flat plates are chips beneath it and everything below this block
   still tests them, after clicking `elevation`.

   The scene is one metered call that solves the house, so the wait is generous. */
{
  const webgl = await page.evaluate(() => {
    const c = document.createElement('canvas');
    return !!(c.getContext('webgl2') || c.getContext('webgl'));
  });
  if (!webgl) {
    // A real COULD NOT EVALUATE: this machine cannot draw the model at all, and saying so is
    // not the same as the Round being broken. It is PRINTED rather than counted as a pass.
    console.log('N/EV  the Round: this browser reports no WebGL context — the model checks '
      + 'could not be evaluated here (the flat plates below are unaffected)');
  } else {
    await page.waitForSelector('[data-round-canvas]', { timeout: 120000 });
    const cap0 = await page.locator('[data-plate-title]').first().innerText();
    /* The default view shows the entrance face and the face to its left, so which axon opens
       is a fact about the RECORD. This asserted SOUTH-WEST, which is true of the Tidewater
       front and of nothing else: the subject's own entrance face decides it, and this walk
       now draws a record whose front is west. Derived, and the record is quoted in the
       message so a reader can see what it was derived from. */
    const AXON = { S: 'SOUTH-WEST', W: 'NORTH-WEST', N: 'NORTH-EAST', E: 'SOUTH-EAST' }[FRONT];
    check(`the Round opens on the axon that shows the entrance front (${cap0}; front ${FRONT})`,
      !!AXON && new RegExp(`AXONOMETRIC · FROM THE ${AXON}`, 'i').test(cap0));

    // Every named view chip produces its own caption. Counted, so a chip that silently does
    // nothing cannot pass by leaving the previous caption on the plate.
    const bar = page.locator('[role="radiogroup"][aria-label="view"]');
    check(`the view bar offers every named view (${await bar.getByRole('radio').count()})`,
      (await bar.getByRole('radio').count()) >= 10);
    /* AND THE FACE CHIPS ARE THE RECORD'S TOO. `S` carried `· THE ENTRANCE FRONT` as part of
       its expected caption, which is a claim about where the door is and not about whether a
       chip captions its own drawing. The entrance face's chip must carry the suffix and a
       chip that is not the entrance face must not -- which is the stronger pair, and it holds
       on any record. */
    let named = 0;
    for (const [chip, want] of [[FRONT, new RegExp(`${FACE_WORD[FRONT]} ELEVATION · THE ENTRANCE FRONT`, 'i')],
                                [NOT_FRONT, new RegExp(`${FACE_WORD[NOT_FRONT]} ELEVATION(?! · THE ENTRANCE)`, 'i')],
                                ['ROOF', /ROOF PLAN/i],
                                ['PLAN·L0', /GROUND FLOOR PLAN · CUT AT/i],
                                ['AXON·NE', /AXONOMETRIC · FROM THE NORTH-EAST/i]]) {
      await bar.getByRole('radio', { name: chip, exact: true }).click();
      await page.waitForTimeout(220);
      const cap = await page.locator('[data-plate-title]').first().innerText();
      if (want.test(cap)) named += 1;
      else check(`the ${chip} chip captions its own drawing (got "${cap}")`, false);
    }
    check(`every named view captions its own drawing (${named} of 5)`, named === 5);

    // THE PLATE OVER THE MODEL. `data-frame` is what registers it, so its presence is the
    // thing to assert -- an overlay drawn without one is an SVG floating at whatever scale
    // the browser chose.
    await bar.getByRole('radio', { name: 'S', exact: true }).click();
    await page.waitForTimeout(200);
    await page.getByRole('button', { name: 'plate', exact: true }).click();
    await page.waitForTimeout(400);
    const ov = await page.evaluate(() => {
      const el = document.querySelector('[data-round-overlay]');
      if (!el) return null;
      const svg = el.querySelector('svg');
      return { frame: svg ? svg.getAttribute('data-frame') : null,
               t: getComputedStyle(el).transform };
    });
    check('the plate is laid over the model at the same view', !!ov);
    check('and it carries the frame that registers it',
      !!(ov && ov.frame && /"px_per_ft"/.test(ov.frame)));
    check(`and it is placed by a real transform (${ov && ov.t && ov.t.slice(0, 24)})`,
      !!(ov && ov.t && ov.t !== 'none'));

    // AND THE NORTH PLATE IS LAID OVER THE MODEL THE RIGHT WAY ROUND (WP-16.3). From WP-15.8's
    // audit until WP-16.3 the record drew every face with the plan's own axis, which from the north
    // runs right to left, and the affine carries no mirror -- so this check asserted the plate was
    // REFUSED. R2 (ruled 29 Sep 2026) draws N and W as seen from outside, east on the north
    // plate's left, so the plate reads with the camera and is laid; a refusal here now means the
    // record and the Round disagree about which way the face runs.
    await bar.getByRole('radio', { name: 'N', exact: true }).click();
    await page.waitForTimeout(400);
    const north = await page.evaluate(() => {
      const el = document.querySelector('[data-round-overlay]');
      const svg = el ? el.querySelector('svg') : null;
      return { overlay: !!el, frame: svg ? svg.getAttribute('data-frame') : null,
               t: el ? getComputedStyle(el).transform : null,
               note: (document.querySelector('[data-plate-note]') || {}).innerText || '' };
    });
    if (/the flat plate for this view was refused/i.test(north.note)) {
      // the server drew no N face for this record, so the direction has no plate to be about
      unjudged.push(`the N plate reads the record's direction -- COULD NOT EVALUATE: ${north.note.slice(0, 90)}`);
      console.log('N/EV', unjudged[unjudged.length - 1]);
    } else {
      check(`the N plate is laid over the model, reading as the camera does (${north.note.slice(0, 70)})`,
        north.overlay && !/not laid over the model/i.test(north.note)
          && !!(north.frame && /"px_per_ft"/.test(north.frame))
          && !!(north.t && north.t !== 'none'));
    }
    await bar.getByRole('radio', { name: 'S', exact: true }).click();
    await page.waitForTimeout(300);
    await page.getByRole('button', { name: 'plate', exact: true }).click();
    await shot('round-axon-sw');

    // AN ORBIT IS NOT A NAMED DRAWING, and the caption must stop claiming to be one. A free
    // view that still called itself SOUTH ELEVATION would be a drawing lying about its own
    // projection, and every dimension on it would read as measured.
    const cv = page.locator('[data-round-canvas]');
    const b = await cv.boundingBox();
    await page.mouse.move(b.x + b.width / 2, b.y + b.height / 2);
    await page.mouse.down();
    await page.mouse.move(b.x + b.width / 2 + 140, b.y + b.height / 2 + 30, { steps: 12 });
    await page.mouse.up();
    await page.waitForTimeout(300);
    const capFree = await page.locator('[data-plate-title]').first().innerText();
    check(`after an orbit the caption says it is a free view (${capFree.slice(0, 40)})`,
      /FREE VIEW · NOT A NAMED DRAWING · DIMENSIONS WITHHELD/i.test(capFree));
    await shot('round-free');

    // ---------------------------------------------------------- the approach (WP-12.7)
    //
    // THE ASSERTIONS HERE ARE ABOUT WHAT THE VIEW REFUSES. A perspective is easy to add and
    // easy to get wrong in a way no picture shows: the caption must say the dimensions are
    // withheld, and the flat plate must NOT be laid over it -- an affine registers a plate at
    // one depth and floats it off the model everywhere else, which looks registered and is not.
    // WP-12.5's rule applies to the screenshot below: looking at it FINDS defects and does not
    // adjudicate them, so the checks read the DOM and the picture is evidence for a reader.
    await bar.getByRole('radio', { name: 'APPROACH', exact: true }).click();
    await page.waitForTimeout(900);
    const capApp = await page.locator('[data-plate-title]').first().innerText();
    check(`the approach names itself and withholds its dimensions (${capApp.slice(0, 46)})`,
      /APPROACH TO THE/i.test(capApp) && /DIMENSIONS WITHHELD/i.test(capApp)
      && /PERSPECTIVE/i.test(capApp));
    check('and it states the ruled eye height', /5′-6″|5'-6"/.test(capApp));
    check('the approach is addressable in the URL',
      /[?&]view=approach\b/.test(page.url()), page.url().slice(-52));
    const appOv = await page.evaluate(() => {
      const el = document.querySelector('[data-plate-overlay]');
      return el ? getComputedStyle(el).transform : 'ABSENT';
    });
    check(`no flat plate is laid over the perspective (${appOv})`, appOv === 'ABSENT');
    /* AND THE MODEL IS IN THE RENDERER AT THIS VIEW -- an empty canvas would pass every line
       above, because a canvas with a house in it and a canvas with nothing in it are the same
       element, the same size and the same caption.

       THE FIRST VERSION OF THIS CHECK READ ZERO AND THE MODEL WAS FINE: it selected
       `[data-round-canvas] canvas`, and `[data-round-canvas]` IS the canvas, so the descendant
       matched nothing. A check that reads 0 because its selector is wrong is indistinguishable
       from one that reads 0 because nothing was drawn -- which is WP-12.5's own finding wearing
       the other face, so the count is published by the renderer now rather than sniffed out of
       the DOM. */
    const cvEl = page.locator('[data-round-canvas]');
    const appSolids = +(await cvEl.getAttribute('data-round-solids') || 0);
    const appRefused = +(await cvEl.getAttribute('data-round-refused') || 0);
    check(`and the model is in the renderer at it (${appSolids} solids built)`, appSolids > 100);
    check(`and no solid was refused by the renderer (${appRefused})`, appRefused === 0);
    await shot('round-approach');

    // and a named chip takes it back
    await bar.getByRole('radio', { name: 'PLAN·L0', exact: true }).click();
    await page.waitForTimeout(700);
    check('a named chip snaps back out of the free view',
      /GROUND FLOOR PLAN/i.test(await page.locator('[data-plate-title]').first().innerText()));
    await shot('round-plan');

    // ------------------------------------------------------------ overlays (WP-12.5)
    //
    // THE FAILURE THESE GUARD IS AN OVERLAY THAT LOOKS LIKE IT WORKS. Without `rooms_meta` on
    // the scene response every wash comes back empty -- no privacy rank resolves, no room is
    // wet -- and a surface that draws nothing is indistinguishable from a house with nothing
    // to draw. So each of these asserts a POSITIVE, and the URL is asserted too, because a
    // chip that does not reach the query string is a place nobody can send.
    const ovBar = page.locator('[data-chipgroup="overlay"], text=overlay').first();
    await page.getByRole('button', { name: 'privacy', exact: true }).click();
    await page.waitForTimeout(500);
    check('an overlay chip puts itself in the URL',
      /(\?|&)ov=[^&]*privacy/.test(page.url()), page.url().slice(-70));
    // AND THAT IT DREW SOMETHING. The first version of this block asserted the URL and the
    // caption and nothing else, so it passed green over an overlay that drew NOTHING at all --
    // a translucent wash that is absent looks exactly like one drawn faintly over a sepia
    // floor. Only a count can tell those apart, so the canvas states what it built.
    const drew1 = await page.locator('[data-round-canvas]').getAttribute('data-round-overlays');
    check(`the privacy overlay actually draws geometry (${drew1})`,
      /privacy:[1-9]/.test(drew1 || ''));
    await shot('round-privacy');

    await page.getByRole('button', { name: 'wet', exact: true }).click();
    await page.waitForTimeout(500);
    check('two overlays coexist in one query key',
      /(\?|&)ov=[^&]*privacy/.test(page.url()) && /(\?|&)ov=[^&]*wet/.test(page.url()),
      page.url().slice(-70));
    const drew2 = await page.locator('[data-round-canvas]').getAttribute('data-round-overlays');
    check(`and both draw (${drew2})`,
      /privacy:[1-9]/.test(drew2 || '') && /wet:[1-9]/.test(drew2 || ''));

    // ------------------------------------------------------------ modifiers (WP-12.5)
    //
    // A MODIFIER PERSISTS ACROSS VIEWS, SO THE CAPTION MUST CARRY IT. A plate still captioned
    // GROUND FLOOR PLAN while its storeys float apart has told the reader something untrue.
    await page.getByRole('radio', { name: 'levels', exact: true }).click();
    await page.waitForTimeout(700);
    const capEx = await page.locator('[data-plate-title]').first().innerText();
    check(`an exploded model says so in its caption (${capEx.slice(-46)})`,
      /EXPLODED BY LEVEL/i.test(capEx));
    check('the modifier is in the URL', /(\?|&)explode=levels/.test(page.url()),
      page.url().slice(-70));
    await shot('round-explode');

    // THE CUT SAYS WHERE IT CAME FROM. With a face selected this is the building section the
    // project does not draw flat, and a reader who mistook it for a plate would be citing a
    // drawing that does not exist.
    await page.getByRole('radio', { name: 'level', exact: true }).click();
    await page.waitForTimeout(700);
    const capCut = await page.locator('[data-plate-title]').first().innerText();
    check(`a cut says it is derived from the model and not a plate (${capCut.slice(-52)})`,
      /DERIVED FROM THE MODEL, NOT A PLATE/i.test(capCut));
    await shot('round-cut');
  }
}

// The five flat plates are chips beneath the model now, so the rest of ⑧ asks for one first.
await page.getByRole('radio', { name: 'elevation', exact: true }).click();

// The disclosure is asserted by its CLAIM, not by a number. It used to wait on the literal
// "83 of" — which was tidewater-georgian's own fault-coverage count (wp-3.2's report says so
// in as many words) printed unqualified beneath a Craftsman or Charleston elevation, and
// corpus-wide it was 175 rather than 177 besides. Pinning it here is what kept it shipping.
await page.waitForSelector('text=photograph-measurable', { timeout: 40000 });
const ds = await page.locator('main').innerText();
check('drawing set: WP-3.2 disclosure on-sheet',
  /photograph-measurable fault corpus/i.test(ds) && /no model at this layer yet/i.test(ds));
check('drawing set: the disclosure states the unjudged rule, not a borrowed count',
  /absent from the measurements rather than reported as zero/i.test(ds));
check('drawing set: no per-style fault count is printed as if it were universal',
  !/\b\d+ of the \d+ applicable/i.test(ds));
{
  /* The sheet's own declared ground must survive being embedded. It did not: the fit was
     injected as a SECOND `style` attribute before the element's own, so the parser kept
     the injected one and silently dropped `style="background:…"` that every Python
     renderer writes. Invisible only because what showed through happened to be a
     near-identical vellum, and one theme change from dark ink on a dark ground. */
  const g = await page.evaluate(() => {
    const svg = document.querySelector('.plate-fit > svg');
    if (!svg) return null;
    const head = svg.outerHTML.slice(0, svg.outerHTML.indexOf('>') + 1);
    return { dup: (head.match(/style=/g) || []).length,
             bg: getComputedStyle(svg).backgroundColor,
             fits: svg.getBoundingClientRect().width
               <= svg.parentElement.getBoundingClientRect().width + 1 };
  });
  check('drawing set: the sheet carries one style attribute, not two', g && g.dup === 1);
  check(`drawing set: its declared ground actually applies (${g && g.bg})`,
    g && g.bg !== 'rgba(0, 0, 0, 0)');
  check('drawing set: and the sheet still fits its column', g && g.fits);
}
await shot('drawing-elevation');

/* (8a) WP-12.0 — the four faces, and the plate that says which placement drew it.

   `render_elevation` has taken a `face` since WP-3.2 and `corpus.drawing` has forwarded
   `body.face` since WP-5.1, and until WP-12.0 no client sent one: three of the four
   elevations this system can draw had never been looked at, and the one it did draw was
   the one face the placement defect could not reach (the front is drawn on the WIDTH,
   which does not move between the two engines; only the gable ends move). So the check
   that matters is that a chosen face draws a DIFFERENT plate — a `face` argument accepted
   and ignored looks exactly like one that works. */
{
  const faceChips = page.getByRole('radio', { name: /^(south|north|east|west)/ });
  check('drawing set: four face chips, as radios', await faceChips.count() === 4);
  check('drawing set: exactly one face is named the entrance front',
    await page.getByRole('radio', { name: /the entrance front/ }).count() === 1);
  const ink = async () => (await page.locator('.plate-fit > svg').innerHTML()).length;
  const before = await ink();
  /* A FACE THAT IS NOT THE ONE ALREADY ON THE PLATE. This clicked `west` outright, which is a
     CHANGE on a record whose front is south and a NO-OP on one whose front is west -- and the
     no-op is indistinguishable from a `face` argument accepted and ignored, which is the
     exact defect this check exists to catch. The face opposite the front is a change on any
     record. */
  const pick = FACE_WORD[NOT_FRONT].toLowerCase();
  await page.getByRole('radio', { name: new RegExp(`^${pick}`, 'i') }).click();
  await page.waitForFunction((n) => {
    const s = document.querySelector('.plate-fit > svg');
    return s && s.innerHTML.length !== n;
  }, before, { timeout: 60000 }).catch(() => {});
  check(`drawing set: a chosen face draws a different plate (${before} → ${await ink()})`,
    (await ink()) !== before);
  /* WP-14.27: the sheet and the face are filters in the address, not state the page forgets.
     They were React state, so a reload or a shared link drew the plan sheet and the entrance
     front whatever the reader had been looking at. */
  {
    const dsHash = parseHash(await page.evaluate(() => location.hash));
    check(`drawing set: the sheet and the face are in the address (${JSON.stringify(dsHash.params)})`,
      dsHash.params.sheet === 'elevation' && dsHash.params.face === NOT_FRONT);
  }
  const cap = await page.locator('main').innerText();
  /* THE CAPTION THAT NAMES THE FACE IS GATED ON THE DATE OF REPRESENTATION, which is a
     coupling nobody chose and which this subject exposes: `DrawingSet.jsx` renders
     `{kind === 'elevation' && result.date_of_representation && (<p>…{face} elevation · the
     entrance front is X · drawn for …</p>)}`, and `good-03-parlor-drawing-room-house` returns
     `date_of_representation: null` (asked of the API directly, not inferred), so the whole
     line is absent. The face and the entrance front are facts about the DRAWING; the date is
     a separate disclosure, and one being unavailable should not take the other two with it.

     Reported as COULD NOT EVALUATE rather than failed -- the surface is doing what it was
     written to do -- and as a finding in WP-13.9's report, because the check is about the
     caption and there is no caption to judge. The letter or the word, either case: what is
     asserted where it DOES render is that the caption names the face that was chosen, not the
     spelling this surface happens to use for it today. */
  /* THE DISCRIMINATOR TOOK TWO GOES AND BOTH MISSES ARE WORTH KNOWING, because each matched
     something else on the same page and a three-state check whose third state never fires is
     a two-state check with a longer comment. "the entrance front" is also the text of the face
     CHIP that names the front, so the first guard matched a radio label. "glass module" is
     also drawn INTO THE PLATE, in the sheet's own margin schedule -- measured, the walk
     reported `tidewater-georgian · 3 BAYS · side-gable 8.0:12 · GLASS MODULE 9.0 IN (undated)`,
     which is the SVG and not the caption, and whose `(undated)` is the same null this branch
     exists for. `elevation · the entrance front` is the JSX line's own shape and nothing
     else's. */
  if (!/elevation · the entrance front/i.test(cap)) {
    unjudged.push(`drawing set: the caption names the face drawn — ${DRAWABLE} returns no `
      + '`date_of_representation`, and that line is gated on it, so there is no caption to '
      + 'judge. The face and the front are facts about the drawing and the date is not');
  } else {
    const capLine = (/[^\n]*elevation · the entrance front[^\n]*/i.exec(cap) || ['(not found)'])[0];
    check(`drawing set: the caption names the face drawn (${NOT_FRONT}), and where the front is`
          + ` — "${capLine.slice(0, 90)}"`,
      new RegExp(`\\b(${NOT_FRONT}|${FACE_WORD[NOT_FRONT]}) elevation`, 'i').test(capLine)
      && /the entrance front/i.test(capLine));
  }
  // WP-11.8's J6 on the two plates that could not carry it: two sheets of "the same house"
  // that disagree differ because the INPUT differed, and a reader must be able to see it.
  /* RE-CUT AGAINST THE PROPERTY (WP-13.4), AND IT WENT RED FIRST, WHICH IS THE POINT.
     This pinned the plate's sentence VERBATIM -- `placed by (proof (CP-SAT)|search
     (hill-climb)|an engine this plate does not name)` -- so widening that line to say whether
     a CP-SAT placement was proved AT THE OPTIMUM broke a guard about the engine with a change
     about the proof. That is this repository's pinned-literal trap, five packages running: a
     stale SELECTOR goes quietly blind and a pinned LITERAL fails loudly on an unrelated change,
     and neither is the property. The property is that the line names an engine from a closed
     vocabulary, carries the input digest, and -- where it names CP-SAT -- says which of the two
     CP states it is, because "CP-SAT" alone is exactly the claim that captioned a FEASIBLE
     truncation as a proof. */
  /* AND A FOURTH STATE, RULED 30 OCT 2026 (R11): a placement CARRIED with the record from the
     compose was not solved by this surface, and the plate says "the compose, carried with the
     record and not solved here" in place of an engine. The closed vocabulary predated it, so the
     walk read a correct caption as unnamed (PR #45's workbench job, 19 Nov 2026). The state is
     in the vocabulary now, and a carried caption is held to the half of R11 that matters: it
     never says proved. */
  const engineLine = (/placed by ([^\n]*)/.exec(cap) || [])[1] || '';
  const carriedLine = /the compose, carried with the record and not solved here/.test(engineLine);
  check(`drawing set: the elevation names the engine that placed it (${engineLine.slice(0, 60)})`,
    carriedLine || /(CP-SAT|hill-climb|an engine this plate does not name)/.test(engineLine));
  check('drawing set: and a carried placement is never captioned proved',
    !carriedLine || !/proved/i.test(engineLine));
  check('drawing set: and a CP-SAT plate says whether it was proved at the optimum',
    !/CP-SAT/.test(engineLine) || /(proved at the optimum|NOT proved at the optimum)/.test(engineLine));
  check('drawing set: and it carries the input digest', /input [0-9a-f]{12}/.test(cap));
  // The face group made this strip wider than the pane; without `flex: none` and `nowrap`
  // on the right-hand block the plan id wrapped inside a 34px bar and collided with the
  // chips. The strip is overflowX:auto by design — it scrolls, it does not reflow.
  const strip = await page.evaluate(() => {
    const el = [...document.querySelectorAll('div')].find((d) => d.innerText.includes('download SVG')
      && d.innerText.includes('elevation') && d.getBoundingClientRect().height < 60);
    if (!el) return null;
    const dl = [...el.querySelectorAll('button')].find((b) => /download SVG/.test(b.innerText));
    return { h: Math.round(el.getBoundingClientRect().height),
             dlw: dl ? Math.round(dl.getBoundingClientRect().width) : 0 };
  });
  check(`drawing set: the sheet strip is one row (${strip && strip.h}px) with its download still whole`,
    strip && strip.h <= 40 && strip.dlw > 40);
  await shot('drawing-elevation-west');
  // ...and a reload draws the same sheet at the same face, because the address says which.
  await page.reload();
  await page.waitForSelector('.plate-fit > svg', { timeout: 90000 }).catch(() => {});
  const checkedOf = async (re) => page.getByRole('radio', { name: re }).first()
    .getAttribute('aria-checked').catch(() => null);
  const kindOn = await checkedOf(/^elevation$/);
  const faceOn = await checkedOf(new RegExp(`^${pick}`, 'i'));
  check(`drawing set: a reload keeps the sheet and the face (elevation ${kindOn}, ${pick} ${faceOn})`,
    kindOn === 'true' && faceOn === 'true');
}

// A sheet kind is one of a set, so it is a radio now, not a button — the chips that pick
// between alternatives say so to a screen reader since WP-5.6.
await page.getByRole('radio', { name: 'bearing lines' }).click();
await page.waitForTimeout(3000);
await shot('drawing-bearing');

// (8b) Details & Export - forthcoming, never hidden
await visit('#/export');
await page.waitForSelector('main [data-not-built]', { timeout: 15000 });
const ex = await page.locator('main').innerText();
check('export: DXF/IFC live (WP-5.1)', /plan dxf/.test(ex) && /ifc model/.test(ex));
/* WP-14.31: WHAT IS NOT BUILT IS NAMED BY WHAT IT IS, AND THE FIGURE IS THE API'S. These checks
   pinned "WP-5.3 is not built", "No costing engine exists" and "262 recorded pack conflicts" --
   a work-package numeral in reader copy, a sentence written in the page, and a count typed into
   it. Each unbuilt card is a glossary record now and is held to that record's own words; the
   costing sentence is the `no-costing-engine` record's; and the conflict figure the page draws
   is held to the pack index's own rows, summed here from the route rather than remembered. */
{
  const cards = await page.$$eval('main [data-not-built]', (cs) => cs.map((c) => ({
    id: c.getAttribute('data-not-built'),
    title: ((c.querySelector('h3') || {}).innerText || '').replace(/\s+/g, ' ').trim(),
    body: ((c.querySelector('[data-not-built-definition]') || {}).innerText || '').replace(/\s+/g, ' ').trim() })));
  const recs = await Promise.all(cards.map((c) => termOf(c.id)));
  const flat = (t) => String(t || '').replace(/\s+/g, ' ').trim();
  check(`export: each unbuilt card states its forthcoming work in its record's words (${cards.map((c) => c.id).join(', ') || 'none'})`,
    cards.length > 0 && cards.every((c, i) => recs[i] && c.title === flat(recs[i].term) && c.body === flat(recs[i].definition)));
  check('export: no unbuilt card names the work package that would build it',
    cards.length > 0 && !cards.some((c) => /\bWP-\d/.test(`${c.title} ${c.body}`)));
  const costRec = await termOf('no-costing-engine');
  const cost = flat(await page.locator('main [data-no-costing]').first().innerText().catch(() => ''));
  if (!costRec) unjudged.push('export: no costing engine implied -- GET /api/glossary/no-costing-engine did not answer');
  else check('export: no costing engine implied, in its record\'s words', cost.includes(flat(costRec.definition)));
  const packs = await fetch(`${BASE}/api/proportions`).then((r) => (r.ok ? r.json() : null)).catch(() => null);
  const rows = packs && Array.isArray(packs.packs) ? packs.packs : [];
  const want = rows.length && rows.every((r) => Number.isInteger(r.conflicts))
    ? rows.reduce((n, r) => n + r.conflicts, 0) : null;
  /* THE RACE (WP-15.8, found on CI run 124): `ex` is read the moment the unbuilt cards appear,
     and this span renders only once `api.proportionPacks()` answers -- so on a slow route the
     figure was not yet in `ex`, and the check printed "262 against 262" and failed. The figure
     a reader sees is read off the span's OWN text now, after waiting for the span, which is
     also the stronger claim: the number must be in the span that states it, not anywhere on
     the page. */
  const conflictsEl = page.locator('main [data-pack-conflicts]').first();
  await conflictsEl.waitFor({ state: 'visible', timeout: 30000 }).catch(() => {});
  const drawn = await conflictsEl.getAttribute('data-pack-conflicts', { timeout: 5000 }).catch(() => null);
  const shown = flat(await conflictsEl.innerText({ timeout: 5000 }).catch(() => ''));
  if (want == null) unjudged.push('export: the conflict count -- GET /api/proportions states no per-pack conflicts');
  else check(`export: the conflict count is the pack index's own rows summed (${drawn} against ${want}, the span reads "${shown}")`,
    drawn !== null && Number(drawn) === want && shown.includes(String(want)));
}
await shot('export');

/* WP-14.27: an elevation leaves as the face the reader chose. Export drew only the entrance
   front, so three of the four elevations the Drawing Set shows could be looked at and never
   taken away. The face is an address filter worded by its record, and what is asserted is the
   REQUEST BODY -- a picker that changes the chip and not the POST is the defect's own shape.
   The two routes are answered here with a stand-in, because what is under test is what the
   page SENDS; the drawing itself is the Drawing Set's subject above. */
{
  const faceTerm = (FACES.find((f) => f.id === NOT_FRONT) || {}).term;
  const faceRec = faceTerm ? await termOf(faceTerm) : null;
  const faceWord = faceRec && faceRec.term;
  if (!faceWord) {
    unjudged.push(`export: the face picker -- no glossary record answers for the ${NOT_FRONT} face`);
  } else {
    const chip = page.getByRole('radio', { name: new RegExp(`^${faceWord}$`, 'i') });
    await chip.first().click().catch(() => {});
    await page.waitForFunction((f) => new RegExp(`[?&]face=${f}(&|$)`).test(location.hash),
      NOT_FRONT, { timeout: 10000 }).catch(() => {});
    const exHash = parseHash(await page.evaluate(() => location.hash));
    check(`export: picking a face writes it in the address (${JSON.stringify(exHash.params)})`,
      exHash.surface === 'export' && exHash.params.face === NOT_FRONT);
    await page.reload();
    await page.waitForSelector('main [data-not-built]', { timeout: 15000 }).catch(() => {});
    check(`export: and a reload keeps the face picked (${faceWord})`,
      await chip.first().getAttribute('aria-checked').catch(() => null) === 'true');

    const sent = {};
    const standIn = async (route, key, body) => {
      try { sent[key] = JSON.parse(route.request().postData() || '{}'); } catch { sent[key] = {}; }
      await route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(body) });
    };
    await page.route('**/api/drawings/elevation', (r) => standIn(r, 'svg', { svg: '<svg/>' }));
    await page.route('**/api/export/dxf', (r) => standIn(r, 'dxf', { filename: 'walk.dxf', text: '' }));
    const svgBtn = page.locator('main button').filter({ hasText: /^\s*elevation\s*↓?\s*$/ }).first();
    const dxfBtn = page.locator('main button').filter({ hasText: /^\s*elevation dxf\s*↓?\s*$/ }).first();
    const enabled = async (b) => (await b.count()) > 0 && !(await b.isDisabled().catch(() => true));
    if (!(await enabled(svgBtn)) || !(await enabled(dxfBtn))) {
      unjudged.push('export: the face reaches the request -- the elevation buttons are not live on '
        + 'this bench (no plan, a refused placement or a sketch), so nothing can be sent');
    } else {
      await svgBtn.click().catch(() => {});
      await page.waitForTimeout(1500);
      await dxfBtn.click().catch(() => {});
      await page.waitForTimeout(1500);
      check(`export: the elevation SVG is asked for at the face picked (${JSON.stringify(sent.svg && { face: sent.svg.face })})`,
        !!sent.svg && sent.svg.face === NOT_FRONT);
      check(`export: and so is the elevation DXF (${JSON.stringify(sent.dxf && { kind: sent.dxf.kind, face: sent.dxf.face })})`,
        !!sent.dxf && sent.dxf.kind === 'elevation' && sent.dxf.face === NOT_FRONT);
    }
    await page.unroute('**/api/drawings/elevation');
    await page.unroute('**/api/export/dxf');
  }
}

// (11) Transcription - a drawing goes in, a record comes out, gaps named
await visit('#/transcription');
await page.getByRole('button', { name: 'start a draft' }).click();
const tr = await page.locator('main').innerText();
check('transcription: gaps named before it is a record', /not yet a record/i.test(tr));
check('transcription: style stays a recorded judgment', /style is unset — a judgment/i.test(tr));
check('transcription: backdrop never uploaded', /stays in this browser — never uploaded/i.test(tr));
// actually trace a room: drag on the canvas, then the draft should hold one
// untyped room and the completeness panel should name its missing type
const svg = await page.locator('main svg').first().boundingBox();
await page.mouse.move(svg.x + svg.width * 0.3, svg.y + svg.height * 0.3);
await page.mouse.down();
await page.mouse.move(svg.x + svg.width * 0.55, svg.y + svg.height * 0.55, { steps: 5 });
await page.mouse.up();
const tr2 = await page.locator('main').innerText();
check('transcription: a drag traces a room', /type unset/.test(tr2));
check('transcription: the untyped room is a named gap', /has no type from the catalog/.test(tr2));
await shot('transcription');

// The assistant's pane is here, and it is NAMED — by its own glossary record, not by the words
// "the rail" the pane printed before it said what it was (WP-14.13, PRD §I.11). The aside's
// label is unchanged and is how it is found; the head is read with textContent, because the
// eyebrow is upper-cased by CSS and innerText would return what the CSS drew.
{
  const assistant = await (await fetch(BASE + '/api/glossary/assistant')).json().catch(() => null);
  const want = assistant && assistant.term ? assistant.term.term : null;
  const aside = page.locator('aside[aria-label*="the rail"]');
  // Phase 17: the pane opens only when summoned, so the walk summons it with the top bar's button,
  // and the choice is the reader's from here on (the layout stores it)
  if (await aside.count() === 0) {
    await page.locator('[data-ask]').first().click().catch(() => {});
    await page.waitForSelector('aside[aria-label*="the rail"]', { timeout: 5000 }).catch(() => {});
  }
  const head = ((await aside.locator('[data-rail-head]').first().textContent().catch(() => '')) || '').trim();
  check(`the rail opens when summoned, named by its record (${JSON.stringify(head)})`,
    await aside.count() === 1 && Boolean(want) && head === want);
}

// ── WP-5.6: navigation, addressing and search ──────────────────────────────────
// A place is a URL. Everything below is the one claim, tested from both ends.

// A citation pasted cold resolves, and canonicalises to the place it names — so the URL
// you copy back out is the place, not the redirect that reached it.
await page.goto(BASE + '/#/cite/fault:porch-too-shallow-to-inhabit', { waitUntil: 'networkidle' });
await page.waitForTimeout(1200);
check('a #/cite/ link resolves cold', /#\/faults\/porch-too-shallow-to-inhabit/.test(page.url()));
check('and it landed on the fault', /four-foot porch/i.test(await page.locator('main').innerText()));

// A deep link restores on refresh — the thing no amount of useState could do. The link is the
// RETIRED `#/kit/craftsman` on purpose (WP-14.12, PRD §E.1): it is read as the dossier's kit
// section and the address bar is rewritten without a history entry, so a link pasted before the
// Kit moved still arrives, and the refresh below is of the address the app lives at.
await page.goto(BASE + '/#/kit/craftsman', { waitUntil: 'networkidle' });
await page.waitForTimeout(1500);
check('a legacy #/kit address is rewritten to the dossier\'s kit section',
  /#\/style\/craftsman\/kit$/.test(page.url()));
await page.reload({ waitUntil: 'networkidle' });
await page.waitForTimeout(1500);
check('a refresh keeps the place', /#\/style\/craftsman\/kit$/.test(page.url()));
check('and the place is loaded', await page.locator('[data-kit-style="craftsman"]').count() === 1);

// Filters live in the URL, survive leaving and returning, and can be cleared in one act.
await page.goto(BASE + '/#/faults', { waitUntil: 'networkidle' });
await page.waitForTimeout(1200);
await page.keyboard.press('/');                      // focuses this surface's filter bar
await page.keyboard.type('porch');
await page.waitForTimeout(500);
check('/ reaches the filter bar and it narrows', /q=porch/.test(page.url()));
const faultsFiltered = await page.locator('main').innerText();
check('the list says how much it is hiding',
  new RegExp(`${overview.counts.faults} solecisms · [1-9]\\d? shown`, 'i').test(faultsFiltered));
await visit('#/style');
await page.waitForTimeout(700);
await page.goBack();
await page.waitForTimeout(900);
check('filters survive leaving and coming back', /q=porch/.test(page.url()));
await page.getByRole('button', { name: /narrowing · clear/ }).click();
await page.waitForTimeout(500);
check('one act clears every filter', !/q=porch/.test(page.url()));

// The palette: opened by key, dispatches by citation, reachable by a word a newcomer
// would actually type.
// FOUND BY ITS OWN NAME (WP-14.7). It was `[role="dialog"]`, which was true only while the
// palette was the one dialog this app could open; a definition popover is a dialog too, and
// the name is the one `palette/CommandPalette.jsx` puts on its dialog element. Its results
// are read inside it for the same reason -- `[role="option"]` is also any combobox's list.
// AND THAT NAME IS A RECORD'S (WP-14.31): the dialog is labelled with the `search-the-corpus`
// record's term, so the walk reads the name from the record rather than remembering it.
const paletteName = await termOf('search-the-corpus').then((r) => (r && r.term) || null);
if (!paletteName) unjudged.push('the palette -- GET /api/glossary/search-the-corpus did not answer, so its name is unknown');
const palette = page.getByRole('dialog', { name: paletteName || 'Search the corpus', exact: true });
/* WHERE THE KEYBOARD IS AT THE INSTANT THE DIALOG ENTERS THE DOCUMENT (28 Nov 2026). The check
   below this one types the moment the dialog is visible, and since Phase 18 merged it failed on
   six CI runs of six: the palette focused its input from a timer, all eight keys of the word
   landed on <body>, the query stayed empty and the first row was the front door. That check is
   a race against the app and says so only when it loses. This one is not a race: a mutation
   observer's callback runs after the commit that added the dialog and before any timer, so it
   reads the same answer on a fast machine and a slow one. Its premise (the observer saw the
   palette's own list arrive) is asserted first, because an observer that saw nothing reads null. */
await page.evaluate(() => {
  window.__paletteFocusAtEntry = null;
  const seen = new MutationObserver(() => {
    const list = document.getElementById('palette-list');
    if (!list) return;
    const a = document.activeElement;
    window.__paletteFocusAtEntry = {
      tag: a ? a.tagName : null,
      role: a ? a.getAttribute('role') : null,
      inDialog: !!(a && a.closest('[role="dialog"]')),
    };
    seen.disconnect();
  });
  seen.observe(document.body, { childList: true, subtree: true });
});
await page.keyboard.press('Control+k');
await palette.waitFor({ state: 'visible', timeout: 5000 });
check('⌘K opens the palette', await palette.count() > 0);
const focusAtEntry = await page.evaluate(() => window.__paletteFocusAtEntry);
check('the walk saw the palette enter the document', !!focusAtEntry);
const heldAtEntry = !!focusAtEntry && focusAtEntry.tag === 'INPUT'
  && focusAtEntry.role === 'combobox' && focusAtEntry.inDialog;
if (focusAtEntry && !heldAtEntry) console.log(`     the keyboard was on <${String(focusAtEntry.tag).toLowerCase()}> when the dialog entered`);
check('the palette\'s input holds the keyboard the moment the dialog is in the document', heldAtEntry);
await page.keyboard.type('mistakes');
await page.waitForTimeout(500);
// By the option's own id (WP-14.13): the place's words are its glossary record's and may be
// reworded there; the id is the site map's and does not move.
check('a newcomer word finds the fault corpus',
  (await palette.locator('[role="option"]').first().getAttribute('data-id')) === 'faults');
await page.keyboard.press('Escape');
await page.waitForTimeout(200);
await page.keyboard.press('Control+k');
await page.waitForTimeout(300);
await page.keyboard.type('tidewater georgian');      // words in either order
await page.waitForTimeout(500);
const hit = await palette.locator('[role="option"]').first().innerText();
check('half-remembered word order still finds it', /Tidewater/i.test(hit));
check('the citation is printed beside the result', /style:tidewater-georgian/.test(hit));
check('and the result carries its citation as data, which a place does not',
  (await palette.locator('[role="option"]').first().getAttribute('data-cite')) === 'style:tidewater-georgian');
await shot('palette');
await page.keyboard.press('Enter');
await page.waitForTimeout(900);
check('the palette navigates to the cited place', /#\/style\/tidewater-georgian/.test(page.url()));

// ── The phylogeny's map reading ────────────────────────────────────────────────
await page.goto(BASE + '/#/phylogeny/tidewater-georgian?view=map', { waitUntil: 'networkidle' });
await page.waitForTimeout(2000);
const mapSvg = page.locator('main svg[role="img"]');
const mapLabel = await mapSvg.getAttribute('aria-label');
check('the map reading is addressable', /view=map/.test(page.url()));
check('hearths and arcs are drawn', /hearths carrying \d+ styles/.test(mapLabel || ''));
const mapText = await page.locator('main').innerText();
// The whole point of the precision tiers: a country is not a hearth, and the drawing
// says so rather than planting a firm dot in the middle of a nation.
check('placement precision is counted, not implied', /\d+ country/i.test(mapText)
  && /no hearth to place it at/i.test(mapText));
// The disclaimer is the `map-positions` record's definition since WP-14.33 (a corpus fact is
// recorded, not typed): held to the record the API serves rather than to a phrase copied here.
{
  const rec = await termOf('map-positions');
  const flat = (t) => String(t).replace(/\s+/g, ' ').trim();
  check('the gazetteer is disclaimed as interface, not source, in the map-positions record\'s words',
    !!rec && typeof rec.definition === 'string' && typeof rec.more === 'string'
    && flat(rec.definition).length > 20 && flat(rec.more).length > 20
    && flat(mapText).includes(flat(rec.definition)) && flat(mapText).includes(flat(rec.more))
    && await page.locator('main [data-term-definition="map-positions"]').count() === 1);
}
// OQ 65: a country-wide mark must be distinguishable from a failure to place. Every one
// of them is now country-wide by the corpus's own account — a family, a tradition, or a
// record whose hearth says it has none — and the drawing says which.
check('coarse marks are attributed to the record, not to the drawing',
  /because the corpus says so rather than because this drawing failed/i.test(mapText));
// Every taxon must be either placed or named as unplaced — never dropped.
{
  const phyl = await (await fetch(BASE + '/api/phylogeny')).json();
  const placedM = /(\d+) hearths carrying (\d+) styles/.exec(mapLabel || '');
  const unlocated = /(\d+) styles? name no region the gazetteer knows/.exec(mapText);
  const accounted = Number(placedM[2]) + (unlocated ? Number(unlocated[1]) : 0);
  check('every taxon is placed or listed as unplaced, none dropped',
    accounted === phyl.taxa.length);
}
check('edges inside one hearth are counted, not faked',
  /share a hearth/i.test(mapText) || !/not drawn/i.test(mapText));
await shot('phylogeny-map');

// and the two readings are one graph: switching back keeps the taxon
await page.locator('main').getByRole('radio', { name: 'tree' }).click();
await page.waitForTimeout(900);
check('switching back to the tree keeps the taxon and drops the param',
  /#\/phylogeny\/tidewater-georgian$/.test(page.url()));

// The keys card teaches the grammar the rail and the URL share.
await page.goto(BASE + '/#/faults', { waitUntil: 'networkidle' });
await page.waitForTimeout(600);
await page.keyboard.press('?');
await page.waitForTimeout(400);
// by its own name, as the palette is and for the same reason (WP-14.7): the dialog
// `palette/ShortcutCard.jsx` opens, not whichever dialog happens to be on the page
const card = await page.getByRole('dialog', { name: 'Keyboard shortcuts and addressing', exact: true })
  .innerText();
// ── the adversarial audit's fixes, pinned so they cannot come back ──────────────
// Every one of these passed the suite while being broken; that is why they are here.

// B2: `style` is both a filter axis and a router selection key. It used to read from the
// query, where the router never puts it, so the picker snapped back and the style-specific
// exception set was never fetched.
await page.goto(BASE + '/#/faults?style=craftsman');
await page.waitForTimeout(1600);
const styleFilter = await page.locator('main input[role="combobox"]').first().inputValue();
check('a selection-key filter axis actually holds', /craftsman/i.test(styleFilter));
check('and it counts as narrowing', /1 narrowing/i.test(await page.locator('main').innerText()));

// W3, RE-CUT AT WP-14.23 (tranche 2 §B.1). 138 of 665 palette entries once dispatched a
// selection key no surface read, so the search silently did nothing; the fix of the day was a
// "searched" card floated over a surface that could not show the record -- a room over the
// bench, a massing over the family tree. Every kind of record has a page of its own now, so the
// property that card stood in for is asserted instead: A PALETTE RESULT LANDS ON A PAGE SHOWING
// THAT RECORD. One record of every kind with a page, read from the index the palette searches
// (the first of its kind by id, never a literal), found in the palette by typing its id,
// dispatched the way a reader does, and held to three things: the address is its page's own, the
// page carries that citation, and the record's own head drew -- a page saying the record could
// not be read is not the record.
{
  // the keys card opened above may still be up; the palette is opened from a clear page
  const keysCard = page.getByRole('dialog', { name: 'Keyboard shortcuts and addressing', exact: true });
  if (await keysCard.isVisible().catch(() => false)) await page.keyboard.press('Escape');
  const entries = Array.isArray(INDEX.entries) ? INDEX.entries : [];
  for (const k of PAGE_KINDS) {
    const e = entries.filter((x) => x && x.kind === k.cite).sort((a, b) => String(a.id).localeCompare(String(b.id)))[0];
    if (!e) { check(`the search index holds a ${k.cite} record to look for`, false); continue; }
    await visit('#/faults');
    await page.keyboard.press('Control+k');
    await palette.waitFor({ state: 'visible', timeout: 5000 }).catch(() => {});
    /* `fill` writes the input itself, which is what a reader's typing ends as, and the option is
       waited for rather than slept on. It was taken up at WP-14.23, when the palette focused its
       input a tick AFTER it painted (`setTimeout(..., 0)`) and two of five typed ids went unfound
       on this block's first run. The palette takes focus in the commit that shows it now
       (28 Nov 2026), and the check above the newcomer word holds that. `fill` is kept: this block
       is about which page a row opens, not about typing. */
    await palette.locator('input').first().fill(e.id);
    const opt = palette.locator(`[role="option"][data-cite="${e.cite}"]`);
    await opt.first().waitFor({ state: 'visible', timeout: 5000 }).catch(() => {});
    if (!(await opt.count())) {
      check(`the palette offers ${e.cite} when its id is typed`, false);
      await page.keyboard.press('Escape');
      continue;
    }
    await opt.first().click();
    const want = '#/' + SURFACE_PATHS[k.surface].path + '/' + e.id;
    const sel = `[data-record-page="${e.cite}"] [data-record-head="${e.id}"]`;
    await page.waitForSelector(sel, { timeout: 20000 }).catch(() => {});
    const at = new URL(page.url()).hash;
    const heads = await page.locator(sel).count();
    check(`a palette ${k.cite} result lands on its own page, showing it (${e.cite} -> ${at}, ${heads} head)`,
      at === want && heads === 1);
  }
}

// W5: every surface guarded its sync with `if (selection?.x)`, so going back to a bare
// surface left the previous record on screen — the URL and the panel disagreeing. The bare
// style surface is the Styles INDEX since WP-14.12 (PRD §E.2) and never a record, so the check
// is structural -- the index is on screen and no dossier head is -- where it read the first
// 400 characters for one word. The premise is asserted first: a record that never rendered
// cannot be left behind, and the check would pass on it.
await page.goto(BASE + '/#/style/craftsman');
await page.waitForSelector('[data-dossier-head="craftsman"]', { timeout: 15000 }).catch(() => {});
check('W5 premise: the record was on screen before the bare address',
  await page.locator('[data-dossier-head="craftsman"]').count() === 1);
await page.goto(BASE + '/#/style');
await page.waitForSelector('[data-styles-index]', { timeout: 15000 }).catch(() => {});
check('a bare surface URL does not still show the last record',
  await page.locator('[data-styles-index]').count() === 1
  && await page.locator('[data-dossier-head]').count() === 0);

// W6: setPointerCapture on the <svg> retargeted the click, so no mark on the map could be
// selected — while panning still worked, which is why it looked fine.
/* RE-CUT AT WP-14.27: THIS CHECK COULD NOT FAIL. It asserted that the page's text held a rank
   word, and the page always did -- the rank chips in the strip read "tradition family style
   variant", and a bare #/phylogeny drew the default taxon's record with its rank beside the map
   before anything was clicked. Deleting the click, or the hearth's handler, left it green. What a
   click on a hearth does is PICK a taxon: nothing is shown before it, and after it the address
   names a taxon and that taxon's own record is open. */
/* AND THE RE-CUT'S FIRST RUN WENT RED, ON THE INSTRUMENT AND THEN ON THE PRODUCT. The old
   locator clicked the FIRST hearth in document order with `force`, and the first hearth sits
   beneath the record pane: its centre is the pane, so the click never reached the map. The
   hearth clicked now is one whose centre is its own mark, asked of the page with
   `elementFromPoint`, at that point. And a HOLLOW mark -- a country-precision hearth, drawn
   `fill="none"` -- took a click only on its dashed stroke: measured, three of the six on screen
   passed a click at their centre through to the coastline beneath, and the map panned instead of
   picking. `MapView.jsx` gives the disc `pointer-events: visible` now, and the second check here
   picks a hollow mark at its centre, which fails with that attribute removed. */
const hearthCentres = async (hollow) => page.evaluate((h) => {
  const out = [];
  for (const c of document.querySelectorAll('main svg g[style*="pointer"] > circle')) {
    if ((c.getAttribute('fill') === 'none') !== h) continue;
    const b = c.getBoundingClientRect();
    const x = b.x + b.width / 2, y = b.y + b.height / 2;
    const w = document.querySelector('main svg').getBoundingClientRect();
    // on the plate, and not under the record pane or the strip: the centre must be inside the
    // map's own box and the topmost thing there must not be outside the map's svg
    const e = document.elementFromPoint(x, y);
    if (x > w.left && x < w.right && y > w.top && y < w.bottom && e && e.closest('main svg')) {
      // `own`: the mark itself is topmost there. `onMark`: SOME mark is -- a neighbouring hearth
      // may overlap this one at the atlas's scale, and a click there picks that neighbour, which
      // is a pick; what may not happen is a click at a mark's centre reaching the map beneath.
      out.push({ x, y, own: c.parentNode.contains(e), onMark: !!e.closest('g[style*="pointer"]'),
        hit: e.tagName.toLowerCase() });
    }
  }
  return out;
}, hollow);
async function pickOnMap(hollow, what) {
  await page.goto(BASE + '/#/phylogeny?view=map');
  await page.reload();
  await page.waitForTimeout(2000);
  const before = await page.locator('main [data-taxon-record]').count();
  const marks = await hearthCentres(hollow);
  const at = marks.find((m) => m.own);
  if (!at) { unjudged.push(`${what} -- no such mark is on screen at the map's opening view`); return; }
  // every such mark on screen takes the click at its centre, which is a question of geometry
  // and asks no request; then one of them is really clicked
  const through = marks.filter((m) => !m.onMark);
  check(`${what}: no click at the centre of one on screen falls through to the map (${through.length} of ${marks.length}${through.length ? ': ' + [...new Set(through.map((m) => m.hit))].join(', ') : ''})`,
    through.length === 0);
  await page.mouse.click(at.x, at.y);
  await page.waitForTimeout(900);
  const picked = parseHash(await page.evaluate(() => location.hash)).selection.style;
  check(`${what}: it names a taxon in the address and opens its record (${before} shown before, ${picked} after)`,
    before === 0 && !!picked && await page.locator(`main [data-taxon-record="${picked}"]`).count() === 1);
}
await pickOnMap(false, 'a hearth on the map can be clicked');
await pickOnMap(true, 'a hollow (country-precision) mark is picked by a click in its middle, not only on its stroke');

/* ── WP-14.23: the Elements index and one record of each kind ─────────────────────────────

   The Elements index is every slot the ontology names, each with the count of styles whose
   RESOLVED kit specifies it; the four plan-type kinds are links to their own indexes above it.
   Every figure here is read from the API the page reads, never typed: the row count is
   `GET /api/slots`'s, each row's count is that row's `specified_by`, and a kind's index holds
   exactly the records the search index names of that kind. Then one record of each kind -- the
   one its own surface record offers as `try` (§A.2), so the example a reader is handed is the
   one walked -- each held to its head, and to the relation it shows FROM THE OTHER SIDE, whose
   count must be the server's own list for that record and must not be zero (a record with an
   empty inverse would pass the comparison with nothing drawn). The parti's rooms are a TABLE,
   and its page draws no diagram (§G). */
{
  const slotsBody = await (await fetch(BASE + '/api/slots')).json().catch(() => null);
  const slotRows = slotsBody && Array.isArray(slotsBody.slots) ? slotsBody.slots : [];
  await visit('#/elements');
  await page.waitForSelector('[data-elements-index] [data-slot-row]', { timeout: 20000 }).catch(() => {});
  const drawn = await page.evaluate(() => [...document.querySelectorAll('[data-elements-index] [data-slot-row]')]
    .map((r) => [r.getAttribute('data-slot-row'), r.getAttribute('data-specified-by')]));
  const served = new Map(slotRows.map((r) => [r.id, String(r.specified_by)]));
  const off = drawn.filter(([id, n]) => served.get(id) !== n).map(([id]) => id);
  check(`Elements lists every slot the ontology names with its served count (${drawn.length} drawn of ${slotRows.length}`
    + (off.length ? `; off: ${off.slice(0, 5).join(', ')}` : '') + ')',
    slotRows.length > 0 && drawn.length === slotRows.length && off.length === 0);
  const kindLinks = await page.evaluate(() => [...document.querySelectorAll('[data-record-kinds] [data-kind-index] a')]
    .map((a) => [a.closest('[data-kind-index]').getAttribute('data-kind-index'), a.getAttribute('href')]));
  const wantKinds = RECORD_KINDS.map((k) => [k.surface, formatHash(k.surface, {}, {})]);
  check(`Elements links each plan-type kind to its own index (${kindLinks.map(([s]) => s).join(', ')})`,
    JSON.stringify(kindLinks) === JSON.stringify(wantKinds));
  await shot('elements', [1440]);

  // each kind's index holds exactly the records of that kind the search index names
  const entries = Array.isArray(INDEX.entries) ? INDEX.entries : [];
  for (const k of RECORD_KINDS) {
    await visit(formatHash(k.surface, {}, {}));
    await page.waitForSelector(`[data-record-index="${k.surface}"] [data-index-row]`, { timeout: 20000 }).catch(() => {});
    const rows = await page.locator(`[data-record-index="${k.surface}"] [data-index-row]`).count();
    const want = entries.filter((x) => x && x.kind === k.cite).length;
    check(`the ${k.surface} index lists every ${k.cite} record (${rows} of ${want})`, want > 0 && rows === want);
  }

  const terms = GLOSSARY_BODY && Array.isArray(GLOSSARY_BODY.terms) ? GLOSSARY_BODY.terms : [];
  const tryOf = (surface) => (terms.find((t) => t.id === `surface-${surface}`) || {}).surface?.try || null;
  // the relation each page shows from the other side, and where the server states it
  const INVERSE = {
    slot: { sel: '[data-specified-by]', attr: 'data-specified-by', read: (r) => r.bindings && r.bindings.specified, api: (id) => `/api/slots/${id}` },
    room: { sel: '[data-inverse="grouping"]', attr: 'data-count', read: (r) => r.appears_in_groupings, api: (id) => `/api/rooms/${id}` },
    massing: { sel: '[data-inverse="style"]', attr: 'data-count', read: (r) => r.used_by, api: (id) => `/api/massings/${id}` },
    grouping: { sel: '[data-inverse="parti"]', attr: 'data-count', read: (r) => r.carried_by, api: (id) => `/api/groupings/${id}` },
    parti: { sel: '[data-inverse="style-native"]', attr: 'data-count', read: (r) => r.nativity_by_style && r.nativity_by_style.native, api: (id) => `/api/partis/${id}` },
  };
  for (const k of PAGE_KINDS) {
    const eg = tryOf(k.surface);
    const id = typeof eg === 'string' && eg.startsWith(k.cite + ':') ? eg.slice(k.cite.length + 1) : null;
    if (!id) {
      check(`surface-${k.surface} offers a ${k.cite} record to try (${eg})`, false);
      continue;
    }
    const inv = INVERSE[k.cite];
    const rec = await (await fetch(BASE + inv.api(encodeURIComponent(id)))).json().catch(() => null);
    const list = rec && inv.read(rec);
    const want = Array.isArray(list) ? list.length : null;
    await visit(formatHash(k.surface, { [k.key]: id }, {}));
    const page_ = `[data-record-page="${eg}"]`;
    await page.waitForSelector(`${page_} [data-record-head="${id}"]`, { timeout: 20000 }).catch(() => {});
    const head = await page.locator(`${page_} [data-record-head="${id}"]`).count();
    const got = await page.locator(`${page_} ${inv.sel}`).first().getAttribute(inv.attr, { timeout: 2000 }).catch(() => null);
    check(`the ${k.cite} page for ${id} draws its head and its other side at the server's count (${got} of ${want})`,
      head === 1 && typeof want === 'number' && want > 0 && got === String(want));
    if (k.cite === 'parti') {
      const tableRows = await page.locator(`${page_} table[data-parti-topology] tr[data-parti-room]`).count();
      const svgs = await page.locator(`${page_} [data-record-body="parti"] svg`).count();
      const stated = rec && rec.parti && Array.isArray(rec.parti.rooms) ? rec.parti.rooms.length : null;
      check(`the parti's rooms are a table of ${stated} rows and the page draws no diagram (${tableRows} rows, ${svgs} svg)`,
        typeof stated === 'number' && stated > 0 && tableRows === stated && svgs === 0);
    }
    await shot(`record-${k.cite}`, [1440]);
  }
}

check('? explains the keys and the addressing', /kind:id/.test(card) && /⌘K/.test(card));
await page.keyboard.press('Escape');

// ── WP-5.7: the shell's proportions, and an atlas that sharpens ────────────────
// The report that started it: "the map is VERY crude and doesn't take well to zooming in
// since the resolution does not scale up as you zoom in." Two separate causes, both
// pinned here, plus the three affordances asked for in the same breath.
await page.goto(BASE + '/#/phylogeny/tidewater-georgian?view=map', { waitUntil: 'networkidle' });
await page.waitForTimeout(1800);

/* (1) The pen was scaled with the drawing: `vector-effect` does not inherit, so it was on
   the <g> and reached none of the paths, and a 0.7-unit coastline was 0.7 DEGREES of ink.

   THIS READS COMPUTED STYLE, AND THE FIRST VERSION DID NOT — which made it inert against
   the exact defect it names. It filtered on `el.getAttribute('stroke-width')`, but
   `stroke-width` IS inherited: the coastline paths and the graticule lines take theirs
   from their <g> and carry no attribute of their own, so both were dropped from the
   population before the vector-effect test ever ran. Reverting the fix left it reporting
   zero. Only the resolved value distinguishes the two shapes, because "does not inherit"
   is a statement about resolution. Verified against a reconstruction of both. */
async function penCheck(where) {
  const r = await page.evaluate(() => {
    const svgs = [...document.querySelectorAll('main svg')];
    let stroked = 0;
    const bad = [];
    svgs.forEach((svg) => {
      // a scalable drawing is one whose user units are not pixels
      if (!svg.getAttribute('viewBox')) return;
      svg.querySelectorAll('path,line,circle,rect,polyline,polygon,ellipse,polygon').forEach((el) => {
        const c = getComputedStyle(el);
        if (!c.stroke || c.stroke === 'none' || !(parseFloat(c.strokeWidth) > 0)) return;
        // a mark inside a <pattern> is deliberately in model units — the hatch spacing is
        // a measurement, not a pen — and is the one exemption.
        if (el.closest('pattern')) return;
        stroked += 1;
        if (c.vectorEffect !== 'non-scaling-stroke') bad.push(el.tagName + ':' + (el.getAttribute('class') || ''));
      });
    });
    return { stroked, bad: bad.slice(0, 6), n: bad.length };
  });
  // Assert the DENOMINATOR too: a guard whose population is empty passes on anything.
  check(`${where}: the guard actually inspects marks (${r.stroked} stroked)`, r.stroked > 0);
  check(`${where}: no stroked mark scales its own pen with the view${r.n ? ' — ' + r.bad.join(', ') : ''}`,
    r.n === 0);
}
await penCheck('the atlas');

// (2) The outline itself gains detail. Zoom in and the tier the map is drawing must
// change — and it must SAY which one, so a coarse coastline is never passed off as a
// fine one.
const atHome = await page.locator('main').innerText();
check('the atlas names the outline it is drawing and how much it can show',
  /Coastline · land-110m\.json/.test(atHome) && /simplified at 0\.35°/.test(atHome));
{
  const svg = await page.locator('main svg[role="img"]').boundingBox();
  for (let i = 0; i < 14; i += 1) {
    await page.mouse.move(svg.x + svg.width * 0.78, svg.y + svg.height * 0.35);
    await page.mouse.wheel(0, -200);
    await page.waitForTimeout(60);
  }
  await page.waitForTimeout(2500);       // the fine tier is a fetched chunk
  const zoomed = await page.locator('main').innerText();
  check('zooming in fetches an outline that can carry the scale',
    /land-10m\.json/.test(zoomed) && /simplified at 0\.012°/.test(zoomed));
  // and the grid does not vanish at the zooms that were just made reachable
  const grid = await page.locator('main svg[role="img"] line').count();
  check(`the graticule follows the scale rather than disappearing (${grid} lines)`,
    grid >= 5 && grid <= 40);
}
{
  /* THE PLATE AND THE VIEWBOX ARE THE SAME RECTANGLE. They were not: the svg had no
     `preserveAspectRatio`, so `meet` painted 27.8 degrees of latitude above and below the
     box while the new cull and the new graticule were both cut TO the box — South America
     vanished from the home view because its bounding box misses the viewBox and not the
     paper, and the grid ended short of the edge of the plate. One mismatch, three defects.
     Asserting the two rectangles agree is what stops all three coming back. */
  await page.locator('main').getByRole('button', { name: 'reset the view' }).click();
  await page.waitForTimeout(700);
  const m = await page.evaluate(() => {
    const svg = document.querySelector('main svg[role="img"]');
    const r = svg.getBoundingClientRect();
    const vb = svg.getAttribute('viewBox').split(/\s+/).map(Number);
    const g = [...svg.querySelectorAll('g')].find((x) => x.getAttribute('fill') === 'var(--paper-deep)');
    const par = [...svg.querySelectorAll('line')].filter((l) => l.getAttribute('y1') === l.getAttribute('y2'));
    return { pane: r.width / r.height, box: vb[2] / vb[3], vbW: vb[2], vb,
             land: g ? g.children.length : 0,
             gratSpan: par.length ? Math.abs(+par[0].getAttribute('x2') - +par[0].getAttribute('x1')) : 0,
             southern: g ? [...g.children].some((pa) => { const b = pa.getBBox(); return b.y + b.height > 20 && b.width > 20; }) : false };
  });
  check(`the viewBox has the pane's own shape, so nothing is letterboxed `
    + `(${m.pane.toFixed(3)} vs ${m.box.toFixed(3)})`, Math.abs(m.pane - m.box) < 0.01);
  check(`the graticule spans the whole plate (${m.gratSpan} of ${m.vbW})`,
    Math.abs(m.gratSpan - m.vbW) < 0.01);
  /* EXACT, AND AGAINST THE DATA RATHER THAN A RANGE. This was `30 <= rings <= 120`, a band struck
     on whatever pane shape the first machine had, and the viewBox takes the pane's own shape
     (above), so the count is a property of the layout: it read 29 in CI and 33 here, with one
     viewport (1680 x 1000) and the same build, and why the two panes differ in shape is NOT
     established -- the real webfonts were tried (they do not move it here). The property the band
     stood for is that the plate draws every ring whose bounding box meets the view and no other:
     too few is the cull dropping land the plate paints, too many is a hemisphere view mounting
     the 10m outline it fetched earlier (827 rings, one 25,000-point path). That is stated
     directly now:
     the rings of the coarse tier (the home view is wider than 70 degrees, which the caption
     check above holds to `land-110m.json`) whose recorded box meets the viewBox the page itself
     carries. The reference is the bundled data and the plain test for two boxes meeting, never
     `visibleRings`, which is what draws the plate. `want > 0` is the premise: a pane so squat
     that no ring meets it would pass an equality of zeros. */
  const [vbx, vby, vbw, vbh] = m.vb;
  let want = 0;
  for (let i = 0; i < COAST_COARSE.paths.length; i += 1) {
    const b = COAST_COARSE.bounds;
    if (b[i * 4] <= vbx + vbw && b[i * 4 + 2] >= vbx && b[i * 4 + 1] <= vby + vbh && b[i * 4 + 3] >= vby) want += 1;
  }
  check(`land that the plate paints is drawn, and no more (${m.land} rings at the home view, ${want} meet it)`,
    want > 0 && m.land === want && m.southern);
}

// (3) Full screen: the atlas takes the window, and escape gives the instrument back.
// The rail's presence is asserted BEFORE it is asserted absent — the two fold checks below
// are both `=== 0`, and would pass together if the rail simply stopped rendering here.
check('the rail is on this surface to begin with',
  await page.locator('aside[aria-label*="the rail"]').count() === 1);
await page.getByRole('button', { name: /full screen/i }).click();
await page.waitForTimeout(500);
check('full screen takes the masthead and both rails',
  await page.locator('nav[aria-label="surfaces"]').count() === 0
  && await page.locator('aside[aria-label*="the rail"]').count() === 0);
{
  /* IN THE VIEWPORT, not merely in the DOM. `innerText` includes text inside a scrolled
     `overflow-y: auto` container, so the original textual check passed on exactly the
     shipped defect it was written for — the exit control sitting 1,256px below the
     bottom of the legend's scroller. A way out that can be scrolled away is not a way out,
     and a check that reads innerText cannot tell the difference. */
  const exit = page.getByRole('button', { name: /leave full screen/i }).first();
  check('and says how to leave', await exit.count() === 1);
  const box = await exit.boundingBox();
  const vp = page.viewportSize();
  check(`and the way out is on screen (${box ? Math.round(box.y) : '?'} of ${vp.height})`,
    !!box && box.y >= 0 && box.y + box.height <= vp.height && box.x >= 0);
}
await shot('phylogeny-map-full');
/* Switching the READING while full used to strand the reader: the exit chip lived only in
   MapView, so pressing `tree` unmounted the one visible way out while the chrome stayed
   hidden. The strip survives both readings, so the control belongs to the strip. */
await page.locator('main').getByRole('radio', { name: 'tree' }).click();
await page.waitForTimeout(700);
check('switching the reading in full screen keeps a visible way out',
  await page.locator('nav[aria-label="surfaces"]').count() === 0
  && await page.getByRole('button', { name: /leave full screen/i }).first().isVisible());
await page.locator('main').getByRole('radio', { name: 'map' }).click();
await page.waitForTimeout(700);
await page.keyboard.press('Escape');
await page.waitForTimeout(500);
check('escape gives the instrument back',
  await page.locator('nav[aria-label="surfaces"]').count() === 1);
// ⌘K still works in full screen, and a jump out of the atlas used to carry the
// chrome-less shell onto a surface with no control to leave it by.
await page.getByRole('button', { name: /full screen/i }).click();
await page.waitForTimeout(400);
await page.goto(BASE + '/#/style', { waitUntil: 'networkidle' });
await page.waitForTimeout(1200);
check('leaving the atlas leaves full screen with it, not a shell with no way out',
  await page.locator('nav[aria-label="surfaces"]').count() === 1);
await page.goto(BASE + '/#/phylogeny/tidewater-georgian?view=map', { waitUntil: 'networkidle' });
await page.waitForTimeout(1500);

// (4) Both rails fold, from the keyboard, and a fold leaves a way back rather than a hole.
await page.keyboard.press('[');
await page.keyboard.press(']');
await page.waitForTimeout(300);
check('[ and ] fold the surface list and the rail away',
  await page.locator('nav[aria-label="surfaces"]').count() === 0
  && await page.locator('aside[aria-label*="the rail"]').count() === 0);
check('a folded pane leaves a spine to bring it back, not a trapdoor',
  await page.getByRole('button', { name: /show the surface list/i }).count() === 1
  && await page.getByRole('button', { name: /show the rail/i }).count() === 1);
await shot('phylogeny-map-folded');
await page.getByRole('button', { name: /show the surface list/i }).click();
await page.getByRole('button', { name: /show the rail/i }).click();
await page.waitForTimeout(300);
check('and the spine brings it back', await page.locator('nav[aria-label="surfaces"]').count() === 1);

// (5) The margins pull. A width the reader chose has to survive a reload, or it is a
// gesture rather than a setting.
{
  const navW = () => page.locator('nav[aria-label="surfaces"]').evaluate((e) => e.getBoundingClientRect().width);
  const before = await navW();
  const sep = page.locator('[role="separator"][aria-label*="surface list"]');
  check('the margin between the panes is a real separator', await sep.count() === 1);
  /* AND IT ANSWERS KEYS. The original check counted the element and stopped there — and
     `onKeyDown` was written, documented in the component header, in docs/workbench.md and
     in the package report, and never attached to the element. A focusable role="separator"
     that announces aria-valuenow and then swallows every key is worse for a keyboard user
     than one that is not focusable at all, and this is the check that was meant to catch
     it. Drive the keys and measure the pane. */
  await sep.focus();
  check('and it takes focus', await sep.evaluate((e) => e === document.activeElement));
  const kb0 = await navW();
  for (let i = 0; i < 4; i += 1) await page.keyboard.press('ArrowRight');
  await page.waitForTimeout(200);
  const kb1 = await navW();
  check(`arrow keys resize the pane (${Math.round(kb0)} → ${Math.round(kb1)})`, kb1 > kb0 + 20);
  await page.keyboard.press('ArrowLeft');
  await page.keyboard.press('ArrowLeft');
  await page.waitForTimeout(200);
  const kb2 = await navW();
  check(`and go back the other way (${Math.round(kb1)} → ${Math.round(kb2)})`, kb2 < kb1);
  await page.keyboard.down('Shift');
  await page.keyboard.press('ArrowRight');
  await page.keyboard.up('Shift');
  await page.waitForTimeout(200);
  check('shift strides further than an arrow nudges',
    (await navW()) - kb2 > (kb1 - kb0) / 4 + 8);
  await page.keyboard.press('Home');
  await page.waitForTimeout(200);
  check(`Home returns it to its shipped width (${PANES.nav.def})`,
    Math.abs((await navW()) - PANES.nav.def) < 3);
  const box = await sep.boundingBox();
  await page.mouse.move(box.x + box.width / 2, box.y + 200);
  await page.mouse.down();
  await page.mouse.move(box.x + 110, box.y + 200, { steps: 12 });
  await page.mouse.up();
  await page.waitForTimeout(300);
  const after = await page.locator('nav[aria-label="surfaces"]').evaluate((e) => e.getBoundingClientRect().width);
  check('pulling the margin widens the pane', after > before + 60);
  await page.reload({ waitUntil: 'networkidle' });
  await page.waitForTimeout(1200);
  const kept = await page.locator('nav[aria-label="surfaces"]').evaluate((e) => e.getBoundingClientRect().width);
  check('and the width the reader chose survives a reload', Math.abs(kept - after) < 3);
  // put it back, so the screenshots the rest of this walk takes are the shipped layout
  await page.locator('[role="separator"][aria-label*="surface list"]').dblclick();
  await page.waitForTimeout(300);
  check('double-clicking the margin returns the pane to its shipped width',
    Math.abs(await navW() - PANES.nav.def) < 3);
}

/* ------------------------------------------------------------------ WP-13.4: REFUSED, NOT DRAWN

   Lucas ruled on 15 Sep 2026 that a placement breaking a hard fact of the type is REFUSED and
   not drawn: the bench shows the conflict set, and the brief or the parti is what changes. This
   block is the behavioural half of that, and it is the only half a node test cannot reach --
   `src/refusal.test.mjs` drives every branch of the leaf with a hand-built body and holds the
   surfaces to it by source, and neither can see a refused record arriving from a real server and
   a plate coming back anyway.

   THE RECORD IS DRIVEN AND THE DRIVING IS PROVED. No shipped plan is guaranteed to refuse -- that
   is a property of the prover's budget on the day -- so this builds one that MUST: every upper
   room is pointed at the SMALLEST ground room. Two rooms cannot both sit over one closet without
   overlapping each other, and rooms may not overlap, so at least all but one of those claims is
   geometrically impossible and `stacking.lands` must break it. The shipped record is tried first
   in case it already refuses, because driving a case the corpus reaches anyway would be inventing
   work.

   AND IF THE SERVER DOES NOT ANSWER THE CONTRACT, THIS IS UNJUDGED. The server slice of WP-13.4
   builds the routes in parallel with this one; until it lands, `placement_refused` is absent and
   every check below would pass vacuously over a bench that is behaving exactly as it did before.
   `unjudged` is what that costs, and it is not a pass. */
{
  const example = await fetch(BASE + '/api/plans/examples/tidewater-georgian-careful')
    .then((r) => r.json()).then((p) => p.plan || p).catch(() => null);

  const refusing = (() => {
    if (!example) return null;
    const q = JSON.parse(JSON.stringify(example));
    const levels = q.levels || [];
    const ground = levels.find((l) => (l.index ?? 0) === 0);
    const upper = levels.filter((l) => (l.index ?? 0) > 0);
    if (!ground || !upper.length) return null;
    const area = (r) => (r.width_ft || 0) * (r.length_ft || 0);
    const smallest = (ground.rooms || []).slice().sort((a, b) => area(a) - area(b))[0];
    if (!smallest) return null;
    let n = 0;
    for (const lv of upper) for (const r of lv.rooms || []) { r.stacks_over = smallest.id; n += 1; }
    return n >= 2 ? q : null;   // one claim alone could hold; two over one closet cannot
  })();

  const evaluate = (plan) => fetch(BASE + '/api/plan/evaluate', {
    method: 'POST', headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ plan, place: true }),
  }).then((r) => r.json()).catch(() => null);

  let record = null, body = null;
  for (const cand of [example, refusing]) {
    if (!cand) continue;
    const got = await evaluate(cand);
    if (got && got.placement_refused) { record = cand; body = got; break; }
  }

  if (!body) {
    unjudged.push('a refused placement shows the conflict set where the plate was');
    unjudged.push('a refused placement disables the download and the exports');
    console.log('N/EV a refused placement shows the conflict set where the plate was');
    console.log('N/EV a refused placement disables the download and the exports');
    console.log('     COULD NOT EVALUATE: this server answers no `placement_refused`, on the');
    console.log('     shipped record or on one driven to break its declared stacks. The server');
    console.log('     slice of WP-13.4 is what makes these judgeable; they are NOT passes.');
  } else {
    const r = body.placement_refused;
    check(`the refused evaluate sends NO placement (kind ${r.kind})`, !body.placement);
    // the contract's own three-state rule, asserted from the API rather than from the screen:
    // unjudged does not refuse, so a body arriving here must name one of the two kinds
    check('and the refusal names a kind this app can read',
      r.kind === 'infeasible' || r.kind === 'type-fact-downgraded');

    await page.evaluate((plan) => {
      // planDoc persists to localStorage and reads it at boot, so this is how a record reaches
      // the bench without a route: no app change, and the reload proves the store's own path.
      localStorage.setItem('tdl-workbench-plan', JSON.stringify(plan));
    }, record);
    /* RELOAD, FOR THE REASON THE DRAWABLE SUBJECT ABOVE RELOADS. A `goto` whose only
       difference from the current URL is the fragment is a SAME-DOCUMENT navigation: the app
       never re-boots, `planDoc` never re-reads localStorage, and the bench goes on showing
       whatever it had -- which, once this walk got far enough to reach this block, is a
       DRAWABLE record. Every assertion below then measures the wrong house and the first of
       them ("a refused placement draws NO plate") fails on a plate that is correctly there. */
    await page.goto(BASE + '#/workbench');
    // `load`, not `networkidle`: the refused record's evaluate is the same 25 s solve the
    // reload near the top of this file races (see the note there); its conflict set is the wait.
    await page.reload({ waitUntil: 'load' });
    await page.waitForLoadState('networkidle', { timeout: 150000 }).catch(() => {});
    await page.waitForSelector('[data-conflict-set]', { timeout: 90000 }).catch(() => {});

    const bench = await page.evaluate(() => {
      const p = document.querySelector('[data-conflict-set]');
      const cap = document.querySelector('[data-engine-claim]');
      return {
        panel: !!p,
        kind: p ? p.getAttribute('data-conflict-set') : null,
        facts: p ? +p.getAttribute('data-refusal-facts') : 0,
        lines: p ? +p.getAttribute('data-refusal-lines') : 0,
        text: p ? p.textContent.replace(/\s+/g, ' ').trim() : '',
        plates: document.querySelectorAll('main svg[role="img"]').length,
        capRefused: cap ? cap.getAttribute('data-placement-refused') : null,
      };
    });
    check('a refused placement draws NO plate on the bench', bench.plates === 0);
    check('and the conflict set stands where the plate would be', bench.panel === true);
    // A REFUSAL IS CONTENT: it names what could not hold. A panel that named nothing would be a
    // bare error wearing the word, so the count is read from the panel's own attributes rather
    // than from a phrase -- and zero is a failure, not a smaller refusal.
    check(`and it names at least one fact or conflict (facts ${bench.facts}, lines ${bench.lines})`,
      (bench.facts + bench.lines) > 0);
    check('and it says the brief or the parti is what changes',
      /brief or the parti/i.test(bench.text));
    check(`the caption publishes the refusal beside the words (${bench.capRefused})`,
      bench.capRefused === r.kind);

    await visit('#/drawings');
    await page.waitForTimeout(2500);
    const ds = await page.evaluate(() => ({
      download: [...document.querySelectorAll('button')]
        .filter((b) => /download SVG/i.test(b.textContent)).length,
      plates: document.querySelectorAll('main svg[role="img"]').length,
    }));
    check('the Drawing Set offers no download for a refused record', ds.download === 0);
    check('and draws no plate for one', ds.plates === 0);
    // WP-14.10: and the journey, standing on the drawings step, does not offer them either
    {
      const jb = await journeyRead();
      const st = jb && jb.steps.drawings;
      check(`the journey on the Drawing Set reads its own step as blocked: refused (${st ? `${st.tag}, ${st.blocked}` : 'absent'})`,
        !!st && st.tag === 'span' && st.blocked === 'refused' && st.current === 'step');
      check('and offers no link on to the export', !!jb && !(jb.next && jb.next.tag === 'a')
        && !!jb.steps.export && jb.steps.export.tag === 'span');
    }

    await visit('#/export');
    await page.waitForTimeout(800);
    const ex = await page.evaluate(() => {
      const chips = [...document.querySelectorAll('button')]
        .filter((b) => /(^| )(plan|elevation|section|bearing|roof)( dxf)?$|ifc model/i.test(b.textContent.trim()));
      return {
        n: chips.length,
        enabled: chips.filter((b) => !b.disabled).length,
        blocked: !!document.querySelector('[data-export-blocked]'),
        panel: !!document.querySelector('[data-conflict-set]'),
      };
    });
    // the denominator first: a selector matching nothing makes "0 enabled" look like a pass
    check(`Details & Export offers its export controls to be judged (${ex.n})`, ex.n > 0);
    check(`and every one is disabled on a refused record (${ex.enabled} enabled)`, ex.enabled === 0);
    check('and it says why', ex.blocked === true);
    check('and shows the same conflict set the bench showed', ex.panel === true);
    // WP-14.10: and the journey on the export step says the same, as text and not a link
    {
      const jb = await journeyRead();
      const st = jb && jb.steps.export;
      check(`the journey on Details & Export reads its own step as blocked: refused (${st ? `${st.tag}, ${st.blocked}` : 'absent'})`,
        !!st && st.tag === 'span' && st.blocked === 'refused' && st.current === 'step');
    }
  }
}

/* DEFINITIONS ON SCREEN (WP-14.8, PRD §E.2, §E.4, §I.1, §I.4).

   The Glossary index and a term page, read against `GET /api/glossary` rather than against any
   count typed here: the families the page draws must be the payload's non-empty `by_family` in
   its order, the words it draws must number the payload's `count`, and a term page must show
   that record's own definition. Then one `Term`, driven the three ways a reader opens it:
   Enter (a non-modal dialog, labelled by its word, focus taken inside, "more" at the record's
   citation), Escape (closed, focus back on the word), and a resting mouse (open after the
   delay) -- and a change of place closes it. Last, the page reflows: at 1280 px there is no
   sideways scroll, and the shell marks it a reflow page (WP-14.30's table; the 1380 px floor it
   once released is gone).

   WP-14.3 serves the route in parallel with this package. Where it does not answer with a
   terms list, every check below would be judging an app with no glossary to read, so the block
   is UNJUDGED by name -- the walk's own third state -- and not a pass. */
{
  const gl = await fetch(`${BASE}/api/glossary`)
    .then((r) => (r.ok ? r.json() : null)).catch(() => null);
  if (!gl || !Array.isArray(gl.terms) || !gl.terms.length) {
    unjudged.push('definitions on screen — GET /api/glossary did not answer with a terms list, so '
      + 'the Glossary, its page head and the Term popover have nothing to be judged against');
  } else {
    await visit('#/glossary');
    await page.waitForSelector('[data-glossary-index], [data-glossary-failed]', { timeout: 30000 })
      .catch(() => {});
    const idx = await page.evaluate(() => ({
      families: [...document.querySelectorAll('[data-glossary-index] [data-family]')]
        .map((s) => s.getAttribute('data-family')),
      terms: document.querySelectorAll('[data-glossary-index] [data-glossary-term]').length,
      heads: [...document.querySelectorAll('[data-page-head]')].map((h) => h.getAttribute('data-page-head')),
      failed: !!document.querySelector('[data-glossary-failed]'),
      reflow: !!document.getElementById('root')?.hasAttribute('data-reflow'),
      noEntry: /no entry:/.test(document.querySelector('main')?.textContent || ''),
    }));
    const nonEmpty = Object.entries(gl.by_family || {})
      .filter(([, ids]) => Array.isArray(ids) && ids.length).map(([f]) => f);
    check('the Glossary read the glossary rather than reporting it unreadable', !idx.failed);
    // the denominator first: a selector matching nothing would make every comparison below vacuous
    check(`the Glossary draws families to judge (${idx.families.length})`, idx.families.length > 0);
    check(`and they are the payload's non-empty families, in its order (${idx.families.length} of ${nonEmpty.length})`,
      JSON.stringify(idx.families) === JSON.stringify(nonEmpty));
    check(`and it lists every word the server serves (${idx.terms} of ${gl.count})`, idx.terms === gl.count);
    check(`exactly one page head, and it is the Glossary's own record (${JSON.stringify(idx.heads)})`,
      idx.heads.length === 1 && idx.heads[0] === 'surface-glossary');
    check('the shell marks the Glossary a reflow page while it is shown', idx.reflow);
    check('no word on the index reads "no entry"', !idx.noEntry);

    // The page head's "Try" link, where the record's own `surface.try` is a `term:` cite: the
    // search index names no term, so the link is worded by the glossary record it points at,
    // never printed as the raw cite. Read hidden or not -- the words are the claim, not the fold.
    const head = gl.terms.find((t) => t.id === 'surface-glossary');
    const tryCite = head && head.surface && typeof head.surface.try === 'string' ? head.surface.try : null;
    if (!tryCite || !tryCite.startsWith('term:')) {
      unjudged.push(`the page head's Try link -- surface-glossary's try is ${JSON.stringify(tryCite)}, `
        + 'not a term: cite, so the wording rule has no subject here');
    } else {
      const target = gl.terms.find((t) => t.id === tryCite.slice('term:'.length));
      const tryText = await page.evaluate(() =>
        document.querySelector('[data-page-head] .tdl-page-head-try .tdl-record-name')?.textContent || '');
      check(`the page head's Try link is worded by its record, not printed as ${tryCite} (${JSON.stringify(tryText)})`,
        !!target && tryText.trim() === String(target.term).trim());
    }

    // The focus ring: the index's filter field, focused, draws the global ring rather than none.
    const ring = await page.evaluate(() => {
      const i = document.querySelector('[data-glossary-index] input');
      if (!i) return null;
      i.focus();
      const cs = getComputedStyle(i);
      return { style: cs.outlineStyle, width: cs.outlineWidth };
    });
    check(`a focused text field draws a focus ring (${ring && `${ring.style} ${ring.width}`})`,
      !!ring && ring.style !== 'none' && parseFloat(ring.width) >= 2);

    // A term page, for a record naming a confusable, so the page carries a Term to open.
    const rec = gl.terms.find((t) => Array.isArray(t.confusable_with) && t.confusable_with.length);
    if (!rec) {
      unjudged.push('the Term popover — no glossary record names a confusable, so no term page '
        + 'carries a Term to open');
    } else {
      await visit(formatHash('glossary', { term: rec.id }));
      await page.waitForSelector('[data-glossary-page] [data-definition]', { timeout: 15000 })
        .catch(() => {});
      const shown = await page.evaluate(() =>
        document.querySelector('[data-glossary-page] [data-definition]')?.textContent || '');
      check(`the term page shows the record's own definition (${rec.id})`,
        shown.trim() === String(rec.definition).trim());
      const terms = page.locator('[data-glossary-page] button.tdl-term[data-term]');
      const nTerms = await terms.count();
      check(`the term page carries a Term to open (${nTerms})`, nTerms > 0);
      if (nTerms) {
        const term = terms.first();
        const tid = await term.getAttribute('data-term');
        await term.focus();
        await page.keyboard.press('Enter');
        await page.waitForSelector('[role="dialog"][data-term-popover]', { timeout: 5000 }).catch(() => {});
        await page.waitForTimeout(150);
        const pop = await page.evaluate(() => {
          const d = document.querySelector('[role="dialog"][data-term-popover]');
          if (!d) return null;
          const b = document.querySelector('button.tdl-term[aria-expanded="true"]');
          const lab = d.getAttribute('aria-labelledby');
          const r = d.getBoundingClientRect();
          return {
            modal: d.getAttribute('aria-modal'),
            labelled: !!(lab && document.getElementById(lab)?.textContent.trim()),
            controls: !!b && b.getAttribute('aria-controls') === d.id,
            more: d.querySelector('.tdl-term-pop-more')?.getAttribute('href') || null,
            focusInside: d.contains(document.activeElement),
            inView: r.width > 0 && r.left >= 0 && r.top >= 0 && r.right <= innerWidth && r.bottom <= innerHeight,
            def: d.querySelector('.tdl-term-pop-def')?.textContent || '',
          };
        });
        check('Enter on a Term opens its definition as a dialog', pop !== null);
        if (pop) {
          check('the dialog is non-modal: it carries no aria-modal', pop.modal === null);
          check('and is labelled by its word', pop.labelled);
          check('the word says it is expanded and names the dialog it controls', pop.controls);
          check(`"more" is the record's citation (${pop.more})`, pop.more === `#/cite/term:${tid}`);
          check('a keyboard reader is taken into the definition', pop.focusInside);
          check('the definition stands inside the window', pop.inView);
          const want = gl.terms.find((t) => t.id === tid)?.definition || '';
          check('and it says the record’s own definition', !!want && pop.def.trim() === want.trim());
        }
        await page.keyboard.press('Escape');
        await page.waitForTimeout(200);
        const after = await page.evaluate(() => ({
          open: !!document.querySelector('[role="dialog"][data-term-popover]'),
          back: !!document.activeElement?.matches?.('button.tdl-term')
            && document.activeElement.getAttribute('aria-expanded') === 'false',
        }));
        check('Escape closes the definition', !after.open);
        check('and gives focus back to the word', after.back);

        await page.mouse.move(0, 0);
        await term.hover();
        await page.waitForTimeout(800);
        check('a mouse resting on the word opens it after the delay',
          (await page.locator('[role="dialog"][data-term-popover]').count()) === 1);
        await visit('#/glossary');
        await page.waitForTimeout(300);
        check('a change of place closes every definition',
          (await page.locator('[role="dialog"][data-term-popover]').count()) === 0);
      }
    }

    // The reflow: at a laptop's width the Glossary still fits the window.
    const vp = page.viewportSize();
    await page.setViewportSize({ width: 1280, height: vp.height });
    await page.waitForTimeout(400);
    const sideways = await page.evaluate(() =>
      document.scrollingElement.scrollWidth - document.scrollingElement.clientWidth);
    check(`the Glossary reflows at 1280 px with no sideways scroll (${sideways} px over)`, sideways <= 1);
    await page.setViewportSize(vp);
    await shot('glossary', [SHOT_WIDTH, 1280]);
  }
}

/* ------------------------------------------------------------ WP-14.10: THE HOUSE JOURNEY

   One bar, mounted by App above <main> on the six house surfaces -- the five steps and the
   tracing surface that joins them at the plan -- and on no other. Where it is shown is read off
   the router's own table of surfaces, so a surface added later is judged without this list
   growing; which six are the house is the bar's rule and is stated here once, for the check.
   Full screen is not driven: only the family tree offers it and the bar is not there anyway, so a
   walk check would pass over an absence it did not cause. `journey/bar.js`'s `showJourneyBar`
   is driven over every surface with full screen on in `src/journeyBar.test.mjs`. */
async function journeyRead() {
  // A FUNCTION DECLARATION, so the two refusal blocks above can call it: it is hoisted to the
  // top of the module, where a const or a block-scoped declaration here would not be.
  return page.evaluate(() => {
    const bar = document.querySelector('nav[aria-label="house journey"]');
    if (!bar) return null;
    const steps = {};
    for (const el of bar.querySelectorAll('[data-step]')) {
      const id = el.getAttribute('data-step');
      const w = bar.querySelector(`[data-step-words="${id}"]`);
      steps[id] = { tag: el.tagName.toLowerCase(), blocked: el.getAttribute('data-blocked'),
        current: el.getAttribute('aria-current'), href: el.getAttribute('href'),
        words: w ? w.textContent.replace(/\s+/g, ' ').trim() : null };
    }
    const next = bar.querySelector('[data-next]');
    return {
      inMain: !!bar.closest('main'),
      steps,
      next: next ? { tag: next.tagName.toLowerCase(), id: next.getAttribute('data-next'),
        href: next.getAttribute('href'), text: next.textContent.replace(/\s+/g, ' ').trim() } : null,
      origin: bar.querySelector('[data-journey-origin]')?.getAttribute('data-journey-origin') || null,
    };
  });
}
{
  const HOUSE = { brief: 'brief', candidates: 'candidates', workbench: 'plan', drawings: 'drawings',
    export: 'export', transcription: 'transcription' };
  const surfaces = Object.keys(SURFACE_PATHS);
  // the denominator first: the router must still know every house surface this names
  const unknown = Object.keys(HOUSE).filter((s) => !surfaces.includes(s));
  check(`the router knows every house surface the bar is for (${unknown.join(', ') || 'all six'})`, !unknown.length);
  const shownOn = [];
  const wrong = [];
  for (const s of surfaces) {
    await visit(formatHash(s, {}, {}));
    await page.waitForTimeout(250);
    const jb = await journeyRead();
    if (jb) shownOn.push(s);
    /* Phase 17: the house is the sidebar's block on EVERY page (compact on a library page), and a
       step is marked current only where its own surface is the page. */
    const cur = jb ? Object.entries(jb.steps).filter(([, v]) => v.current === 'step').map(([k]) => k) : null;
    if (!jb) wrong.push(`${s}: no journey`);
    else if (jb.inMain) wrong.push(`${s}: the journey is inside <main>`);
    else if (HOUSE[s] && (cur.length !== 1 || cur[0] !== HOUSE[s])) wrong.push(`${s}: marks ${JSON.stringify(cur)} current`);
    else if (!HOUSE[s] && cur.length) wrong.push(`${s}: marks ${JSON.stringify(cur)} current where no house step is the page`);
  }
  check(`the journey is in the sidebar on every page, current only on the house's own (shown on ${shownOn.length} of ${surfaces.length})`
    + (wrong.length ? ' -- ' + wrong.join('; ') : ''), wrong.length === 0 && shownOn.length === surfaces.length);

  /* Next is a link exactly where the step in view can proceed. Read on the steps a fresh reader
     meets: whatever the bench holds by now, the export step is last and offers no Next, and a
     step that is blocked is never the target of a link. */
  await visit('#/export');
  await page.waitForTimeout(250);
  const last = await journeyRead();
  check('the last step offers no Next', !!last && !last.next);
  for (const s of ['brief', 'candidates', 'workbench', 'drawings']) {
    await visit(formatHash(s, {}, {}));
    await page.waitForTimeout(250);
    const jb = await journeyRead();
    const n = jb && jb.next;
    const target = n && jb.steps[n.id];
    const why = [];
    if (!n) why.push('no Next at all');
    else if (n.tag === 'a' && (!target || target.tag !== 'a')) why.push(`a link on to ${n.id}, which is ${target ? target.blocked : 'absent'}`);
    else if (n.tag === 'a' && parseHash(n.href).surface !== parseHash(target.href).surface) why.push(`it links to ${n.href}, not the ${n.id} step`);
    else if (n.tag !== 'a' && !n.text) why.push('a blocked Next that does not say why');
    check(`Next on ${s} is a link only where the step can proceed (${n ? `${n.tag} "${n.text}"` : 'none'})`
      + (why.length ? ' -- ' + why.join('; ') : ''), why.length === 0);
  }
  await visit('#/workbench');
  await page.waitForTimeout(250);
  await shot('journey', [SHOT_WIDTH, 1440, 1280]);
}

/* ── WP-14.11: A LICENCE SHOWS THE SERVER'S VERDICT, NEVER COLLAPSED ────────────────────────────
   A style's exception is a licence, and whether the style EARNS it is `core.grant_exception`'s
   verdict, served as `for_this_style.exception.granted`: granted, refused or unjudged. The card
   printed the licence's own words under an "exception for" heading whatever the verdict, so a
   refused licence and one nobody could judge both read as earned. One fault and style per verdict
   is FOUND through `/api/faults?style=` (whose cards name the verdict), never named here; the card
   must print that verdict's glossary word, after the two answers and before the symptom. A verdict
   the corpus offers no instance of is COULD NOT EVALUATE, not a pass.

   AND THE CARD MUST BE THE FAULT THE ADDRESS NAMES. This block's first run went red on the refused
   case with no licence on the card at all -- and the card was not the fault asked for: moving to a
   new fault AND a new style in one navigation sent two requests (the old fault under the new style,
   then the new fault), and whichever resolved last was drawn. Every check here reads the card's own
   `data-fault` first, and the last check forces the stale answer to land last, so the guard does
   not depend on the machine's timing to bite. */
{
  const phyl = await (await fetch(BASE + '/api/phylogeny')).json();
  const CARD_KEY = { granted: 'EXCEPTION_FOR_THIS_STYLE', refused: 'EXCEPTION_NOT_EARNED_BY_THIS_STYLE',
    unjudged: 'EXCEPTION_WHOSE_CONDITION_COULD_NOT_BE_JUDGED' };
  const TERM = { granted: 'exception-granted', refused: 'exception-refused', unjudged: 'judgment-unjudged' };
  const found = {};
  for (const id of phyl.taxa.map((t) => t.id).sort()) {
    if (Object.keys(found).length === 3) break;
    const r = await (await fetch(`${BASE}/api/faults?style=${encodeURIComponent(id)}&limit=300`)).json();
    for (const [v, k] of Object.entries(CARD_KEY)) {
      const c = !found[v] && (r.faults || []).find((f) => f[k]);
      if (c) found[v] = { fault: c.id, style: id };
    }
  }
  let last = null;
  for (const v of ['granted', 'refused', 'unjudged']) {
    if (!found[v]) {
      unjudged.push(`a licence ${v} is shown as ${v} — no fault in the corpus carries a ${v} licence for any style`);
      continue;
    }
    const { fault: fid, style: sid } = found[v];
    const served = await (await fetch(`${BASE}/api/faults/${fid}?style=${encodeURIComponent(sid)}`)).json();
    const verdict = served && served.for_this_style && served.for_this_style.exception
      ? served.for_this_style.exception.granted : null;
    await visit(`#/faults/${fid}?style=${sid}`);
    last = { fault: fid, style: sid };
    await page.waitForSelector(
      `main article[data-fault="${fid}"] [data-fault-section="licence"] [data-licence-verdict] button.tdl-term`,
      { timeout: 20000 }).catch(() => {});
    const onCard = await page.$eval('main article[data-fault]', (el) => el.getAttribute('data-fault'))
      .catch(() => null);
    const shown = await page.$$eval('main [data-fault-section="licence"] [data-licence-verdict] [data-term]',
      (els) => els.map((el) => el.getAttribute('data-term')));
    const order = await page.$$eval('main article[data-fault] [data-fault-section]',
      (els) => els.map((el) => el.getAttribute('data-fault-section')));
    check(`${v === 'unjudged' ? 'an' : 'a'} ${v} licence (${fid} for ${sid}): the card is that fault (${onCard}) and prints the server's `
      + `verdict, ${verdict} (${shown.join(',')})`,
      onCard === fid && verdict === v && shown.length === 1 && shown[0] === TERM[verdict]);
    check(`and the licence follows the two answers and leads the rule (${order.slice(0, 4).join(' · ')})`,
      order[0] === 'correct_practice' && order[1] === 'detection' && order[2] === 'licence'
        && order.indexOf('licence') < order.indexOf('symptom'));
    await page.evaluate(() => {
      const el = document.querySelector('main [data-fault-section="licence"]');
      if (el) el.scrollIntoView({ block: 'center' });
    });
    await page.waitForTimeout(300);
    await shot('fault-licence-' + v);
  }

  /* The superseded answer, forced. Delay every response about the fault on screen, then move to
     another fault under another style: the request the surface sends for the OLD fault under the
     NEW style now lands last, and the card must still be the fault the address names. */
  const to = ['granted', 'refused', 'unjudged'].map((v) => found[v])
    .find((f) => f && last && f.fault !== last.fault && f.style !== last.style);
  if (!to) {
    unjudged.push('a superseded fault request does not replace the card — the corpus offered no '
      + 'second fault under a second style to move to');
  } else {
    const stale = last.fault;
    const slow = (url) => url.pathname === '/api/faults/' + stale;
    let delayed = 0;
    await page.route(slow, async (route) => {
      delayed += 1;
      await new Promise((r) => setTimeout(r, 900));
      await route.continue().catch(() => {});
    });
    await visit(`#/faults/${to.fault}?style=${to.style}`);
    await page.waitForTimeout(2500);
    const onCard = await page.$eval('main article[data-fault]', (el) => el.getAttribute('data-fault'))
      .catch(() => null);
    await page.unroute(slow);
    if (!delayed) {
      unjudged.push(`a superseded fault request does not replace the card — moving from ${stale} to `
        + `${to.fault} sent no request for ${stale}, so there was no stale answer to hold back`);
    } else {
      check(`a superseded fault request does not replace the card: the address names ${to.fault}, `
        + `the late answer was ${stale}, the card is ${onCard}`, onCard === to.fault);
    }
  }
}

/* ------------------------------------------------------------------ WP-14.13: THE SHELL

   Every page says where it is, what it is and what comes next. What is asserted here is read
   off the server — the glossary, the dossier, the search index, /api/overview — never a figure
   or a label written into this file, and every negative assertion first proves that the thing
   it looks for can be found. Each block that needs an empty browser opens its own context, so
   nothing the walk above stored in localStorage decides what these see. */
{
  const glossaryOk = Boolean(LOOKUP);
  if (!glossaryOk) {
    unjudged.push('the shell\'s crumbs, titles and names -- GET /api/glossary did not answer with a terms '
      + 'list, so there is no record to hold a crumb or a title against');
  }

  // (1) THE TRAIL. Styles, then the member_of chain root first, then the style, the section and
  // the slot; every name the server's, the last crumb the page and no link.
  /* `load` AND THE CRUMBS, NOT `networkidle` (19 Nov 2026). This page is the walk's long-lived one,
     and the journey block above visited #/drawings, whose sheet is a placement at the batch budget
     (40 s) still in flight when this navigation starts. Measured on the Tidewater record after
     37b9886: 41.4 s, where it had been 17.4 s, because its polish now runs to its budget. So
     `networkidle` raced another surface's solve and died at 30 s with 601 checks green, on a page
     that needs only its own crumbs. Waited for by their own selector. */
  await page.goto(BASE + '/#/style/tidewater-georgian/kit/cornice', { waitUntil: 'load' });
  await page.waitForLoadState('networkidle', { timeout: 150000 }).catch(() => {});
  await page.waitForSelector('nav[aria-label="crumbs"] li', { timeout: 60000 }).catch(() => {});
  await page.waitForTimeout(1200);
  const dossier = await (await fetch(BASE + '/api/styles/tidewater-georgian/dossier')).json().catch(() => null);
  const crumbs = page.locator('nav[aria-label="crumbs"] li');
  const got = (await crumbs.evaluateAll((lis) => lis.map((li) => {
    const t = li.querySelector('a, [aria-current], span:not([aria-hidden])');
    return { text: (t ? t.textContent : '').trim(), href: li.querySelector('a')?.getAttribute('href') || null,
      current: li.querySelector('[aria-current="page"]') ? true : false };
  })));
  if (glossaryOk && dossier && Array.isArray(dossier.chain)) {
    const want = [TERM('nav-group-styles'), ...dossier.chain.map((c) => c.name), dossier.name,
      TERM('section-kit'), NAME_OF('slot:cornice')];
    check(`the crumbs follow the filing, not the lineage (${got.map((g) => g.text).join(' › ')})`,
      JSON.stringify(got.map((g) => g.text)) === JSON.stringify(want));
    check('each ancestor crumb links its own dossier',
      dossier.chain.every((c, i) => got[1 + i] && got[1 + i].href === formatHash('style', { style: c.id }, {})));
    check('the last crumb is the page, and not a link',
      got.length > 0 && got[got.length - 1].current && got[got.length - 1].href === null
      && got.filter((g) => g.current).length === 1);
  } else {
    unjudged.push('the crumb trail -- /api/styles/tidewater-georgian/dossier answered no chain to hold it to');
  }
  const crumbText = await page.locator('nav[aria-label="crumbs"]').innerText().catch(() => '');
  check('no work-package or question ids in the crumbs', crumbText.length > 0
    && !/\bWP-\d|\bOQ\s?\d|\boq\//.test(crumbText));
  check('the front door has no trail', await (async () => {
    await visit('#/');
    await page.waitForTimeout(300);
    return (await page.locator('nav[aria-label="crumbs"]').count()) === 0;
  })());

  // (2) THE PAGE HEAD: one per page, and the record the site map names for the place.
  for (const [hash, want] of [['#/faults', 'surface-faults'], ['#/proportions', 'surface-proportions'],
    ['#/style/tidewater-georgian/lineage', 'section-lineage'], ['#/workbench', 'surface-workbench']]) {
    await visit(hash);
    await page.waitForTimeout(300);
    const heads = await page.locator('[data-page-head]').evaluateAll((hs) => hs.map((h) => h.getAttribute('data-page-head')));
    check(`${hash} is headed by its own record, once (${JSON.stringify(heads)})`,
      heads.length === 1 && heads[0] === want);
  }

  // (3) THE TAB TITLE: the page first, the product last, and no two places alike.
  if (glossaryOk) {
    const titles = new Map();
    const places = ['#/', '#/style', '#/style/tidewater-georgian', '#/style/tidewater-georgian/kit/cornice',
      '#/style/craftsman', '#/phylogeny', '#/brief', '#/candidates', '#/workbench', '#/transcription',
      '#/drawings', '#/export', '#/proportions', '#/proportions/trim-classical', '#/faults', '#/glossary',
      '#/glossary/judgment-unjudged'];
    const clashes = [];
    for (const h of places) {
      await visit(h);
      await page.waitForFunction((about) => document.title && (location.hash === '#/' || location.hash === ''
        || document.title !== about), TERM('about-tdl'), { timeout: 5000 }).catch(() => {});
      await page.waitForTimeout(250);
      const t = await page.title();
      if (titles.has(t)) clashes.push(`${h} and ${titles.get(t)} both read "${t}"`);
      titles.set(t, h);
    }
    check(`no two places share a tab title (${titles.size} of ${places.length})` + (clashes.length ? ' -- ' + clashes.join('; ') : ''),
      clashes.length === 0 && titles.size === places.length);
    check('the front door\'s title is the product\'s name alone', titles.get(TERM('about-tdl')) === '#/');
    check('a page\'s title ends with the product\'s name',
      [...titles.keys()].every((t) => t.endsWith(TERM('about-tdl'))));
  }

  // (4) THE MASTHEAD: home, the bench as a place and three counts, the keys, and nothing inert.
  await visit('#/faults');
  await page.waitForTimeout(300);
  /* Phase 17: the wordmark, the bench and the keys moved from the masthead into the sidebar, and
     the masthead is the top bar (the trail, the address and the assistant's button). `header` is
     read where each of them now stands. */
  const header = page.locator('nav[aria-label="surfaces"]');
  const topbar = page.locator('header[data-topbar]');
  check('the wordmark is the way home', await header.locator('a[href="#/"]').count() === 1);
  // the masthead's own words, wherever they stand now: the top bar and the bench block. The rest
  // of the sidebar carries each link's glossary definition as described-by text, which innerText
  // reads, and a definition is the corpus's sentence and not the masthead's.
  const headText = (await topbar.innerText().catch(() => '')) + '\n'
    + (await header.locator('[data-bench]').first().innerText().catch(() => ''));
  check('the masthead no longer calls a page "the workbench"', !/\bthe workbench\b/i.test(headText));
  check('the inert Export and Settings icons are gone',
    await header.locator('[title="Export"], [title="Settings"], svg[aria-label="Export"], svg[aria-label="Settings"]').count() === 0);
  check('no work-package or question ids in the masthead', !/\bWP-\d|\bOQ\s?\d|\boq\//.test(headText));
  const stored = await page.evaluate(() => { try { return JSON.parse(localStorage.getItem('tdl-workbench-plan') || 'null'); } catch { return null; } });
  const benchPlan = stored && (stored.plan || stored.doc || stored);
  const benchLink = header.locator('[data-bench-link]');
  if (benchPlan && (benchPlan.name || benchPlan.id)) {
    const text = (await benchLink.first().textContent().catch(() => '')) || '';
    check(`the bench is a place: "On the bench: <its name>" links to it (${JSON.stringify(text.trim())})`,
      await benchLink.count() === 1 && (await benchLink.getAttribute('href')) === '#/workbench'
      && text.includes(benchPlan.name || benchPlan.id));
    const counted = await header.locator('[data-count]').count();
    const terms = await header.locator('[data-bench-counts] [data-term]').evaluateAll((ts) => ts.map((t) => t.getAttribute('data-term')));
    check(`fatal, serious and unjudged stay three, or the plan says it is not yet evaluated (${JSON.stringify(terms)})`,
      counted === 0
        ? /not yet evaluated/.test(await header.innerText())
        : JSON.stringify(terms) === JSON.stringify(['severity-fatal', 'severity-serious', 'judgment-unjudged']));
  } else {
    unjudged.push('the masthead\'s bench line -- no plan was on the bench to name');
  }
  const keys = header.getByRole('button', { name: /^Keys/ });
  check('a visible Keys button', await keys.count() === 1 && await keys.isVisible());
  await keys.click();
  const card = page.getByRole('dialog', { name: 'Keyboard shortcuts and addressing', exact: true });
  await card.waitFor({ state: 'visible', timeout: 3000 }).catch(() => {});
  check('and it opens the keys card', await card.count() === 1);
  await page.keyboard.press('Escape');
  await page.waitForTimeout(200);

  // (5) FULL SCREEN TAKES THE TRAIL AND THE HEAD WITH IT. Asserted present first, so the two
  // zeroes cannot both be the shell failing to draw them.
  // `load` and the head, for the reason given at the crumbs block above: the same long-lived page.
  await page.goto(BASE + '/#/phylogeny/tidewater-georgian?view=map', { waitUntil: 'load' });
  await page.waitForLoadState('networkidle', { timeout: 150000 }).catch(() => {});
  await page.waitForSelector('[data-page-head]', { timeout: 60000 }).catch(() => {});
  await page.waitForTimeout(1500);
  const trailAndHead = async () => [await page.locator('nav[aria-label="crumbs"]').count(),
    await page.locator('[data-page-head]').count()];
  const before = await trailAndHead();
  check(`the trail and the head are on this page to begin with (${before})`, before[0] === 1 && before[1] === 1);
  await page.getByRole('button', { name: /full screen/i }).first().click();
  await page.waitForTimeout(500);
  const inFull = await trailAndHead();
  check(`full screen hides the crumbs and the page head (${inFull})`, inFull[0] === 0 && inFull[1] === 0);
  await page.keyboard.press('Escape');
  await page.waitForTimeout(500);
  const after = await trailAndHead();
  check(`and leaving it brings both back (${after})`, after[0] === 1 && after[1] === 1);
}

/* (6) THE COLD LINK, ONCE PER BROWSER. A fresh browser opening a deep link is told what this is
   and where it has landed; dismissing it is remembered; a browser that has seen the front door
   is never told. Three contexts, each with empty storage. */
{
  const about = await (await fetch(BASE + '/api/glossary/about-tdl')).json().catch(() => null);
  const def = about && about.term ? about.term.definition : null;
  const ctx = await browser.newContext({ viewport: { width: 1680, height: 1000 } });
  const p = await ctx.newPage();
  await p.goto(BASE + '/#/faults', { waitUntil: 'networkidle' });
  await p.waitForTimeout(1000);
  const banner = p.locator('[data-cold-link]');
  const text = (await banner.first().textContent().catch(() => '')) || '';
  check('a cold deep link is told what this is', await banner.count() === 1 && Boolean(def) && text.includes(def));
  /* ONE TRAIL OF CRUMBS (ruled 26 Nov 2026, "reader first"). The banner carried a second trail
     under the top bar's own; where the reader has landed is said once now, by the crumbs directly
     above the banner, and the banner draws none. */
  check('and where it has landed is said by the top bar\'s crumbs, above it',
    /Faults/i.test(await p.locator('header[data-topbar] nav[aria-label="crumbs"]').first().textContent().catch(() => '')));
  check('once: the banner carries no second trail', await banner.locator('[data-cold-link-trail]').count() === 0);
  check('with the front door and the guided example as its two ways in',
    (await banner.locator('[data-cold-link-front]').getAttribute('href')) === '#/'
    && /^#\/style\//.test((await banner.locator('[data-cold-link-guided]').getAttribute('href')) || ''));
  await banner.locator('[data-cold-link-dismiss]').click();
  await p.waitForTimeout(300);
  check('dismissing it takes it away', await p.locator('[data-cold-link]').count() === 0);
  await p.reload({ waitUntil: 'networkidle' });
  await p.waitForTimeout(800);
  check('and it does not come back on a reload', await p.locator('[data-cold-link]').count() === 0);
  await ctx.close();

  const ctx2 = await browser.newContext({ viewport: { width: 1680, height: 1000 } });
  const p2 = await ctx2.newPage();
  await p2.goto(BASE + '/', { waitUntil: 'networkidle' });
  await p2.waitForTimeout(800);
  check('the front door itself shows no banner', await p2.locator('[data-cold-link]').count() === 0);
  await p2.goto(BASE + '/#/faults', { waitUntil: 'networkidle' });
  await p2.reload({ waitUntil: 'networkidle' });
  await p2.waitForTimeout(800);
  check('a browser that has seen the front door is not told again', await p2.locator('[data-cold-link]').count() === 0);
  await ctx2.close();
}

/* (7) THE NARROW FOLD (PRD §I.11). With nothing stored the assistant starts folded below
   NARROW_FOLD_PX and open above it; a stored choice wins; the spine carries its record's name. */
{
  const assistant = await (await fetch(BASE + '/api/glossary/assistant')).json().catch(() => null);
  const name = assistant && assistant.term ? assistant.term.term : null;
  const open = async (w, seed) => {
    const ctx = await browser.newContext({ viewport: { width: w, height: 800 } });
    if (seed) await ctx.addInitScript((v) => { localStorage.setItem('tdl-workbench-layout', v); }, JSON.stringify(seed));
    const p = await ctx.newPage();
    await p.goto(BASE + '/#/faults', { waitUntil: 'networkidle' });
    await p.waitForSelector('nav[aria-label="surfaces"]', { timeout: 15000 }).catch(() => {});
    await p.waitForTimeout(600);
    return { ctx, p, pane: await p.locator('aside[aria-label*="the rail"]').count(),
      stub: await p.getByRole('button', { name: /show the rail/i }).count() };
  };
  const a = await open(1280);
  check(`at 1280 px with nothing stored the assistant starts folded (${a.pane} pane, ${a.stub} spine)`, a.pane === 0 && a.stub === 1);
  const spine = ((await a.p.locator('button[aria-label="show the rail"] + span').first().textContent().catch(() => '')) || '').trim();
  check(`and its spine carries its name (${JSON.stringify(spine)})`, Boolean(name) && spine === name);
  const storedAfter = await a.p.evaluate(() => localStorage.getItem('tdl-workbench-layout'));
  check('and the fold was not written for the reader', storedAfter === null);
  await a.p.setViewportSize({ width: 1680, height: 800 });
  await a.p.waitForTimeout(400);
  check('widening the window does not unfold it', await a.p.locator('aside[aria-label*="the rail"]').count() === 0);
  await a.ctx.close();
  // Phase 17 (ruled 29 Oct 2026): it opens only when summoned, at every width
  const b = await open(1680);
  check('at 1680 px with nothing stored it is folded too, until it is asked for', b.pane === 0 && b.stub === 1);
  await b.p.locator('[data-ask]').first().click().catch(() => {});
  await b.p.waitForTimeout(400);
  check('the top bar\'s button opens it', await b.p.locator('aside[aria-label*="the rail"]').count() === 1);
  await b.p.setViewportSize({ width: 1280, height: 800 });
  await b.p.waitForTimeout(400);
  check('and narrowing the window does not fold it again', await b.p.locator('aside[aria-label*="the rail"]').count() === 1);
  await b.ctx.close();
  const c = await open(1280, { widths: {}, collapsed: { rail: false } });
  check('a stored open assistant stays open at 1280 px', c.pane === 1);
  await c.ctx.close();
  const d = await open(1680, { widths: {}, collapsed: { rail: true } });
  check('a stored folded assistant stays folded at 1680 px', d.pane === 0 && d.stub === 1);
  await d.ctx.close();
}

/* (8) A SERVER THAT DOES NOT ANSWER IS SAID, WITH A WAY TO TRY AGAIN — never a blank page. */
{
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 } });
  const p = await ctx.newPage();
  await p.route('**/api/health', (r) => r.abort());
  await p.goto(BASE + '/', { waitUntil: 'domcontentloaded' });
  const status = p.locator('[role="status"][data-boot-status]');
  await status.waitFor({ state: 'visible', timeout: 10000 }).catch(() => {});
  check('an unreachable server is said, not a blank page',
    await status.count() === 1 && /Cannot reach the server/.test(await status.innerText()));
  await p.unroute('**/api/health');
  await status.getByRole('button', { name: 'Retry' }).click();
  await p.waitForSelector('nav[aria-label="surfaces"]', { timeout: 15000 }).catch(() => {});
  check('and Retry brings the shell back', await p.locator('nav[aria-label="surfaces"]').count() === 1);
  await ctx.close();
}

/* (8b) A PAGE WHOSE CODE CANNOT BE FETCHED IS SAID, AND THE SHELL STAYS (the second audit of
   Phase 17). Compare is fetched only when first visited; a chunk that fails to arrive used to
   unmount the whole app, because nothing in the tree caught it. A fresh context, so no cached chunk
   answers for the one refused here. */
{
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 } });
  const p = await ctx.newPage();
  await p.route('**/assets/Compare-*.js', (r) => r.abort());
  await p.goto(BASE + '/#/compare/craftsman/greek-revival-american', { waitUntil: 'domcontentloaded' });
  const said = p.locator('[data-surface-failed]');
  await said.waitFor({ state: 'visible', timeout: 20000 }).catch(() => {});
  check('a page whose code could not be fetched says so', await said.count() === 1);
  check('and the shell around it stays standing', await p.locator('nav[aria-label="surfaces"]').count() === 1);
  await ctx.close();
}

/* THE GATE SAYS ONE SENTENCE AND ASKS FOR NOTHING ELSE (WP-14.14, PRD §C.3, §J).

   Signed out, exactly one corpus path answers: `GET /api/glossary/about-tdl`, whose definition
   the Gate shows under its heading. The server this walk is pointed at has no password, so no
   page on it is ever signed out and the Gate cannot be reached there; this block starts a SECOND
   server from the same checkout with a password set, opens a fresh context against it, and asks
   three things: the sentence shown is that record's definition (read from the record, never
   typed here); the page asked no corpus route but that one; and when that one read fails, the
   Gate says NOTHING in its place -- no error, no fallback sentence -- so what is left on the
   form is exactly the signed-out form less the one sentence.

   SIGNED OUT, NOTHING GATED IS ASKED AT ALL (WP-14.20). Until WP-14.20 `App.jsx` booted by
   asking `/api/overview` once to learn whether this browser already held a session, and signed
   out it answered 401 -- one gated request on every signed-out visit, which this block named and
   allowed. `/api/health` states `session` now (the gate's own answer), so the shell learns it
   from the one ungated route and the check below allows NO request that answers 401 and no
   `/api/overview` at all: restoring the probe turns it red. If the gated server cannot be
   started the block is UNJUDGED by name, never passed. */
{
  const GATE_PORT = Number(process.env.WALK_GATE_PORT || (Number(new URL(BASE).port || 80) + 1));
  const GATE = `http://127.0.0.1:${GATE_PORT}`;
  const ROOT = new URL('../../../', import.meta.url).pathname;
  const { spawn } = await import('node:child_process');
  const PASSWORD = `walk-gate-${process.pid}-${Date.now()}`;
  const srv = spawn('python3', ['-m', 'uvicorn', 'workbench.server.app:app', '--host', '127.0.0.1',
    '--port', String(GATE_PORT), '--log-level', 'error'], {
    cwd: ROOT, stdio: 'ignore',
    env: { ...process.env, WORKBENCH_PASSWORD: PASSWORD },
  });
  const stop = () => { try { srv.kill(); } catch { /* already gone */ } };
  process.on('exit', stop);
  let health = null;
  for (let i = 0; i < 80 && !health; i++) {
    health = await fetch(GATE + '/api/health').then((r) => (r.ok ? r.json() : null)).catch(() => null);
    if (!health) await new Promise((r) => setTimeout(r, 500));
  }
  const closed = health && health.auth && health.auth.required
    ? await fetch(GATE + '/api/overview').then((r) => r.status).catch(() => null) : null;
  const aboutOpen = await fetch(GATE + '/api/glossary/about-tdl')
    .then((r) => (r.ok ? r.json() : null)).then((b) => (b && b.term) || null).catch(() => null);
  if (!health || closed !== 401 || !aboutOpen) {
    unjudged.push('the Gate — a password-protected server could not be brought up beside this one '
      + `on port ${GATE_PORT} (health ${health ? 'answered' : 'did not answer'}, /api/overview `
      + `${closed === null ? 'unasked' : closed}, about-tdl ${aboutOpen ? 'answered' : 'did not answer'}), `
      + 'so there is no signed-out page to judge');
  } else {
    const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 } });
    const read = async (gp) => gp.evaluate(() => ({
      about: document.querySelector('[data-about-tdl]')?.textContent || null,
      lines: (document.querySelector('form')?.innerText || '').split('\n').map((s) => s.trim()).filter(Boolean),
    }));

    const gp = await ctx.newPage();
    const calls = [];
    gp.on('response', (r) => {
      const u = new URL(r.url());
      if (u.pathname.startsWith('/api/')) calls.push([u.pathname, r.status()]);
    });
    await gp.goto(GATE + '/', { waitUntil: 'networkidle' });
    await gp.waitForSelector('#wb-password', { timeout: 20000 }).catch(() => {});
    await gp.waitForSelector('[data-about-tdl]', { timeout: 10000 }).catch(() => {});
    await gp.waitForTimeout(500);
    const shown = await read(gp);
    check('signed out, the Gate shows about-tdl\'s definition, read from the one open glossary path',
      shown.about === aboutOpen.definition);
    const gated = calls.filter(([, s]) => s === 401);
    const others = calls.filter(([p]) => !['/api/health', '/api/login', '/api/glossary/about-tdl'].includes(p));
    check(`signed out, the page asked no corpus route but about-tdl (${calls.map(([p, s]) => `${p} ${s}`).join(', ')})`,
      others.length === 0 && calls.some(([p, s]) => p === '/api/glossary/about-tdl' && s === 200));
    // WP-14.20: ZERO gated requests signed out -- the boot learns the session from /api/health
    check(`signed out, /api/health said there is no session and the page made no gated request `
      + `(session ${JSON.stringify(health.session)}; ${gated.length} answered 401: `
      + `${gated.map(([p]) => p).join(', ') || 'none'})`,
      health.session === false && gated.length === 0 && calls.some(([p]) => p === '/api/health'));
    for (const w of [1280, 1440, 1680]) {
      await gp.setViewportSize({ width: w, height: { 1280: 800, 1440: 900, 1680: 1050 }[w] });
      await gp.waitForTimeout(250);
      await gp.screenshot({ path: SHOTS + `gate-${w}.png` });
    }

    // The read fails two ways -- no answer at all, and an error answer -- and neither may leave a
    // sentence behind: the form must read exactly as it does signed out, less the definition.
    const expected = shown.lines.filter((l) => l !== aboutOpen.definition.trim());
    for (const [how, handler] of [
      ['a failed request', (route) => route.abort()],
      ['a 500', (route) => route.fulfill({ status: 500, contentType: 'application/json', body: '{"detail":"x"}' })],
    ]) {
      const fp = await ctx.newPage();
      await fp.route('**/api/glossary/about-tdl', handler);
      await fp.goto(GATE + '/', { waitUntil: 'networkidle' });
      await fp.waitForSelector('#wb-password', { timeout: 20000 }).catch(() => {});
      await fp.waitForTimeout(700);
      const got = await read(fp);
      check(`when the about-tdl read fails (${how}) the Gate says nothing in its place`,
        // the premise: the signed-out form really carried the sentence, so removing it is a change
        expected.length === shown.lines.length - 1
        && got.about === null && got.lines.length > 0
        && JSON.stringify(got.lines) === JSON.stringify(expected));
      await fp.close();
    }

    /* AND SIGNING IN WORKS, AND THE WORDS ARRIVE (WP-14.15). Nothing else in this walk signs in:
       the server it is pointed at has no password. When WP-14.15 made the shell's glossary, name
       and style reads wait for the lock, the risk was a read that then never happened. So the
       sequence a password-protected deployment always runs is walked: sign in on the page that
       was signed out, with no reload. The shell must come up with its rail carrying its glossary
       words, and the glossary must have been asked and answered. The check does NOT show that
       the pre-fix code failed this. It passed it: readers mounting after the Gate opens call
       `load()`, and `fetchOnce` retries the failed read. What it catches is a sign-in that does
       not bring the shell up (driven: `Gate.jsx` not calling `onUnlocked` turns it red, with 0
       items and the glossary never asked). */
    const before = calls.length;
    await gp.fill('#wb-password', PASSWORD);
    await gp.press('#wb-password', 'Enter');
    await gp.waitForSelector('nav[aria-label="surfaces"] a[data-nav]', { timeout: 20000 }).catch(() => {});
    await gp.waitForFunction(() => {
      const as = [...document.querySelectorAll('nav[aria-label="surfaces"] a[data-nav]')];
      return as.length > 0 && !as.some((a) => a.querySelector('[data-missing]')
        || /^\u2026$/.test((a.innerText || '').split('\n')[0].trim()));
    }, null, { timeout: 15000 }).catch(() => {});
    const rail = await gp.evaluate(() => {
      const as = [...document.querySelectorAll('nav[aria-label="surfaces"] a[data-nav]')];
      return { n: as.length,
        unworded: as.filter((a) => a.querySelector('[data-missing]')
          || /^\u2026$/.test((a.innerText || '').split('\n')[0].trim())).map((a) => a.getAttribute('data-nav')) };
    });
    const after = calls.slice(before);
    // and the other half of `session`, read by the signed-in page itself, cookie and all
    const sessionIn = await gp.evaluate(() => fetch('/api/health', { cache: 'no-store' })
      .then((r) => r.json()).then((h) => h.session)).catch(() => null);
    check(`signed in, /api/health says this browser holds a session (session ${JSON.stringify(sessionIn)})`,
      sessionIn === true);
    check(`signed in on the page the Gate was, its rail carries its glossary words (${rail.n} items, `
      + `${rail.unworded.length ? 'unworded: ' + rail.unworded.join(', ') : 'none unworded'}; `
      + `/api/glossary ${after.filter(([p]) => p === '/api/glossary').map(([, st]) => st).join('/') || 'never asked'})`,
      rail.n > 0 && rail.unworded.length === 0
      && after.some(([p, st]) => p === '/api/glossary' && st === 200));
    await ctx.close();
  }
  stop();
}

/* THE ASSISTANT OFFERS THE PAGE'S OWN QUESTIONS, AND A CLICK FILLS AND NEVER SENDS (WP-14.22,
   PRD tranche 2 §C.8, §C.10). A page's starter questions are its `surface-*` glossary record's
   `ask`, shown verbatim as buttons in the assistant's pane; a click puts the question in the input
   and focuses it, and the reader sends it with Enter or not at all. So what is asserted is the
   record's own strings (read from the API, never typed here), that they follow the page, and that
   a click posts nothing to `/api/rail/messages` -- a starter that sent itself would bill a turn the
   reader never asked for. A fresh context, so no fold or width an earlier block left in this
   browser's storage decides whether the pane is open at all. */
{
  const askOf = async (id) => {
    const r = await (await fetch(BASE + '/api/glossary/' + id)).json().catch(() => null);
    return r && r.term && r.term.surface && Array.isArray(r.term.surface.ask) ? r.term.surface.ask : null;
  };
  const wantProportions = await askOf('surface-proportions');
  const wantFaults = await askOf('surface-faults');
  const ctx = await browser.newContext({ viewport: { width: 1680, height: 1000 } });
  const p = await ctx.newPage();
  let railPosts = 0;
  p.on('request', (r) => { if (r.url().includes('/api/rail/messages')) railPosts += 1; });
  const shownOn = async () => {
    const aside = p.locator('aside[aria-label*="the rail"]');
    // Phase 17: a fresh context starts with the pane folded, and the top bar's button opens it
    if (await aside.count() === 0) {
      await p.locator('[data-ask]').first().click().catch(() => {});
      await p.waitForSelector('aside[aria-label*="the rail"]', { timeout: 5000 }).catch(() => {});
    }
    await aside.locator('[data-rail-starter]').first().waitFor({ timeout: 15000 }).catch(() => {});
    return aside.locator('[data-rail-starter]')
      .evaluateAll((bs) => bs.map((b) => (b.textContent || '').trim()));
  };
  await p.goto(BASE + '/#/proportions', { waitUntil: 'networkidle' });
  const shown = await shownOn();
  check(`the assistant offers the page's own starter questions, verbatim (${shown.length} shown, `
    + `${wantProportions ? wantProportions.length : 'none'} in surface-proportions)`,
    Array.isArray(wantProportions) && wantProportions.length > 0
    && JSON.stringify(shown) === JSON.stringify(wantProportions));
  await p.locator('aside[aria-label*="the rail"]').screenshot({ path: SHOTS + 'assistant-starters.png' })
    .catch(() => {});
  const input = p.locator('aside[aria-label*="the rail"] input[aria-label="Ask the corpus"]');
  if (shown.length) await p.locator('aside[aria-label*="the rail"] [data-rail-starter]').last().click();
  await p.waitForTimeout(500);
  const value = await input.inputValue().catch(() => null);
  const focused = await input.evaluate((el) => document.activeElement === el).catch(() => false);
  check(`a starter question fills the input, focused, and sends nothing (${JSON.stringify(value)}; `
    + `${railPosts} request(s) to /api/rail/messages)`,
    shown.length > 0 && value === shown[shown.length - 1] && focused && railPosts === 0);
  await p.evaluate(() => { location.hash = '#/faults'; });
  await p.waitForFunction((first) => {
    const b = document.querySelector('aside[aria-label*="the rail"] [data-rail-starter]');
    return b && (b.textContent || '').trim() === first;
  }, wantFaults ? wantFaults[0] : '', { timeout: 15000 }).catch(() => {});
  const onFaults = await shownOn();
  check(`and the questions follow the page (${onFaults.length} on the Faults page, `
    + `${wantFaults ? wantFaults.length : 'none'} in surface-faults)`,
    Array.isArray(wantFaults) && wantFaults.length > 0
    && JSON.stringify(onFaults) === JSON.stringify(wantFaults));
  await ctx.close();
}

/* THE KEY TO THE MARKS (WP-14.29, ruled 25 Sep 2026; PRD tranche 2 §D).

   One meaning per mark, and one key that says each. The key is `components/MarkKey.jsx` on the
   Glossary's Marks family, reached from the `?` card. What is asserted is its PROPERTY, from the
   glossary the server serves and never from a list typed here: every record carrying a `mark` is
   a row, once; the row's specimen is drawn by that record's own duty token and actually paints
   something; and beside it stands the record's own word. The denominator first, so a selector
   matching nothing cannot pass by finding no row to fault. */
{
  const marked = LOOKUP ? (GLOSSARY_BODY.terms || []).filter((t) => typeof t.mark === 'string') : [];
  if (!LOOKUP) {
    unjudged.push('the key to the marks -- GET /api/glossary did not answer, so there is no mark to key');
  } else if (!marked.length) {
    unjudged.push('the key to the marks -- no glossary record carries a mark, so there is no key to draw');
  } else {
    const keyHref = formatHash('glossary', {}, { family: 'mark' });
    await visit(keyHref);
    await page.waitForSelector('[data-mark-key] [data-mark-row]', { timeout: 20000 }).catch(() => {});
    const rows = await page.evaluate(() => [...document.querySelectorAll('[data-mark-key] [data-mark-row]')]
      .map((row) => {
        const g = row.querySelector('[data-duty]');
        const cs = g ? getComputedStyle(g) : null;
        const box = g ? g.getBoundingClientRect() : null;
        // a mark paints SOMETHING: a hatch or a fill, a border, a rule, or -- for loading -- its word
        const painted = !!cs && (cs.backgroundImage !== 'none'
          || (cs.backgroundColor !== 'rgba(0, 0, 0, 0)' && cs.backgroundColor !== 'transparent')
          || parseFloat(cs.borderTopWidth) > 0 || parseFloat(cs.borderLeftWidth) > 0
          || (g.textContent || '').trim().length > 0);
        return { token: row.getAttribute('data-mark-row'), id: row.getAttribute('data-mark-term'),
          duty: g ? g.getAttribute('data-duty') : null, painted, w: box ? Math.round(box.width) : 0,
          word: (row.querySelector('[data-mark-word]')?.textContent || '').trim() };
      }));
    check(`the key to the marks draws a row for every marked record (${rows.length} of ${marked.length})`,
      rows.length === marked.length && new Set(rows.map((r) => r.id)).size === rows.length);
    const wrong = [];
    for (const rec of marked) {
      const r = rows.filter((x) => x.id === rec.id);
      if (r.length !== 1) { wrong.push(`${rec.id}: ${r.length} rows`); continue; }
      const [row] = r;
      if (row.token !== rec.mark || row.duty !== rec.mark) wrong.push(`${rec.id}: drawn by ${row.duty}, not ${rec.mark}`);
      if (!row.painted || row.w <= 0) wrong.push(`${rec.id}: its specimen paints nothing`);
      if (row.word !== String(rec.term).trim()) wrong.push(`${rec.id}: worded ${JSON.stringify(row.word)}`);
    }
    check(`each mark in the key is its own duty token, painted, beside its record's word${wrong.length ? ' -- ' + wrong.join('; ') : ''}`,
      rows.length > 0 && wrong.length === 0);
    await shot('mark-key', [1440]);

    // and the `?` card reaches it: a link worded by the key's own record, to the address the router writes
    await visit('#/faults');
    await page.keyboard.press('?');
    const keys = page.getByRole('dialog', { name: 'Keyboard shortcuts and addressing', exact: true });
    await keys.waitFor({ state: 'visible', timeout: 5000 }).catch(() => {});
    const link = keys.locator('[data-mark-key-link]');
    const linkHref = await link.getAttribute('href').catch(() => null);
    const linkWord = ((await link.textContent().catch(() => '')) || '').trim();
    check(`the ? card links the key to the marks, worded by its record (${JSON.stringify(linkWord)} -> ${linkHref})`,
      linkHref === keyHref && !!TERM('key-to-the-marks') && linkWord === TERM('key-to-the-marks'));
    if (linkHref) {
      await link.click().catch(() => {});
      await page.waitForSelector('[data-mark-key] [data-mark-row]', { timeout: 10000 }).catch(() => {});
      check('and following it lands on the key, with the card closed',
        page.url().endsWith(keyHref) && await page.locator('[data-mark-key] [data-mark-row]').count() > 0
        && !(await keys.isVisible().catch(() => false)));
    }
  }
}

/* A JUDGMENT MARK'S WORD REACHES ASSISTIVE TECH (WP-14.29). Passed and failed differ in colour,
   and the could-not-evaluate, yours-to-judge and not-applicable marks differ in form; none of that
   reaches a screen reader, so the glyph is `aria-hidden` and the state's own glossary word stands
   beside it -- visibly, or as visually hidden text where the row already names its state. Read
   through the ACCESSIBILITY TREE (`ariaSnapshot`), not the DOM, because hidden-from-sight and
   hidden-from-assistive-tech are different properties and only the second is the claim. Craftsman
   states a judgment constraint; that premise is asserted before any row is judged. */
{
  const word = TERM('judgment-yours-to-judge');
  await visit('#/style/craftsman/rules');
  await page.waitForSelector('[data-constraint]', { timeout: 20000 }).catch(() => {});
  const rows = page.locator('[data-constraint][data-constraint-state="judgment-yours-to-judge"]');
  const n = await rows.count();
  if (!word) {
    unjudged.push("a judgment mark's word reaches assistive tech -- the glossary has no judgment-yours-to-judge word to hold it to");
  } else {
    check(`the rules offer a judgment row to read (${n})`, n > 0);
    const marks = await rows.evaluateAll((rs) => rs.map((r) => {
      const m = r.querySelector('[data-judgment-mark]');
      const g = m && m.querySelector('[data-duty]');
      return { state: m ? m.getAttribute('data-judgment-mark') : null,
        glyphHidden: g ? g.getAttribute('aria-hidden') : null,
        duty: g ? g.getAttribute('data-duty') : null };
    }));
    check('each judgment row is drawn in the yours-to-judge mark, never the could-not-evaluate hatch',
      marks.length > 0 && marks.every((m) => m.state === 'yours-to-judge' && m.duty === '--mark-yours-to-judge'));
    check('and its glyph is decorative (aria-hidden)', marks.length > 0 && marks.every((m) => m.glyphHidden === 'true'));
    const tree = n ? await rows.first().locator('[data-judgment-mark]').ariaSnapshot().catch(() => '') : '';
    check(`and the state's word is in the accessibility tree (${JSON.stringify(tree.slice(0, 120))})`,
      tree.toLowerCase().includes(word.toLowerCase()));
  }
}

/* TWO STYLES AT ONE ADDRESS, AND THE KIT ROWS ARE THE API'S (WP-14.26, PRD tranche 2 §B.1,
   §C.7). `#/compare/<a>/<b>` draws four sections down the page -- identify, kit, proportions,
   plans -- and the kit section's rows are `/api/compare`'s, which the server suite holds equal to
   the difference of the two `/api/kit` payloads (`test_compare_route.py`). What the walk adds is
   the page: that the four sections are drawn in that order, that the rows DRAWN are the rows the
   API returned -- counted in the DOM and on the section's own attribute, and both held to the
   payload, because a count attribute alone would pass over a page that drew none -- that the
   address's section is the one scrolled to, and that the two ways in (the dossier head's
   "compare with…" picker and the family tree's shift-click) both land on the address rather than
   on a panel. The expected figures are read from the API, never typed here. */
{
  const A = 'craftsman', B = 'tidewater-georgian';
  const cmp = await fetch(`${BASE}/api/compare/${A}/${B}`).then((r) => (r.ok ? r.json() : null)).catch(() => null);
  const apiRows = cmp && cmp.kit && Array.isArray(cmp.kit.rows) ? cmp.kit.rows.length : null;
  await visit(`#/compare/${A}/${B}`);
  await page.waitForSelector('[data-compare-section="plans"]', { timeout: 30000 }).catch(() => {});
  const order = await page.locator('[data-compare-section]')
    .evaluateAll((els) => els.map((e) => e.getAttribute('data-compare-section')));
  check(`the compare page draws its four sections in order (${order.join(', ') || 'none'})`,
    JSON.stringify(order) === JSON.stringify(['identify', 'kit', 'proportions', 'plans']));
  const drawn = await page.locator('[data-kit-row]').count();
  const attr = await page.locator('[data-compare-section="kit"]').getAttribute('data-kit-rows').catch(() => null);
  check(`the compare page draws the API's kit rows (${drawn} drawn, attribute ${attr}, API ${apiRows})`,
    apiRows != null && apiRows > 0 && drawn === apiRows && Number(attr) === apiRows);
  const answer = cmp
    ? cmp.kit.rows.filter((r) => !(r.differs_on.length === 1 && r.differs_on[0] === 'source')).length
    : null;
  const drawnAnswer = await page.locator('[data-kit-answer] [data-kit-row]').count();
  check(`and splits them where the payload says the answer differs (${drawnAnswer} drawn, ${answer} in the payload)`,
    answer != null && drawnAnswer === answer);
  await visit(`#/compare/${A}/${B}/kit`);
  await page.waitForTimeout(600);
  const offset = await page.evaluate(() => {
    const box = document.querySelector('[data-compare-scroller]');
    const el = document.querySelector('[data-compare-section="kit"]');
    if (!box || !el) return null;
    return Math.round(el.getBoundingClientRect().top - box.getBoundingClientRect().top);
  });
  check(`the address's section is the one scrolled to (kit section ${offset} px below the top of the page's scroller)`,
    offset != null && Math.abs(offset) < 60);
  await shot('compare-kit', [1440]);

  await visit(`#/style/${A}`);
  const picker = page.locator(`[data-compare-with="${A}"] input[role="combobox"]`);
  await picker.waitFor({ timeout: 15000 }).catch(() => {});
  await picker.click().catch(() => {});
  await picker.fill('Tidewater Georgian').catch(() => {});
  await page.waitForTimeout(300);
  await picker.press('Enter').catch(() => {});
  await page.waitForFunction(() => location.hash.startsWith('#/compare/'), null, { timeout: 10000 }).catch(() => {});
  const fromDossier = await page.evaluate(() => location.hash);
  check(`the dossier's "compare with…" goes to the address (${fromDossier})`,
    fromDossier === `#/compare/${A}/${B}`);

  await visit(`#/phylogeny/${A}`);
  const row = page.getByRole('button', { name: 'Tidewater Georgian', exact: true }).first();
  await row.waitFor({ timeout: 15000 }).catch(() => {});
  await row.click({ modifiers: ['Shift'] }).catch(() => {});
  await page.waitForFunction(() => location.hash.startsWith('#/compare/'), null, { timeout: 10000 }).catch(() => {});
  const fromTree = await page.evaluate(() => location.hash);
  check(`the family tree's shift-click goes to the address rather than a panel (${fromTree})`,
    fromTree === `#/compare/${A}/${B}`);
}

/* THE READING SURFACES REFLOW AT 1280 × 800, AND THE THREE THAT DRAW KEEP A FLOOR ON `<main>`
   (WP-14.30, tranche 2 PRD §E, ruled 25 Sep 2026).

   `#root` carried `min-width:1380px` until this package, so on a 1280 px laptop every page but two
   scrolled sideways by exactly 100 px, the masthead was drawn 1380 px wide and its Keys button
   stood at x = 1364, off the right edge. `state/layout.js`'s table now says which pages reflow and
   which keep a floor, and this block holds every surface the router writes to that table.

   THE DOCUMENT'S OWN SCROLL IS HALF A GUARD, AND THE BLIND HALF IS THE ONE THAT MATTERS. The
   shell's outer frame is `overflow: hidden`, so with the floor off `#root` the document can read
   0 px over while a page's content is CLIPPED inside `<main>` or scrolls sideways in a pane of
   its own. So a reflow page is judged three ways: the document, `<main>` itself, and every
   element inside `<main>` that scrolls or clips sideways. Two things are set aside and counted:
   a visually hidden text span one pixel wide, which is how a word reaches a screen reader, and a
   cell cut on purpose with `text-overflow: ellipsis`, which truncates and does not scroll.

   THE LAYOUT IS THE LAPTOP THE PRD MEASURES, AND IT IS A FRESH CONTEXT. The reader's records are
   carried across (the compose job, what they have seen), their pane layout is not. With nothing
   stored, the assistant starts folded below NARROW_FOLD_PX (PRD §I.11), so that is the reflow
   case. The same pages are then read with the assistant OPEN at its shipped width, where
   `<main>` is 700 px. There a floored page must keep its floor and scroll inside `<main>`, and the
   masthead must still be the window's width on every page. A reflow page's figures in that
   layout are PRINTED and not judged, because §E rules the laptop default and not every pane
   layout; the report carries them.

   THE PLAN ON THE BENCH IS NOT CARRIED, AND THAT IS THE RATE LIMITER. The bench evaluates its plan
   on load and the Drawing Set asks for a scene, both metered at 60 an hour per identity, which CI
   runs this walk under. A floored page's floor is a rule on `<main>` and holds whatever `<main>`
   holds, so the three floored pages are read in their own empty states. Every metered POST these
   contexts make is counted and the count must be zero. */
{
  const W = 1280, H = 800;
  const LAYOUT_KEY = 'tdl-workbench-layout';
  const carried = await page.evaluate((layoutKey) => {
    const o = {};
    for (let i = 0; i < localStorage.length; i += 1) {
      const k = localStorage.key(i);
      if (k !== layoutKey && k !== 'tdl-workbench-plan') o[k] = localStorage.getItem(k);
    }
    return o;
  }, LAYOUT_KEY);

  /* Where to look, from data rather than from a list typed here: every surface's bare address;
     the record its own glossary record offers as `try`, landing on whatever surface that cite
     routes to; every dossier section of the style the Styles surface offers, with a slot open in
     its kit; and a taxon picked on the family tree, and the map reading. */
  const termsBody = GLOSSARY_BODY && Array.isArray(GLOSSARY_BODY.terms) ? GLOSSARY_BODY.terms : [];
  const tryOf = (s) => (termsBody.find((t) => t.id === `surface-${s}`) || {}).surface?.try || null;
  const idOf = (cite, kind) => (typeof cite === 'string' && cite.startsWith(kind + ':') ? cite.slice(kind.length + 1) : null);
  const addresses = new Set();
  for (const s of Object.keys(SURFACE_WIDTH)) {
    if (!SURFACE_PATHS[s]) continue;               // `compare` before WP-14.26 routes it (PRD §E)
    addresses.add(formatHash(s, {}, {}));
    const r = tryOf(s) ? routeCite(tryOf(s)) : null;
    if (r && SURFACE_PATHS[r.surface]) addresses.add(formatHash(r.surface, r.selection || {}, r.params || {}));
  }
  const dossierStyle = idOf(tryOf('style'), 'style');
  const openSlot = idOf(tryOf('elements'), 'slot');
  if (dossierStyle) {
    for (const section of DOSSIER_SECTIONS) {
      if (section !== 'identify') addresses.add(formatHash('style', { style: dossierStyle, section }, {}));
    }
    if (openSlot) addresses.add(formatHash('style', { style: dossierStyle, section: 'kit', slot: openSlot }, {}));
  }
  const taxon = idOf(tryOf('phylogeny'), 'style');
  if (taxon) addresses.add(formatHash('phylogeny', { style: taxon }, {}));
  addresses.add(formatHash('phylogeny', {}, { view: 'map' }));
  if (SURFACE_PATHS.compare && dossierStyle) {
    // WP-14.26's page, the moment its route lands: two styles side by side, PRD §B.1's address
    const other = idOf(tryOf('overview'), 'style');
    if (other && other !== dossierStyle) addresses.add(formatHash('compare', { style: dossierStyle, compare: other }, {}));
  }
  const places = [...addresses].map((hash) => ({ hash, surface: parseHash(hash).surface }));
  // the premise: every surface the router writes and the table names is read at least once
  const reached = new Set(places.map((p) => p.surface));
  const unreached = Object.keys(SURFACE_WIDTH).filter((s) => SURFACE_PATHS[s] && !reached.has(s));
  check(`the width block reads every surface the router writes (${reached.size} surfaces over ${places.length} addresses`
    + (unreached.length ? `; none for ${unreached.join(', ')}` : '') + ')', places.length > 0 && unreached.length === 0);

  const METERED = /\/api\/(plan\/(evaluate|critique|revise)|compose|drawings\/|scene|export\/|ingest\/)/;
  let metered = 0;
  const readAll = async (seedLayout) => {
    const ctx = await browser.newContext({ viewport: { width: W, height: H } });
    await ctx.addInitScript(({ items, layoutKey, layout }) => {
      try {                                          // about:blank has no storage to seed
        if (sessionStorage.getItem('tdl-walk-seeded')) return;   // once: the app's own writes then stand
        sessionStorage.setItem('tdl-walk-seeded', '1');
        for (const [k, v] of Object.entries(items)) localStorage.setItem(k, v);
        if (layout) localStorage.setItem(layoutKey, layout);
      } catch { /* an opaque origin */ }
    }, { items: carried, layoutKey: LAYOUT_KEY, layout: seedLayout ? JSON.stringify(seedLayout) : null });
    const p = await ctx.newPage();
    p.on('request', (rq) => { if (rq.method() === 'POST' && METERED.test(rq.url())) metered += 1; });
    const out = [];
    for (const place of places) {
      // A fresh document per address: a hash change inside one document keeps whatever the last
      // page left in the stores, and `networkidle` does not wait on a same-document navigation.
      await p.goto('about:blank');
      await p.goto(BASE + '/' + place.hash, { waitUntil: 'networkidle', timeout: 30000 })
        .catch(() => p.waitForLoadState('load').catch(() => {}));
      await p.waitForSelector('main', { timeout: 20000 }).catch(() => {});
      await p.waitForTimeout(500);
      const m = await p.evaluate(() => {
        const se = document.scrollingElement;
        const main = document.querySelector('main');
        const home = document.querySelector('[data-home]');
        // the top bar is the masthead since Phase 17; the wordmark stands in the sidebar
        const mast = document.querySelector('header[data-topbar]');
        const keys = document.querySelector('[data-keys]');
        const root = document.getElementById('root');
        const inner = [];
        let scanned = 0, hidden = 0, cut = 0;
        if (main) {
          for (const e of main.querySelectorAll('*')) {
            scanned += 1;
            const cs = getComputedStyle(e);
            if (!['auto', 'scroll', 'hidden', 'clip'].includes(cs.overflowX)) continue;
            if (e.scrollWidth - e.clientWidth <= 1) continue;
            if (e.clientWidth <= 1) { hidden += 1; continue; }
            if (cs.textOverflow === 'ellipsis') { cut += 1; continue; }
            const tag = e.tagName.toLowerCase();
            const data = [...e.attributes].filter((a) => a.name.startsWith('data-')).map((a) => a.name).join(',');
            inner.push(`${tag}${data ? '[' + data + ']' : ''} +${e.scrollWidth - e.clientWidth}px in ${e.clientWidth}`);
          }
        }
        let scrollsInside = null;
        if (main && main.scrollWidth - main.clientWidth > 1) {
          main.scrollLeft = 40;
          scrollsInside = main.scrollLeft > 0;
          main.scrollLeft = 0;
        }
        const kr = keys ? keys.getBoundingClientRect() : null;
        return {
          doc: se.scrollWidth - se.clientWidth,
          main: main ? main.scrollWidth - main.clientWidth : null,
          mainW: main ? main.clientWidth : null,
          drawn: main && main.firstElementChild ? main.firstElementChild.getBoundingClientRect().height > 0 : false,
          scrollsInside, inner, scanned, hidden, cut,
          mast: mast ? Math.round(mast.getBoundingClientRect().width) : null,
          win: window.innerWidth,
          keysOn: kr ? kr.left >= 0 && kr.right <= window.innerWidth && kr.width > 0 : false,
          marked: root.hasAttribute('data-reflow') ? 'reflow' : (root.hasAttribute('data-floor') ? 'floor' : null),
        };
      });
      out.push({ ...place, ...m });
    }
    await ctx.close();
    return out;
  };

  const laptop = await readAll(null);
  const railOpen = await readAll({ widths: {}, collapsed: { rail: false } });

  // the premise: each page drew something, the shell marked it as the table says, and the
  // inner scan read elements rather than an empty `<main>`
  const unmarked = laptop.filter((m) => m.marked !== SURFACE_WIDTH[m.surface]).map((m) => `${m.hash} ${m.marked}`);
  check(`the shell marks every page as the table says it is (${laptop.length - unmarked.length} of ${laptop.length}`
    + (unmarked.length ? `; ${unmarked.join(', ')}` : '') + ')', laptop.length > 0 && unmarked.length === 0);
  const blank = laptop.filter((m) => !m.drawn || m.scanned === 0).map((m) => m.hash);
  check(`every page the width block reads drew its content (${blank.length ? 'blank: ' + blank.join(', ') : 'all drawn'})`,
    blank.length === 0);

  // the masthead is the window's width and its Keys button is on screen, on EVERY page in BOTH layouts
  for (const [label, rows] of [['nothing stored', laptop], ['the assistant open', railOpen]]) {
    const off = rows.filter((m) => m.mast !== m.win || !m.keysOn).map((m) => `${m.hash} (masthead ${m.mast} of ${m.win}${m.keysOn ? '' : ', Keys off screen'})`);
    check(`at ${W} × ${H} with ${label}, the masthead is the window's width and Keys is on screen on all ${rows.length} pages`
      + (off.length ? ` -- ${off.join('; ')}` : ''), rows.length > 0 && off.length === 0);
  }

  // a reflow page: no sideways scroll on the document, in <main>, or anywhere inside it
  const reflow = laptop.filter((m) => SURFACE_WIDTH[m.surface] === 'reflow');
  for (const m of reflow) {
    check(`${m.hash} reflows at ${W} × ${H} (document +${m.doc}px, main +${m.main}px in ${m.mainW}`
      + (m.inner.length ? `, inside: ${m.inner.slice(0, 3).join('; ')}` : '')
      + (m.cut ? `; ${m.cut} cell(s) cut on purpose` : '') + ')',
      m.doc <= 1 && m.main !== null && m.main <= 1 && m.inner.length === 0);
  }

  // a floored page: the document never scrolls. Where <main> is narrower than the floor -- the
  // assistant-open layout, at 1280 -- its content is still the floor's width and <main> scrolls
  // sideways inside itself, reachably. With nothing stored <main> is wider than the floor, so the
  // floor does not bind there and only the document half is judged; if it did not bind with the
  // assistant open either, the floor would be judged nowhere, and that is said rather than passed.
  for (const [label, rows] of [['nothing stored', laptop], ['the assistant open', railOpen]]) {
    for (const m of rows.filter((x) => SURFACE_WIDTH[x.surface] === 'floor')) {
      const binds = m.mainW !== null && m.mainW < MAIN_FLOOR_PX;
      check(`${m.hash} does not scroll the document with ${label} (+${m.doc}px, main ${m.mainW})`, m.doc <= 1);
      if (binds) {
        check(`and with main at ${m.mainW} px it keeps its ${MAIN_FLOOR_PX} px floor and scrolls inside <main> `
          + `(content ${m.mainW + m.main} px, reachable ${m.scrollsInside})`,
          m.mainW + m.main >= MAIN_FLOOR_PX - 1 && m.scrollsInside === true);
      } else if (label === 'the assistant open') {
        unjudged.push(`${m.hash}'s floor with the assistant open -- main is ${m.mainW} px, not narrower than `
          + `the ${MAIN_FLOOR_PX} px floor, so the floor binds in neither layout and is judged nowhere`);
      }
    }
  }
  check(`the width block made no metered call (${metered} POSTs to a heavy route)`, metered === 0);

  // what a reflow page does with the assistant open at 1280: printed, not judged. RULED 26 Sep
  // 2026 (oq/no-sideways-scroll-at-1280-with-the-assistant-open, closed): "no sideways scroll at
  // 1280" means the shell as it opens, so this residue is information and never a verdict.
  const tight = railOpen.filter((m) => SURFACE_WIDTH[m.surface] === 'reflow' && (m.main > 1 || m.inner.length));
  console.log(`\n     with the assistant open at ${W} (main ${railOpen[0] ? railOpen[0].mainW : '?'} px), `
    + `${tight.length} of ${railOpen.filter((m) => SURFACE_WIDTH[m.surface] === 'reflow').length} reflow pages scroll sideways inside (not judged):`);
  for (const m of tight) console.log(`       ${m.hash}: main +${m.main}px; ${m.inner.slice(0, 3).join('; ')}`);
}

await browser.close();
if (limited) {
  console.error('\nCOULD NOT EVALUATE: the server rate-limited this run (429 at ' + limited
    + '). Restart it and run again — an unjudged walk is not a green one.');
  process.exit(3);
}
if (failures.length) { console.error('\nFAILED:', failures); process.exit(1); }
// FIVE COULD-NOT-EVALUATE CHECKS ARE PINNED BY NAME (ruled 30 Nov 2026): e2e/knownUnjudged.mjs
const { known: pinnedUnjudged, fresh: freshUnjudged } = splitUnjudged(unjudged);
if (pinnedUnjudged.length) {
  console.log('\nCOULD NOT EVALUATE, PINNED BY NAME (' + pinnedUnjudged.length + ' of ' + KNOWN_UNJUDGED.length
    + ') -- not a pass; ruled 30 Nov 2026 not to fail the walk:');
  for (const u of pinnedUnjudged) console.log('  ' + u);
}
if (freshUnjudged.length) {
  console.error('\nCOULD NOT EVALUATE (' + freshUnjudged.length + '):');
  for (const u of freshUnjudged) console.error('  ' + u);
  /* AND THE FOOTER NO LONGER ASSERTS A CAUSE IT CANNOT KNOW. It read "because this server does
     not yet answer WP-13.4's refusal contract" -- which was the only cause when the line was
     written and is now one of several: three of the four unjudged states on this corpus are
     facts about the RECORD on the bench (it places no stack, no stoop, and states no date of
     representation) and one is two separate solves of one document. Each entry above says its
     own reason; a summary that names a different one sends the reader to the wrong place, which
     is `workbench/scripts/walk.sh`'s own lesson one file over. */
  console.error('An unjudged walk is not a green one. Nothing above failed; each line says why');
  console.error('it could not be judged.');
  process.exit(3);
}
console.log('\nE2E WALK GREEN' + (pinnedUnjudged.length ? ` (${pinnedUnjudged.length} could-not-evaluate check(s) pinned by name, printed above)` : ''));
