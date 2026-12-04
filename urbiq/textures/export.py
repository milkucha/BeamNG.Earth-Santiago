"""The textures as BeamNG.Earth's mod ships its script-made textures (read from upstream v1.10.1-beta):

- upstream/tools/build_french_houses.py draws PNGs and writes main.materials.json (one Material per name:
  version 1.5, one stage in "Stages", vertColor, persistentId a uuid5, sort_keys / indent 2);
- upstream/tools/mod_textures_dds.py then turns every PNG in the level into a lossless WebP source under
  mod/texture_sources/<its path>.webp with an entry in mod/texture_sources/textures.json (DDS path -> source,
  format, role), rewrites the materials' references to .dds and removes the PNG: the game must load only DDS
  (a PNG is cooked at run time by the engine, which has deadlocked it);
- upstream/install.py -> modtextures.py encodes the DDS (BC7 sRGB colour, BC5 normal, BC4 one-channel data)
  into the installed mod at the paths the materials name.

So export() writes what that conversion would leave: the materials (naming .dds), the WebP sources and their
manifest entries (merged into an existing textures.json). Nothing here imports upstream.

Incremental: <sources>/<dest's path>/export_hashes.json records, per WebP written, the SHA-256 of the PNG it came from
(with its role and the WebP effort). A PNG whose content has not changed since and whose WebP is still there is not
encoded again (the lossless encode is the export's cost: ~30 min for every sheet); the materials and textures.json are
always rewritten, and a WebP of ours whose PNG is no longer exported is removed.

    dest     <mod>/levels/beamng_earth/art/shapes/beamngEarth/scl     (main.materials.json goes here)
    sources  <mod>/../texture_sources                                 (upstream: mod/beamng_earth + mod/texture_sources)
"""
import hashlib
import io
import json
import os
import uuid
from pathlib import Path

from PIL import Image

from urbiq import atlas
from urbiq.textures import night as night_maps

LEVEL_REL = Path("levels/beamng_earth/art/shapes/beamngEarth/scl")
ROLES = {"color": ("BC7_SRGB", "color"), "normal": ("BC5", "normal"), "data": ("BC4", "data"),
         "emissive": ("BC7", "color")}
OPACITY = {"bne_urbiq_scl_signs", "bne_urbiq_scl_rejas"}                   # the sign glyphs: cut out of their quads by the data map (alphaTest)
# roughness: a map where it varies (glass beside plaster in every band; panes and spandrels), else one factor
ROUGH_MAP = {m for m, s in atlas.sheets().items() if s["kind"] == "bands"} | {"bne_urbiq_scl_glass"}
FACTORS = {                                   # (roughness, metallic)
    "bne_urbiq_scl_glass": (None, 0.25),            # reflective coated glass: low roughness in its map, a little metal
    "bne_urbiq_scl_plaster": (0.9, 0),
    "bne_urbiq_scl_concrete": (0.92, 0),
    "bne_urbiq_scl_brick": (0.88, 0),
    "bne_urbiq_scl_roof_tile": (0.8, 0),
    "bne_urbiq_scl_roof_zinc": (0.45, 0.5),
    "bne_urbiq_scl_roof_flat": (0.95, 0),
    "bne_urbiq_scl_trim": (0.85, 0),
    "bne_urbiq_scl_metal": (0.4, 0.7),
    "bne_urbiq_scl_paving_tactil": (0.6, 0),
}
NIGHT = ROUGH_MAP - {"bne_urbiq_scl_glass"} - night_maps.NO_WINDOWS   # the window sheets: lit at night (urbiq/textures/night.py, nightlights.lua)
DOC = ("The mod's DDS textures made at install time (modtextures.py, tools/mod_textures_dds.py): DDS path in the "
       "mod -> its lossless source under mod/texture_sources, DXGI format, mip role, and for a normal / roughness "
       "map computed from a colour map how (native texdds.rs derive_map).")


def default_dest(root: Path) -> Path:
    """<root>/beamng_earth/levels/.../scl: a mod tree beside <root>/texture_sources, as upstream's mod/ is."""
    return Path(root) / "beamng_earth" / LEVEL_REL


def _split(dest: Path) -> tuple[Path, str]:
    """(mod root, the dest's path inside the mod with '/')."""
    parts = Path(dest).resolve().parts
    if "levels" not in parts:
        raise ValueError(f"{dest}: not inside a mod's levels/ folder")
    i = len(parts) - 1 - parts[::-1].index("levels")
    return Path(*parts[:i]), "/".join(parts[i:])


def persistent_id(name: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, name))


def material(name: str, vfs_dir: str) -> dict:
    rough, metal = FACTORS.get(name, (0.9, 0))
    stage = {"baseColorMap": f"{vfs_dir}/{name}.color.dds", "normalMap": f"{vfs_dir}/{name}.normal.dds",
             "baseColorFactor": [1, 1, 1, 1], "metallicFactor": metal, "vertColor": True}
    if name in ROUGH_MAP:
        stage["roughnessMap"] = f"{vfs_dir}/{name}.data.dds"
    else:
        stage["roughnessFactor"] = rough
    if name in NIGHT:
        from urbiq.textures import night
        stage.update(night.stage_fields(vfs_dir, name))
    out = {"name": name, "mapTo": name, "class": "Material", "version": 1.5, "persistentId": persistent_id(name),
           "Stages": [stage], "translucent": False, "doubleSided": False}
    if name in OPACITY:
        stage["opacityMap"] = f"{vfs_dir}/{name}.data.dds"
        out.update({"alphaTest": True, "alphaRef": 80, "castShadows": False})
    return out


