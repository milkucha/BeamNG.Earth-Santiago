"""Shared paths, HTTP helpers and the cached Overpass client for the corridor pipeline."""
from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path
from typing import Any

import requests

ROOT = Path(__file__).resolve().parent.parent
# the checkout that holds data/ (a git worktree has none: its main checkout's); SCL_DATA points the pipeline elsewhere
MAIN = next((p for p in (ROOT, *ROOT.parents) if (p / "data").is_dir()), ROOT)
DATA = Path(os.environ.get("SCL_DATA") or MAIN / "data")
RAW = DATA / "raw"
UPSTREAM = MAIN / "upstream"        # read only: the pinned Overture file index
USER_AGENT = "santiago-corridor-pipeline/0.1"

# One endpoint at a time; the second is only a fallback when the first keeps failing.
OVERPASS_ENDPOINTS = (
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
)

# Corridor definition (WGS84 lon/lat), shared by every step.
BUFFER_M = 600.0
METRIC_CRS = "EPSG:32719"  # UTM 19S
PAJARITOS = (-70.7155, -33.4445)  # lon, lat
LOS_DOMINICOS = (-70.5447, -33.4079)

ATTRIBUTION_OSM = "© OpenStreetMap contributors (ODbL 1.0, https://www.openstreetmap.org/copyright)"
ATTRIBUTION_OVERTURE = "© OpenStreetMap contributors, Overture Maps Foundation"


def ensure(path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def write_json(path: Path, obj: Any) -> None:
    ensure(path).write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def overpass(query: str, cache_name: str | None = None, max_tries: int = 6) -> dict:
    """Run an Overpass query, caching the raw JSON under data/raw/overpass/.

    The cache key is the query text, so an unchanged query is never sent twice.
    """
    key = hashlib.sha1(query.encode("utf-8")).hexdigest()[:12]
    name = f"{cache_name or 'q'}_{key}.json"
    path = RAW / "overpass" / name
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    ensure(path)
    last: Exception | None = None
    for ep in OVERPASS_ENDPOINTS:
        delay = 20.0
        for attempt in range(max_tries):
            try:
                r = requests.post(ep, data={"data": query}, headers={"User-Agent": USER_AGENT}, timeout=300)
            except requests.RequestException as e:
                last = e
                time.sleep(delay)
                delay = min(delay * 2, 240)
                continue
            if r.status_code == 200:
                try:
                    data = r.json()
                except ValueError as e:
                    last = e
                    time.sleep(delay)
                    continue
                if "remark" in data and not data.get("elements"):
                    last = RuntimeError(data["remark"])
                    time.sleep(delay)
                    delay = min(delay * 2, 240)
                    continue
                path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
                return data
            if r.status_code in (429, 502, 503, 504):
                last = RuntimeError(f"{ep} -> HTTP {r.status_code}")
                time.sleep(delay)
                delay = min(delay * 2, 240)
                continue
            raise RuntimeError(f"Overpass {ep} returned HTTP {r.status_code}: {r.text[:200]}")
        # this endpoint kept failing: try the next one
    raise RuntimeError(f"Overpass failed: {last}")


def download(url: str, dest: Path, max_bytes: int = 200_000_000) -> Path:
    """Download url to dest once (cached). Refuses files over max_bytes."""
    if dest.exists():
        return dest
    ensure(dest)
    head = requests.head(url, headers={"User-Agent": USER_AGENT}, allow_redirects=True, timeout=60)
    size = int(head.headers.get("Content-Length", 0) or 0)
    if size > max_bytes:
        raise RuntimeError(f"{url} is {size} bytes, over the {max_bytes} limit")
    tmp = dest.with_suffix(dest.suffix + ".part")
    with requests.get(url, headers={"User-Agent": USER_AGENT}, stream=True, timeout=120) as r:
        r.raise_for_status()
        got = 0
        with tmp.open("wb") as f:
            for chunk in r.iter_content(1 << 20):
                got += len(chunk)
                if got > max_bytes:
                    raise RuntimeError(f"{url} exceeded {max_bytes} bytes")
                f.write(chunk)
    tmp.replace(dest)
    return dest
