"""Rename the built textures from bne_scl_* to bne_urbiq_scl_* (docs/decisions/023-naming.md): the PNGs of out/textures,
the lossless WebP sources in the mod's texture_sources, and their records (export_hashes.json, textures.json), so the
next `adapter/apply.py` finds every file already encoded and re-encodes nothing.

    .venv\\Scripts\\python.exe tools/rename_textures.py                     dry run: what would be renamed
    .venv\\Scripts\\python.exe tools/rename_textures.py --apply

The drawing's seeds keep the old names (urbiq.textures.noise.seed_name), so the renamed files are the pixels the new
code would draw. Run it once, with the game closed, before the first apply.py after the split. It writes only
out/textures and <upstream>/mod/texture_sources; the DDS files in the game's mod folder are made again at install
(old bne_scl_*.dds left there are never read and can be deleted).
"""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OLD, NEW = "bne_scl_", "bne_urbiq_scl_"
OURS = "levels/beamng_earth/art/shapes/beamngEarth/scl/"       # where the mod keeps our textures (their records' keys)


def renamed(path: str) -> str:
    """One of our records' paths with the prefix of its file name renamed; any other path as it is."""
    if not path.startswith(OURS):
        return path
    head, _, name = path.rpartition("/")
    return head + "/" + NEW + name[len(OLD):] if name.startswith(OLD) else path


def _records(sources: Path, apply: bool) -> int:
    """export_hashes.json (files: source path -> key) and textures.json (textures: dds path -> {source, ...})."""
    n = 0
    for p in sorted(sources.rglob("export_hashes.json")):
        doc = json.loads(p.read_text(encoding="utf-8"))
        files = {renamed(k): v for k, v in doc["files"].items()}
        n += sum(k != renamed(k) for k in doc["files"])
        if apply:
            doc["files"] = dict(sorted(files.items()))
            p.write_text(json.dumps(doc, indent=0) + "\n", encoding="utf-8")
    p = sources / "textures.json"
    if p.is_file():
        doc = json.loads(p.read_text(encoding="utf-8"))
        tex = {}
        for k, v in doc["textures"].items():
            tex[renamed(k)] = dict(v, source=renamed(v["source"])) if "source" in v else v
        n += sum(k != renamed(k) for k in doc["textures"])
        if apply:
            doc["textures"] = dict(sorted(tex.items()))
            p.write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8")
    return n


def run(textures: Path, sources: Path, apply: bool) -> dict:
    """Rename every bne_scl_* file under textures (*.png) and sources (*.webp) and the two records. Returns counts."""
    done = {"png": 0, "webp": 0, "records": 0}
    for key, folder, pattern in (("png", textures, "*.png"), ("webp", sources, "*.webp")):
        for f in sorted(folder.rglob(pattern)) if folder.is_dir() else ():
            if f.name.startswith(OLD):
                done[key] += 1
                if apply:
                    f.rename(f.with_name(NEW + f.name[len(OLD):]))
    if sources.is_dir():
        done["records"] = _records(sources, apply)
    return done


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--textures", type=Path, default=ROOT / "out" / "textures")
    ap.add_argument("--sources", type=Path, default=ROOT / "upstream" / "mod" / "texture_sources")
    ap.add_argument("--apply", action="store_true", help="rename (default: only count)")
    a = ap.parse_args()
    done = run(a.textures, a.sources, a.apply)
    print(("renamed " if a.apply else "would rename ") + ", ".join(f"{v} {k}" for k, v in done.items()))
    if a.apply:
        stamp = ROOT / "out" / "export.stamp"
        stamp.unlink(missing_ok=True)          # (its key names the old files)


if __name__ == "__main__":
    main()
