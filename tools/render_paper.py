#!/usr/bin/env python3
import json, sys, html, re, os
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
NM = os.path.join(HERE, "node_modules")

def esc(s):
    s = html.escape(str(s or ""))
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<!\*)\*(?!\*)(.+?)\*", r"<em>\1</em>", s)
    return s

def attr(obj):
    return html.escape(json.dumps(obj), quote=True)

import zlib, base64
_u = lambda b: zlib.decompress(base64.b64decode("".join(b.split()))).decode()
# CSS and map JavaScript are stored compressed to keep this file short
CSS = _u("""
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
qYNE
""")

MAPJS = _u("""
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
""")


PALETTE = ["#b03a17", "#29496b", "#8a9bb0", "#d39a5b", "#5d7d4a", "#7a5c8e", "#c9b79c", "#3f8a8a", "#9b4f5b", "#6b6b6b"]

def _num(v):
    return f"{v:,.0f}" if abs(v) >= 100 else (f"{v:,.1f}" if abs(v) >= 10 else f"{v:,.2f}")

def line_chart(c):
    if not c or len(c.get("points", [])) < 2: return ""
    pts = c["points"]; ys = [p["y"] for p in pts]
    lo, hi = min(ys), max(ys); pad = (hi - lo) * 0.12 or abs(hi) * 0.05 or 1; lo -= pad; hi += pad
    W, H, L, R, T, B = 220, 92, 30, 8, 8, 16
    X = lambda i: L + (W - L - R) * i / (len(pts) - 1)
    Y = lambda v: T + (H - T - B) * (1 - (v - lo) / (hi - lo))
    d = " ".join(f"{'M' if i == 0 else 'L'}{X(i):.1f},{Y(p['y']):.1f}" for i, p in enumerate(pts))
    area = d + f" L{X(len(pts)-1):.1f},{H-B} L{X(0):.1f},{H-B} Z"
    grid = "".join(f"<line x1='{L}' x2='{W-R}' y1='{Y(v):.1f}' y2='{Y(v):.1f}' stroke='#e2dccf' stroke-width='.6'/>"
                   f"<text x='{L-3}' y='{Y(v)+2.5:.1f}' text-anchor='end' font-size='6.5' fill='#666'>{_num(v)}</text>"
                   for v in (lo + pad, (lo + hi) / 2, hi - pad))
    xl = (f"<text x='{X(0):.1f}' y='{H-4}' font-size='6.5' fill='#666'>{html.escape(str(pts[0]['x']))}</text>"
          f"<text x='{X(len(pts)-1):.1f}' y='{H-4}' text-anchor='end' font-size='6.5' fill='#666'>{html.escape(str(pts[-1]['x']))}</text>")
    hl = "".join(f"<circle cx='{X(i):.1f}' cy='{Y(p['y']):.1f}' r='2' fill='#b03a17'/>"
                 f"<text x='{X(i)+(-3 if i > len(pts)/2 else 3):.1f}' y='{Y(p['y'])-4:.1f}' text-anchor='{'end' if i > len(pts)/2 else 'start'}' font-size='6.8' font-weight='700' fill='#1b1b1b'>{html.escape(str(p.get('label', _num(p['y']))))}</text>"
                 for i, p in enumerate(pts) if p.get("label") or i == len(pts) - 1)
    svg = (f"<svg viewBox='0 0 {W} {H}' class='lchart' font-family='Fira Sans,sans-serif'>{grid}"
           f"<path d='{area}' fill='#b03a17' fill-opacity='.08'/><path d='{d}' fill='none' stroke='#b03a17' stroke-width='1.6' stroke-linejoin='round'/>{hl}{xl}</svg>")
    unit = f" ({esc(c['unit'])})" if c.get("unit") else ""
    foot = " · ".join(esc(x) for x in (c.get("note"), c.get("source")) if x)
    return f"<div class='viz'><div class='vt'>{esc(c['title'])}{unit}</div>{svg}{f'<div class=vs>{foot}</div>' if foot else ''}</div>"

