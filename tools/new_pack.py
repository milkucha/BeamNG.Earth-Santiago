"""Scaffold an empty pack: packs/<id>/ with pack.yaml and empty folders; tools/validate_pack.py then lists what is
missing. Docs: playbook/skills/pack-format. The engine still reads only packs/scl (urbiq/pack.py ID)."""
import sys
from pathlib import Path

PACK_YAML = """id: {id}
name: TODO city name
attribution: TODO  # name the open sources, e.g. OpenStreetMap contributors (ODbL 1.0); Overture Maps (ODbL, CC BY)
"""


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1 or not argv[0].isidentifier():
        print("usage: new_pack.py <id>   (a short code such as scl)")
        return 1
    pack = Path(__file__).resolve().parents[1] / "packs" / argv[0]
    if pack.exists():
        print(f"{pack} exists")
        return 1
    for d in ("archetypes", "sheets", "landmarks"):
        (pack / d).mkdir(parents=True)
        (pack / d / ".gitkeep").touch()
    (pack / "pack.yaml").write_text(PACK_YAML.format(id=argv[0]), encoding="utf-8")
    print(f"made {pack}; next: tools/validate_pack.py {pack}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
