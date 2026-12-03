"""Fallback photos for Local Pick curated places that have no TourAPI photo, from the
Korea Tourism Organization's 관광사진 갤러리 API (PhotoGalleryService1, 공공누리 / source: 한국관광공사).
Writes data/gallery_img.json: { "<id>": "<https image url>" }."""
import json, os, sys, time, urllib.parse, urllib.request, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
KEY = os.environ.get("TOURAPI_KEY") or sys.exit("TOURAPI_KEY missing")
# id -> keywords to try, in order. The photo title must contain the keyword.
KW = {
 "e9": ["마장동", "한우"], "e10": ["족발"], "e11": ["노량진수산시장", "노량진"], "e13": ["낙지볶음", "낙지"],
 "e14": ["해장국"], "e16": ["경의선숲길"], "e17": ["성수동", "성수"], "e18": ["양꼬치"],
 "s1": ["동대문시장", "동대문"], "s3": ["인사동"], "s4": ["명동"], "s5": ["홍대"], "s7": ["한남동"],
 "s8": ["성수동", "성수"], "s9": ["압구정", "청담"], "s10": ["코엑스"], "s11": ["동묘"],
 "d9": ["이태원"], "d10": ["홍대"], "d11": ["방탈출"], "d12": ["PC방", "피시방"], "d13": ["노래방"],
 "d14": ["보드게임"], "d2": ["팝업스토어", "성수동"], "d4": ["버스킹", "홍대"], "d5": ["을지로"],
}

def gallery(kw):
    q = {"serviceKey": KEY, "MobileOS": "ETC", "MobileApp": "SeoulLocalPick", "_type": "json",
         "keyword": kw, "numOfRows": 30, "pageNo": 1, "arrange": "A"}
    url = "https://apis.data.go.kr/B551011/PhotoGalleryService1/gallerySearchList1?" + urllib.parse.urlencode(q)
    with urllib.request.urlopen(url, timeout=30) as r:
        raw = r.read().decode("utf-8")
    try:
        d = json.loads(raw)
    except ValueError:
        sys.exit("PhotoGalleryService1 refused the key (apply for 'KorPhotoGalleryService' on data.go.kr): " + raw[:200])
    items = (((d.get("response") or {}).get("body") or {}).get("items") or {})
    items = items.get("item", []) if isinstance(items, dict) else []
    return items if isinstance(items, list) else [items]

out = {}
for pid, kws in KW.items():
    for kw in kws:
        try:
            items = gallery(kw)
        except Exception as e:
            print("ERR", pid, kw, e); continue
        hit = next((i for i in items if kw.replace(" ", "") in (i.get("galTitle") or "").replace(" ", "") and i.get("galWebImageUrl")), None)
        if hit:
            out[pid] = hit["galWebImageUrl"].replace("http://", "https://")
            print("OK ", pid, kw, "<-", hit.get("galTitle"))
            break
        time.sleep(0.2)
    else:
        print("-- ", pid, kws)
(ROOT / "data" / "gallery_img.json").write_text(json.dumps(out, ensure_ascii=False, indent=0), encoding="utf-8")
print(len(out), "gallery photos")