def seat_chart(c):
    if not c or not c.get("parties"): return ""
    import math
    total = c.get("total") or sum(p["seats"] for p in c["parties"])
    rows = max(3, min(9, round(math.sqrt(total / 3.2))))
    R, r0 = 100.0, 38.0
    radii = [r0 + (R - r0) * i / (rows - 1) for i in range(rows)]
    counts = [max(1, round(total * r / sum(radii))) for r in radii]
    counts[-1] += total - sum(counts)
    dot = min(5.2, 0.42 * (R - r0) / rows * 1.9)
    seats = []
    for r, n in zip(radii, counts):
        for k in range(n):
            a = math.pi * (1 - (k + 0.5) / n)
            seats.append((a, 110 + r * math.cos(a), 106 - r * math.sin(a)))
    seats.sort(key=lambda t: -t[0])
    cols, legend = [], ""
    for j, p in enumerate(c["parties"]):
        col = p.get("color") or PALETTE[j % len(PALETTE)]
        cols += [col] * p["seats"]
        legend += f"<span class='lg'><i style='background:{col}'></i>{esc(p['name'])} {p['seats']}</span>"
    cols += ["#e6e1d6"] * (total - len(cols))
    dots = "".join(f"<circle cx='{x:.1f}' cy='{y:.1f}' r='{dot/2:.2f}' fill='{cols[i]}'/>" for i, (a, x, y) in enumerate(seats))
    maj = (f"<line x1='110' y1='0' x2='110' y2='{106 - r0 + 4}' stroke='#1b1b1b' stroke-dasharray='2 2' stroke-width='.7'/>"
           f"<text x='110' y='103' text-anchor='middle' font-size='7' font-weight='700' fill='#1b1b1b'>{c['majority']} for majority</text>") if c.get("majority") else ""
    svg = f"<svg viewBox='0 0 220 112' class='seats' font-family='Fira Sans,sans-serif'>{dots}{maj}</svg>"
    src = f"<div class='vs'>{esc(c['source'])}</div>" if c.get("source") else ""
    return f"<div class='viz'><div class='vt'>{esc(c['title'])}</div>{svg}<div class='legend'>{legend}</div>{src}</div>"

def timeline(lst, title="How we got here"):
    if not lst: return ""
    rows = "".join(f"<li><b>{esc(e['date'])}</b><span>{esc(e['text'])}</span></li>" for e in lst)
    return f"<div class='viz tl'><div class='vt'>{esc(title)}</div><ol>{rows}</ol></div>"

def spark(series, w=70, h=18):
    if not series or len(series) < 2: return ""
    lo, hi = min(series), max(series); rng = (hi - lo) or 1
    pts = " ".join(f"{w * i / (len(series) - 1):.1f},{h - 2 - (h - 4) * (v - lo) / rng:.1f}" for i, v in enumerate(series))
    return f"<svg viewBox='0 0 {w} {h}' class='spark'><polyline points='{pts}' fill='none' stroke='#29496b' stroke-width='1.3'/></svg>"

def markets_strip(lst):
    if not lst: return ""
    cells = ""
    for m in lst:
        ch = str(m.get("change", ""))
        cls = "up" if ch.startswith("+") else ("dn" if ch.startswith(("-", "−")) else "")
        cells += (f"<div class='mk'><div class='mn'>{esc(m['name'])}</div><div class='mv'>{esc(m['value'])} "
                  f"<span class='{cls}'>{esc(ch)}</span></div>{spark(m.get('series'))}</div>")
    note = esc(lst[0].get("asof", "")) if lst and lst[0].get("asof") else ""
    return f"<div class='markets'><div class='mh3'>Markets &amp; indicators <span>{note}</span></div><div class='mkrow'>{cells}</div></div>"

def visuals(s):
    return (stats(s.get("stats")) + chart(s.get("chart")) + line_chart(s.get("line")) +
            seat_chart(s.get("seats")) + timeline(s.get("timeline")))

def map_svg(spec):
    return f"<svg class='map' data-spec=\"{attr(spec)}\"></svg>"

