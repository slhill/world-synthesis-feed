#!/usr/bin/env python3
"""Finds a freely licensed photo for a live story (or short item) and attaches it.

  python3 tools/photo.py <story-id> "<Wikipedia article>" ["<another article>" ...] [--caption "..."]
  python3 tools/photo.py --missing      list live stories and items that have no photo yet
  python3 tools/photo.py --check        check the caption of every photo set by this tool again

A photo has to be true to its story: the place, institution or thing it is about, never a
stand-in from elsewhere. Where people were killed, hurt, starved, abducted or driven out,
only the exact site, town or object will do. If nothing fits, set "no_photo" on the story to
one sentence saying why: the map shows where it is. (See PHOTOS in tools/instructions/live.md.)

For each English Wikipedia article in turn (name the place, institution or kind of thing
the story is about, most specific first), it takes the article's lead photo and checks on
Wikimedia Commons that it is public domain or Creative Commons. The first one that passes
is downloaded, scaled to at most 900 px wide (JPEG), saved as live/images/<story-id>.jpg
and set as the story's "image" in live/briefing.json, with its credit and a caption.

The caption is the photo's own Commons description, with its date, unless --caption is
given. An article's lead photo often shows something other than the article's subject
("Data center" shows one in Utah), so a caption is refused unless the photo's own Commons
page (its file name, description and categories) names what the caption names. Write the
caption from what the tool prints the photo shows, never from the story or the article.
It must say plainly what the photo shows, so nobody takes an archive picture for today's news. Never use a photo whose subject is an
identifiable person, or a graphic image: run it again with another article instead.

Then run python3 tools/live.py finish as usual. Adding a photo does not mark a story as
updated. Exits 1 with the reason when no article gives a usable photo.
"""
import html
import io
import json
import os
import re
import sys
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIVE = os.path.join(ROOT, 'live')
LIVE_JSON = os.path.join(LIVE, 'briefing.json')
UA = 'WorldSynthesisLiveDesk/1.0 (https://github.com/slhill/world-synthesis-feed)'

FREE = [
    (re.compile(r'\{\{\s*(?:self\s*\|[^}]*?)?(cc-by-sa-[\d.]+)', re.I), lambda m: m.group(1).upper().replace('CC-BY-SA-', 'CC BY-SA ')),
    (re.compile(r'\{\{\s*(?:self\s*\|[^}]*?)?(cc-by-[\d.]+)', re.I), lambda m: m.group(1).upper().replace('CC-BY-', 'CC BY ')),
    (re.compile(r'\{\{\s*(?:self\s*\|[^}]*?)?(cc-zero|cc0)', re.I), lambda m: 'CC0'),
    (re.compile(r'\{\{\s*(PD-[\w-]+)', re.I), lambda m: 'public domain'),
    (re.compile(r'\{\{\s*(?:self\s*\|[^}]*?)?(public domain|pd-self|pd-user)', re.I), lambda m: 'public domain'),
]
# File names of maps, logos and emblems, which are not photos even as JPEG or PNG.
NOT_PHOTO = re.compile(r'map|logo|emblem|seal|siegel|flag|coat_of_arms|wappen|locator|location|topo|deployment|diagram|chart', re.I)
NOT_FREE = re.compile(r'\{\{\s*(non-free|fair use|copyvio|delete|nsd|npd|no license)', re.I)


def get(url, binary=False):
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = r.read()
    return data if binary else data.decode('utf-8', 'replace')


def lead_file(article):
    """The file name of an English Wikipedia article's lead image, or None."""
    title = urllib.parse.quote(article.strip().replace(' ', '_'), safe='')
    try:
        info = json.loads(get(f'https://en.wikipedia.org/api/rest_v1/page/summary/{title}'))
    except urllib.error.HTTPError as e:
        print(f'  {article}: no such article ({e.code})')
        return None
    src = (info.get('originalimage') or {}).get('source', '')
    if not src:
        print(f'  {article}: the article has no lead image')
        return None
    # https://upload.wikimedia.org/wikipedia/commons/[thumb/]a/ab/<Name>[/<w>px-<Name>]?query
    path = urllib.parse.urlparse(src).path
    if '/wikipedia/commons/' not in path:
        print(f'  {article}: the lead image is not on Wikimedia Commons (usually non-free)')
        return None
    parts = path.split('/wikipedia/commons/', 1)[1].split('/')
    if parts[0] == 'thumb':
        parts = parts[1:]
    return urllib.parse.unquote(parts[2]) if len(parts) > 2 else None


