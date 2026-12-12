// Assigns each item to a world region, for colour-coding.
// A copy of the app's src/lib/regions.ts: keep the two in step.

export const REGION_LABEL = {
  europe: 'Europe',
  mena: 'Middle East & N. Africa',
  africa: 'Africa',
  asia: 'Asia',
  americas: 'Americas',
  oceania: 'Oceania & Pacific',
  home: 'Switzerland',
  world: 'World',
};

export const PALETTE = {
  dark: {
    bg: '#07080B', surface: '#111318', elevated: '#191C23', ink: '#F3F4F6', muted: '#A3A9B5', faint: '#6B7280',
    rule: '#22252D', accent: '#6B93FF', sphere: '#0C1018', land: '#1E222B', landStroke: '#2C313C', grid: '#151a24',
    region: { europe: '#6B93FF', mena: '#FF7A59', africa: '#FFB938', asia: '#B98CFF', americas: '#33D6A6', oceania: '#4CC9F0', home: '#FF5470', world: '#A3A9B5' },
  },
  light: {
    bg: '#F4F5F8', surface: '#FFFFFF', elevated: '#FFFFFF', ink: '#0B0D12', muted: '#545B68', faint: '#8A909C',
    rule: '#E3E5EA', accent: '#2F5BEA', sphere: '#E9EDF4', land: '#D5DAE3', landStroke: '#F4F5F8', grid: '#e1e6ee',
    region: { europe: '#2F5BEA', mena: '#E0502C', africa: '#C98300', asia: '#7A45E0', americas: '#0E9C74', oceania: '#1689B5', home: '#E0294A', world: '#545B68' },
  },
};

// Checked in order, so "north africa" wins over "africa", and so on.
const KEYWORDS = [
  ['home', ['switzerland', 'swiss', 'lausanne', 'vaud', 'geneva', 'bern', 'zurich']],
  ['mena', ['middle east', 'north africa', 'maghreb', 'gulf', 'levant', 'israel', 'palestin', 'gaza', 'iran', 'iraq', 'syria', 'lebanon', 'yemen', 'saudi', 'turkey', 'turkish', 'egypt', 'libya', 'arab', 'emirati', 'qatar']],
  ['africa', ['africa', 'sahel', 'nigeria', 'congo', 'kenya', 'ethiopia', 'sudan', 'somalia', 'ghana', 'senegal', 'mali', 'uganda', 'mozambique', 'angola', 'congolese']],
  ['oceania', ['oceania', 'pacific islands', 'australia', 'new zealand', 'fiji', 'papua new guinea']],
  ['asia', ['asia', 'india', 'pakistan', 'bangladesh', 'china', 'chinese', 'japan', 'korea', 'taiwan', 'indonesia', 'papua', 'philippines', 'filipino', 'vietnam', 'thailand', 'thai ', 'myanmar', 'afghanistan', 'afghan', 'kazakh', 'uzbek', 'singapore']],
  ['americas', ['america', 'latin', 'caribbean', 'mexico', 'mexican', 'brazil', 'colombia', 'venezuela', 'argentin', 'chile', 'peru', 'canada', 'canadian', 'united states', 'us ·', 'haiti', 'cuba']],
  ['europe', ['europe', ' eu ', 'germany', 'german', 'france', 'french', ' uk ', 'britain', 'british', 'italy', 'italian', 'spain', 'spanish', 'poland', 'polish', 'ukrain', 'russia', 'balkan', 'serbia', 'nordic', 'baltic', 'caucasus', 'armenia', 'georgia', 'eston', 'latvia', 'lithuania', 'finland', 'finnish', 'swed', 'norw', 'danish', 'denmark', 'dutch', 'netherlands', 'belgi', 'austria', 'czech', 'hungar', 'romania', 'greek', 'greece', 'portug', 'irish', 'ireland']],
];

function fromText(text) {
  if (!text) return null;
  const t = ` ${text.toLowerCase()} `;
  for (const [region, words] of KEYWORDS) if (words.some((w) => t.includes(w))) return region;
  return null;
}

function fromPlace(p) {
  if (!p) return null;
  const { lon, lat } = p;
  if (lon >= 5.9 && lon <= 10.5 && lat >= 45.8 && lat <= 47.8) return 'home';
  if (lon < -25) return 'americas';
  if (lat < -10 && lon > 110) return 'oceania';
  if (lat > 35 && lon > -25 && lon < 60) return 'europe';
  if (lon >= 25 && lon <= 63 && lat >= 12 && lat <= 42) return 'mena';
  if (lat >= 20 && lat <= 37 && lon >= -17 && lon <= 35) return 'mena';
  if (lat < 20 && lon >= -20 && lon <= 52) return 'africa';
  if (lon > 60) return 'asia';
  return null;
}

export function regionOf({ kicker, where, place } = {}) {
  return fromText(kicker) ?? fromText(where) ?? fromPlace(place) ?? 'world';
}
