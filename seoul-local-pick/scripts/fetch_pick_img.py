"""Find freely licensed (CC / public domain) photos on Wikimedia Commons for the
'인기템' items in index.html. Only files whose title contains every significant
word of the item's English name are accepted, and only with a free licence.
Writes data/pick_img.json: { "<store>|<ko name>": {t, u, a, l} }."""
import json, re, time, urllib.parse, urllib.request, html, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
src = (ROOT / "index.html").read_text(encoding="utf-8")
picks = json.loads(re.search(r"^var PICKS = (\[.*\]);$", src, re.M).group(1))
STOP = {"the", "and", "with", "for", "pack", "sheets", "set", "line", "big", "cup", "new", "mix", "cap",
        "standard", "musinsa", "daily", "basic", "classic", "original", "store", "convenience"}
UA = {"User-Agent": "SeoulLocalPick/1.0 (https://hj1ee612.github.io/2026-fall/seoul-local-pick/)"}

def words(s):
    s = re.sub(r"\(.*?\)", " ", s.lower())
    s = s.replace("é", "e").replace("ü", "u").replace("&", " ")
    return [w for w in re.findall(r"[a-z0-9]+", s) if (len(w) >= 3 or w.isdigit()) and w not in STOP]

def api(params):
    params.update(format="json", formatversion="2")
    url = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(params)
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
        return json.load(r)

def strip(h):
    return html.unescape(re.sub(r"<[^>]+>", "", h or "")).strip()[:60]

import sys
PINS = json.loads((ROOT / "scripts" / "pick_img_pins.json").read_text(encoding="utf-8"))
out = {}
if "--search" not in sys.argv:
    # Default: only photos a person has checked by eye (scripts/pick_img_pins.json).
    titles = list(PINS.items())
    for i in range(0, len(titles), 40):
        chunk = titles[i:i + 40]
        d = api(dict(action="query", titles="|".join(t for _, t in chunk), prop="imageinfo",
                     iiprop="url|extmetadata|mime", iiurlwidth=240))
        by = {p["title"]: p for p in d["query"]["pages"]}
        norm = {n["from"]: n["to"] for n in d["query"].get("normalized", [])}
        for key, t in chunk:
            p = by.get(norm.get(t, t))
            ii = (p or {}).get("imageinfo", [{}])[0]
            md = ii.get("extmetadata", {})
            if not ii.get("thumburl"):
                print("MISSING", key, t); continue
            out[key] = {"t": ii["thumburl"], "u": ii.get("descriptionurl"),
                        "a": strip(md.get("Artist", {}).get("value")) or "Wikimedia Commons",
                        "l": strip(md.get("LicenseShortName", {}).get("value"))}
    (ROOT / "data" / "pick_img.json").write_text(json.dumps(out, ensure_ascii=False, indent=0), encoding="utf-8")
    print(len(out), "photos"); sys.exit()
for r in picks:
    key = r[0] + "|" + r[4]
    ws = words(r[5])
    if not ws:
        continue
    q = " ".join(ws) + " filetype:bitmap"
    try:
        d = api(dict(action="query", generator="search", gsrsearch=q, gsrnamespace=6, gsrlimit=10,
                     prop="imageinfo", iiprop="url|extmetadata|mime", iiurlwidth=240))
    except Exception as e:
        print("ERR", key, e); time.sleep(2); continue
    pages = sorted((d.get("query") or {}).get("pages", []), key=lambda p: p.get("index", 99))
    for p in pages:
        title = p["title"].lower().replace("_", " ")
        tw = set(re.findall(r"[a-z0-9]+", title.replace("é", "e").replace("ü", "u")))
        if not all(w in tw for w in ws):
            continue
        ii = (p.get("imageinfo") or [{}])[0]
        if ii.get("mime") not in ("image/jpeg", "image/png", "image/webp"):
            continue
        md = ii.get("extmetadata", {})
        lic = strip(md.get("LicenseShortName", {}).get("value"))
        if not re.search(r"CC|Public domain|PD", lic, re.I) or re.search(r"\bNC\b|ND", lic):
            continue
        out[key] = {"t": ii.get("thumburl"), "u": ii.get("descriptionurl"),
                    "a": strip(md.get("Artist", {}).get("value")) or "Wikimedia Commons", "l": lic}
        print("OK ", key, "<-", p["title"], "|", lic)
        break
    else:
        print("-- ", key, "(", q, ")")
    time.sleep(0.4)

print(len(out), "candidates (search mode: review, then add good ones to pick_img_pins.json)")
