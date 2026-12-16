// Share images, rendered with Satori (layout and type) and resvg (to PNG):
//   card.png   1200 x 630, the link preview (Open Graph / X / Bluesky / WhatsApp / iMessage)
//   share.png  1080 x 1350, a portrait image to post on its own (Instagram, Threads, stories)
//   map.png    1600 x 800, the hero map on the story's web page
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { Resvg } from '@resvg/resvg-js';
import satori from 'satori';

import { locatorSvg } from './map.mjs';
import { PALETTE, REGION_LABEL, regionOf } from './regions.mjs';

const pal = PALETTE.dark;
const fontFile = (f) => fileURLToPath(new URL(`../fonts/${f}`, import.meta.url));
const FONT_FILES = ['Inter_400Regular.ttf', 'Inter_600SemiBold.ttf', 'InterTight_700Bold.ttf', 'InterTight_800ExtraBold.ttf'].map(fontFile);
const FONTS = [
  { name: 'Inter', data: readFileSync(FONT_FILES[0]), weight: 400, style: 'normal' },
  { name: 'Inter', data: readFileSync(FONT_FILES[1]), weight: 600, style: 'normal' },
  { name: 'Inter Tight', data: readFileSync(FONT_FILES[2]), weight: 700, style: 'normal' },
  { name: 'Inter Tight', data: readFileSync(FONT_FILES[3]), weight: 800, style: 'normal' },
];

const cap = (s) => s.charAt(0).toUpperCase() + s.slice(1);

export const plain = (s) => String(s ?? '').replace(/\*\*([^*]+)\*\*/g, '$1').replace(/\*([^*]+)\*/g, '$1');

/** Cuts text at a word boundary so it fits a fixed layout. */
export function clip(s, n) {
  s = plain(s).trim();
  if (s.length <= n) return s;
  const cut = s.slice(0, n - 1);
  return cut.slice(0, Math.max(cut.lastIndexOf(' '), n * 0.6)).replace(/[\s,;:.–-]+$/, '') + '…';
}

function png(svg, width) {
  return new Resvg(svg, {
    fitTo: { mode: 'width', value: width },
    font: { fontFiles: FONT_FILES, loadSystemFonts: false, defaultFontFamily: 'Inter' },
  })
    .render()
    .asPng();
}

const dataUri = (buf) => `data:image/png;base64,${buf.toString('base64')}`;

// A tiny element builder for Satori: h('div', style, ...children).
function h(type, style, ...children) {
  const kids = children.flat().filter((c) => c !== null && c !== undefined && c !== false && c !== '');
  return { type, props: { style: { display: 'flex', ...style }, children: kids.length === 1 ? kids[0] : kids } };
}
const img = (src, width, height, style = {}) => ({ type: 'img', props: { src, width, height, style } });

function wordmark(size) {
  return h(
    'div',
    { fontFamily: 'Inter Tight', fontWeight: 800, fontSize: size, color: pal.ink, letterSpacing: -size * 0.03, alignItems: 'center' },
    'World',
    h('div', { width: size * 0.22, height: size * 0.22, borderRadius: size, background: pal.accent, margin: `0 ${size * 0.08}px` }),
    'Synthesis',
  );
}

function chip(text, tint, size) {
  return h(
    'div',
    { alignItems: 'center', fontFamily: 'Inter', fontWeight: 600, fontSize: size, color: tint, letterSpacing: size * 0.06, textTransform: 'uppercase' },
    h('div', { width: size * 0.55, height: size * 0.55, borderRadius: size, background: tint, marginRight: size * 0.55 }),
    text,
  );
}

function headlineSize(text, sizes) {
  const n = text.length;
  return n <= 55 ? sizes[0] : n <= 80 ? sizes[1] : sizes[2];
}

/** What a story is about, for the chip: "Europe · Germany". */
export function storyKicker(story) {
  return story.kicker || REGION_LABEL[regionOf({ place: story.place })];
}

async function render(tree, width, height) {
  const svg = await satori(tree, { width, height, fonts: FONTS });
  return png(svg, width);
}