def materials(vfs_dir: str) -> dict:
    return {m: material(m, vfs_dir) for m in atlas.materials()}


def _webp(path: Path, role: str, method: int = 6) -> bytes:
    with Image.open(path) as im:
        im = im.convert("L" if role == "data" else "RGB")
        im.load()
    b = io.BytesIO()
    im.save(b, "WEBP", lossless=True, quality=100, method=method, exact=True)
    data = b.getvalue()
    with Image.open(io.BytesIO(data)) as back:                  # lossless, checked as upstream checks it
        same = back.convert(im.mode).tobytes() == im.tobytes()
    if not same:
        raise RuntimeError(f"{path}: its WebP does not decode to the same texels")
    return data


def _write(path: Path, data: bytes):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_bytes(data)
    os.replace(tmp, path)


HASHES = "export_hashes.json"   # beside our WebP sources: what each was encoded from
ENCODER = 1                     # bump when _webp's output changes: every WebP is encoded again


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def export(dest: Path, textures: Path = Path("out/textures"), sources: Path | None = None,
           webp_method: int = 6, log=None) -> Path:
    """Write <dest>/main.materials.json, the WebP sources and their manifest entries. Returns the json's path.
    webp_method: WebP effort (6 as upstream; lossless at any value, lower is faster and a little bigger).
    Only the PNGs changed since the last export are encoded again (export_hashes.json); log(str): a summary line."""
    dest, textures = Path(dest), Path(textures)
    mod, rel_dir = _split(dest)
    sources = Path(sources) if sources else mod.parent / "texture_sources"
    vfs_dir = "/" + rel_dir
    mats = materials(vfs_dir)
    entries = {}
    record_path = sources / rel_dir / HASHES
    try:
        record = json.loads(record_path.read_text(encoding="utf-8"))
        done = record["files"] if record.get("encoder") == ENCODER else {}
    except (OSError, ValueError, KeyError, TypeError):
        done = {}
    files, encoded, kept = {}, 0, 0
    for name, m in mats.items():
        refs = []
        for slot, role in (("baseColorMap", "color"), ("normalMap", "normal"), ("roughnessMap", "data"),
                           ("opacityMap", "data"), ("emissiveMap", "emissive")):
            ref = m["Stages"][0].get(slot)
            if ref:
                refs.append((ref, f"{name}.{role}.png", role))
                if role == "emissive":      # (the later steps of the night: swapped in by nightlights.lua)
                    refs += [(ref.replace(".emissive.", f"{s}.emissive."), f"{name}{s}.emissive.png", role)
                             for s in ("_late", "_dawn")]
        for ref, png_name, role in refs:
            png = textures / png_name
            dds_rel = ref.lstrip("/")
            src_rel = dds_rel[:-4] + ".webp"
            if dds_rel in entries:      # (opacity shares the data map's DDS)
                continue
            have = done.get(src_rel) and (sources / src_rel).is_file()
            if not png.is_file() and have:      # the ready-textures zip ships the WebP and the record, no PNGs
                key = done[src_rel]
            elif not png.is_file():
                raise FileNotFoundError(f"{png}: run python -m urbiq.textures (and urbiq.textures.night) first")
            else:
                key = f"{_sha256(png)}:{role}:{webp_method}"
            if done.get(src_rel) == key and have:
                kept += 1
            else:
                _write(sources / src_rel, _webp(png, role, webp_method))
                encoded += 1
            files[src_rel] = key
            fmt, mip_role = ROLES[role]
            entries[dds_rel] = {"source": src_rel, "format": fmt, "role": mip_role}
    manifest = sources / "textures.json"
    doc, old = DOC, {}
    if manifest.is_file():
        data = json.loads(manifest.read_text(encoding="utf-8"))
        doc, old = data.get("_", DOC), data.get("textures", {})
    old = {k: v for k, v in old.items() if not k.startswith(rel_dir + "/")}    # ours replaced, others kept
    old.update(entries)
    text = json.dumps({"_": doc, "textures": dict(sorted(old.items()))}, indent=1) + "\n"
    _write(manifest, text.encode("utf-8"))
    out = dest / "main.materials.json"
    _write(out, (json.dumps(mats, indent=2, sort_keys=True) + "\n").encode("utf-8"))
    removed = 0
    ours = sources / rel_dir
    for old_webp in sorted(ours.rglob("*.webp")) if ours.is_dir() else ():     # (a PNG no longer exported)
        if old_webp.relative_to(sources).as_posix() not in files:
            old_webp.unlink()
            removed += 1
    _write(record_path, (json.dumps({"encoder": ENCODER, "files": dict(sorted(files.items()))}, indent=0)
                         + "\n").encode("utf-8"))
    if log:
        log(f"textures: {encoded} encoded, {kept} unchanged, {removed} removed")
    return out


def build_dds(mod: Path, upstream: Path, threads: int = 0) -> list[str]:
    """Encode our manifest entries into <mod> as upstream's install does (its modtextures.py + native earthfast:
    BC7 sRGB colour, BC5 normal, BC4 data, full mip chain). Returns the DDS paths written (relative to the mod).
    Needs upstream's own native module (server/earthfast); nothing is downloaded or vendored."""
    import sys
    sys.path.insert(0, str(upstream))
    try:
        import modtextures
        sources = Path(mod).parent / "texture_sources"
        rel = LEVEL_REL.as_posix() + "/"
        entries = {k: v for k, v in modtextures.manifest(str(sources / "textures.json")).items() if k.startswith(rel)}
        todo = modtextures.plan(str(sources), entries)
        modtextures.build(str(mod), todo, threads=threads)
        return sorted(todo)
    finally:
        sys.path.remove(str(upstream))
