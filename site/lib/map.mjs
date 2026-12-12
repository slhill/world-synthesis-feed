// Draws the close-up locator map for a story or item as an SVG string, the same
// way the app's LocatorMap does: an orthographic view centred on the place, the
// main countries in the region colour, neighbours involved in a lighter tint.
import { createRequire } from 'node:module';
import { geoGraticule10, geoOrthographic, geoPath } from 'd3-geo';
import { feature } from 'topojson-client';

const require = createRequire(import.meta.url);
const ATLAS = {
  '50m': require('world-atlas/countries-50m.json'),
  '110m': require('world-atlas/countries-110m.json'),
};
const cache = {};
function countries(res) {
  cache[res] ??= feature(ATLAS[res], ATLAS[res].objects.countries).features;
  return cache[res];
}

const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const r1 = (n) => Math.round(n * 10) / 10;

/**
 * @param place  the item's place ({lon, lat, label, span, highlight, secondary, extra})
 * @param opts   width, height: the drawing; cx, cy: where the place sits in it;
 *               box: the size the span should fit; tint, pal: colours;
 *               fade: edges that fade into the background ('left', 'bottom', 'top');
 *               labels: whether to draw place names; fontSize.
 */
export function locatorSvg(place, opts) {
  const { width, height, tint, pal } = opts;
  const cx = opts.cx ?? width / 2;
  const cy = opts.cy ?? height / 2;
  const box = opts.box ?? Math.min(width, height);
  const span = Math.max(3, Math.min(place.span ?? 20, 120));
  const half = ((span / 2) * Math.PI) / 180;
  const scale = opts.scale ?? box / 2 / Math.sin(Math.min(half, Math.PI / 2));
  const proj = geoOrthographic().rotate([-place.lon, -place.lat]).scale(scale).translate([cx, cy]).clipAngle(90);
  const path = geoPath(proj);
  const hi = new Set(place.highlight ?? []);
  const sec = new Set(place.secondary ?? []);
  const fontSize = opts.fontSize ?? 18;
  const fade = opts.fade ?? [];

  const land = [];
  for (const f of countries(span <= 40 ? '50m' : '110m')) {
    const d = path(f);
    if (!d) continue;
    const name = f.properties?.name;
    const lit = opts.lit?.[name];
    const fill = lit ?? (hi.has(name) || sec.has(name) ? tint : pal.land);
    const op = lit ? 0.9 : hi.has(name) ? 0.9 : sec.has(name) ? 0.38 : 1;
    land.push(`<path d="${d}" fill="${fill}" fill-opacity="${op}" stroke="${pal.landStroke}" stroke-width="0.6"/>`);
  }
  const grid = path(geoGraticule10()) ?? '';
  const sphere = path({ type: 'Sphere' }) ?? '';

  const marks = [];
  const label = (lon, lat, text, main) => {
    const xy = proj([lon, lat]);
    if (!xy || xy[0] < 0 || xy[0] > width || xy[1] < 0 || xy[1] > height) return;
    const [x, y] = xy.map(r1);
    const color = main ? tint : pal.muted;
    marks.push(
      main
        ? `<circle cx="${x}" cy="${y}" r="${fontSize * 1.1}" fill="${tint}" fill-opacity="0.22"/><circle cx="${x}" cy="${y}" r="${fontSize * 0.42}" fill="${pal.bg}" stroke="${tint}" stroke-width="${fontSize * 0.17}"/>`
        : `<circle cx="${x}" cy="${y}" r="${fontSize * 0.3}" fill="${color}"/>`,
    );
    if (opts.labels !== false && text) {
      const fs = main ? fontSize : fontSize * 0.85;
      const right = x < width - fs * 9;
      const tx = right ? x + fs * 0.9 : x - fs * 0.9;
      marks.push(
        `<text x="${tx}" y="${y + fs * 0.35}" font-family="Inter" font-weight="${main ? 600 : 400}" font-size="${fs}" fill="${main ? pal.ink : pal.muted}" text-anchor="${right ? 'start' : 'end'}" stroke="${pal.bg}" stroke-width="${fs * 0.22}" stroke-linejoin="round" paint-order="stroke">${esc(text)}</text>`,
      );
    }
  };
  if (opts.marker !== false) {
    for (const e of place.extra ?? []) label(e.lon, e.lat, e.label, false);
    label(place.lon, place.lat, place.label, true);
  }

  const grads = [];
  const overlays = [];
  const stops = (id, x1, y1, x2, y2, from) =>
    `<linearGradient id="${id}" x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}"><stop offset="0" stop-color="${pal.bg}" stop-opacity="1"/><stop offset="${from}" stop-color="${pal.bg}" stop-opacity="0"/></linearGradient>`;
  if (fade.includes('left')) {
    grads.push(stops('fl', 0, 0, 1, 0, opts.fadeLeft ?? 0.5));
    overlays.push(`<rect width="${width}" height="${height}" fill="url(#fl)"/>`);
  }
  if (fade.includes('bottom')) {
    grads.push(stops('fb', 0, 1, 0, 0, opts.fadeBottom ?? 0.35));
    overlays.push(`<rect width="${width}" height="${height}" fill="url(#fb)"/>`);
  }
  if (fade.includes('top')) {
    grads.push(stops('ft', 0, 0, 0, 1, 0.2));
    overlays.push(`<rect width="${width}" height="${height}" fill="url(#ft)"/>`);
  }

  return [
    `<svg xmlns="http://www.w3.org/2000/svg" width="${width}" height="${height}" viewBox="0 0 ${width} ${height}"${opts.attrs ? ' ' + opts.attrs : ''}>`,
    grads.length ? `<defs>${grads.join('')}</defs>` : '',
    opts.background === false ? '' : `<rect width="${width}" height="${height}" fill="${pal.bg}"/>`,
    `<path d="${sphere}" fill="${pal.sphere}"${opts.scale ? ` stroke="${pal.accent}" stroke-opacity="0.45" stroke-width="2"` : ''}/>`,
    `<path d="${grid}" fill="none" stroke="${pal.grid}" stroke-width="0.8"/>`,
    land.join(''),
    marks.join(''),
    overlays.join(''),
    `</svg>`,
  ].join('');
}