def clean(wikitext):
    t = re.sub(r'\{\{\s*(?:en|1)\s*\|\s*(?:1\s*=\s*)?', '', wikitext)
    t = re.sub(r'\[\[(?:[^|\]]*\|)?([^\]]*)\]\]', r'\1', t)
    t = re.sub(r'\[https?://\S+\s*([^\]]*)\]', r'\1', t)
    t = re.sub(r'\{\{[^{}]*\}\}', '', t)
    t = re.sub(r"<[^>]+>|'''?|\}\}|\{\{", '', t)
    return html.unescape(re.sub(r'\s+', ' ', t)).strip(' .|')


def field(text, name):
    m = re.search(r'^\s*\|\s*' + name + r'\s*=\s*(.*?)(?=^\s*\||^\}\}|\Z)', text, re.I | re.M | re.S)
    return m.group(1).strip() if m else ''


def fold(text):
    """Lower case, without accents: "Zürich" and "Zurich" match."""
    return unicodedata.normalize('NFKD', text).encode('ascii', 'ignore').decode().lower()


# Plain words a caption may open with; any other capitalised first word is taken for a name.
OPENERS = set('aerial view views rooftops roofs street streets skyline panorama downtown central centre center coast '
              'waterfront satellite map office buildings building houses market inside two three people night sunset sunrise a an the'.split())


def unsupported(caption, shows):
    """The names and years in a caption that the photo's Commons page does not mention.

    Names are the capitalised words before the first comma or bracket; what follows is
    background ("Bukavu, capital of South Kivu"). A plain first word ("Rooftops of Gedaref")
    does not count."""
    have = set(re.findall(r'[a-z0-9]+', fold(shows)))
    head = re.split(r'[,(;:]', caption, maxsplit=1)[0]
    words = re.findall(r"[^\W_]+", re.sub(r"['’]s\b", '', head))
    names = [w for w in words if w[0].isupper()]
    names = [w for i, w in enumerate(names) if not (i == 0 and w == words[0] and fold(w) in OPENERS)] + re.findall(r'\b(?:1[89]|20)\d\d\b', caption)
    # "UN" is written out on most Commons pages.
    return [w for w in names if fold(w) and fold(w) not in have and not (w == 'UN' and {'united', 'nations'} <= have)]


def licence(name):
    """(licence, author, description, year, what the page says it shows) from the Commons file page, or None if not free."""
    try:
        text = get('https://commons.wikimedia.org/w/index.php?' + urllib.parse.urlencode({'title': f'File:{name}', 'action': 'raw'}))
    except urllib.error.HTTPError:
        print(f'  {name}: not on Wikimedia Commons (probably a non-free file)')
        return None
    if NOT_FREE.search(text):
        print(f'  {name}: not freely licensed')
        return None
    lic = None
    for pattern, label in FREE:
        m = pattern.search(text)
        if m:
            lic = label(m)
            break
    if not lic:
        print(f'  {name}: no free licence found on its Commons page')
        return None
    desc = field(text, 'description')
    shows = ' '.join([os.path.splitext(name)[0].replace('_', ' '), desc, field(text, 'title'), field(text, 'depicted place'),
                      field(text, 'date')] + re.findall(r'\[\[\s*Category:([^|\]]+)', text, re.I))
    en = re.search(r'\{\{\s*en\s*\|\s*(?:1\s*=\s*)?(.*?)\}\}', desc, re.S)
    desc = clean(en.group(1) if en else desc)
    author = clean(field(text, 'author') or field(text, 'artist') or field(text, 'photographer'))
    author = re.sub(r'^(User:)', '', author)[:60] or 'Unknown author'
    date = clean(field(text, 'date'))
    year = re.search(r'(1[89]\d\d|20\d\d)', date)
    return lic, author, desc, year.group(1) if year else '', shows


def fetch_image(name, dest):
    from PIL import Image  # noqa: imported here so --missing works without Pillow

    url = 'https://commons.wikimedia.org/wiki/Special:FilePath/' + urllib.parse.quote(name) + '?width=960'
    data = get(url, binary=True)
    if data[:15].lstrip().lower().startswith((b'<!doctype', b'<html')):
        data = get(url.replace('width=960', 'width=500'), binary=True)
    im = Image.open(io.BytesIO(data))
    im.load()
    w, h = im.size
    if w < 500 or h > w * 1.1:
        print(f'  {name}: {w}x{h} is too small or not landscape')
        return False
    if w > 900:
        im = im.resize((900, round(h * 900 / w)), Image.LANCZOS)
    im.convert('RGB').save(dest, 'JPEG', quality=78, optimize=True, progressive=True)
    return True


