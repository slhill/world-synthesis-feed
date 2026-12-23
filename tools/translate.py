#!/usr/bin/env python3
"""Translations of the live story list into the readers' languages.

The live list is written in English. Readers whose phone is set to one of LANGS get
it in their language: the publish workflow builds live/briefing.<code>.json from the
English list and the translations kept in live/i18n/<code>.json, and the app loads
that copy. A story or item whose English has changed since it was translated is shown
in English until it is translated again, so a translation is never out of date.

  python3 tools/translate.py todo        writes, per language, what needs translating
                                         (new or changed stories and items, most
                                         important first, at most MAX_UNITS) to
                                         /tmp/ws-translate/<code>.json
                                         and prints what to do
  python3 tools/translate.py set         reads /tmp/ws-translate/<code>.done.json, checks
                                         it and stores the translations in live/i18n/
  python3 tools/translate.py status      how much of the list is translated, per language
  python3 tools/translate.py build <dir> writes <dir>/live/briefing.<code>.json and lists
                                         the languages in <dir>/index.json (the workflow
                                         runs this on the built site)

Each todo file has, per unit (a story, or a short item), "text": a flat map from a
path such as "facts.2" or "views.0.view" to the English. The .done.json file has the
same units and paths, with the text translated: {"<unit>": {"<path>": "<translation>"}}.
"""
import hashlib
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIVE_JSON = os.path.join(ROOT, 'live', 'briefing.json')
I18N = os.path.join(ROOT, 'live', 'i18n')
WORK = '/tmp/ws-translate'
MAX_UNITS = 25   # per language per run, most important first, so a backlog never makes a run drag on

# The readers' languages (ISO 639-1 code: name). Add one here to translate into it.
LANGS = {'es': 'Spanish', 'fr': 'French', 'de': 'German'}

ITEM_LISTS = ['missing', 'business', 'science', 'roundup', 'swiss', 'local', 'colombia', 'opinion', 'week']
CHARTS = ['swiss_chart', 'swiss_line', 'local_chart', 'local_line', 'colombia_chart', 'colombia_line']
EDITION_KEYS = ['tagline', 'coverage', 'coverage_note', 'ear_left']
# Not text for readers, or needed unchanged by the app (ids, times, addresses, names
# of outlets and photo credits, country names the maps look up, map coordinates).
SKIP = {'no_photo', 'id', 'published', 'updated', 'corrected', 'region', 'score', 'url', 'file', 'lang', 'outlet', 'credit', 'countries',
        'highlight', 'secondary', 'lon', 'lat', 'span', 'color', 'json', 'time', 'source', 'date',
        'kind', 'followup_of', 'to', 'claimed', 'value', 'mark', 'total', 'majority', 'seats', 'y', 'asof', 'change', 'series'}
# The app picks a region colour from these English fields, so the translated copy keeps them in "_en".
REGION_KEYS = ['kicker', 'where', 'who', 'field', 'title']


def flat(obj, prefix=''):
    out = {}
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k not in SKIP and not k.startswith('_'):
                out.update(flat(v, f'{prefix}{k}.'))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            out.update(flat(v, f'{prefix}{i}.'))
    elif isinstance(obj, str) and obj.strip():
        out[prefix[:-1]] = obj
    return out


def put(obj, path, text):
    keys = path.split('.')
    for k in keys[:-1]:
        obj = obj[int(k)] if isinstance(obj, list) else obj[k]
    last = keys[-1]
    if isinstance(obj, list):
        obj[int(last)] = text
    else:
        obj[last] = text


