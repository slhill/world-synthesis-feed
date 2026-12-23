# The World Synthesis: feed

Public feed for the World Synthesis reader app. A daily cloud routine writes each edition here; GitHub Pages serves it at <https://slhill.github.io/world-synthesis-feed/>.

| Path | What it is |
| --- | --- |
| `index.json` | Every edition, newest first: `{ "updated", "editions": [{ "date", "date_long", "headlines", "json", "pdf" }] }` |
| `<YYYY-MM-DD>/briefing.json` | The edition's content |
| `<YYYY-MM-DD>/images/*.jpg` | Its freely licensed photos |
| `<YYYY-MM-DD>/World Synthesis <YYYY-MM-DD>.pdf` | The six-page A4 PDF |
| `history.json` | A condensed list of the stories in the last 14 editions, so the routine never repeats one |

## Live news: stories first, the morning paper on top

World Synthesis is built from live stories, kept up to date around the clock. The daily paper is a snapshot taken from them each morning.

| Path | What it is |
| --- | --- |
| `live/briefing.json` | The live list: every story still developing, ranked, most important first. Same shape as a day's `briefing.json`, so the app and the website show it with the same code |
| `live/images/*.jpg` | Its photos |
| `live/i18n/<code>.json` | Its translations (Spanish, French, German), kept by the live desk; the site build turns them into `live/briefing.<code>.json`, which the app reads when the phone is set to that language |
| `archive/<YYYY-MM-DD>.json` | Stories that left the live list that day (`{ "date", "stories", "missing" }`), so links to them keep working |
| `index.json` → `live` | `{ "json": "live/briefing.json", "updated", "stories", "headlines" }`; `updated` changes whenever the live list does |

Who writes what:

- **The live desk, hourly around the clock** (a cloud scheduled task, at :06 past each hour except 05 and 06 Zurich, when the morning paper runs): reads the wire and outlets in every region, follows developing stories, adds significant new ones, re-ranks the list and publishes it. No PDF and no email.
- **The morning paper, 05:36 Zurich** (a cloud scheduled task): the full sweep of every region. It writes the day's paper (`<date>/briefing.json` and the six-page PDF), reusing the ids of live stories it continues, emails the PDF, then merges the paper into the live list with `python3 tools/live.py adopt <date>`.
- **The people's run, 04:20 Zurich** (a cloud scheduled task): the slow part. It reads two days of features, society and obituary headlines (`features.json`), opens at least a dozen articles, adds one to three stories about how people live (`"kind": "life"`) and one follow-up on a story that dropped out of the news (`"kind": "followup"`), and marks connections the reporting itself makes. It publishes with `python3 tools/live.py people <file>`.
- **The wire, every 10 minutes**: the publish workflow polls the outlets in `site/wire-feeds.json` and serves `wire.json`, and those in `site/features-feeds.json` as `features.json`. Nothing is committed for it.

The live desk gives stories photos with `python3 tools/photo.py <story-id> "<Wikipedia article>" …`, which takes the article's lead photo only if Wikimedia Commons shows it is public domain or Creative Commons, and records the credit. A new photo does not mark a story as updated.

After `finish`, the live desk translates new and changed stories and items with `python3 tools/translate.py todo` / `set` (see its header). A story whose English has changed since it was translated shows in English until it is translated again.

Both tasks finish with `python3 tools/live.py finish` (run by `adopt`), which fills in ids and times by comparing with the last published version, keeps each story's history of developments, retires stories nobody has updated for 36 hours (stories about people after 48, the newest three after 96; short items after 36 hours, Swiss, Vaud and Colombia items after 72), deletes unused photos after 14 days, checks every story has sources, and points `index.json` at the new version. It refuses to publish a list with errors.

Each day's folder is that day's morning paper and stays as it was published.

The two cloud tasks' instructions are in `tools/instructions/` (`morning.md`, `live.md`, `people.md`); each task's own prompt only points at its file and adds the private delivery address. Change the instructions here, by commit; the tasks read them fresh on every run. The publish workflow never lets a run change them.

### Live fields in briefing.json

All optional, so older days still read correctly.

| Field | Meaning |
| --- | --- |
| `edition.updated` | When this version was written, ISO 8601 UTC (`2026-12-13T13:36:00Z`) |
| `stories[].id` | Stable id for the story, kept across updates and days: lowercase words joined by hyphens, e.g. `yemen-saada-prison-strike` |
| `stories[].published` | When the story first appeared, ISO 8601 UTC |
| `stories[].updated` | When its content last changed, ISO 8601 UTC |
| `stories[].whats_new` | One sentence on the latest development, set when the story changed after it was published |
| `stories[].updates` | Earlier developments, newest first, at most 8: `[{ "time": "<ISO>", "text": "…" }]` |

In the live list every item in `missing`, `business`, `science`, `roundup`, `swiss`, `local` and `colombia` also has `id`, `published` and `updated`. `edition.paper` names the morning paper the list last took in.

### wire.json

```json
{ "updated": "2026-12-13T08:52:27Z", "feeds": 50,
  "items": [{ "id": "3f2a…", "outlet": "Der Spiegel", "lang": "German", "region": "europe", "country": "Germany",
              "title": "…", "url": "https://…", "time": "2026-12-13T08:48:00Z", "seen": "2026-12-13T08:50:02Z" }] }
```

Newest first, the last 36 hours, at most 500 items. `time` is the outlet's publication time, `seen` when the wire first saw the item. Headlines stay in their original language.

## How an edition gets published

The cloud tasks push to a `claude/…` branch. The `publish` workflow checks that only feed files changed (`<date>/…`, `live/…`, `archive/…`, `index.json`, `history.json`), merges the branch into `main`, deletes it and deploys Pages. A push straight to `main` just redeploys.

## history.json

```json
{
  "updated": "2026-12-11T05:40:00Z",
  "days": [
    {
      "date": "2026-12-11",
      "stories": [
        { "section": "main", "where": "Israel", "title": "Knesset votes today on Eisenkot government", "key": "israel knesset eisenkot government vote" }
      ]
    }
  ]
}
```

`section` is one of `main`, `missing`, `roundup`, `swiss`, `local`, `colombia`, `opinion`, `business`, `science`, `week`. `key` is a few lowercase words naming the event, used to match it on later days.

## Public site

On every deploy, `site/build.mjs` writes the translated live lists (`tools/translate.py build`) and turns the live list and each edition in `index.json` into public web pages:

- `/` — the front page: the day's news as one feed, like the app, with **Top** (the editors' order, the wire after the third story) and **Latest** (newest first, `/#latest`) tabs. Every item of the live list, short items included, is shown as a story with the same card and a page of its own (`site/lib/onelist.mjs`). `/es/`, `/fr/`, `/de/` are the same in Spanish, French and German; an English page sends a browser set to one of those languages there, unless the reader picked a language in the footer. The site's own words are in `site/lib/i18n.mjs`
- `live/s/<id>/` — one page per live story, with `card.png` (link preview), `share.png` (portrait image to post) and `map.png`; `live/s/<id>/<lang>/` in each language
- `<edition>/` and `<edition>/s/<n>/` — each earlier morning paper and its stories, as published (English); `/archive/` lists them
- `/latest/` and `/live/` point to the front page, for older links

The bundled `sample` edition is left out once a real edition exists. Run `npm ci --prefix site && node site/build.mjs` to build into `_site/` locally.
