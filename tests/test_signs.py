"""Shop signs: the font covers the names in the data, long names fit by condensing / two lines / truncation, and
everything is deterministic."""
import json

import numpy as np
import pytest

from urbiq.mesh.sinks import RecordingSink
from urbiq.signs import atlas, font, sign

RING = [(0.0, 0.0), (12.0, 0.0), (12.0, 10.0), (0.0, 10.0)]
FACADE = [True, False, False, False]


def _rec(name, **kw):
    return {"name": name, "dx": 0.0, "dy": -5.0, "nx": 0.0, "ny": -1.0, "w": 12.0, "px": 0.0, "py": -5.0, **kw}


def _draw(names, ring=RING, gh=4.0):
    s = RecordingSink()
    n = sign.draw(s, ring, FACADE, ring, tuple(_rec(x, px=-3.0 + 6.0 * i) for i, x in enumerate(names)), 0.0, gh)
    return s, n


def _names():
    if not sign.SIGNS_JSON.exists():
        pytest.skip("packs/scl/signs/signs.json not built")
    return [r["name"] for r in json.loads(sign.SIGNS_JSON.read_text(encoding="utf-8"))["signs"]]


def test_font_draws_spanish_letters():
    for ch in "ÁÉÍÓÚÜÑáéíóúüñÇç&'.-0123456789":
        assert font.has(ch) and ch in atlas.fit(ch)
    a, _b, _k = font.render_line("Ñandú Pingüino", 40, "cond")
    assert a.max() > 0.9 and a.shape[1] > 100


def test_font_covers_the_names_in_the_data():
    names = _names()
    assert len(names) > 1000
    lost = sum(1 for n in names if atlas.fit(n).replace(" ", "") != "".join(n.split()))
    assert lost / len(names) < 0.03          # 97 %+ of the names are drawn letter for letter
    lay = atlas.layout()
    for n in names:
        for ch in atlas.fit(n):
            assert ch == " " or ("sans", ch) in lay and ("cond", ch) in lay


def test_atlas_cells_do_not_overlap_and_board_is_solid():
    cov = atlas.coverage()
    assert cov.shape == (atlas.SIZE, atlas.SIZE)
    x, y, w, h = atlas.SOLID
    assert cov[y:y + h, x:x + w].min() == 1.0
    taken = np.zeros(cov.shape, bool)
    for (x, y, w, h, _b, _k) in atlas.layout().values():
        assert not taken[y:y + h, x:x + w].any()
        taken[y:y + h, x:x + w] = True


@pytest.mark.parametrize("name,w", [("Farmacias Cruz Verde", 5.0), ("Importadora y Distribuidora Santa Rosa de Lima Ltda", 4.0),
                                    ("Supercalifragilisticoespialidosoextraordinario", 3.0), ("OK", 2.2)])
def test_long_names_fit_the_board(name, w):
    lines = sign.text_layout(name, w, 0.9)
    assert lines and len(lines) <= 2
    for text, style, cap in lines:
        assert cap >= sign.MIN_CAP_M - 1e-9
        assert font.text_width(text, style) * cap / font.CAP <= w - 2 * sign.MARGIN_M + 1e-6


def test_unreadable_names_are_skipped():
    assert sign.text_layout("", 5.0, 0.9) == []
    s, n = _draw(["日本語"])
    assert n == 0 and s.tri_count == 0


def test_draw_is_deterministic_and_on_the_wall():
    a, na = _draw(["Panadería La Espiga", "Café Haití"])
    b, nb = _draw(["Panadería La Espiga", "Café Haití"])
    assert na == nb == 2 and a.P == b.P and a.UV == b.UV and a.C == b.C
    P = np.asarray(a.P).reshape(-1, 3)
    assert np.all(P[:, 1] < 0) and np.all(P[:, 1] > -0.1)                # just in front of the wall at y = 0
    assert P[:, 2].min() > 2.0 and P[:, 2].max() < 4.0                  # above the door, under the floor slab
    assert a.materials == [atlas.MATERIAL]


def test_two_signs_on_one_edge_do_not_overlap():
    s, n = _draw(["Librería Nacional", "Peluquería Rosa"])
    assert n == 2
    P = np.asarray(s.P).reshape(-1, 3)
    boards = [P[i:i + 4] for i in range(0, len(P), 4) if abs(max(P[i:i + 4, 2]) - min(P[i:i + 4, 2]) - 0.9) < 0.31]
    xs = sorted((b[:, 0].min(), b[:, 0].max()) for b in boards if (b[:, 0].max() - b[:, 0].min()) > 1.5)
    assert xs[0][1] <= xs[1][0] + 1e-9


def test_low_ground_floor_or_wrong_wall_draws_nothing():
    assert _draw(["Kiosco"], gh=2.5)[1] == 0
    s = RecordingSink()
    rec = _rec("Kiosco", nx=0.0, ny=1.0)                                # the record's wall faces the other way
    assert sign.draw(s, RING, FACADE, RING, (rec,), 0.0, 4.0) == 0


def test_chains_get_a_neutral_board():
    for nm in ("Cruz Verde", "Starbucks", "Banco Estado"):
        assert sign.palette(nm, True)[0] in [p[0] for p in sign.NEUTRAL]