def locator(place):
    if not place: return ""
    spec = {"kind": "loc", "lon": place["lon"], "lat": place["lat"], "span": place.get("span", 12),
            "highlight": place.get("highlight", []), "secondary": place.get("secondary", []),
            "markers": [{"lon": place["lon"], "lat": place["lat"], "label": place.get("label", "")}] +
                       [{"lon": m["lon"], "lat": m["lat"], "label": m.get("label", ""), "minor": True} for m in place.get("extra", [])]}
    return f"<div class='loc'>{map_svg(spec)}</div>"

def stats(lst):
    if not lst: return ""
    return "<div class='stats'>" + "".join(f"<div class='stat'><div class='v'>{esc(s['value'])}</div><div class='l'>{esc(s['label'])}</div></div>" for s in lst) + "</div>"

def chart(c):
    if not c: return ""
    mx = max([b["value"] for b in c["bars"]] + [c.get("mark") or 0]) * 1.05 or 1
    rows = ""
    for b in c["bars"]:
        mark = f"<div class='mark' style='left:{100 * c['mark'] / mx:.1f}%'></div>" if c.get("mark") else ""
        rows += (f"<div class='bar{' hi' if b.get('highlight') else ''}'><span>{esc(b['label'])}</span>"
                 f"<div class='track'><div class='fill' style='width:{100 * b['value'] / mx:.1f}%'></div>{mark}</div>"
                 f"<span class='val'>{esc(b.get('display', b['value']))}</span></div>")
    ml = f"<div class='ml'>Dashed line: {esc(c.get('mark_label', ''))}</div>" if c.get("mark") else ""
    src = f"<div class='ml'>{esc(c['source'])}</div>" if c.get("source") else ""
    return f"<div class='chart'><div class='t'>{esc(c['title'])}</div>{rows}{ml}{src}</div>"

def views_box(s):
    v = s.get("views")
    if v:
        lis = "".join(f"<li><b>{esc(x['who'])}</b> {esc(x['view'])}</li>" for x in v)
        return f"<div class='framed'><span class='lbl'>How it's seen</span><ul class='views'>{lis}</ul></div>"
    if s.get("framing"):
        return f"<div class='framed'><span class='lbl'>How it's framed</span><p>{esc(s['framing'])}</p></div>"
    return ""

def missing_section(lst):
    if not lst: return ""
    cards = ""
    for m in lst:
        loc = locator(m.get("place")) if m.get("place") else ""
        ev = f"<div class='ev'>{esc(m['evidence'])}</div>" if m.get("evidence") else ""
        why = f"<p class='why'><b>Why it matters:</b> {esc(m['why'])}</p>" if m.get("why") else ""
        cards += (f"<div class='mcard'><div class='kicker'>{esc(m.get('where', ''))}</div><h4>{esc(m['title'])}</h4>"
                  f"{figure(m.get('image')) or loc}<p>{esc(m['text'])}</p>{why}{ev}</div>")
    return (f"<div class='missing'><h3 class='mh'>Missing from the world's front pages</h3>"
            f"<div class='mgrid' style='grid-template-columns: repeat({min(len(lst), 3)}, 1fr)'>{cards}</div></div>")

def feature_section(lst, title, cls=""):
    if not lst: return ""
    cards = ""
    for j, s in enumerate(lst):
        kick = " · ".join(esc(x) for x in (s.get("field"), s.get("where")) if x)
        why = f"<p class='why'><b>Why it matters:</b> {esc(s['why'])}</p>" if s.get("why") else ""
        head = f"<h3 class='sh'>{title}</h3>" if j == 0 else ""
        cards += (f"<div class='scard {cls}{' first' if j == 0 else ''}'>{head}<div class='kicker'>{kick}</div><h4>{esc(s['title'])}</h4>"
                  f"{figure(s.get('image'))}<p>{esc(s['text'])}</p>{why}{visuals(s)}</div>")
    return cards

def week_ahead(lst):
    if not lst: return ""
    rows = "".join(f"<li><b>{esc(e['date'])}</b> <span class='where'>{esc(e.get('where', ''))}</span>{esc(e['text'])}</li>" for e in lst)
    return f"<div class='week'><h3 class='sh'>The week ahead</h3><ol>{rows}</ol></div>"

