"""Find a photo for each hand-picked place (QUERY table in index.html) with TourAPI keyword search.
Writes data/curated_img.json: {place_id: image_url}. Needs env TOURAPI_KEY."""
import json, os, re, sys, time, urllib.parse, urllib.request
KEY = os.environ.get("TOURAPI_KEY", "").strip()
if not KEY:
    sys.exit("TOURAPI_KEY is not set")
HERE = os.path.dirname(__file__)
html = open(os.path.join(HERE, "..", "index.html"), encoding="utf-8").read()
qblock = html[html.index("var QUERY"):]
qblock = qblock[:qblock.index("};")]
pairs = re.findall(r'(\w+):\s*\["([^"]+)",\s*"([^"]+)"\]', qblock)
STOP = {"골목", "거리", "시장", "서울", "본점", "길"}

def search(kw):
    q = {"serviceKey": KEY, "MobileOS": "ETC", "MobileApp": "SeoulLocalPick", "_type": "json", "keyword": kw, "numOfRows": 20, "pageNo": 1, "arrange": "Q"}
    url = "https://apis.data.go.kr/B551011/KorService2/searchKeyword2?" + urllib.parse.urlencode(q)
    for a in range(3):
        try:
            with urllib.request.urlopen(url, timeout=40) as r:
                body = json.loads(r.read().decode("utf-8"))["response"]["body"]
            it = body.get("items") or {}
            if isinstance(it, str): return []
            it = it.get("item") or []
            return it if isinstance(it, list) else [it]
        except Exception as e:
            print("  retry", kw, str(e)[:120]); time.sleep(2 * (a + 1))
    return []

def tokens(s):
    return [t for t in re.split(r"[\s·()]+", s) if len(t) >= 2 and t not in STOP]

out = {}
for pid, ko, en in pairs:
    found = ""
    for kw in [ko, " ".join(tokens(ko)[:2]), (tokens(ko) or [ko])[0]]:
        if not kw: continue
        for it in search(kw):
            img = it.get("firstimage") or it.get("firstimage2") or ""
            addr = it.get("addr1") or ""
            title = it.get("title") or ""
            if not img or not addr.startswith("서울"): continue
            if any(t in title for t in tokens(ko)) or any(t in title for t in tokens(kw)):
                found = ("https://" + img[7:]) if img.startswith("http://") else img
                print(pid, ko, "->", title); break
        if found: break
    if found: out[pid] = found
    else: print(pid, ko, "-> none")
with open(os.path.join(HERE, "..", "data", "curated_img.json"), "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=0)
print(len(out), "of", len(pairs))
