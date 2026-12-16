// Builds the public site from the feed: copies the feed files, writes the
// translated live lists (tools/translate.py build), then adds
//   index.html                  the front page: the day's news as one feed, Top and Latest tabs
//   <lang>/index.html           the same in each language the live list is translated into
//   archive/index.html          every earlier morning paper
//   <edition>/index.html        one page per earlier morning paper, plus card.png for link previews and globe.png
//   <edition>/s/<id or n>/index.html  one page per story, plus card.png, share.png and map.png;
//                               live stories also at live/s/<id>/<lang>/index.html
//   latest/, live/              pointers to the front page (older links)
// Run by the publish workflow before each deploy; output goes to ../_site.
//   SITE_URL overrides the public address, SITE_OUT the output folder, FEED_DIR the feed to read.
import { execFileSync } from 'node:child_process';
import { cpSync, existsSync, mkdirSync, readdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

import { editionCard, editionGlobe, storyCards } from './lib/cards.mjs';
import { archivePage, editionPage, frontPage, redirectPage, storyPage, storySlug, textPage } from './lib/html.mjs';
import { LANGS, missing, setLang } from './lib/i18n.mjs';
import { oneList } from './lib/onelist.mjs';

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
// The live list in other languages: OUT/live/briefing.<lang>.json, and live.languages in OUT/index.json.
try {
  execFileSync('python3', [join(FEED, 'tools', 'translate.py'), 'build', OUT], { stdio: 'inherit' });
} catch (err) {
  console.warn(`no translations: ${err.message}`);
}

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
    // Every item of the live list is a story on the site (lib/onelist.mjs), labelled in each language.
    setLang('en');
    live = { date: 'live', date_long: 'Live', json: index.live.json, dir: dirname(index.live.json), briefing: oneList(JSON.parse(readFileSync(join(FEED, index.live.json), 'utf8'))) };
    live.translations = {};
    for (const code of LANGS) {
      const file = join(OUT, live.dir, `briefing.${code}.json`);
      if (!existsSync(file)) continue;
      setLang(code);
      live.translations[code] = oneList(JSON.parse(readFileSync(file, 'utf8')));
    }
    setLang('en');
  } catch (err) {
    console.warn(`skip live: ${err.message}`);
  }
}
const shortDate = (iso) => new Date(iso).toLocaleDateString('en-GB', { weekday: 'short', day: 'numeric', month: 'short', timeZone: 'Europe/Zurich' });

const write = (path, data) => {
  mkdirSync(dirname(path), { recursive: true });
  writeFileSync(path, data);
};

// The languages of the live pages, and where each live page is in each of them.
const langs = live ? ['en', ...Object.keys(live.translations)] : ['en'];
const frontLinks = Object.fromEntries(langs.map((code) => [code, `${base}/${code === 'en' ? '' : `${code}/`}`]));
const storyLinks = (slug) => Object.fromEntries(langs.map((code) => [code, `${base}/${live.dir}/s/${slug}/${code === 'en' ? '' : `${code}/`}`]));

const t0 = Date.now();
for (const ed of live ? [live, ...shown] : shown) {
  const { briefing } = ed;
  const isLive = ed === live;
  const dir = join(OUT, ed.dir);
  const short = briefing.edition.date_long.replace(/^(\w{3})\w*/, '$1').replace(/(\d+ \w{3})\w*/, '$1');
  setLang('en');
  // The live list's own page is the front page now.
  write(join(dir, 'index.html'), isLive ? redirectPage(`${base}/`, 'The World Synthesis') : editionPage({ briefing, ed, site }));
  const cardDate = isLive ? shortDate(briefing.edition.updated ?? Date.now()) : briefing.edition.date_long;
  write(join(dir, 'card.png'), await editionCard({ briefing, date: cardDate, host: site.host }));
  if (!isLive) write(join(dir, 'globe.png'), editionGlobe(briefing));
  for (const [i, story] of briefing.stories.entries()) {
    const n = i + 1;
    // Live stories live at s/<id>/, so a shared link keeps pointing at the same story as the order changes.
    const slug = storySlug(story, i);
    const sdir = join(dir, 's', decodeURIComponent(slug));
    const links = isLive && langs.length > 1 ? storyLinks(slug) : undefined;
    setLang('en');
    write(join(sdir, 'index.html'), storyPage({ briefing, story, n, ed, site, live: isLive, links }));
    if (isLive) {
      for (const [code, tb] of Object.entries(ed.translations)) {
        const ts = tb.stories.find((s) => s.id && s.id === story.id);
        if (!ts) continue;
        setLang(code);
        write(join(sdir, code, 'index.html'), storyPage({ briefing: tb, story: ts, n, ed, site, live: true, links }));
      }
      setLang('en');
    }
    const img = await storyCards({ story, date: ed === live && story.updated ? shortDate(story.updated) : short, host: site.host });
    write(join(sdir, 'card.png'), img.card);
    write(join(sdir, 'share.png'), img.share);
    write(join(sdir, 'map.png'), img.hero);
  }
  console.log(`built ${ed.dir}: ${briefing.stories.length} stories`);
}

if (live) {
  // The front page, in every language the live list is translated into.
  for (const code of langs) {
    setLang(code);
    const briefing = code === 'en' ? live.briefing : live.translations[code];
    write(join(OUT, code === 'en' ? '' : code, 'index.html'), frontPage({ briefing, ed: live, site, links: langs.length > 1 ? frontLinks : undefined }));
  }
  setLang('en');
  write(join(OUT, 'latest', 'index.html'), redirectPage(`${base}/#latest`, 'Latest · The World Synthesis'));
} else if (shown.length) {
  write(join(OUT, 'index.html'), redirectPage(`${base}/${shown[0].dir}/`, 'The World Synthesis'));
}
if (shown.length) {
  // Earlier days: every morning paper the live list has not taken in.
  const earlier = live ? shown.filter((e) => e.date !== live.briefing.edition.paper) : shown;
  write(join(OUT, 'archive', 'index.html'), archivePage({ editions: earlier, site }));
}
// Plain pages, also linked from the app.
const cardImage = shown[0] ? `${site.base}/${shown[0].dir}/card.png` : undefined;
for (const [slug, title, description] of [
  ['about', 'How this is made', 'How The World Synthesis is written, sourced and corrected.'],
  ['privacy', 'Privacy policy', 'What the World Synthesis app and website collect, and what they do not.'],
]) {
  const md = readFileSync(new URL(`./content/${slug}.md`, import.meta.url), 'utf8');
  write(join(OUT, slug, 'index.html'), textPage({ md, slug, title, description, site, image: cardImage }));
}
if (missing.size) console.warn(`untranslated site words:\n  ${[...missing].join('\n  ')}`);
console.log(`site built in ${((Date.now() - t0) / 1000).toFixed(1)}s → ${OUT}`);