def items(lst):
    return "".join(f"<div class='item'><span class='where'>{esc(r['where'])}</span>{esc(r['text'])}</div>" for r in lst)


import base64, mimetypes
IMG_BASE = HERE

def img_uri(path):
    p = path if os.path.isabs(path) else os.path.join(IMG_BASE, path)
    mt = mimetypes.guess_type(p)[0] or "image/jpeg"
    return f"data:{mt};base64," + base64.b64encode(open(p, "rb").read()).decode()

def figure(img, cls="ph"):
    if not img or not img.get("file"): return ""
    try: uri = img_uri(img["file"])
    except OSError: return ""
    cap = esc(img.get("caption", ""))
    cred = f" <i>{esc(img['credit'])}</i>" if img.get("credit") else ""
    return f"<figure class='{cls}'><img src='{uri}' alt=''><figcaption>{cap}{cred}</figcaption></figure>"

INSIDE = {"roundup": "Around the world", "swiss": "Switzerland & neighbours", "opinion": "Opinion around the world",
          "business": "Business & economy", "science": "Science & technology", "week": "The week ahead"}

def find_pages(pdf):
    import subprocess
    n = int(re.search(r"Pages:\s+(\d+)", subprocess.run(["pdfinfo", pdf], capture_output=True, text=True).stdout).group(1))
    texts = {k: re.sub(r"\s+", " ", subprocess.run(["pdftotext", "-f", str(k), "-l", str(k), pdf, "-"], capture_output=True, text=True).stdout).lower()
             for k in range(2, n + 1)}
    out = {}
    for key, needle in INSIDE.items():
        for k in range(2, n + 1):
            if needle.lower() in texts[k]: out[key] = k; break
    return out

