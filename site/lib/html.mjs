// HTML for the public pages: one per story, one per edition, and the front page.
// Plain static HTML with a little JavaScript for the share buttons; no tracking,
// no third-party requests.
import { clip, plain, storyKicker } from './cards.mjs';
import { PALETTE, REGION_LABEL, regionOf } from './regions.mjs';

import { readFileSync } from 'node:fs';

const pal = PALETTE.dark;
const CONFIG = JSON.parse(readFileSync(new URL('../config.json', import.meta.url), 'utf8'));
const PH_KEY = (process.env.POSTHOG_KEY ?? CONFIG.posthogKey ?? '').trim();
const PH_HOST = CONFIG.posthogHost || 'https://eu.i.posthog.com';

// Anonymous page analytics (PostHog EU). Cookieless: no cookies or browser storage;
// PostHog counts unique visitors with a daily server-side hash. Off without a key.
const ANALYTICS = PH_KEY
  ? `<script>
!function(t,e){var o,n,p,r;e.__SV||(window.posthog=e,e._i=[],e.init=function(i,s,a){function g(t,e){var o=e.split(".");2==o.length&&(t=t[o[0]],e=o[1]),t[e]=function(){t.push([e].concat(Array.prototype.slice.call(arguments,0)))}}(p=t.createElement("script")).type="text/javascript",p.crossOrigin="anonymous",p.async=!0,p.src=s.api_host.replace(".i.posthog.com","-assets.i.posthog.com")+"/static/array.js",(r=t.getElementsByTagName("script")[0]).parentNode.insertBefore(p,r);var u=e;for(void 0!==a?u=e[a]=[]:a="posthog",u.people=u.people||[],Object.defineProperty(u,"toString",{configurable:!0,enumerable:!0,writable:!0,value:function(t){var e="posthog";return"posthog"!==a&&(e+="."+a),t||(e+=" (stub)"),e}}),Object.defineProperty(u.people,"toString",{configurable:!0,enumerable:!0,writable:!0,value:function(){return u.toString(1)+".people (stub)"}}),o="init capture register register_once register_for_session unregister unregister_for_session getFeatureFlag getFeatureFlagResult isFeatureEnabled reloadFeatureFlags updateEarlyAccessFeatureEnrollment getEarlyAccessFeatures on onFeatureFlags onSessionId getSurveys getActiveMatchingSurveys renderSurvey canRenderSurvey getNextSurveyStep identify setPersonProperties group resetGroups setPersonPropertiesForFlags resetPersonPropertiesForFlags setGroupPropertiesForFlags resetGroupPropertiesForFlags reset get_distinct_id getGroups get_session_id get_session_replay_url alias set_config startSessionRecording stopSessionRecording sessionRecordingStarted captureException loadToolbar get_property getSessionProperty createPersonProfile opt_in_capturing opt_out_capturing has_opted_in_capturing has_opted_out_capturing clear_opt_in_out_capturing debug".split(" "),n=0;n<o.length;n++)g(u,o[n]);e._i.push([i,s,a])},e.__SV=1)}(document,window.posthog||[]);
posthog.init(${JSON.stringify(PH_KEY)}, { api_host: ${JSON.stringify(PH_HOST)}, defaults: '2026-08-30', cookieless_mode: 'always', person_profiles: 'identified_only', autocapture: false, disable_session_recording: true, disable_surveys: true });
</script>`
  : '';

const REPO = 'https://github.com/slhill/world-synthesis-feed';

