# The World Synthesis: feed

Public feed for the World Synthesis reader app. A daily cloud routine writes each edition here; GitHub Pages serves it at <https://slhill.github.io/world-synthesis-feed/>.

| Path | What it is |
| --- | --- |
| `index.json` | Every edition, newest first: `{ "updated", "editions": [{ "date", "date_long", "headlines", "json", "pdf" }] }` |
| `<YYYY-MM-DD>/briefing.json` | The edition's content |
| `<YYYY-MM-DD>/images/*.jpg` | Its freely licensed photos |
| `<YYYY-MM-DD>/World Synthesis <YYYY-MM-DD>.pdf` | The six-page A4 PDF |
| `history.json` | A condensed list of the stories in the last 14 editions, so the routine never repeats one |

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