def render(data, pagemap=None):
    ed = data["edition"]
    title = ed.get("title", "The World Synthesis")
    o = [f"<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><title>{esc(title)}</title><style>{CSS}</style></head><body>"]
    pm = pagemap or {}
    ear_items = [("World", pm.get("roundup", 0)), ("Swiss, Vaud, Colombia", pm.get("swiss", 0)),
                 ("Opinion", pm.get("opinion", 0)), ("Business", pm.get("business", 0)), ("Science", pm.get("science", 0)), ("Week ahead", pm.get("week", 0))]
    box = ed.get("ear_box") or {"head": "Inside", "text": " · ".join(f"{a} p.{b}" for a, b in ear_items)}
    o.append(f"""<div class='mast'><div class='ears'><span>{esc(ed.get('ear_left', 'Lausanne edition'))}</span>
      <span><b style='color:var(--accent)'>{esc(box['head'])}</b> · {esc(box['text'])}</span></div>
      <div class='title'>{esc(title)}</div>
      <div class='tag'>{esc(ed.get('tagline', 'A daily reading of the world press, in its own languages'))}</div></div>
      <div class='dateline'><span>{esc(ed['date_long'])}</span><span>{esc(ed.get('coverage', ''))}</span>
      <span>{esc(ed.get('edition_label', 'Morning edition'))}</span></div>""")
    stories = data["stories"]
    markers = [{"lon": s["place"]["lon"], "lat": s["place"]["lat"], "n": i + 1} for i, s in enumerate(stories) if s.get("place")]
    world_hi = sorted({c for s in stories if s.get("place") for c in s["place"].get("highlight", [])})
    world_lo = sorted({c for m in data.get("missing", []) if m.get("place") for c in m["place"].get("highlight", [])} |
                      {c for r in (data.get("roundup") or []) for c in r.get("countries", [])} - set(world_hi))
    brief = ""
    for h in data["headlines"]:
        n = h.get("story") if isinstance(h, dict) else None
        txt = h["text"] if isinstance(h, dict) else h
        tg = f"<span class='stag'>{esc(h['tag'])}</span>" if isinstance(h, dict) and h.get("tag") else ""
        brief += f"<li><span class='num'>{n if n else '•'}</span>{esc(txt)}{tg}</li>"
    o.append(markets_strip(data.get("markets")))
    s0 = stories[0]
    st0 = f"<span class='stag'>{esc(s0['status'])}</span>" if s0.get("status") else ""
    dek0 = f"<p class='dek'>{esc(s0['dek'])}</p>" if s0.get("dek") else ""
    hd0 = f"<header><div class='kicker'><span class='num'>1</span>{esc(s0.get('kicker', ''))}{st0}</div><h2>{esc(s0['title'])}</h2>{dek0}</header>"
    vis = ""
    if (s0.get("image") or {}).get("file"):
        try:
            im = s0["image"]; cred = f" <i>{esc(im['credit'])}</i>" if im.get("credit") else ""
            inset = f"<div class='inset'>{locator(s0.get('place'))}</div>" if s0.get("place") else ""
            vis = (f"<div class='visbox'><img class='vis' src='{img_uri(im['file'])}' alt=''>{inset}</div>"
                   f"<figcaption>{esc(im.get('caption', ''))}{cred}</figcaption>")
        except OSError:
            pass
    if not vis and s0.get("place"):
        vis = locator(s0["place"]).replace("<svg class='map'", "<svg class='map vis'").replace("<div class='loc'>", "<div>")
    lead_extras = chart(s0.get("chart")) + line_chart(s0.get("line")) + seat_chart(s0.get("seats"))
    paras0 = "".join(f"<p>{esc(p)}</p>" for p in s0["facts"])
    tl0 = f"<div class='tlbox'>{timeline(s0.get('timeline'))}</div>" if s0.get("timeline") else ""
    o.append(f"<div class='fp'><div class='fgrid'>"
             f"<article class='lead2'>{hd0}<div class='leadvis'>{vis}</div>"
             f"<div class='txt'>{paras0}{views_box(s0)}{lead_extras}</div></article>"
             f"<aside class='rail'><div class='brief'><h3>Today in brief</h3><ol>{brief}</ol></div><div class='rstats'>{stats(s0.get('stats'))}</div>{tl0}</aside></div>"
             f"<div class='worldstrip'><div class='whead'><h3>Where today's stories are</h3>"
             f"<span class='caption'>Numbers match the main stories. Dark: their countries. Light: other countries in this edition.</span></div>"
             f"{map_svg({'kind': 'world', 'strip': True, 'highlight': world_hi, 'secondary': world_lo, 'markers': markers})}"
             f"{('<div class=covnote>' + esc(ed['coverage_note']) + '</div>') if ed.get('coverage_note') else ''}</div></div>")
    for i, s in enumerate(stories):
        if i == 0:
            if len(stories) < 2: o.append("<div class='stories'>")
            continue
        st = f"<span class='stag'>{esc(s['status'])}</span>" if s.get("status") else ""
        dek = f"<p class='dek'>{esc(s['dek'])}</p>" if s.get("dek") and i < 2 else ""
        hd = f"<header><div class='kicker'><span class='num'>{i + 1}</span>{esc(s.get('kicker', ''))}{st}</div><h2>{esc(s['title'])}</h2>{dek}</header>"
        paras = "".join(f"<p>{esc(p)}</p>" for p in s["facts"])
        framed = views_box(s)
        extras = visuals(s)
        if i == 1:
            o.append(f"<article class='second'><div class='hd'>{hd}</div><div class='body'>{figure(s.get('image'))}{paras}{locator(s.get('place'))}{extras}{framed}</div></article><div class='stories'>")
        else:
            ps = [f"<p>{esc(x)}</p>" for x in s["facts"]]
            loc = locator(s.get("place"))
            body = ps[0] + figure(s.get("image")) + loc + "".join(ps[1:]) if ps else loc
            o.append(f"<article><div class='hd'>{hd}</div>{body}{extras}{framed}</article>")
    o.append("</div>")
    lmap = map_svg({"kind": "loc", "lon": 7.6, "lat": 46.75, "span": 5.2, "secondary": ["Switzerland"],
                    "markers": [{"lon": 6.633, "lat": 46.52, "label": "Lausanne"}, {"lon": 7.447, "lat": 46.948, "minor": True},
                                {"lon": 6.143, "lat": 46.204, "minor": True}, {"lon": 8.54, "lat": 47.37, "minor": True}]})
    cmap = map_svg({"kind": "loc", "lon": -73.5, "lat": 4.6, "span": 15, "secondary": ["Colombia"],
                    "markers": [{"lon": -74.08, "lat": 4.71, "label": "Bogotá"}, {"lon": -75.57, "lat": 6.25, "minor": True},
                                {"lon": -76.53, "lat": 3.45, "minor": True}, {"lon": -74.8, "lat": 10.96, "minor": True}]})
    o.append(missing_section(data.get("missing")))
    o.append(f"<div class='panel radar'><h3>{'Around the world'}</h3>"
             f"<div class='cols'>{items(data.get('roundup', []))}</div></div>"
             f"<div class='lower'><div class='panel tint'><h3>Switzerland &amp; neighbours</h3>{items(data['swiss'])}{chart(data.get('swiss_chart'))}{line_chart(data.get('swiss_line'))}</div>"
             f"<div class='panel tint'><h3>Lausanne &amp; Vaud</h3>{lmap}{items(data.get('local', []))}{chart(data.get('local_chart'))}{line_chart(data.get('local_line'))}</div>"
             f"<div class='panel tint'><h3>Colombia</h3>{cmap}{items(data.get('colombia', []))}{chart(data.get('colombia_chart'))}{line_chart(data.get('colombia_line'))}</div></div>")
    feat = feature_section(data.get("opinion"), "Opinion around the world", "op") + feature_section(data.get("business"), "Business &amp; economy", "biz") + feature_section(data.get("science"), "Science &amp; technology")
    if feat: o.append(f"<div class='scitech'><div class='scols'>{feat}</div></div>")
    o.append(week_ahead(data.get("week")))
    regs = ""
    for reg in data["sources"]:
        links = " · ".join(f"<a href='{html.escape(it['url'])}'>{esc(it['name'])}</a>" if it.get("url") else esc(it["name"]) for it in reg["items"])
        regs += f"<div class='reg'><b>{esc(reg['region'])}</b>{links or '(none reachable today)'}</div>"
    cov = chart({'title': 'Outlets read today, by region', 'bars': [{'label': r['region'], 'value': len(r['items'])} for r in data['sources']]})
    o.append(f"<div class='sources'><h3>Sources read for this edition</h3><div class='srcwrap'><div class='covchart'>{cov}</div><div class='srcgrid'>{regs}</div></div>")
    if data.get("gaps"):
        o.append(f"<div class='gaps'>{esc(data['gaps'])}</div>")
    o.append("</div>")
    js = "".join(open(os.path.join(NM, p), encoding="utf-8").read() + "\n" for p in
                 ["d3-array/dist/d3-array.min.js", "d3-geo/dist/d3-geo.min.js", "topojson-client/dist/topojson-client.min.js"])
    topo = open(os.path.join(NM, "world-atlas/countries-50m.json"), encoding="utf-8").read()
    o.append(f"<script>{js}</script><script>const TOPO = {topo};</script><script>{MAPJS}</script></body></html>")
    return "".join(o)