function viewDots(views, size) {
  const regions = [...new Set((views ?? []).map((v) => regionOf({ kicker: v.who })))];
  return h(
    'div',
    { alignItems: 'center' },
    regions.map((r, i) =>
      h('div', { width: size, height: size, borderRadius: size, background: pal.region[r], marginLeft: i ? -size * 0.25 : 0, border: `${size * 0.14}px solid ${pal.bg}` }),
    ),
  );
}

export async function storyCards({ story, date, host }) {
  const region = story.region ?? regionOf({ kicker: story.kicker, place: story.place });
  const tint = pal.region[region];
  const title = clip(story.title, 110);
  const kicker = clip(storyKicker(story), 40);
  const views = story.views ?? [];
  const nRegions = new Set(views.map((v) => regionOf({ kicker: v.who }))).size;
  const seen = views.length ? `How ${views.length} outlets in ${nRegions} ${nRegions === 1 ? 'region' : 'regions'} see it` : 'Read the full story';
  const place = story.place ?? { lon: 10, lat: 20, span: 120 };

  // Link preview, 1200 x 630.
  const mapW = 820;
  const cardMap = png(
    locatorSvg(place, { width: mapW, height: 630, cx: mapW * 0.6, cy: 315, box: 560, tint, pal, fade: ['left'], fadeLeft: 0.55, fontSize: 22 }),
    mapW,
  );
  const tSize = headlineSize(title, [66, 56, 48]);
  const card = await render(
    h(
      'div',
      { width: 1200, height: 630, background: pal.bg, position: 'relative', fontFamily: 'Inter', color: pal.ink },
      img(dataUri(cardMap), mapW, 630, { position: 'absolute', right: 0, top: 0 }),
      h(
        'div',
        { position: 'absolute', left: 64, top: 52, bottom: 52, width: 700, flexDirection: 'column', justifyContent: 'space-between' },
        h('div', { alignItems: 'center' }, wordmark(30), h('div', { marginLeft: 20, fontSize: 22, color: pal.muted }, date)),
        h(
          'div',
          { flexDirection: 'column' },
          chip(kicker, tint, 20),
          h(
            'div',
            { marginTop: 18, fontFamily: 'Inter Tight', fontWeight: 800, fontSize: tSize, lineHeight: 1.04, letterSpacing: -tSize * 0.025 },
            title,
          ),
        ),
        h('div', { alignItems: 'center', fontSize: 22, color: pal.muted }, viewDots(views, 26), h('div', { marginLeft: 14 }, `${seen}  →`)),
      ),
    ),
    1200,
    630,
  );

  // Portrait post, 1080 x 1350.
  const sMap = png(
    locatorSvg(place, { width: 1080, height: 760, cx: 540, cy: 360, box: 640, tint, pal, fade: ['bottom', 'top'], fadeBottom: 0.45, fontSize: 26 }),
    1080,
  );
  const pTitle = clip(story.title, 100);
  const pSize = headlineSize(pTitle, [76, 66, 58]);
  const quotes = views.slice(0, views.length > 3 ? 3 : views.length).map((v) => ({
    who: clip(v.who.replace(/:\s*$/, ''), 48),
    view: cap(clip(v.view, 105)),
    tint: pal.region[regionOf({ kicker: v.who })],
  }));
  const dek = !quotes.length && story.dek ? clip(story.dek, 170) : null;
  const share = await render(
    h(
      'div',
      { width: 1080, height: 1350, background: pal.bg, position: 'relative', fontFamily: 'Inter', color: pal.ink },
      img(dataUri(sMap), 1080, 760, { position: 'absolute', left: 0, top: 0 }),
      h('div', { position: 'absolute', left: 72, top: 64, right: 72, alignItems: 'center', justifyContent: 'space-between' }, wordmark(36), h('div', { fontSize: 26, color: pal.muted }, date)),
      h(
        'div',
        { position: 'absolute', left: 72, right: 72, top: 600, bottom: 64, flexDirection: 'column', justifyContent: 'space-between' },
        h(
          'div',
          { flexDirection: 'column' },
          chip(kicker, tint, 24),
          h('div', { marginTop: 20, fontFamily: 'Inter Tight', fontWeight: 800, fontSize: pSize, lineHeight: 1.03, letterSpacing: -pSize * 0.025 }, pTitle),
          dek && h('div', { marginTop: 24, fontSize: 32, lineHeight: 1.35, color: pal.muted }, dek),
          quotes.length &&
            h(
              'div',
              { flexDirection: 'column', marginTop: 34 },
              quotes.map((q, i) =>
                h(
                  'div',
                  { marginTop: i ? 20 : 0, paddingLeft: 22, borderLeft: `5px solid ${q.tint}`, flexDirection: 'column' },
                  h('div', { fontSize: 22, fontWeight: 600, color: q.tint, letterSpacing: 0.4 }, q.who),
                  h('div', { marginTop: 4, fontSize: 27, lineHeight: 1.3, color: pal.ink }, q.view),
                ),
              ),
            ),
        ),
        h(
          'div',
          { alignItems: 'center', justifyContent: 'space-between', fontSize: 24, color: pal.muted, borderTop: `2px solid ${pal.rule}`, paddingTop: 22 },
          h('div', {}, 'The world, read in its own languages'),
          h('div', { color: pal.ink, fontWeight: 600 }, host),
        ),
      ),
    ),
    1080,
    1350,
  );

  // Hero map for the web page, 1600 x 800 (shown at half size on most screens).
  const hero = png(locatorSvg(place, { width: 1600, height: 800, box: 700, tint, pal, fade: ['bottom'], fadeBottom: 0.4, fontSize: 28 }), 1600);

  return { card, share, hero };
}

