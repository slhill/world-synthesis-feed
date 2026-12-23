#!/usr/bin/env python3
"""Keeps the live story list (live/briefing.json) in order.

The live desk and the morning paper edit live/briefing.json, then run one of:

  python3 tools/live.py finish          stamp times, keep update histories, retire stale
                                        stories, check everything, point index.json at it
  python3 tools/live.py adopt <date> [<published>]
                                        merge the morning paper <date>/briefing.json into
                                        the live list (gives its stories ids), then finish
  python3 tools/live.py people <file>   add the daily people's run (stories about people, a
                                        follow-up, connections) from a file, then finish
  python3 tools/live.py check           only check; changes nothing

All commands print what they did. On any error they print it, change nothing and exit 1.

live/briefing.json has the same shape as a day's briefing.json, so the app and the
website show it with the same code. Its "stories" are ranked, most important first.
Every story and every item in missing, business, science, roundup, swiss, local and
colombia carries "id", "published" and "updated" (ISO 8601 UTC); stories may carry
"whats_new" and "updates". Photos live in live/images/.

Times are filled in here, by comparing with the last published version (git HEAD), so
the desk never has to get them right by hand:
  - an item that is new gets published = updated = now;
  - an item whose content changed gets updated = now;
  - when a story's whats_new changes, the old one moves into "updates" (newest first, 8 at most).
Stories not updated for RETIRE_HOURS move to archive/<date>.json; short items are dropped
after ITEM_HOURS (the morning papers keep them). Stories about people stay LIFE_HOURS, and the
newest LIFE_KEEP of them up to LIFE_MAX_HOURS, so the list is never without one.
"""
import copy
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIVE = os.path.join(ROOT, 'live')
LIVE_JSON = os.path.join(LIVE, 'briefing.json')
ARCHIVE = os.path.join(ROOT, 'archive')
INDEX = os.path.join(ROOT, 'index.json')

RETIRE_HOURS = 36       # a story nobody has updated for this long leaves the live list
LIFE_HOURS = 48         # a story about people, or a follow-up, stays this long…
LIFE_KEEP = 3           # …and the newest few stay on until others replace them…
LIFE_MAX_HOURS = 96     # …but never longer than this
MIN_OPENED = 8          # articles the daily people's run must open and judge before it may publish
ITEM_HOURS = 36         # short items (roundup, business, science…) are kept this long
PANEL_HOURS = 72        # Swiss, Lausanne & Vaud and Colombia items move more slowly
MAX_STORIES = 30        # news stories; stories about people and follow-ups come on top
MAX_SPECIAL = 10
MAX_UPDATES = 8
IMAGE_DAYS = 14         # photos no longer used are deleted after this many days

