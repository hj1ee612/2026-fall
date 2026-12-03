"""Product thumbnails for the '인기템' items via the official Naver Search API (shopping).
Needs repo secrets NAVER_CLIENT_ID / NAVER_CLIENT_SECRET (developers.naver.com, 검색 API).
Writes data/pick_naver.json: { "<store>|<ko name>": {t: image url, u: product link} }."""
import json, os, re, sys, time, urllib.parse, urllib.request, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
cid, sec = os.environ.get("NAVER_CLIENT_ID"), os.environ.get("NAVER_CLIENT_SECRET")
if not cid or not sec:
    sys.exit("NAVER_CLIENT_ID / NAVER_CLIENT_SECRET secrets are missing")
src = (ROOT / "index.html").read_text(encoding="utf-8")
picks = json.loads(re.search(r"^var PICKS = (\[.*\]);$", src, re.M).group(1))
out = {}
for r in picks:
    key = r[0] + "|" + r[4]
    q = re.sub(r"\s*\(.*?\)", "", r[4]).strip()
    url = "https://openapi.naver.com/v1/search/shop.json?" + urllib.parse.urlencode({"query": q, "display": 5, "sort": "sim"})
    req = urllib.request.Request(url, headers={"X-Naver-Client-Id": cid, "X-Naver-Client-Secret": sec})
    try:
        with urllib.request.urlopen(req, timeout=20) as f:
            items = json.load(f).get("items", [])
    except Exception as e:
        print("ERR", key, e); time.sleep(1); continue
    it = next((i for i in items if i.get("image")), None)
    if it:
        out[key] = {"t": it["image"].replace("http://", "https://"), "u": it.get("link", "")}
        print("OK ", key, "<-", re.sub(r"<[^>]+>", "", it.get("title", ""))[:60])
    else:
        print("-- ", key)
    time.sleep(0.12)
(ROOT / "data" / "pick_naver.json").write_text(json.dumps(out, ensure_ascii=False, indent=0), encoding="utf-8")
print(len(out), "photos")