/** The globe for an edition's front page: every story's countries lit in its region colour. */
export function editionGlobe(briefing) {
  const { lit, centre } = litCountries(briefing);
  return png(locatorSvg(centre, { width: 900, height: 900, scale: 430, tint: pal.accent, pal, lit, marker: false, background: false }), 900);
}

function litCountries(briefing) {
  const lit = {};
  for (const st of briefing.stories) {
    const t = pal.region[st.region ?? regionOf({ kicker: st.kicker, place: st.place })];
    for (const n of st.place?.highlight ?? []) lit[n] ??= t;
  }
  const lead = briefing.stories[0]?.place ?? { lon: 15, lat: 25 };
  return { lit, centre: { lon: lead.lon, lat: Math.max(-35, Math.min(45, lead.lat)) } };
}

/** Link preview for a whole edition: the masthead and the top headlines. */
export async function editionCard({ briefing, date, host }) {
  const lines = (briefing.headlines?.length ? briefing.headlines.map((x) => x.text) : briefing.stories.map((s) => s.title)).slice(0, 4);
  const { lit, centre } = litCountries(briefing);
  const map = png(
    locatorSvg(centre, { width: 560, height: 630, cx: 370, cy: 315, scale: 300, tint: pal.accent, pal, lit, marker: false, fade: ['left'], fadeLeft: 0.3 }),
    560,
  );
  return render(
    h(
      'div',
      { width: 1200, height: 630, background: pal.bg, position: 'relative', fontFamily: 'Inter', color: pal.ink },
      img(dataUri(map), 560, 630, { position: 'absolute', right: 0, top: 0 }),
      h(
        'div',
        { position: 'absolute', left: 64, top: 52, bottom: 52, width: 740, flexDirection: 'column', justifyContent: 'space-between' },
        h('div', { flexDirection: 'column' }, wordmark(40), h('div', { marginTop: 10, fontSize: 24, color: pal.muted }, date)),
        h(
          'div',
          { flexDirection: 'column' },
          lines.map((t, i) =>
            h(
              'div',
              { marginTop: i ? 16 : 0, alignItems: 'flex-start' },
              h('div', { fontFamily: 'Inter Tight', fontWeight: 800, fontSize: 30, color: pal.accent, width: 52 }, String(i + 1).padStart(2, '0')),
              h('div', { fontSize: 28, lineHeight: 1.25, flex: 1 }, clip(t, 82)),
            ),
          ),
        ),
        h('div', { fontSize: 22, color: pal.muted }, briefing.edition.coverage ?? 'The world press, in its own languages'),
      ),
    ),
    1200,
    630,
  );
}
