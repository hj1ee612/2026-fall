"""NAVER API HUB (naverapihub.apigw.ntruss.com) lookups for Local Pick.
- Image search: one product thumbnail per '인기템' item  -> data/pick_naver.json {key: {t, u}}
- Blog search: number of Naver blog posts per curated place -> data/blog_count.json {id: total}
Needs repo secrets NAVER_CLIENT_ID / NAVER_CLIENT_SECRET (API HUB application)."""
import json, os, re, sys, time, urllib.parse, urllib.request, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
cid, sec = os.environ.get("NAVER_CLIENT_ID"), os.environ.get("NAVER_CLIENT_SECRET")
if not cid or not sec:
    sys.exit("NAVER_CLIENT_ID / NAVER_CLIENT_SECRET secrets are missing")
BASE = "https://naverapihub.apigw.ntruss.com"
src = (ROOT / "index.html").read_text(encoding="utf-8")

def call(path, **q):
    url = BASE + path + "?" + urllib.parse.urlencode(q)
    req = urllib.request.Request(url, headers={"X-NCP-APIGW-API-KEY-ID": cid, "X-NCP-APIGW-API-KEY": sec})
    with urllib.request.urlopen(req, timeout=20) as f:
        return json.load(f)

def strip(s): return re.sub(r"<[^>]+>", "", s or "")

# 1) product images
picks = json.loads(re.search(r"^var PICKS = (\[.*\]);$", src, re.M).group(1))
REJECT = set(json.loads((ROOT / "scripts" / "naver_img_reject.json").read_text(encoding="utf-8")))  # wrong photos found by eye
img = {}
for r in picks:
    key = r[0] + "|" + r[4]
    if key in REJECT:
        continue
    q = re.sub(r"\s*\(.*?\)", "", r[4]).strip()
    try:
        items = call("/search/v1/image", query=q, display=10, sort="sim", filter="medium").get("items", [])
    except Exception as e:
        print("ERR img", key, e); time.sleep(1); continue
    pick = next((i for i in items if int(i.get("sizewidth") or 0) >= 300 and int(i.get("sizeheight") or 0) >= 300), None) or (items[0] if items else None)
    if pick:
        img[key] = {"t": pick["thumbnail"].replace("http://", "https://"), "u": pick.get("link", "")}
        print("IMG", key, "<-", strip(pick.get("title"))[:50])
    time.sleep(0.12)
(ROOT / "data" / "pick_naver.json").write_text(json.dumps(img, ensure_ascii=False, indent=0), encoding="utf-8")
print(len(img), "product images")

# 2) blog post counts for curated places
qblock = re.search(r"var QUERY = \{(.*?)\n\};", src, re.S).group(1)
places = re.findall(r'(\w+): \["([^"]+)",', qblock)
blog = {}
for pid, name in places:
    try:
        d = call("/search/v1/blog", query=name, display=1)
        blog[pid] = int(d.get("total", 0)); print("BLOG", pid, name, blog[pid])
    except Exception as e:
        print("ERR blog", pid, e)
    time.sleep(0.12)
(ROOT / "data" / "blog_count.json").write_text(json.dumps(blog, ensure_ascii=False, indent=0), encoding="utf-8")
print(len(blog), "blog counts")
