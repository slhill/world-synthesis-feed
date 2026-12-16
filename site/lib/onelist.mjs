// The live list as one list of stories, as in the app. The live desk keeps the
// ranked stories and shorter items (under the radar, Switzerland, Vaud,
// Colombia, the round-up, business, science) in separate lists; the site shows
// them all the same way: a card on the front page and a page of their own.
import { t } from './i18n.mjs';
import { regionOf } from './regions.mjs';

const LABEL = {
  missing: 'Under the radar',
  swiss: 'Switzerland',
  local: 'Lausanne & Vaud',
  colombia: 'Colombia',
  roundup: 'Around the world',
  business: 'Business',
  science: 'Science',
};
export const SECTIONS = Object.keys(LABEL);

const en = (x, k) => x?._en?.[k] ?? x?.[k];

/** The region an item is coloured by, from its English fields. */
function itemRegion(x, section) {
  if (section === 'swiss' || section === 'local') return 'home';
  return regionOf({ kicker: en(x, 'where'), where: (x.countries ?? []).join(' ') || en(x, 'field'), place: x.place });
}

function asStory(x, section) {
  const label = t(LABEL[section]);
  const kicker =
    section === 'business' || section === 'science'
      ? [label, x.field].filter(Boolean).join(' · ')
      : section === 'missing' || section === 'roundup'
        ? x.where || label
        : [label, x.where && x.where !== label ? x.where : ''].filter(Boolean).join(' · ');
  const { text, why, evidence, field, ...rest } = x;
  return {
    ...rest,
    section,
    region: itemRegion(x, section),
    kicker,
    status: section === 'missing' ? label : undefined,
    // Items written before every item had a headline: the place stands in.
    title: x.title || x.where || label,
    facts: [text, why, evidence].filter(Boolean),
  };
}

/** Every item of the live list in "stories", in reading order; the item lists left empty. Call after setLang. */
export function oneList(b) {
  const stories = b.stories.map((s) => ({ ...s, section: 'stories' }));
  const seen = new Set(stories.map((s) => s.id).filter(Boolean));
  const out = { ...b, stories };
  for (const section of SECTIONS) {
    for (const x of b[section] ?? []) {
      if (x.id && seen.has(x.id)) continue;
      if (x.id) seen.add(x.id);
      stories.push(asStory(x, section));
    }
    out[section] = [];
  }
  return out;
}

const timeOf = (s) => Date.parse(s.updated ?? s.published ?? '') || 0;

/** [story, index] pairs, newest first; at the same time, the editors' order. */
export function newestFirst(stories) {
  return stories.map((s, i) => [s, i]).sort((a, z) => timeOf(z[0]) - timeOf(a[0]) || a[1] - z[1]);
}
