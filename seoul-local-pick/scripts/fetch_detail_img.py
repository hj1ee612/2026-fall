"""For TourAPI places that came without a main photo, ask TourAPI detailImage2 for extra photos
(same KorService2 / EngService2 key). Writes data/detail_img.json: { "<contentid>": "<https image url>" }."""
import json, os, sys, time, pathlib, urllib.parse, urllib.request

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


ROOT = pathlib.Path(__file__).resolve().parent.parent
out_path = ROOT / "data" / "detail_img.json"
out = json.loads(out_path.read_text()) if out_path.exists() else {}
for lang, service in (("ko", "KorService2"), ("en", "EngService2")):
    for cat in ("eat", "do", "shop"):
        rows = json.loads((ROOT / "data" / f"{lang}_{cat}.json").read_text(encoding="utf-8"))
        for r in rows:
            cid = str(r["id"])
            if r.get("img") or cid in out:
                continue
            try:
                body = call(service, "detailImage2", {"contentId": cid, "imageYN": "Y", "numOfRows": 3, "pageNo": 1})
            except Exception as e:
                print("ERR", cid, e); continue
            its = items_of(body)
            url = next((i.get("originimgurl") or i.get("smallimageurl") for i in its if i.get("originimgurl") or i.get("smallimageurl")), "")
            out[cid] = url.replace("http://", "https://") if url else ""
            if url: print("OK", lang, cat, cid, r.get("n"))
            time.sleep(0.05)
out_path.write_text(json.dumps(out, ensure_ascii=False, indent=0), encoding="utf-8")
print(sum(1 for v in out.values() if v), "extra photos of", len(out), "checked")
