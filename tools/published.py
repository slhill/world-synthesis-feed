#!/usr/bin/env python3
"""Wait until the public site serves an edition, so readers who open the app see it.

    python3 tools/published.py YYYY-MM-DD [--minutes 12]

Polls https://slhill.github.io/world-synthesis-feed/index.json (bypassing caches)
until its first edition is the given date. Prints "published" and exits 0, or
prints "not published after N minutes" and exits 1.
"""
import json
import sys
import time
import urllib.request

URL = 'https://slhill.github.io/world-synthesis-feed/index.json'


def first_date() -> str:
    req = urllib.request.Request(f'{URL}?t={int(time.time())}', headers={'Cache-Control': 'no-cache'})
    with urllib.request.urlopen(req, timeout=20) as r:
        idx = json.load(r)
    eds = idx.get('editions') or []
    return eds[0].get('date', '') if eds else ''


def main() -> int:
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return 2
    date = args[0]
    minutes = float(args[args.index('--minutes') + 1]) if '--minutes' in args else 12
    end = time.time() + minutes * 60
    while True:
        try:
            if first_date() == date:
                print('published')
                return 0
        except Exception as e:  # network hiccup: try again
            print(f'(retrying: {e})', file=sys.stderr)
        if time.time() > end:
            print(f'not published after {minutes:g} minutes')
            return 1
        time.sleep(15)


if __name__ == '__main__':
    sys.exit(main())