def digest(text):
    return hashlib.sha1(json.dumps(text, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]


def units(live):
    """(key, object) for everything translated separately, most important first."""
    out = [('edition', {k: live['edition'][k] for k in EDITION_KEYS if live['edition'].get(k)})]
    for s in live.get('stories') or []:
        out.append((s['id'], s))
    for name in ITEM_LISTS:
        for i, it in enumerate(live.get(name) or []):
            out.append((it.get('id') or f'{name}.{i}', it))
    for name in CHARTS:
        if live.get(name):
            out.append((name, live[name]))
    return [(k, o) for k, o in out if flat(o)]


def load(path, default):
    try:
        with open(path, encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        return default


def save(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write('\n')
    os.replace(tmp, path)


def memory(code):
    return load(os.path.join(I18N, f'{code}.json'), {})


def todo(live):
    os.makedirs(WORK, exist_ok=True)
    total = 0
    for code, name in LANGS.items():
        mem = memory(code)
        need = {}
        for key, obj in units(live):
            text = flat(obj)
            if mem.get(key, {}).get('src') != digest(text):
                need[key] = {'src': digest(text), 'text': text}
        later = max(0, len(need) - MAX_UNITS)
        need = dict(list(need.items())[:MAX_UNITS])
        save(os.path.join(WORK, f'{code}.json'), {'language': name, 'units': need})
        words = sum(len(t.split()) for u in need.values() for t in u['text'].values())
        print(f'{code} ({name}): {len(need)} to translate, about {words} words -> {WORK}/{code}.json'
              + (f' ({later} more next run)' if later else ''))
        total += len(need)
    if total:
        print(f'\nFor each language, read {WORK}/<code>.json and write {WORK}/<code>.done.json:\n'
              '{"<unit>": {"<path>": "<translation>", ...}, ...} with exactly the same units and paths.\n'
              'Then run: python3 tools/translate.py set')
    return total


def set_(live):
    current = dict(units(live))
    problems = 0
    for code, name in LANGS.items():
        done_path = os.path.join(WORK, f'{code}.done.json')
        want = load(os.path.join(WORK, f'{code}.json'), {}).get('units', {})
        done = load(done_path, None)
        if done is None:
            if want:
                print(f'{code}: no {done_path}; {len(want)} units stay in English for now')
            continue
        mem = memory(code)
        stored, bad = 0, []
        for key, tr in done.items():
            src = want.get(key)
            if not src or key not in current:
                bad.append(f'{key}: not in the todo list (or no longer in the live list)')
                continue
            if not isinstance(tr, dict) or set(tr) != set(src['text']):
                missing = set(src['text']) - set(tr if isinstance(tr, dict) else {})
                extra = set(tr if isinstance(tr, dict) else {}) - set(src['text'])
                bad.append(f'{key}: paths differ (missing {sorted(missing)[:5]}, extra {sorted(extra)[:5]})')
                continue
            empty = [p for p, t in tr.items() if not isinstance(t, str) or not t.strip()]
            if empty:
                bad.append(f'{key}: empty translations at {empty[:5]}')
                continue
            # A mark sits on exact words, so its translated words must be in the translated text.
            body = '\n'.join(t for p, t in tr.items() if p == 'text' or p.startswith('facts.'))
            lost = [p for p, t in tr.items() if p.endswith('.words') and body.count(t) != 1]
            if lost:
                bad.append(f'{key}: {", ".join(lost)} must be copied exactly from your translation of the text, where it appears once')
                continue
            if src['src'] != digest(flat(current[key])):
                bad.append(f'{key}: the English changed after todo; run todo again')
                continue
            mem[key] = {'src': src['src'], 'text': tr}
            stored += 1
        keep = {k for k, _ in units(live)}
        mem = {k: v for k, v in mem.items() if k in keep}
        save(os.path.join(I18N, f'{code}.json'), mem)
        left = len(want) - stored
        print(f'{code} ({name}): stored {stored}' + (f', {left} still in English' if left else ''))
        for b in bad:
            print('  -', b)
        problems += len(bad)
    return problems


def translated(live, code):
    """The live list in one language, falling back to English for anything not (yet) translated."""
    mem = memory(code)
    out = json.loads(json.dumps(live))
    by_key = dict(units(out))
    english = dict(units(live))
    done = 0
    for key, obj in by_key.items():
        entry = mem.get(key)
        if not entry or entry.get('src') != digest(flat(obj)):
            continue
        for path, text in entry['text'].items():
            put(obj if key != 'edition' else out['edition'], path, text)
        # keep the English the app uses to pick region colours
        orig = english[key]
        for o, e in zip([obj] + list(obj.get('views') or []), [orig] + list(orig.get('views') or [])):
            en = {k: e[k] for k in REGION_KEYS if isinstance(e.get(k), str)}
            if en:
                o['_en'] = en
        done += 1
    out['edition']['lang'] = code
    return out, done, len(by_key)


def status(live):
    for code, name in LANGS.items():
        _, done, total = translated(live, code)
        print(f'{code} ({name}): {done} of {total} translated and up to date')


def build(out_dir):
    live = load(LIVE_JSON, None)
    if not live:
        print('no live list; nothing to build')
        return
    langs = []
    for code in LANGS:
        doc, done, total = translated(live, code)
        if not done:
            continue
        save(os.path.join(out_dir, 'live', f'briefing.{code}.json'), doc)
        langs.append(code)
        print(f'live/briefing.{code}.json: {done} of {total} translated')
    index_path = os.path.join(out_dir, 'index.json')
    index = load(index_path, None)
    if index and index.get('live'):
        index['live']['languages'] = langs
        save(index_path, index)


def main(argv):
    if not argv or argv[0] not in ('todo', 'set', 'status', 'build'):
        print(__doc__)
        return 1
    if argv[0] == 'build':
        build(argv[1] if len(argv) > 1 else os.path.join(ROOT, '_site'))
        return 0
    live = load(LIVE_JSON, None)
    if not live:
        print('no live list')
        return 1
    if argv[0] == 'todo':
        todo(live)
    elif argv[0] == 'set':
        return 1 if set_(live) else 0
    else:
        status(live)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
