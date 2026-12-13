# The World Synthesis: feed

Public feed for the World Synthesis reader app. A daily cloud routine writes each edition here; GitHub Pages serves it at <https://slhill.github.io/world-synthesis-feed/>.

| Path | What it is |
| --- | --- |
| `index.json` | Every edition, newest first: `{ "updated", "editions": [{ "date", "date_long", "headlines", "json", "pdf" }] }` |
| `<YYYY-MM-DD>/briefing.json` | The edition's content |
| `<YYYY-MM-DD>/images/*.jpg` | Its freely licensed photos |
| `<YYYY-MM-DD>/World Synthesis <YYYY-MM-DD>.pdf` | The six-page A4 PDF |
| `history.json` | A condensed list of the stories in the last 14 editions, so the routine never repeats one |

## Live news

World Synthesis is live, not a once-a-day paper. Each day still has its own folder, but today's folder is rewritten through the day:

- **05:36 Zurich, the full sweep:** the routine reads every region, writes the day's `briefing.json` from scratch (carrying continuing stories over with their `id`), renders the PDF and emails the morning digest.
- **Hourly from 06:36 to 23:36, update passes:** the routine reads today's `briefing.json` and the wire, follows developing stories, adds significant new ones, retires stale ones, and rewrites `briefing.json`. No PDF or email.
- **Every 10 minutes, the wire:** the publish workflow polls the outlets in `site/wire-feeds.json` and serves `wire.json`. Nothing is committed for it.

Once the day ends, its folder is that day's archive.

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

`index.json` entries gain `updated`, copied from `edition.updated`, so the app knows when to fetch a day again.

### wire.json

```json
{ "updated": "2026-12-13T08:52:27Z", "feeds": 50,
  "items": [{ "id": "3f2a…", "outlet": "Der Spiegel", "lang": "German", "region": "europe", "country": "Germany",
              "title": "…", "title_en": "…", "url": "https://…", "time": "2026-12-13T08:48:00Z", "seen": "2026-12-13T08:50:02Z" }] }
```

Newest first, the last 36 hours, at most 500 items. `time` is the outlet's publication time, `seen` when the wire first saw the item. `title` is the outlet's own headline. For non-English headlines, `title_en` is an English translation made by an AI model when the repository has an `ANTHROPIC_API_KEY` secret (model `claude-haiku-5-5`, or `WIRE_TRANSLATE_MODEL`); each headline is translated once and carried over while its title is unchanged. Without the key, or if translation fails, `title_en` is absent and the original is shown.

## How an edition gets published

The routine pushes to a `claude/…` branch. The `publish` workflow checks that only feed files changed (`<date>/…`, `index.json`, `history.json`), merges the branch into `main`, deletes it and deploys Pages. A push straight to `main` just redeploys.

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

On every deploy, `site/build.mjs` turns each edition in `index.json` into public web pages:

- `<edition>/s/<n>/` — one page per story, with `card.png` (link preview), `share.png` (portrait image to post) and `map.png`
- `<edition>/` — the edition, with `card.png` and `globe.png`
- `/` — the latest edition, and `/archive/` — every edition

The bundled `sample` edition is left out once a real edition exists. Run `npm ci --prefix site && node site/build.mjs` to build into `_site/` locally.