export const esc = (s) =>
  String(s ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');

/** The routine's **bold** and *italic*, as HTML. */
const rich = (s) =>
  esc(s)
    .replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>')
    .replace(/\*([^*]+)\*/g, '<em>$1</em>');

const cap = (s) => s.charAt(0).toUpperCase() + s.slice(1);

/** "https://www.haaretz.co.il/…" → "haaretz.co.il"; empty for anything that is not http(s). */
const hostOf = (url) => (/^https?:\/\/([^/?#:@\s]+)/i.exec(String(url ?? ''))?.[1] ?? '').toLowerCase().replace(/^www\./, '');

/**
 * Links to the original articles ("links": [{outlet, url, title?, lang?}]),
 * as a row of outlet chips. Only http(s) links, each once, at most four.
 */
function sourceLinks(links, tint, where, heading = '') {
  const seen = new Set();
  const list = (Array.isArray(links) ? links : []).filter((l) => l && hostOf(l.url) && !seen.has(l.url) && seen.add(l.url)).slice(0, 4);
  if (!list.length) return '';
  const a = list
    .map((l) => {
      const outlet = String(l.outlet || hostOf(l.url)).trim();
      const label = `${outlet} article${l.title ? `: ${l.title}` : ''}${l.lang ? ` (${l.lang})` : ''}`;
      return `<a class="src" href="${esc(l.url)}" target="_blank" rel="noopener nofollow" title="${esc(label)}" data-outlet="${esc(outlet)}" data-where="${where}">${esc(outlet)}${l.lang ? `<span> · ${esc(l.lang)}</span>` : ''}<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M14 4h6v6M20 4l-9 9M18 14v4a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4"/></svg></a>`;
    })
    .join('');
  return `<div class="srcs" style="--t:${tint}">${heading ? `<h4>${heading}</h4>` : ''}${a}</div>`;
}
const tintOf = (opts) => pal.region[regionOf(opts)];

function head({ title, description, url, image, imageW = 1200, imageH = 630, type = 'article', root }) {
  return `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>${esc(title)}</title>
<meta name="description" content="${esc(description)}">
<link rel="canonical" href="${esc(url)}">
<meta name="theme-color" content="${pal.bg}">
<meta property="og:site_name" content="The World Synthesis">
<meta property="og:type" content="${type}">
<meta property="og:title" content="${esc(title)}">
<meta property="og:description" content="${esc(description)}">
<meta property="og:url" content="${esc(url)}">
<meta property="og:image" content="${esc(image)}">
<meta property="og:image:width" content="${imageW}">
<meta property="og:image:height" content="${imageH}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="${esc(title)}">
<meta name="twitter:description" content="${esc(description)}">
<meta name="twitter:image" content="${esc(image)}">
<link rel="icon" href="${root}favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="${root}site.css">
${ANALYTICS}
</head>`;
}

/** A story's address under its day: its stable id on live days, else its position from 1. */
export function storySlug(story, i) {
  return story.id ? encodeURIComponent(story.id) : String(i + 1);
}

/** A time, shown in the reader's own time zone by LOCAL_TIME_JS (Zurich time without JavaScript). */
function localTime(iso, mode = 'clock') {
  if (!iso) return '';
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return '';
  const zurich = d.toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit', timeZone: 'Europe/Zurich' });
  return `<time datetime="${esc(iso)}" data-local="${mode}">${zurich}</time>`;
}

const LOCAL_TIME_JS = `<script>
(function () {
  var now = Date.now();
  document.querySelectorAll('time[data-local]').forEach(function (el) {
    var t = Date.parse(el.getAttribute('datetime'));
    if (!t) return;
    if (el.dataset.local === 'ago') {
      var m = Math.round((now - t) / 60000);
      el.textContent = m < 2 ? 'just now' : m < 60 ? m + ' min ago' : m < 1440 ? Math.round(m / 60) + ' h ago' : new Date(t).toLocaleDateString([], { day: 'numeric', month: 'short' });
    } else {
      el.textContent = new Date(t).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    }
  });
})();
</script>`;

/** The live wire on the front page: fetched in the browser, since wire.json changes every 10 minutes. */
const WIRE_JS = (root) => `<script>
(function () {
  var box = document.getElementById('wire');
  if (!box) return;
  var tint = ${JSON.stringify(pal.region)};
  function ago(t) { var m = Math.round((Date.now() - Date.parse(t)) / 60000); return m < 2 ? 'just now' : m < 60 ? m + ' min ago' : Math.round(m / 60) + ' h ago'; }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  fetch('${root}wire.json', { cache: 'no-store' }).then(function (r) { return r.ok ? r.json() : null; }).then(function (w) {
    if (!w || !w.items || !w.items.length) return;
    var list = box.querySelector('ul');
    w.items.slice(0, 12).forEach(function (it) {
      var li = document.createElement('li');
      li.className = 'item';
      li.style.setProperty('--t', tint[it.region] || tint.world);
      li.innerHTML = '<span class="where"><b>' + esc(it.outlet) + '</b> · ' + ago(it.time) + (it.lang !== 'English' ? ' · ' + esc(it.lang) : '') + '</span><h4><a href="' + esc(it.url) + '" target="_blank" rel="noopener nofollow">' + esc(it.title) + '</a></h4>';
      list.appendChild(li);
    });
    box.querySelector('.note').textContent = 'Headlines straight from ' + (w.feeds || 'the') + ' outlets, in their own languages, updated ' + ago(w.updated) + '. Not checked or compared: each headline is the outlet\\'s own.';
    box.hidden = false;
  }).catch(function () {});
})();
</script>`;

/** A live story's first-reported and updated times, and its latest development. */
function liveBlock(story) {
  const times = [
    story.published ? `First reported ${localTime(story.published)}` : '',
    story.updated && story.updated !== story.published ? `updated ${localTime(story.updated, 'ago')}` : '',
  ].filter(Boolean);
  const stamp = times.length ? `<p class="stamp">${times.join(' · ')}</p>` : '';
  const latest = story.whats_new
    ? `<div class="latest"><span>Latest${story.updated ? ` · ${localTime(story.updated)}` : ''}</span><p>${rich(story.whats_new)}</p></div>`
    : '';
  return stamp + latest;
}

/** Earlier developments of a live story, newest first. */
function developments(story, tint) {
  if (!story.updates?.length) return '';
  return `<section><h2 class="eyebrow" style="color:${tint}">How it developed</h2><ol class="devs" style="--t:${tint}">${story.updates
    .map((u) => `<li><span>${localTime(u.time)} · ${localTime(u.time, 'ago')}</span><p>${rich(u.text)}</p></li>`)
    .join('')}</ol></section>`;
}

function topbar(root, right = '') {
  return `<header class="top"><a class="mark" href="${root}">World<i></i>Synthesis</a>${right}</header>`;
}

function footer(root, extra = '') {
  return `<footer class="foot">
  ${extra}
  <p><strong>How this is made.</strong> An AI model reads newspapers and broadcasters around the world in their own languages, and writes up what they agree on and where they differ. It follows the news around the clock, checking every hour, and puts together a morning paper at 05:36 Swiss time. It names the outlets it read, and it can make mistakes.</p>
  <p><a href="${REPO}/issues/new?labels=correction&amp;title=Correction%3A%20">Report an error</a> · <a href="${root}about/">How this is made</a> · <a href="${root}privacy/">Privacy</a> · <a href="${root}">Live front page</a> · <a href="${root}latest/">Latest</a> · <a href="${root}archive/">Earlier days</a></p>
</footer>`;
}

function shareBar({ url, title, image, text, what }) {
  const t = encodeURIComponent(text);
  const u = encodeURIComponent(url);
  return `<div class="share" data-url="${esc(url)}" data-title="${esc(title)}" data-what="${what}">
  <button class="btn primary" data-act="share" data-via="native" hidden>Share</button>
  <button class="btn" data-act="copy" data-via="copy">Copy link</button>
  <a class="btn" href="${esc(image)}" download data-via="image">Download image</a>
  <a class="btn" href="https://bsky.app/intent/compose?text=${encodeURIComponent(`${text} ${url}`)}" target="_blank" rel="noopener" data-via="bluesky">Bluesky</a>
  <a class="btn" href="https://x.com/intent/post?text=${t}&amp;url=${u}" target="_blank" rel="noopener" data-via="x">X</a>
  <a class="btn" href="https://wa.me/?text=${encodeURIComponent(`${text} ${url}`)}" target="_blank" rel="noopener" data-via="whatsapp">WhatsApp</a>
</div>`;
}

const SHARE_JS = `<script>
for (const a of document.querySelectorAll('a.src')) a.addEventListener('click', () => window.posthog?.capture('article_opened', { outlet: a.dataset.outlet, host: a.hostname.replace(/^www\\./, ''), where: a.dataset.where }));
for (const bar of document.querySelectorAll('.share')) {
  const url = bar.dataset.url, title = bar.dataset.title;
  for (const el of bar.querySelectorAll('[data-via]')) el.addEventListener('click', () => window.posthog?.capture('shared', { what: bar.dataset.what, via: el.dataset.via, url }));
  const native = bar.querySelector('[data-act=share]');
  if (navigator.share) { native.hidden = false; native.onclick = () => navigator.share({ title, url }).catch(() => {}); }
  const copy = bar.querySelector('[data-act=copy]');
  copy.onclick = async () => { try { await navigator.clipboard.writeText(url); copy.textContent = 'Copied'; setTimeout(() => (copy.textContent = 'Copy link'), 1600); } catch {} };
}
</script>`;

/** A freely licensed photo from the routine, with its caption and credit. `base` leads to the edition folder. */
function photo(image, base, cls = 'photo') {
  if (!image?.file) return '';
  const cap = [image.caption && esc(image.caption), image.credit && `<span>${esc(image.credit)}</span>`].filter(Boolean).join(' ');
  return `<figure class="${cls}"><img src="${esc(base + image.file)}" alt="${esc(image.caption ?? '')}" loading="lazy">${cap ? `<figcaption>${cap}</figcaption>` : ''}</figure>`;
}

function chip(text, tint) {
  return `<span class="chip" style="--t:${tint}"><i></i>${esc(text)}</span>`;
}

// ---------- graphics ----------

function stats(list) {
  if (!list?.length) return '';
  return `<div class="stats">${list.map((s) => `<div><b>${esc(s.value)}</b><span>${esc(s.label)}</span></div>`).join('')}</div>`;
}

function bars(ch, tint) {
  if (!ch?.bars?.length) return '';
  const max = Math.max(...ch.bars.map((b) => b.value), ch.mark ?? 0) || 1;
  const mark = ch.mark != null ? `<i class="mark-line" style="left:${(ch.mark / max) * 100}%"></i>` : '';
  return `<figure class="panel"><figcaption>${esc(ch.title)}</figcaption>${ch.bars
    .map(
      (b) =>
        `<div class="bar"><div class="bl"><span>${esc(b.label)}</span><b${b.highlight !== false ? ` style="color:${tint}"` : ''}>${esc(b.value.toLocaleString('en-GB'))}</b></div><div class="track">${mark}<i style="width:${(b.value / max) * 100}%;background:${b.highlight ? tint : pal.muted}"></i></div></div>`,
    )
    .join('')}${ch.mark_label ? `<p class="note">${esc(ch.mark_label)}</p>` : ''}${ch.source ? `<p class="src">${esc(ch.source)}</p>` : ''}</figure>`;
}

function line(ch, tint) {
  const pts = ch?.points ?? [];
  if (pts.length < 2) return '';
  const W = 600, H = 180, P = 8;
  const ys = pts.map((p) => p.y);
  const lo = Math.min(...ys), hi = Math.max(...ys), span = hi - lo || 1;
  const xy = pts.map((p, i) => [P + (i / (pts.length - 1)) * (W - 2 * P), P + (1 - (p.y - lo) / span) * (H - 2 * P)]);
  const d = xy.map(([x, y], i) => `${i ? 'L' : 'M'}${x.toFixed(1)} ${y.toFixed(1)}`).join('');
  const last = pts[pts.length - 1];
  return `<figure class="panel"><figcaption>${esc(ch.title)}${ch.unit ? ` <span>(${esc(ch.unit)})</span>` : ''}</figcaption>
<svg viewBox="0 0 ${W} ${H}" class="spark" preserveAspectRatio="none"><path d="${d}L${W - P} ${H}L${P} ${H}Z" fill="${tint}" fill-opacity=".12"/><path d="${d}" fill="none" stroke="${tint}" stroke-width="3" vector-effect="non-scaling-stroke"/></svg>
<div class="axis"><span>${esc(pts[0].x)}</span><span>${esc(last.x)}: <b>${esc(last.label ?? last.y)}</b></span></div>${ch.source ? `<p class="src">${esc(ch.source)}</p>` : ''}</figure>`;
}

function seats(s, tint) {
  if (!s?.parties?.length) return '';
  const total = s.total || s.parties.reduce((a, p) => a + p.seats, 0);
  const colors = [tint, pal.faint, pal.muted, pal.land];
  const cols = s.parties.map((p, i) => p.color ?? colors[i % colors.length]);
  return `<figure class="panel"><figcaption>${esc(s.title)}</figcaption><div class="seats">${s.parties
    .map((p, i) => `<i style="flex:${p.seats};background:${cols[i]}"></i>`)
    .join('')}${s.majority ? `<b class="maj" style="left:${(s.majority / total) * 100}%"></b>` : ''}</div><ul class="legend">${s.parties
    .map((p, i) => `<li><i style="background:${cols[i]}"></i>${esc(p.name)} <b>${p.seats}</b></li>`)
    .join('')}</ul>${s.majority ? `<p class="note">Majority: ${s.majority}</p>` : ''}${s.source ? `<p class="src">${esc(s.source)}</p>` : ''}</figure>`;
}

function timeline(list, tint) {
  if (!list?.length) return '';
  return `<figure class="panel"><figcaption>How we got here</figcaption><ol class="timeline" style="--t:${tint}">${list
    .map((e) => `<li><time>${esc(e.date)}</time><span>${esc(e.text)}</span></li>`)
    .join('')}</ol></figure>`;
}

function graphics(g, tint) {
  return [stats(g.stats), bars(g.chart, tint), line(g.line, tint), seats(g.seats, tint), timeline(g.timeline, tint)].join('');
}

// ---------- pages ----------

export function storyPage({ briefing, story, n, ed, site }) {
  const root = '../../../';
  const slug = storySlug(story, n - 1);
  const url = `${site.base}/${ed.dir}/s/${slug}/`;
  const region = regionOf({ kicker: story.kicker, place: story.place });
  const tint = pal.region[region];
  const description = plain(story.dek || story.facts?.[0] || '');
  const stories = briefing.stories;
  const prev = n > 1 ? stories[n - 2] : null;
  const next = n < stories.length ? stories[n] : null;
  const views = story.views ?? [];
  const viewRegions = new Set(views.map((v) => regionOf({ kicker: v.who })));
  const shareText = clip(story.title, 200);

  const viewsHtml = views.length
    ? `<section><h2 class="eyebrow" style="color:${tint}">How it is seen</h2><h3 class="sub">${views.length} perspectives, ${viewRegions.size} ${viewRegions.size === 1 ? 'region' : 'regions'}</h3>
<div class="views">${views
        .map((v) => {
          const t = tintOf({ kicker: v.who });
          return `<blockquote style="--t:${t}"><cite>${esc(v.who.replace(/:\s*$/, ''))}</cite><p>${rich(cap(v.view))}</p>${sourceLinks(v.links, t, 'view')}</blockquote>`;
        })
        .join('')}</div></section>`
    : '';

  const nav = `<nav class="pager">${prev ? `<a href="../${storySlug(prev, n - 2)}/"><span>Previous</span>${esc(clip(prev.title, 90))}</a>` : '<span></span>'}${
    next ? `<a class="next" href="../${storySlug(next, n)}/"><span>Next story</span>${esc(clip(next.title, 90))}</a>` : `<a class="next" href="../../"><span>Back to</span>The front page</a>`
  }</nav>`;

  return `${head({ title: `${plain(story.title)} · The World Synthesis`, description, url, image: `${url}card.png`, root })}
<body>
${topbar(root, `<a class="date" href="../../">${esc(briefing.edition.date_long)}</a>`)}
<main>
<div class="hero"><img src="map.png" width="1600" height="800" alt="Map: ${esc(story.place?.label ?? storyKicker(story))}"></div>
<article class="story">
<div class="chips">${chip(storyKicker(story), tint)}${story.status ? `<span class="status">${esc(story.status)}</span>` : ''}</div>
<h1>${esc(plain(story.title))}</h1>
<i class="rule" style="background:${tint}"></i>
${story.dek ? `<p class="dek">${rich(story.dek)}</p>` : ''}
${liveBlock(story)}
${photo(story.image, '../../')}
${(story.facts ?? []).map((f) => `<p>${rich(f)}</p>`).join('\n')}
${sourceLinks(story.links, tint, 'story', 'Original reporting')}
${graphics(story, tint)}
${developments(story, tint)}
${viewsHtml}
${shareBar({ url, title: plain(story.title), image: 'share.png', text: shareText, what: 'story' })}
${nav}
</article>
</main>
${footer(root)}
${SHARE_JS}
${LOCAL_TIME_JS}
</body></html>`;
}

function lineItem({ title, text, where, why, tint, image, base = '', links, kind = 'item' }) {
  return `<li class="item" style="--t:${tint}">${where ? `<span class="where">${esc(where)}</span>` : ''}${title ? `<h4>${rich(title)}</h4>` : ''}${photo(image, base, 'photo small')}${text ? `<p>${rich(text)}</p>` : ''}${why ? `<p class="why">${rich(why)}</p>` : ''}${sourceLinks(links, tint, kind)}</li>`;
}

export function editionPage({ briefing, ed, site, isFront }) {
  const root = isFront ? '' : '../';
  const prefix = isFront ? `${ed.dir}/` : '';
  const url = isFront ? `${site.base}/` : `${site.base}/${ed.dir}/`;
  const e = briefing.edition;
  const description = (briefing.headlines ?? []).slice(0, 3).map((h) => plain(h.text)).join(' ') || e.tagline || '';
  const storyLink = (i) => `${prefix}s/${storySlug(briefing.stories[i] ?? {}, i)}/`;
  // The newest day, written through the day by the hourly routine, is live.
  const live = isFront && !!e.updated;

  const brief = (briefing.headlines ?? [])
    .map((h, i) => {
      const t = h.story ? tintOf({ kicker: briefing.stories[h.story - 1]?.kicker, place: briefing.stories[h.story - 1]?.place }) : pal.muted;
      const body = esc(plain(h.text));
      return `<li style="--t:${t}"><b>${String(i + 1).padStart(2, '0')}</b>${h.story ? `<a href="${storyLink(h.story - 1)}">${body}</a>` : `<span>${body}</span>`}</li>`;
    })
    .join('');

  const cards = briefing.stories
    .map((s, i) => {
      const t = tintOf({ kicker: s.kicker, place: s.place });
      // A story shows its photo when the desk found a freely licensed one, else its map.
      const hasPhoto = !!s.image?.file;
      const pic = hasPhoto ? `${prefix}${s.image.file}` : `${storyLink(i)}map.png`;
      return `<a class="card${i === 0 ? ' lead' : ''}" href="${storyLink(i)}" style="--t:${t}"><img src="${esc(pic)}" width="1600" height="800" alt="${esc(hasPhoto ? s.image.caption ?? '' : '')}" loading="${i < 2 ? 'eager' : 'lazy'}"><div>${hasPhoto && s.image.credit ? `<p class="credit">${esc(s.image.credit)}</p>` : ''}<span class="chip" style="--t:${t}"><i></i>${esc(storyKicker(s))}</span><h3>${esc(plain(s.title))}</h3>${s.dek ? `<p>${rich(s.dek)}</p>` : ''}${s.whats_new ? `<p class="new"><b>Latest${s.updated ? ` · ${localTime(s.updated, 'ago')}` : ''}</b> ${rich(s.whats_new)}</p>` : ''}</div></a>`;
    })
    .join('');

  const section = (id, eyebrow, title, body) => (body ? `<section id="${id}"><h2 class="eyebrow">${eyebrow}</h2><h3 class="sub">${title}</h3>${body}</section>` : '');
  const list = (items) => (items?.length ? `<ul class="items">${items.join('')}</ul>` : '');

  const missing = list(
    (briefing.missing ?? []).map((m) => lineItem({ where: m.where, title: m.title, text: m.text, why: m.evidence ?? m.why, tint: tintOf({ kicker: m.where, place: m.place }), image: m.image, base: prefix, links: m.links, kind: 'missing' })),
  );
  const byRegion = new Map();
  for (const r of briefing.roundup ?? []) {
    const reg = regionOf({ kicker: r.where });
    if (!byRegion.has(reg)) byRegion.set(reg, []);
    byRegion.get(reg).push(r);
  }
  const world = [...byRegion]
    .map(
      ([reg, rs]) =>
        `<h4 class="region">${chip(REGION_LABEL[reg], pal.region[reg])}</h4><ul class="items">${rs.map((r) => lineItem({ title: r.where, text: r.text, tint: pal.region[reg], links: r.links, kind: 'world' })).join('')}</ul>`,
    )
    .join('');
  const items = (arr, kind) => list((arr ?? []).map((x) => lineItem({ where: [x.field, x.where].filter(Boolean).join(' · '), title: x.title, text: x.text, tint: tintOf({ kicker: x.field ?? x.where }), image: x.image, base: prefix, links: x.links, kind })));
  const week = briefing.week?.length
    ? `<ul class="week">${briefing.week.map((w) => `<li><time>${esc(w.date)}</time><span>${w.where ? `<b>${esc(w.where)}</b> ` : ''}${esc(w.text)}</span></li>`).join('')}</ul>`
    : '';
  const sources = briefing.sources?.length
    ? `<div class="sources">${briefing.sources
        .map((r) => `<div><h4>${esc(r.region)}</h4><p>${r.items.map((s) => (s.url ? `<a href="${esc(s.url)}" target="_blank" rel="noopener nofollow">${esc(s.name)}</a>` : esc(s.name))).join(', ')}</p></div>`)
        .join('')}</div>${briefing.gaps ? `<p class="note">${esc(briefing.gaps)}</p>` : ''}`
    : '';

  return `${head({ title: `The World Synthesis · ${e.date_long}`, description, url, image: `${site.base}/${ed.dir}/card.png`, type: 'website', root })}
<body>
${topbar(root, `<nav class="toplinks">${live ? `<a class="date" href="${root}latest/">Latest</a>` : ''}<a class="date" href="${root}archive/">Archive</a></nav>`)}
<main class="edition">
<div class="masthead">
<div>
<p class="kicker">${live ? `<span class="live"><i></i>Live</span> Updated ${localTime(e.updated)}${e.date_long !== 'Live' ? ` · ${esc(e.date_long)}` : ''}${isFront ? ` · <a href="${root}latest/">Latest</a>` : ''}${e.paper ? ` · <a href="${root}${esc(e.paper)}/">This morning’s paper</a>` : ''}` : esc(e.date_long)}</p>
<h1>The world, read in its own <em>languages.</em></h1>
${e.coverage ? `<p class="coverage">${esc(e.coverage)}</p>` : ''}
</div>
<img class="globe" src="${prefix}globe.png" width="900" height="900" alt="Globe showing the countries in today's top stories">
</div>
${brief ? `<section><h2 class="eyebrow">Today in brief</h2><ol class="brief">${brief}</ol></section>` : ''}
${live ? `<section id="wire" hidden><h2 class="eyebrow wire-eyebrow">Latest · from the wire</h2><h3 class="sub">Just in</h3><p class="note"></p><ul class="items wire"></ul></section>` : ''}
${shareBar({ url, title: `The World Synthesis · ${e.date_long}`, image: `${prefix}card.png`, text: `The world press, read in its own languages: ${e.date_long}`, what: 'edition' })}
<section><h2 class="eyebrow">Top stories</h2><h3 class="sub">${e.date_long === 'Live' ? 'What is happening' : 'What happened'}</h3><div class="cards">${cards}</div></section>
${section('missing', 'Under the radar', 'Missing from the world’s front pages', missing)}
${section('world', 'Around the world', 'Elsewhere today', world)}
${section('opinion', 'Opinion', 'What commentators are arguing', items(briefing.opinion, 'opinion'))}
${section('business', 'Business', 'Money and markets', items(briefing.business, 'business'))}
${section('science', 'Science', 'Discoveries and research', items(briefing.science, 'science'))}
${section('week', 'Week ahead', 'Coming up', week)}
${section('sources', 'Sources', 'Who we read today', sources)}
</main>
${footer(root)}
${SHARE_JS}
${LOCAL_TIME_JS}
${live ? WIRE_JS(root) : ''}
</body></html>`;
}

export function archivePage({ editions, site }) {
  const root = '../';
  return `${head({ title: 'Archive · The World Synthesis', description: 'Every edition of The World Synthesis.', url: `${site.base}/archive/`, image: `${site.base}/${editions[0]?.dir}/card.png`, type: 'website', root })}
<body>
${topbar(root)}
<main class="edition">
<div class="masthead"><h1>Archive</h1></div>
<ul class="archive">${editions
    .map((ed) => `<li><a href="${root}${ed.dir}/"><time>${esc(ed.date_long)}</time>${(ed.headlines ?? []).slice(0, 2).map((h) => `<span>${esc(plain(h))}</span>`).join('')}</a></li>`)
    .join('')}</ul>
</main>
${footer(root)}
</body></html>`;
}

/** Short items of the live list, with the label each gets on the Latest page. */
const SHORT_LISTS = [
  ['missing', 'Under the radar'],
  ['roundup', 'Around the world'],
  ['business', 'Business'],
  ['science', 'Science'],
  ['opinion', 'Opinion'],
  ['swiss', 'Switzerland'],
  ['local', 'Lausanne & Vaud'],
  ['colombia', 'Colombia'],
];

/** Every story and short item of the live list at the time it last changed, newest first. */
export function latestEntries(briefing) {
  const out = [];
  briefing.stories.forEach((s, i) => {
    const time = s.updated ?? s.published;
    if (!time) return;
    const updated = !!(s.published && s.updated && s.updated !== s.published);
    out.push({ time, updated, story: s, i, label: storyKicker(s), title: s.title, text: updated && s.whats_new ? s.whats_new : s.dek, tint: tintOf({ kicker: s.kicker, place: s.place }) });
  });
  for (const [key, label] of SHORT_LISTS) {
    for (const x of briefing[key] ?? []) {
      const time = x.updated ?? x.published;
      if (!time || !x.text) continue;
      const where = [x.field, x.where].filter(Boolean).join(' · ');
      out.push({ time, updated: !!(x.published && x.updated && x.updated !== x.published), label: where ? `${label} · ${where}` : label, title: x.title, text: x.text, links: x.links, tint: tintOf({ kicker: x.field ?? x.where, place: x.place }) });
    }
  }
  return out.sort((a, b) => Date.parse(b.time) - Date.parse(a.time) || Number(!!b.story) - Number(!!a.story));
}

/** Marks what changed since the reader's last visit (kept in this browser only), and relabels days. */
const LATEST_JS = (updated) => `<script>
(function () {
  var KEY = 'ws-latest-seen', seen = null;
  try { seen = localStorage.getItem(KEY); } catch (e) {}
  var since = seen ? Date.parse(seen) : NaN, fresh = 0, divided = false;
  document.querySelectorAll('.tl li[data-time]').forEach(function (li) {
    var t = Date.parse(li.dataset.time);
    if (since && t > since) { li.classList.add('fresh'); fresh++; }
    else if (since && fresh && !divided) { var d = document.createElement('li'); d.className = 'divider'; d.textContent = 'Before your last visit'; li.parentNode.insertBefore(d, li); divided = true; }
  });
  if (fresh) { var c = document.getElementById('fresh'); c.textContent = fresh + ' new or updated since your last visit.'; c.hidden = false; }
  var today = new Date(), y = new Date(Date.now() - 864e5);
  document.querySelectorAll('h2[data-day]').forEach(function (h) {
    var d = new Date(h.dataset.day);
    if (d.toDateString() === today.toDateString()) h.textContent = 'Today';
    else if (d.toDateString() === y.toDateString()) h.textContent = 'Yesterday';
  });
  try { localStorage.setItem(KEY, ${JSON.stringify(updated ?? '')} || new Date().toISOString()); } catch (e) {}
})();
</script>`;

export function latestPage({ briefing, ed, site }) {
  const root = '../';
  const e = briefing.edition;
  const entries = latestEntries(briefing);
  const dayOf = (iso) => new Date(iso).toLocaleDateString('en-GB', { weekday: 'long', day: 'numeric', month: 'long', timeZone: 'Europe/Zurich' });
  const days = [];
  for (const x of entries) {
    const d = dayOf(x.time);
    if (days.at(-1)?.label !== d) days.push({ label: d, iso: x.time, items: [] });
    days.at(-1).items.push(x);
  }
  const row = (x) => {
    const tag = `<span class="tag">${x.updated ? 'Updated' : 'New'}</span>`;
    const head = x.story
      ? `<h3><a href="${root}${ed.dir}/s/${storySlug(x.story, x.i)}/">${esc(plain(x.title))}</a></h3>`
      : x.title
        ? `<h4>${rich(x.title)}</h4>`
        : '';
    const body = x.text ? `<p>${rich(x.text)}</p>` : '';
    const src = x.story ? '' : sourceLinks(x.links, x.tint, 'latest');
    return `<li class="${x.story ? 'is-story' : ''}" data-time="${esc(x.time)}" style="--t:${x.tint}"><div class="when">${localTime(x.time)}${tag}</div><div><span class="where">${esc(x.label)}</span>${head}${body}${src}</div></li>`;
  };
  const list = days.map((d) => `<h2 class="day" data-day="${esc(d.iso)}">${esc(d.label)}</h2><ol class="tl">${d.items.map(row).join('')}</ol>`).join('');
  const description = 'Everything in The World Synthesis live news, newest first.';
  return `${head({ title: 'Latest · The World Synthesis', description, url: `${site.base}/latest/`, image: `${site.base}/${ed.dir}/card.png`, type: 'website', root })}
<body>
${topbar(root, `<a class="date" href="${root}">Front page</a>`)}
<main class="edition latest-page">
<div class="masthead"><div>
<p class="kicker"><span class="live"><i></i>Live</span> Updated ${localTime(e.updated)} · ${localTime(e.updated, 'ago')}</p>
<h1>Latest</h1>
<p class="coverage">Everything in the live news, newest first: each story and short item at the time it appeared or last changed. <span id="fresh" hidden></span></p>
</div></div>
${list || '<p class="note">Nothing in the live news yet.</p>'}
</main>
${footer(root)}
${LOCAL_TIME_JS}
${LATEST_JS(e.updated)}
</body></html>`;
}

// ---------- plain text pages (how this is made, privacy) ----------

/** Minimal Markdown: # and ## headings, paragraphs, nested "- " lists, **bold**, *italic*, [links](url). */
function markdown(md) {
  const inline = (t) =>
    esc(t)
      .replace(/\[([^\]]+)\]\(([^)]+)\)/g, '<a href="$2">$1</a>')
      .replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>')
      .replace(/\*([^*]+)\*/g, '<em>$1</em>');
  const out = [];
  const stack = [];
  let para = [];
  const flushPara = () => {
    if (para.length) out.push(`<p>${inline(para.join(' '))}</p>`);
    para = [];
  };
  const closeTo = (depth) => {
    while (stack.length > depth) out.push(stack.pop() === 'li' ? '</li>' : '</ul>');
  };
  for (const raw of md.split('\n')) {
    const item = raw.match(/^(\s*)- (.*)$/);
    if (item) {
      flushPara();
      const depth = Math.floor(item[1].length / 2) * 2 + 2; // ul + li per level
      if (stack.length < depth - 1) {
        out.push('<ul>');
        stack.push('ul');
      } else closeTo(depth - 1);
      out.push(`<li>${inline(item[2])}`);
      stack.push('li');
      continue;
    }
    if (stack.length && raw.match(/^\s+\S/)) {
      out.push(` ${inline(raw.trim())}`);
      continue;
    }
    closeTo(0);
    const h = raw.match(/^(#{1,2}) (.*)$/);
    if (h) {
      flushPara();
      out.push(h[1] === '#' ? `<h1>${inline(h[2])}</h1>` : `<h2>${inline(h[2])}</h2>`);
    } else if (!raw.trim()) flushPara();
    else para.push(raw.trim());
  }
  flushPara();
  closeTo(0);
  return out.join('\n');
}

export function textPage({ md, slug, title, description, site, image }) {
  const root = '../';
  return `${head({ title: `${title} · The World Synthesis`, description, url: `${site.base}/${slug}/`, image, type: 'website', root })}
<body>
${topbar(root)}
<main class="prose">
${markdown(md)}
</main>
${footer(root)}
</body></html>`;
}