ITEM_LISTS = ['missing', 'business', 'science', 'roundup', 'swiss', 'local', 'colombia']
PANELS = {'swiss', 'local', 'colombia'}
# Not news: changing these does not mark a story as updated (re-ranking, a new photo or map, its region,
# a mark on words already there, a connection to another story).
TIME_KEYS = {'published', 'updated', 'updates', 'corrected', 'score', 'image', 'place', 'region', 'kind', 'marks', 'connection', 'contrast', 'trend', 'no_photo'}
MARK_KINDS = {'disputed', 'told', 'unknown'}
HEADLINES = 6           # the biggest stories open the list; a story about people comes after them
# The world regions the app balances the big stories across and colours stories by.
REGIONS = {'europe', 'mena', 'africa', 'asia', 'americas', 'oceania', 'home', 'world'}
# The region of a story that carries none, from the first country its map highlights (Natural Earth names).
REGION_OF = {c.strip(): r for r, names in {
    'home': 'Switzerland',
    'europe': 'Albania, Andorra, Armenia, Austria, Azerbaijan, Belarus, Belgium, Bosnia and Herz., Bulgaria, Croatia, Cyprus, Czechia, Denmark, '
              'Estonia, Finland, France, Georgia, Germany, Greece, Hungary, Iceland, Ireland, Italy, Kosovo, Latvia, Liechtenstein, Lithuania, Luxembourg, '
              'Macedonia, North Macedonia, Malta, Moldova, Monaco, Montenegro, N. Cyprus, Netherlands, Norway, Poland, Portugal, Romania, Russia, San Marino, '
              'Serbia, Slovakia, Slovenia, Spain, Sweden, Ukraine, United Kingdom, Vatican',
    'mena': 'Algeria, Bahrain, Egypt, Iran, Iraq, Israel, Jordan, Kuwait, Lebanon, Libya, Morocco, Oman, Palestine, Qatar, Saudi Arabia, Syria, Tunisia, '
            'Turkey, United Arab Emirates, W. Sahara, Yemen',
    'africa': "Angola, Benin, Botswana, Burkina Faso, Burundi, Cabo Verde, Cameroon, Central African Rep., Chad, Comoros, Congo, Côte d'Ivoire, "
              'Dem. Rep. Congo, Djibouti, Eq. Guinea, Eritrea, Ethiopia, Gabon, Gambia, Ghana, Guinea, Guinea-Bissau, Kenya, Lesotho, Liberia, Madagascar, '
              'Malawi, Mali, Mauritania, Mauritius, Mozambique, Namibia, Niger, Nigeria, Rwanda, S. Sudan, São Tomé and Principe, Senegal, Seychelles, '
              'Sierra Leone, Somalia, Somaliland, South Africa, Sudan, Tanzania, Togo, Uganda, Zambia, Zimbabwe, eSwatini',
    'asia': 'Afghanistan, Bangladesh, Bhutan, Brunei, Cambodia, China, Hong Kong, India, Indonesia, Japan, Kazakhstan, Kyrgyzstan, Laos, Macao, Malaysia, '
            'Maldives, Mongolia, Myanmar, Nepal, North Korea, Pakistan, Philippines, Singapore, South Korea, Sri Lanka, Taiwan, Tajikistan, Thailand, '
            'Timor-Leste, Turkmenistan, Uzbekistan, Vietnam',
    'americas': 'Antigua and Barb., Argentina, Bahamas, Barbados, Belize, Bolivia, Brazil, Canada, Chile, Colombia, Costa Rica, Cuba, Dominica, '
                'Dominican Rep., Ecuador, El Salvador, Greenland, Grenada, Guatemala, Guyana, Haiti, Honduras, Jamaica, Mexico, Nicaragua, Panama, Paraguay, '
                'Peru, Puerto Rico, Saint Lucia, St. Kitts and Nevis, St. Vin. and Gren., Suriname, Trinidad and Tobago, United States of America, Uruguay, Venezuela',
    'oceania': 'Australia, Cook Is., Fiji, Fr. Polynesia, Guam, Kiribati, Marshall Is., Micronesia, N. Mariana Is., Nauru, New Caledonia, New Zealand, '
               'Niue, Palau, Papua New Guinea, Samoa, American Samoa, Solomon Is., Tonga, Tuvalu, Vanuatu',
}.items() for c in names.split(', ')}
WEEKDAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
MONTHS = 'January February March April May June July August September October November December'.split()
DATED = re.compile(r'\b(' + '|'.join(WEEKDAYS) + r'),? (\d{1,2}) (' + '|'.join(MONTHS) + r')\b(?: (\d{4}))?')
ID_RE = re.compile(r'^[a-z0-9]+(-[a-z0-9]+)*$')
ISO_RE = re.compile(r'^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(:\d{2})?Z$')
STOP = set('a an the of in on at to for and or but as by with from after over into is are was were be '
           'its it this that their his her says say said new more than'.split())


def now_iso():
    return dt.datetime.now(dt.timezone.utc).replace(second=0, microsecond=0).strftime('%Y-%m-%dT%H:%M:00Z')


def parse(iso):
    try:
        return dt.datetime.strptime(iso.replace('Z', ''), '%Y-%m-%dT%H:%M:%S' if iso.count(':') == 2 else '%Y-%m-%dT%H:%M').replace(tzinfo=dt.timezone.utc)
    except Exception:
        return None


