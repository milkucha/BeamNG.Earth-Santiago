"""Fetch look-only reference photos from Wikimedia Commons into MAIN's data/landmark_refs/<folder>/ with a sources.json
(title, file, author, licence, page): MODELER.md step 2. Nothing is written into git; the pictures are for looking at only.

    .venv\\Scripts\\python.exe tools\\commons_refs.py 50_plaza_de_armas "Portal Fernández Concha, Santiago 20230310.jpg" ...
    .venv\\Scripts\\python.exe tools\\commons_refs.py 50_plaza_de_armas --search "Palacio Arzobispal de Santiago"   (lists titles)

Thumbnails of 1100 px, one request every 4 s (Commons answers 429 to a burst: the script waits and retries).
"""
import os
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

MAIN = Path(os.environ.get("SCL_MAIN") or Path(__file__).resolve().parents[1])    # the main checkout (data/, out/, upstream/, .venv/)
UA = {"User-Agent": "santiago-reference/0.1"}
API = "https://commons.wikimedia.org/w/api.php?"


def get(url):
    for _ in range(6):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=UA)).read()
        except Exception as e:                      # (429 and the like: wait, try again)
            print("retry:", e)
            time.sleep(25)
    raise SystemExit("Commons did not answer")


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    folder, args = sys.argv[1], sys.argv[2:]
    if args[0] == "--search":
        q = {"action": "query", "list": "search", "srsearch": args[1], "srnamespace": 6, "srlimit": 10, "format": "json"}
        for r in json.loads(get(API + urllib.parse.urlencode(q)))["query"]["search"]:
            print(r["title"])
        return
    out = MAIN / "data" / "landmark_refs" / folder
    out.mkdir(parents=True, exist_ok=True)
    idx_path = out / "sources.json"
    idx = json.loads(idx_path.read_text(encoding="utf-8")) if idx_path.exists() else []
    have = {r["title"] for r in idx}
    for t in args:
        if t in have:
            continue
        q = {"action": "query", "titles": "File:" + t, "prop": "imageinfo", "iiprop": "url|extmetadata",
             "iiurlwidth": 1100, "format": "json"}
        page = next(iter(json.loads(get(API + urllib.parse.urlencode(q)))["query"]["pages"].values()))
        if "imageinfo" not in page:
            print("missing:", t)
            continue
        ii = page["imageinfo"][0]
        em = ii["extmetadata"]
        fn = re.sub(r"[^A-Za-z0-9._-]+", "_", t)
        (out / fn).write_bytes(get(ii["thumburl"]))
        idx.append({"title": t, "file": fn, "author": re.sub("<[^>]+>", "", em.get("Artist", {}).get("value", "?")),
                    "licence": em.get("LicenseShortName", {}).get("value", "?"), "page": ii["descriptionurl"]})
        idx_path.write_text(json.dumps(idx, ensure_ascii=False, indent=1), encoding="utf-8")
        print(fn, idx[-1]["licence"])
        time.sleep(4)


if __name__ == "__main__":
    main()
