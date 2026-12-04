"""Where the city pack lives: the one place the engine learns a path to the pack (docs/ARCHITECTURE.md "Layout").

    root()        the pack folder, packs/scl/: archetypes, rules, zones, landmarks, space data, and `code/` (the
                  pack's own Python: landmark pieces, façade bands, the kit's pieces)
    extend(path, name)   adds <pack>/code/<name>/ to an engine package's __path__, so the pack's modules import as
                  urbiq.<package>.<module> (landmarks/pieces_*.py, textures/bands/*.py, space_kit/pieces.py)

The engine adds nothing on its own (docs/decisions/022): without the pack's folder it has nothing to draw.
"""
from pathlib import Path

ID = "scl"
ROOT = Path(__file__).resolve().parents[1]      # the checkout, or server/ once adapter/apply.py has installed us


def root() -> Path:
    return ROOT / "packs" / ID


def extend(path: list, name: str) -> None:
    """Add the pack's code folder for the package `name` (a package's `__path__`) once."""
    code = root() / "code" / name
    if code.is_dir() and str(code) not in path:
        path.append(str(code))
