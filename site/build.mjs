// Builds the public site from the feed: copies the feed files, then adds
//   index.html                  the latest edition (the front page)
//   archive/index.html          every edition
//   latest/index.html           the live list in time order, newest first
//   <edition>/index.html        one page per edition, plus card.png for link previews and globe.png
//   <edition>/s/<id or n>/index.html  one page per story, plus card.png, share.png and map.png
// Run by the publish workflow before each deploy; output goes to ../_site.
//   SITE_URL overrides the public address, SITE_OUT the output folder, FEED_DIR the feed to read.
import { cpSync, existsSync, mkdirSync, readdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

import { editionCard, editionGlobe, storyCards } from './lib/cards.mjs';
import { archivePage, editionPage, latestPage, storyPage, storySlug, textPage } from './lib/html.mjs';

const HERE = dirname(fileURLToPath(import.meta.url));
const FEED = resolve(process.env.FEED_DIR ?? join(HERE, '..'));
const OUT = resolve(FEED, process.env.SITE_OUT ?? '_site');
const base = (process.env.SITE_URL ?? 'https://slhill.github.io/world-synthesis-feed').replace(/\/$/, '');
const site = { base, host: base.replace(/^https?:\/\//, '') };

const SKIP = new Set(['site', 'tools', '.github', '.git', 'node_modules', '_site', 'README.md']);
rmSync(OUT, { recursive: true, force: true });
mkdirSync(OUT, { recursive: true });
for (const name of readdirSync(FEED)) {
  if (!SKIP.has(name)) cpSync(join(FEED, name), join(OUT, name), { recursive: true });
}
cpSync(join(HERE, 'static'), OUT, { recursive: true });
cpSync(join(HERE, 'fonts'), join(OUT, 'fonts'), { recursive: true });

const index = JSON.parse(readFileSync(join(FEED, 'index.json'), 'utf8'));
const editions = [];
for (const e of index.editions ?? []) {
  const file = join(FEED, e.json);
  if (!existsSync(file)) {
    console.warn(`skip ${e.date}: ${e.json} not found`);
    continue;
  }
  try {
    editions.push({ ...e, dir: dirname(e.json), briefing: JSON.parse(readFileSync(file, 'utf8')) });
  } catch (err) {
    console.warn(`skip ${e.date}: ${err.message}`);
  }
}
// A real edition replaces the bundled sample on the public site.
const real = editions.filter((e) => e.date !== 'sample');
const shown = real.length ? real : editions;
// The live story list, kept up to date around the clock, is the front page when there is one.
let live = null;
if (index.live?.json && existsSync(join(FEED, index.live.json))) {
  try {
    live = { date: 'live', date_long: 'Live', json: index.live.json, dir: dirname(index.live.json), briefing: JSON.parse(readFileSync(join(FEED, index.live.json), 'utf8')) };
  } catch (err) {
    console.warn(`skip live: ${err.message}`);
  }
}
const shortDate = (iso) => new Date(iso).toLocaleDateString('en-GB', { weekday: 'short', day: 'numeric', month: 'short', timeZone: 'Europe/Zurich' });

const write = (path, data) => {
  mkdirSync(dirname(path), { recursive: true });
  writeFileSync(path, data);
};

const t0 = Date.now();
for (const ed of live ? [live, ...shown] : shown) {
  const { briefing } = ed;
  const dir = join(OUT, ed.dir);
  const short = briefing.edition.date_long.replace(/^(\w{3})\w*/, '$1').replace(/(\d+ \w{3})\w*/, '$1');
  write(join(dir, 'index.html'), editionPage({ briefing, ed, site }));
  const cardDate = ed === live ? shortDate(briefing.edition.updated ?? Date.now()) : briefing.edition.date_long;
  write(join(dir, 'card.png'), await editionCard({ briefing, date: cardDate, host: site.host }));
  write(join(dir, 'globe.png'), editionGlobe(briefing));
  for (const [i, story] of briefing.stories.entries()) {
    const n = i + 1;
    // Live stories live at s/<id>/, so a shared link keeps pointing at the same story as the order changes.
    const sdir = join(dir, 's', decodeURIComponent(storySlug(story, i)));
    write(join(sdir, 'index.html'), storyPage({ briefing, story, n, ed, site }));
    const img = await storyCards({ story, date: ed === live && story.updated ? shortDate(story.updated) : short, host: site.host });
    write(join(sdir, 'card.png'), img.card);
    write(join(sdir, 'share.png'), img.share);
    write(join(sdir, 'map.png'), img.hero);
  }
  console.log(`built ${ed.dir}: ${briefing.stories.length} stories`);
}

if (shown.length) {
  const latest = live ?? shown[0];
  write(join(OUT, 'index.html'), editionPage({ briefing: latest.briefing, ed: latest, site, isFront: true }));
  write(join(OUT, 'archive', 'index.html'), archivePage({ editions: shown, site }));
}
if (live) write(join(OUT, 'latest', 'index.html'), latestPage({ briefing: live.briefing, ed: live, site }));
// Plain pages, also linked from the app.
const cardImage = shown[0] ? `${site.base}/${shown[0].dir}/card.png` : undefined;
for (const [slug, title, description] of [
  ['about', 'How this is made', 'How The World Synthesis is written, sourced and corrected.'],
  ['privacy', 'Privacy policy', 'What the World Synthesis app and website collect, and what they do not.'],
]) {
  const md = readFileSync(new URL(`./content/${slug}.md`, import.meta.url), 'utf8');
  write(join(OUT, slug, 'index.html'), textPage({ md, slug, title, description, site, image: cardImage }));
}
console.log(`site built in ${((Date.now() - t0) / 1000).toFixed(1)}s → ${OUT}`);
