"""Fetch Seoul places from the Korea Tourism Organization TourAPI (KorService2 / EngService2)
and save small JSON files the site loads per tab and language.
Needs env TOURAPI_KEY (the Decoding key from data.go.kr)."""
import json, os, sys, time, urllib.parse, urllib.request

KEY = os.environ.get("TOURAPI_KEY", "").strip()
if not KEY:
    sys.exit("TOURAPI_KEY is not set")
OUT = os.path.join(os.path.dirname(__file__), "..", "data")
os.makedirs(OUT, exist_ok=True)

SERVICES = {
    "ko": ("KorService2", {"eat": [39], "do": [12, 14, 28], "shop": [38]}),
    "en": ("EngService2", {"eat": [82], "do": [76, 78, 75], "shop": [79]}),
}

def call(service, op, params):
    q = {"serviceKey": KEY, "MobileOS": "ETC", "MobileApp": "SeoulLocalPick", "_type": "json"}
    q.update(params)
    url = "https://apis.data.go.kr/B551011/%s/%s?%s" % (service, op, urllib.parse.urlencode(q))
    for attempt in range(4):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                raw = r.read().decode("utf-8")
            data = json.loads(raw)
            return data["response"]["body"]
        except Exception as e:  # retry on network or parse errors
            print("  retry", attempt + 1, op, params.get("contentTypeId"), str(e)[:160])
            time.sleep(3 * (attempt + 1))
    raise RuntimeError("TourAPI call failed: %s %s" % (op, params))

def items_of(body):
    it = body.get("items") or {}
    if isinstance(it, str):
        return []
    it = it.get("item") or []
    return it if isinstance(it, list) else [it]

def fetch_type(service, ctype):
    # Seoul: new legal-dong code 11; fall back to the old area code 1.
    for region in ({"lDongRegnCd": "11"}, {"areaCode": "1"}):
        out, page = [], 1
        try:
            while True:
                body = call(service, "areaBasedList2", dict(region, contentTypeId=ctype, numOfRows=1000, pageNo=page, arrange="Q"))
                got = items_of(body)
                out += got
                total = int(body.get("totalCount") or 0)
                if not got or len(out) >= total:
                    break
                page += 1
        except RuntimeError:
            out = []
        if out:
            print("  type", ctype, "via", region, len(out))
            return out
    print("  type", ctype, "no data")
    return []

def https(u):
    return ("https://" + u[7:]) if u and u.startswith("http://") else (u or "")

def slim(it):
    try:
        lat, lng = float(it.get("mapy") or 0), float(it.get("mapx") or 0)
    except ValueError:
        return None
    if not lat or not lng:
        return None
    return {
        "id": str(it.get("contentid")),
        "n": (it.get("title") or "").strip(),
        "a": (it.get("addr1") or "").strip(),
        "p": [round(lat, 5), round(lng, 5)],
        "img": https(it.get("firstimage2") or it.get("firstimage") or ""),
        "t": str(it.get("contenttypeid") or ""),
        "c": it.get("cat3") or it.get("lclsSystm3") or "",
    }

summary = {}
for lang, (service, tabs) in SERVICES.items():
    for tab, types in tabs.items():
        rows, seen = [], set()
        for t in types:
            for it in fetch_type(service, t):
                s = slim(it)
                if s and s["id"] not in seen:
                    seen.add(s["id"]); rows.append(s)
        path = os.path.join(OUT, "%s_%s.json" % (lang, tab))
        with open(path, "w", encoding="utf-8") as f:
            json.dump(rows, f, ensure_ascii=False, separators=(",", ":"))
        summary["%s_%s" % (lang, tab)] = len(rows)
        print(lang, tab, len(rows))
summary["updated"] = time.strftime("%Y-%m-%d")
with open(os.path.join(OUT, "meta.json"), "w", encoding="utf-8") as f:
    json.dump(summary, f, ensure_ascii=False)
print(summary)