def load(path, default=None):
    if not os.path.exists(path):
        return default
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def save(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write('\n')
    os.replace(tmp, path)


def published_version():
    """live/briefing.json as last committed, or an empty list."""
    try:
        out = subprocess.run(['git', 'show', 'HEAD:live/briefing.json'], cwd=ROOT, capture_output=True, check=True)
        return json.loads(out.stdout.decode('utf-8'))
    except Exception:
        return {}


def slug(text, taken):
    t = unicodedata.normalize('NFKD', text or '').encode('ascii', 'ignore').decode().lower()
    words = [w for w in re.findall(r'[a-z0-9]+', t) if w not in STOP and (len(w) > 1 or w.isdigit())][:6] or ['story']
    base = '-'.join(words)
    s, n = base, 2
    while s in taken:
        s, n = f'{base}-{n}', n + 1
    taken.add(s)
    return s


def content(item, ignore=TIME_KEYS):
    return json.dumps({k: v for k, v in item.items() if k not in ignore}, sort_keys=True, ensure_ascii=False)


# A new photo or a new ranking is not news for a story, but it is a new version of the list.
VERSION_IGNORE = {'published', 'updated', 'updates'}


def empty_live():
    return {'edition': {'title': 'The World Synthesis', 'tagline': 'A live reading of the world press, in its own languages',
                        'date_long': 'Live', 'edition_label': 'Live'},
            'stories': [], **{k: [] for k in ITEM_LISTS}}


# ---------- checks ----------

def check_notes(it, label, ids):
    """Marks and the connection sit on exact words of the story, and lead to stories that exist."""
    errs = []
    text = '\n'.join(it.get('facts') or [it.get('text') or ''])
    marks = it.get('marks') or []
    if len(marks) > 3:
        errs.append(f'{label}: {len(marks)} marks; at most 3')
    link = it.get('connection')
    for name, m in [('mark', m) for m in marks] + ([('connection', link)] if link else []):
        words = m.get('words') or ''
        if not words or text.count(words) != 1:
            errs.append(f'{label}: the {name} words "{words}" must appear in the text exactly once (found {text.count(words) if words else 0})')
        if not m.get('note'):
            errs.append(f'{label}: the {name} on "{words}" needs a "note"')
        if name == 'mark' and m.get('kind') not in MARK_KINDS:
            errs.append(f'{label}: a mark\'s "kind" must be one of {", ".join(sorted(MARK_KINDS))}')
    if link:
        if not link.get('links'):
            errs.append(f'{label}: the connection needs the article that makes it, in "links"')
        if not link.get('to') and not link.get('at'):
            errs.append(f'{label}: the connection needs "to" (story ids) or "at" (places)')
        for i in link.get('to') or []:
            if i not in ids or i == it.get('id'):
                errs.append(f'{label}: the connection leads to "{i}", which is not another story in the live list')
    return errs


def check_contrast(it, label):
    """Two or three sides that say different things, short enough for one line each on a story's card."""
    c = it.get('contrast')
    if c is None:
        return []
    if not isinstance(c, list) or not 2 <= len(c) <= 3:
        return [f'{label}: "contrast" needs two or three sides']
    errs = []
    for side in c:
        who, says = side.get('who') or '', side.get('says') or ''
        if not who or len(who) > 28:
            errs.append(f'{label}: a contrast\'s "who" must be 1–28 characters ("{who}")')
        if not says or len(says) > 90:
            errs.append(f'{label}: a contrast\'s "says" must be 1–90 characters ("{says}" has {len(says)})')
    return errs


def check_trend(it, label):
    """Which way something is moving: one sentence, and the dated figures it rests on. The app draws the chart."""
    tr = it.get('trend')
    if tr is None:
        return []
    errs = []
    for k, most in (('text', 110), ('what', 70), ('source', 80)):
        if not tr.get(k) or len(tr[k]) > most:
            errs.append(f'{label}: the trend\'s "{k}" must be 1–{most} characters')
    if not str(tr.get('url', '')).startswith('http'):
        errs.append(f'{label}: the trend needs the "url" of the source its figures come from')
    if tr.get('kind') not in ('count', 'level'):
        errs.append(f'{label}: the trend\'s "kind" must be "count" (new cases, deaths or arrivals in each period) or "level" (a price, a rate, a stock)')
    pts = tr.get('points') or []
    days = []
    for p in pts:
        t = parse(str(p.get('date', '')) + 'T00:00')
        if t is None or not isinstance(p.get('y'), (int, float)) or isinstance(p.get('y'), bool):
            errs.append(f'{label}: each trend point needs a "date" like 2026-12-15 (the last day its figure covers) and a number "y"')
            return errs
        days.append(t)
    if len(pts) < 3:
        errs.append(f'{label}: a trend needs at least three dated figures; this has {len(pts)}')
        return errs
    gaps = [(b - a).days for a, b in zip(days, days[1:])]
    if min(gaps) <= 0:
        errs.append(f'{label}: the trend\'s points must be in date order, one per date')
    elif tr.get('kind') == 'count':
        if max(gaps) > 1.25 * min(gaps):
            errs.append(f'{label}: counts can only be compared over periods of the same length; these are {gaps} days apart')
        ys = [p['y'] for p in pts]
        if len(ys) > 3 and all(b > a for a, b in zip(ys, ys[1:])) and re.search(r'\b(total|cumulative|so far|since)\b', tr.get('what') or '', re.I):
            errs.append(f'{label}: a running total only ever rises; give what is new in each period')
    return errs


# Openings that describe coverage instead of saying what someone holds.
EMPTY_VIEW = re.compile(r'^\W*(stress(es)?|reports?|leads?|frames?|headlines?|notes?|highlights?|carries|relies|track|focus(es)?)\b', re.I)


def empty_views(live, before):
    """Views in new or changed stories that seem to describe coverage; printed as a reminder, never an error."""
    old = {s.get('id'): json.dumps(s.get('views')) for s in before.get('stories') or []}
    return [f'{s["id"]}: {v.get("who", "")} {v.get("view", "")[:70]}…'
            for s in live['stories'] if old.get(s.get('id')) != json.dumps(s.get('views'))
            for v in s.get('views') or [] if EMPTY_VIEW.match(v.get('view') or '')]


def big_news_first(live):
    """The biggest stories open the list; stories about people and follow-ups are spread among the rest,
    the first one just below the headlines and never two in a row while news is left to part them."""
    news = [s for s in live['stories'] if not s.get('kind')]
    special = [s for s in live['stories'] if s.get('kind')]
    out, rest = news[:HEADLINES], news[HEADLINES:]
    while special:
        out.append(special.pop(0))
        out += rest[:2]
        rest = rest[2:]
    live['stories'] = out + rest


def drop_dead_connections(live):
    """A connection to a story that has left the list goes with it, unless it also leads to a place."""
    ids = {it.get('id') for k in ['stories'] + ITEM_LISTS for it in live.get(k) or []}
    for k in ['stories'] + ITEM_LISTS:
        for it in live.get(k) or []:
            link = it.get('connection')
            if not link or not link.get('to'):
                continue
            link['to'] = [i for i in link['to'] if i in ids]
            if not link['to']:
                link.pop('to')
                if not link.get('at'):
                    it.pop('connection')
    if live.get('closing') and live['closing'] not in ids:
        live.pop('closing')


def fill_regions(live):
    """Gives a region to stories and items that carry none (the morning paper's don't)."""
    for key in ['stories'] + ITEM_LISTS:
        for it in live.get(key) or []:
            if it.get('region'):
                continue
            names = (it.get('place') or {}).get('highlight') or it.get('countries') or []
            r = 'home' if key in ('swiss', 'local') else 'americas' if key == 'colombia' else \
                'world' if it.get('where') == 'Global' else next((REGION_OF[n] for n in names if n in REGION_OF), None)
            if r:
                it['region'] = r


def wrong_weekdays(it, label, now=None):
    """'Saturday 20 December' when the 20th was a Sunday: one of the two is wrong."""
    today = (parse(now) if now else dt.datetime.now(dt.timezone.utc)).date()
    errs = []
    words = [it.get(k) for k in ('title', 'dek', 'text', 'whats_new')] + list(it.get('facts') or [])
    for text in words:
        for m in DATED.finditer(text or ''):
            month = MONTHS.index(m[3]) + 1
            years = [int(m[4])] if m[4] else [today.year - 1, today.year, today.year + 1]
            days = []
            for y in years:
                try:
                    days.append(dt.date(y, month, int(m[2])))
                except ValueError:
                    pass
            # Without a year, the one nearest today is meant.
            day = min(days, key=lambda x: abs((x - today).days)) if days else None
            if not day or day.weekday() != WEEKDAYS.index(m[1]):
                right = f'it was a {WEEKDAYS[day.weekday()]}' if day else 'there is no such day'
                errs.append(f'{label}: "{m[0]}" is wrong ({right}); check the article and correct the day or the date')
    return errs


def check(live, strict=True):
    errs = []
    if not isinstance(live.get('stories'), list):
        return ['"stories" must be a list']
    ids = set()
    for where, items in [('stories', live['stories'])] + [(k, live.get(k) or []) for k in ITEM_LISTS]:
        for i, it in enumerate(items):
            label = f'{where}[{i}] ({it.get("id") or it.get("title") or it.get("where") or "?"})'
            sid = it.get('id')
            if not sid or not ID_RE.match(sid):
                errs.append(f'{label}: "id" must be lowercase words joined by hyphens')
            elif sid in ids:
                errs.append(f'{label}: id "{sid}" is used twice')
            ids.add(sid)
            if it.get('region') and it['region'] not in REGIONS:
                errs.append(f'{label}: "region" must be one of {", ".join(sorted(REGIONS))}')
            if strict and not it.get('region'):
                errs.append(f'{label}: needs a "region" (see REGIONS)')
            if strict:
                errs += wrong_weekdays(it, label)
            for k in ('published', 'updated'):
                if it.get(k) and not ISO_RE.match(it[k]):
                    errs.append(f'{label}: "{k}" must look like 2026-12-15T09:36:00Z')
            if where == 'stories':
                for k in ('title', 'kicker'):
                    if not it.get(k):
                        errs.append(f'{label}: needs "{k}"')
                if not it.get('facts'):
                    errs.append(f'{label}: needs "facts"')
                if not it.get('links'):
                    errs.append(f'{label}: needs at least one entry in "links"')
                errs += check_contrast(it, label)
                errs += check_trend(it, label)
                if it.get('kind') not in (None, 'life', 'followup'):
                    errs.append(f'{label}: "kind" can only be "life" (a story about people) or "followup"; leave it out otherwise')
                if it.get('kind'):
                    if it.get('score') is not None:
                        errs.append(f'{label}: a story about people or a follow-up has no "score"')
                    if strict and not it.get('place'):
                        errs.append(f'{label}: a story about people or a follow-up needs a "place"')
            else:
                if not it.get('text'):
                    errs.append(f'{label}: needs "text"')
                # The app and the website show every item as a story, under its headline.
                if strict and not it.get('title'):
                    errs.append(f'{label}: needs a "title" (a headline)')
                if strict and not it.get('place'):
                    errs.append(f'{label}: needs a "place" (the map on its page)')
                if strict and not it.get('links'):
                    errs.append(f'{label}: needs a source in "links": open an article that reports it and link that, or drop the item')
            img = it.get('image')
            if img:
                f = img.get('file', '')
                if not f.startswith('images/') or not os.path.exists(os.path.join(LIVE, f)):
                    errs.append(f'{label}: photo "{f}" is not in live/images/')
                if not img.get('credit'):
                    errs.append(f'{label}: photo needs a "credit"')
            for link in (it.get('links') or []) + [l for v in (it.get('views') or []) for l in (v.get('links') or [])]:
                if not str(link.get('url', '')).startswith('http'):
                    errs.append(f'{label}: a link has no real URL')
    for where in ['stories'] + ITEM_LISTS:
        for it in live.get(where) or []:
            errs += check_notes(it, f'{where} ({it.get("id")})', ids)
    if live.get('closing') and live['closing'] not in ids:
        errs.append(f'"closing" names "{live["closing"]}", which is not in the live list')
    elif live.get('closing') and any(s.get('id') == live['closing'] for s in live['stories'] if not s.get('kind')):
        errs.append('"closing" must be a short item or a story about people, never one of the scored news stories')
    special = sum(1 for s in live['stories'] if s.get('kind'))
    if len(live['stories']) - special > MAX_STORIES:
        errs.append(f'{len(live["stories"]) - special} news stories; keep at most {MAX_STORIES} (drop or merge the weakest)')
    if special > MAX_SPECIAL:
        errs.append(f'{special} stories about people and follow-ups; keep at most {MAX_SPECIAL} (drop the oldest)')
    return errs


# ---------- stamping and retiring ----------

def stamp(live, before, now, log):
    """Fills ids and times by comparing with the published version."""
    taken = {it.get('id') for k in ['stories'] + ITEM_LISTS for it in (live.get(k) or []) if it.get('id')}
    for key in ['stories'] + ITEM_LISTS:
        old = {it.get('id'): it for it in (before.get(key) or []) if it.get('id')}
        for it in live.get(key) or []:
            if not it.get('id'):
                it['id'] = slug(it.get('title') or f"{it.get('where', '')} {it.get('text', '')}", taken)
            prev = old.get(it['id'])
            # A new or changed correction is stamped, so readers see "Corrected" with its time.
            if it.get('correction'):
                if it['correction'] != (prev or {}).get('correction'):
                    it['corrected'] = now
                else:
                    it['corrected'] = (prev or {}).get('corrected') or it.get('corrected') or now
            else:
                it.pop('corrected', None)
            if prev is None:
                it.setdefault('published', now)
                it.setdefault('updated', it['published'])
                if key == 'stories':
                    log['new'].append(it['id'])
                continue
            it['published'] = prev.get('published') or it.get('published') or now
            if content(it) != content(prev):
                if not it.get('updated') or it.get('updated') == prev.get('updated'):
                    it['updated'] = now
                if key == 'stories':
                    log['updated'].append(it['id'])
            else:
                it['updated'] = prev.get('updated') or it.get('updated') or it['published']
            if key == 'stories':
                updates = it.get('updates') if it.get('updates') is not None else list(prev.get('updates') or [])
                old_new = prev.get('whats_new')
                if old_new and old_new != it.get('whats_new') and not any(u.get('text') == old_new for u in updates):
                    updates.insert(0, {'time': prev.get('updated') or prev.get('published'), 'text': old_new})
                if updates:
                    it['updates'] = updates[:MAX_UPDATES]


def retire(live, now, log):
    t_now = parse(now)
    keep, gone = [], []

    def age(s):
        t = parse(s.get('updated') or s.get('published') or now)
        return (t_now - t).total_seconds() / 3600 if t else 0
    stay = sorted((s for s in live['stories'] if s.get('kind') == 'life'), key=age)[:LIFE_KEEP]
    for s in live['stories']:
        limit = RETIRE_HOURS
        if s.get('kind'):
            limit = LIFE_MAX_HOURS if any(s is x for x in stay) else LIFE_HOURS
        (gone if age(s) > limit else keep).append(s)
    live['stories'] = keep
    retired_missing = []
    for key in ITEM_LISTS:
        hours = PANEL_HOURS if key in PANELS else ITEM_HOURS
        kept = []
        for it in live.get(key) or []:
            t = parse(it.get('updated') or it.get('published') or now)
            if t and (t_now - t).total_seconds() > hours * 3600:
                if key == 'missing':
                    retired_missing.append(it)
                log['dropped'].append(f'{key}:{it["id"]}')
            else:
                kept.append(it)
        live[key] = kept
    if gone or retired_missing:
        day = now[:10]
        path = os.path.join(ARCHIVE, f'{day}.json')
        arch = load(path, {'date': day, 'stories': [], 'missing': []})
        for name, items in (('stories', gone), ('missing', retired_missing)):
            have = {s['id'] for s in arch.get(name, [])}
            for s in items:
                s = copy.deepcopy(s)
                if s.get('image', {}).get('file', '').startswith('images/'):
                    s['image']['file'] = '../live/' + s['image']['file']
                if s['id'] not in have:
                    arch.setdefault(name, []).append(s)
        log['archive'] = (path, arch)
        log['retired'] = [s['id'] for s in gone]


def prune_images(live, now):
    """Deletes photos that neither the live list nor a recent archive day uses."""
    folder = os.path.join(LIVE, 'images')
    if not os.path.isdir(folder):
        return []
    used = set()

    def collect(doc, prefix):
        for key in ['stories'] + ITEM_LISTS:
            for it in doc.get(key) or []:
                f = (it.get('image') or {}).get('file', '')
                if f.startswith(prefix):
                    used.add(f[len(prefix):])
    collect(live, 'images/')
    cutoff = parse(now) - dt.timedelta(days=IMAGE_DAYS)
    if os.path.isdir(ARCHIVE):
        for name in os.listdir(ARCHIVE):
            day = parse(name[:10] + 'T00:00')
            if day and day >= cutoff:
                collect(load(os.path.join(ARCHIVE, name), {}), '../live/images/')
    removed = []
    for name in os.listdir(folder):
        p = os.path.join(folder, name)
        age = dt.datetime.now(dt.timezone.utc).timestamp() - os.path.getmtime(p)
        if name not in used and age > IMAGE_DAYS * 86400:
            os.remove(p)
            removed.append(name)
    return removed


def finish(live, now=None, quiet=False, strict=True):
    now = now or now_iso()
    before = published_version()
    log = {'new': [], 'updated': [], 'retired': [], 'dropped': []}
    live = copy.deepcopy(live)
    base = empty_live()
    for k, v in base.items():
        live.setdefault(k, v)
    live['edition'] = {**base['edition'], **{k: v for k, v in live['edition'].items() if k not in ('date_long', 'edition_label')}}
    stamp(live, before, now, log)
    retire(live, now, log)
    drop_dead_connections(live)
    fill_regions(live)
    big_news_first(live)
    errs = check(live, strict)
    if errs:
        print('Not published. Fix these and run it again:')
        for e in errs:
            print('  -', e)
        sys.exit(1)
    changed = content_of(live) != content_of(before)
    if changed or not live['edition'].get('updated'):
        live['edition']['updated'] = now
    save(LIVE_JSON, live)
    if 'archive' in log:
        save(*log['archive'])
    index = load(INDEX, {'editions': []})
    index['live'] = {'json': 'live/briefing.json', 'updated': live['edition']['updated'],
                     'stories': len(live['stories']),
                     'headlines': [s['title'] for s in live['stories'][:3]]}
    save(INDEX, index)
    removed = prune_images(live, now)
    if not quiet:
        print(f'live/briefing.json: {len(live["stories"])} stories, version {live["edition"]["updated"]}'
              + ('' if changed else ' (nothing changed)'))
        for k in ('new', 'updated', 'retired'):
            if log[k]:
                print(f'  {k}: {", ".join(log[k])}')
        if log['dropped']:
            print(f'  short items dropped (older than {ITEM_HOURS}/{PANEL_HOURS} h): {len(log["dropped"])}')
        if removed:
            print(f'  unused photos deleted: {", ".join(removed)}')
        weak = empty_views(live, before)
        if weak:
            print('  These views seem to describe coverage. Say what each side claims or argues, or drop the view, then finish again:')
            for w in weak:
                print('   -', w)
    return live


def content_of(doc):
    return json.dumps({k: [content(i, VERSION_IGNORE) for i in doc.get(k) or []] if isinstance(doc.get(k), list) else doc.get(k)
                       for k in ['stories', 'closing', 'markets', 'opinion', 'week'] + ITEM_LISTS}, sort_keys=True, ensure_ascii=False)


# ---------- adopting the morning paper ----------

def adopt(date, now=None, at=None):
    """at: when the paper came out (defaults to now); its new stories count as published then."""
    now = now or now_iso()
    at = at or now
    paper_path = os.path.join(ROOT, date, 'briefing.json')
    paper = load(paper_path)
    if not paper:
        print(f'Not published: {paper_path} not found')
        sys.exit(1)
    live = load(LIVE_JSON) or empty_live()
    taken = {it.get('id') for k in ['stories'] + ITEM_LISTS for it in (live.get(k) or []) + (paper.get(k) or []) if it.get('id')}

    def bring_image(it):
        img = it.get('image')
        if not img or not img.get('file', '').startswith('images/'):
            return
        src = os.path.join(ROOT, date, img['file'])
        if not os.path.exists(src):
            it.pop('image')
            return
        name = os.path.basename(src)
        dst = os.path.join(LIVE, 'images', name)
        if os.path.exists(dst) and open(dst, 'rb').read() != open(src, 'rb').read():
            name = f'{date}-{name}'
            dst = os.path.join(LIVE, 'images', name)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copyfile(src, dst)
        it['image'] = {**img, 'file': f'images/{name}'}

    # The paper's stories lead, in its order; live stories it did not carry follow.
    paper_changed = False
    for key in ['stories'] + ITEM_LISTS:
        for it in paper.get(key) or []:
            if not it.get('id'):
                it['id'] = slug(it.get('title') or f"{it.get('where', '')} {it.get('text', '')}", taken)
                paper_changed = True
    old = {s['id']: s for s in live.get('stories', [])}
    stories = []
    for s in paper.get('stories', []):
        s = copy.deepcopy(s)
        bring_image(s)
        had_story = old.pop(s['id'], None)
        if had_story is None:
            s.setdefault('published', at)  # finish() keeps a continuing story's first-published time
        else:
            # The paper doesn't write these; they still hold for the same story.
            for k in ('trend', 'contrast'):
                if not s.get(k) and had_story.get(k):
                    s[k] = had_story[k]
        stories.append(s)
    live['stories'] = stories + [s for s in live.get('stories', []) if s['id'] in old]
    for key in ITEM_LISTS:
        mine = []
        had = {it.get('id'): it for it in live.get(key) or []}
        for it in paper.get(key) or []:
            it = copy.deepcopy(it)
            bring_image(it)
            # The paper's short items may have no headline, map or photo; keep the live list's.
            for k in ('title', 'place', 'image'):
                if not it.get(k) and had.get(it['id'], {}).get(k):
                    it[k] = had[it['id']][k]
            it.setdefault('published', at)
            mine.append(it)
        ids = {it['id'] for it in mine}
        live[key] = mine + [it for it in live.get(key) or [] if it['id'] not in ids]
    for key in ('markets', 'opinion', 'week', 'swiss_chart', 'swiss_line', 'local_chart', 'local_line',
                'colombia_chart', 'colombia_line'):
        if paper.get(key) is not None:
            live[key] = paper[key]
    live.setdefault('edition', {})['paper'] = date
    if paper_changed:
        save(paper_path, paper)
        print(f'{date}/briefing.json: gave its stories and items ids')
    # Items still without a headline, map or source link get them in the next hourly run, whose check requires them.
    finish(live, now, strict=False)


# ---------- the daily people's run ----------

def people(path):
    """Adds {"considered": [...], "stories": [...], "connections": {id: connection}, "closing": id or null} to the live list."""
    doc = load(path)
    live = load(LIVE_JSON)
    errs = []
    if not doc or not live:
        errs.append(f'{path if not doc else LIVE_JSON} not found')
    else:
        opened = {c.get('url') for c in doc.get('considered') or []
                  if str(c.get('url', '')).startswith('http') and c.get('verdict') and c.get('opened') is True}
        if len(opened) < MIN_OPENED:
            errs.append(f'"considered" lists {len(opened)} different articles opened and judged; read at least {MIN_OPENED}, '
                        'whether or not any is good enough to publish')
        for s in doc.get('stories') or []:
            if s.get('kind') not in ('life', 'followup'):
                errs.append(f'{s.get("id")}: "kind" must be "life" or "followup"')
        # Two runs can pick the same article (one started by hand, or one that had to start over).
        told = {l.get('url'): o.get('id') for o in live['stories'] if o.get('kind') for l in o.get('links') or []}
        for s in doc.get('stories') or []:
            twin = next((told[l.get('url')] for l in s.get('links') or [] if told.get(l.get('url')) not in (None, s.get('id'))), None)
            if twin:
                errs.append(f'{s.get("id")}: "{twin}" in the live list already tells this from the same article; '
                            'leave yours out, or use that id to replace it with a better version')
        items = {it.get('id'): it for k in ['stories'] + ITEM_LISTS for it in live.get(k) or []}
        for i in doc.get('connections') or {}:
            if i not in items:
                errs.append(f'connection on "{i}": no such story in the live list')
    if errs:
        print('Not published. Fix these and run it again:')
        for e in errs:
            print('  -', e)
        sys.exit(1)
    for i, link in (doc.get('connections') or {}).items():
        items[i]['connection'] = link
    new = doc.get('stories') or []
    ids = {s.get('id') for s in new}
    # Newest first; finish() then spreads them below the headlines.
    live['stories'] = new + [s for s in live['stories'] if s.get('id') not in ids]
    if 'closing' in doc:
        live.pop('closing', None)
        if doc['closing']:
            live['closing'] = doc['closing']
    finish(live)


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else ''
    if cmd == 'check':
        live = load(LIVE_JSON)
        errs = check(live) if live else ['live/briefing.json not found']
        print('\n'.join(f'  - {e}' for e in errs) if errs else 'live/briefing.json is fine')
        sys.exit(1 if errs else 0)
    if cmd == 'finish':
        live = load(LIVE_JSON)
        if not live:
            print('Not published: live/briefing.json not found')
            sys.exit(1)
        finish(live)
        return
    if cmd == 'people' and len(sys.argv) > 2:
        people(sys.argv[2])
        return
    if cmd == 'adopt' and len(sys.argv) > 2:
        adopt(sys.argv[2], at=sys.argv[3] if len(sys.argv) > 3 else None)
        return
    print(__doc__)
    sys.exit(2)


if __name__ == '__main__':
    main()