ITEM_LISTS = ['missing', 'swiss', 'local', 'colombia', 'roundup', 'business', 'science']


def everything(live):
    """(list name, story or item) for everything the readers see as a story, in reading order."""
    return [('stories', s) for s in live.get('stories') or []] + [(k, it) for k in ITEM_LISTS for it in live.get(k) or []]


def main(argv):
    live = json.load(open(LIVE_JSON, encoding='utf-8'))
    if argv[:1] == ['--missing']:
        n = 0
        for where, s in everything(live):
            if not (s.get('image') or {}).get('file') and not s.get('no_photo'):
                n += 1
                print(f'{n:2}. {s.get("id")}  |  {where}  |  {s.get("kicker") or s.get("where", "")}  |  {s.get("title", "")}')
        return 0
    if argv[:1] == ['--check']:
        bad = 0
        for where, s in everything(live):
            img = s.get('image') or {}
            page = licence(img['source']) if img.get('source') else None
            wrong = unsupported(img.get('caption', ''), page[4]) if page else []
            if wrong:
                bad += 1
                print(f'{s.get("id")}: caption "{img.get("caption")}" names {", ".join(wrong)}, but the photo is {img["source"]}: {page[2][:200]}')
        print(f'{bad} captions to fix' if bad else 'every caption matches its photo')
        return 1 if bad else 0
    caption = None
    if '--caption' in argv:
        i = argv.index('--caption')
        caption = argv[i + 1] if i + 1 < len(argv) else None
        argv = argv[:i] + argv[i + 2:]
    if len(argv) < 2:
        print(__doc__)
        return 1
    sid, articles = argv[0], argv[1:]
    story = next((s for _, s in everything(live) if s.get('id') == sid), None)
    if not story:
        print(f'no live story with id "{sid}"; run with --missing to list them')
        return 1
    if story.get('no_photo'):
        print(f'{sid} is deliberately without a photo: {story["no_photo"]} Leave it as it is.')
        return 1
    os.makedirs(os.path.join(LIVE, 'images'), exist_ok=True)
    # A replacement gets a new file name: phones keep a photo they have already downloaded.
    base, n = sid, 2
    while os.path.exists(os.path.join(LIVE, 'images', f'{base}.jpg')):
        base, n = f'{sid}-{n}', n + 1
    dest = os.path.join(LIVE, 'images', f'{base}.jpg')
    for article in articles:
        name = lead_file(article)
        if name and NOT_PHOTO.search(name):
            print(f'  {article}: lead image {name} looks like a map, logo, seal or flag, not a photo')
            continue
        if not name or not re.search(r'\.(jpe?g|png|webp|tiff?)$', name, re.I):
            if name:
                print(f'  {article}: lead image {name} is a drawing or map, not a photo')
            continue
        lic = licence(name)
        if not lic:
            continue
        lic_name, author, desc, year, shows = lic
        # Without a description, the file's own name says what it shows; the article's title may not.
        shown = desc[:140] or re.sub(r'[_\s]+', ' ', os.path.splitext(name)[0]).strip()
        cap = caption or shown + (f' ({year})' if year and year not in shown else '')
        wrong = unsupported(caption, shows) if caption else []
        if wrong:
            print(f'  {article}: caption refused. It names {", ".join(wrong)}, which the photo\'s own page does not mention.')
            print(f'    The photo is {name}: {shown}{f" ({year})" if year else ""}')
            print('    Caption what it shows, leave --caption out to use that description, or try another article.')
            continue
        try:
            if not fetch_image(name, dest):
                continue
        except Exception as e:  # network or image error: try the next article
            print(f'  {name}: could not download ({e})')
            continue
        story['image'] = {'file': f'images/{base}.jpg', 'caption': cap, 'credit': f'{author} / Wikimedia Commons, {lic_name}', 'source': name}
        with open(LIVE_JSON, 'w', encoding='utf-8') as f:
            json.dump(live, f, ensure_ascii=False, indent=1)
            f.write('\n')
        print(f'photo set for {sid} from "{article}": {name}')
        print(f'  caption: {cap}')
        print(f'  credit:  {story["image"]["credit"]}')
        print(f'  shows:   {shown}')
        print('The caption must say plainly what the photo shows; to change it, run again with --caption "...".')
        return 0
    print(f'no usable photo for {sid} from: {", ".join(articles)}. Try other articles (the place, a landmark, the institution).')
    return 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