PAGES = 6
VARIANTS = [dict(fs=fs, loc=loc, lead=1.35) for fs in (10.5, 10.2, 10.8, 11.1, 11.5) for loc in (24, 30, 36)]

def measure(pdf):
    import subprocess, tempfile, glob
    from PIL import Image
    import numpy as np
    d = tempfile.mkdtemp()
    subprocess.run(["pdftoppm", "-r", "30", "-gray", pdf, os.path.join(d, "p")], check=True)
    files = sorted(glob.glob(os.path.join(d, "p-*.pgm")))
    mm = 25.4 / 30
    worst, worst_pg, trail, total = 0.0, 0, 0.0, 0.0
    for k, f in enumerate(files):
        a = np.asarray(Image.open(f)).astype(int)
        H, Wd = a.shape
        top, bot = int(13 / mm), H - int(15 / mm)
        left, right = int(12 / mm), Wd - int(12 / mm)
        ink = a[top:bot, left:right] < 244
        rows_any = ink.any(axis=1)
        last_ink = (np.where(rows_any)[0].max() if rows_any.any() else 0)
        if k == len(files) - 1:
            trail = (len(rows_any) - 1 - last_ink) * mm
        cw = ink.shape[1] / 3
        for c in range(3):
            strip = ink[:, int(c * cw + cw * .06): int((c + 1) * cw - cw * .06)].any(axis=1)
            end = last_ink if k == len(files) - 1 else len(strip) - 1
            run = best = 0
            for v in list(strip[:end + 1]) + [True]:
                if v:
                    if run * mm > 10: total += run * mm - 10
                    run = 0
                else:
                    run += 1
                best = max(best, run)
            if best * mm > worst:
                worst, worst_pg = best * mm, k + 1
    return len(files), worst, worst_pg, trail, total

def main(src, dst):
    import shutil, tempfile
    global IMG_BASE
    IMG_BASE = os.path.dirname(os.path.abspath(src))
    data = json.load(open(src, encoding="utf-8"))
    page = render(data)
    ed = data["edition"]
    footer = ("<div style='width:100%;font-family:Fira Sans,sans-serif;font-size:7pt;color:#777;padding:0 12mm;"
              "display:flex;justify-content:space-between'><span>" + html.escape(ed.get('title', 'The World Synthesis')) +
              " · " + html.escape(ed['date_long']) + "</span><span>Page <span class='pageNumber'></span> of "
              "<span class='totalPages'></span></span></div>")
    tmp = tempfile.mkdtemp()
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        def run(i, v, page, out):
            pg = b.new_page(viewport={"width": 703, "height": 1017})
            pg.emulate_media(media="print")
            vpage = page.replace(":root{--fs:10.5pt;--loc:24mm;--world:54mm;--lead:1.35;",
                                 f":root{{--fs:{v['fs']}pt;--loc:{v['loc']}mm;--world:54mm;--lead:{v['lead']};")
            pg.set_content(vpage, wait_until="load")
            pg.wait_for_function("window.mapsDone === true", timeout=20000)
            over = pg.evaluate("window.leadOver === true")
            fgap = pg.evaluate("window.frontGap || 0") * 25.4 / 96
            pg.pdf(path=out, format="A4", print_background=True, display_header_footer=True,
                   header_template="<div></div>", footer_template=footer,
                   margin={"top": "13mm", "bottom": "15mm", "left": "12mm", "right": "12mm"})
            pg.close()
            return over, fgap
        fgaps = {}
        for i, v in enumerate(VARIANTS):
            out = os.path.join(tmp, f"v{i}.pdf")
            over, fgaps[i] = run(i, v, page, out)
            n, worst, wp, trail, total = measure(out)
            score = total * 2 + max(worst - 15, 0) * 2 + abs(v['fs'] - 10.5) * 4 + over * 500 + abs(n - PAGES) * 300 + (trail if n == PAGES else 0)
            results.append((score, i, n, worst, wp, trail, over))
        results.sort()
        score, i, n, worst, wp, trail, over = results[0]
        pagemap = find_pages(os.path.join(tmp, f"v{i}.pdf"))
        final = os.path.join(tmp, "final.pdf")
        run(i, VARIANTS[i], render(data, pagemap), final)
        n2 = measure(final)[0]
        b.close()
    shutil.copy(final if n2 == n else os.path.join(tmp, f"v{i}.pdf"), dst)
    print("Inside index pages:", pagemap, "| front page spare space %.0f mm" % fgaps[i])
    print(f"Chosen layout {VARIANTS[i]}: {n} pages, largest internal gap {worst:.0f} mm (page {wp}), "
          f"blank at end of last page {trail:.0f} mm")
    if over:
        print("WARNING: the lead does not fit on page 1; shorten its facts or views, or drop one of its graphics, and re-run.")
    if n != PAGES or trail > 25:
        print(f"WARNING: the paper should fill exactly {PAGES} pages; it has {n}, with {trail:.0f} mm blank at the end. "
              + ("Add real content (more items, views or graphics) and re-run." if n < PAGES or trail > 25 else "Trim content and re-run."))
    if worst > 22:
        print(f"WARNING: a gap of {worst:.0f} mm remains on page {wp}; rebalance the content there and re-run.")

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
