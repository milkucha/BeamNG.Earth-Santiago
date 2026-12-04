"""Script-drawn tree textures (numpy + Pillow, no photo pixels): bark tiles and alpha-tested leaf-cluster atlases.

Bark: 512 px, tileable (periodic noise), u around the trunk, v along it. Leaf atlases: 1024 px, 2 x 2 tiles of 512,
each a cluster that fills its tile (a card shows one); RGBA, the colour under transparent texels is the cluster's
mean so mips do not go dark at the edges. Every draw is seeded: same bytes each run.
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw

BARK_PX, TILE_PX = 512, 512


def _pnoise(rng, n, cutoff, aniso=(1., 1.)):
    """Periodic, unit-variance low-pass noise; aniso widens the pass band along x / y (structures stretch along the other)."""
    f = np.fft.fft2(rng.standard_normal((n, n)))
    fy, fx = np.fft.fftfreq(n)[:, None] * n, np.fft.fftfreq(n)[None, :] * n
    f *= np.exp(-((fx / aniso[0]) ** 2 + (fy / aniso[1]) ** 2) / cutoff ** 2)
    a = np.fft.ifft2(f).real
    return (a - a.mean()) / a.std()


def _smooth(x, a, b):
    t = np.clip((x - a) / (b - a), 0., 1.)
    return t * t * (3 - 2 * t)


def _mix(a, b, t):
    return a + (np.asarray(b) - a) * t[..., None]


def bark_plane(seed: int = 1) -> Image.Image:
    """Platanus bark, mature street tree: pale cream-grey with big olive and brown patches where plates flaked off."""
    rng = np.random.default_rng(seed)
    n = BARK_PX
    big, mid = _pnoise(rng, n, 5.), _pnoise(rng, n, 11.)
    patch2 = _pnoise(rng, n, 6.)
    streak = _pnoise(rng, n, 4., (14., 1.))
    fine = _pnoise(rng, n, 30.)
    img = np.empty((n, n, 3)) + np.array([.74, .72, .66])                      # pale cream-grey
    img = _mix(img, (.86, .84, .74), _smooth(mid, .0, 1.2) * .6)               # lighter cream plates
    img = _mix(img, (.52, .53, .36), _smooth(big, .35, 1.0) * .85)             # large olive patches
    img = _mix(img, (.52, .42, .33), _smooth(patch2 - .25 * big, .6, 1.2) * .8)   # brown patches
    img = _mix(img, (.62, .62, .60), _smooth(-mid, .7, 1.4) * .5)              # grey lichen
    edge = np.exp(-((big - .55) / .12) ** 2) + .8 * np.exp(-((patch2 - .6) / .12) ** 2)
    img *= (1 - .22 * edge)[..., None]                                         # dark rims round the patches
    img *= (1 + .05 * streak + .04 * fine)[..., None]
    return Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8), "RGB")


def bark_jacaranda(seed: int = 2) -> Image.Image:
    """Jacaranda bark: dark grey-brown, finely fissured along the trunk."""
    return _fissured(seed, (.30, .27, .24), (.42, .40, .37))


def bark_street(seed: int = 6) -> Image.Image:
    """Box elder / falsa acacia / plum bark: mid grey-brown, furrowed."""
    return _fissured(seed, (.38, .34, .29), (.50, .47, .42))


def bark_native(seed: int = 7) -> Image.Image:
    """Quillay / peumo bark: dark ash grey, finely cracked."""
    return _fissured(seed, (.33, .32, .30), (.46, .45, .42))


def _fissured(seed, dark, light) -> Image.Image:
    rng = np.random.default_rng(seed)
    n = BARK_PX
    ridge = 1 - np.abs(_pnoise(rng, n, 9., (16., 1.)))                         # ridged noise: thin lengthwise cracks
    ridge2 = 1 - np.abs(_pnoise(rng, n, 14., (22., 2.)))
    blotch = _pnoise(rng, n, 6.)
    fine = _pnoise(rng, n, 40.)
    crack = _smooth(ridge, .82, .97) + .6 * _smooth(ridge2, .86, .98)
    img = np.empty((n, n, 3)) + np.array(dark)
    img = _mix(img, light, _smooth(blotch, .2, 1.3) * .8)
    img *= (1 - .55 * np.clip(crack, 0, 1))[..., None]
    img *= (1 + .06 * fine)[..., None]
    return Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8), "RGB")


# --- leaf clusters -------------------------------------------------------------------------------------------------
SS = 2                      # supersampling of the cluster canvases


def _rot(pts, a, org):
    c, s = math.cos(a), math.sin(a)
    return [(org[0] + x * c - y * s, org[1] + x * s + y * c) for x, y in pts]


def _plane_leaf(R, rng):
    """Outline of a Platanus leaf (palmate, three broad toothed lobes), pointing along +x from the petiole at 0."""
    out = []
    for th in np.linspace(-.72 * math.pi, .72 * math.pi, 64):
        lobe = .50 + .50 * abs(math.cos(2.5 * th)) ** .8
        tooth = 1 + .07 * (1 if math.sin(34 * th + rng.uniform(0, .5)) > 0 else -1)
        out.append((R * lobe * tooth * math.cos(th), R * lobe * tooth * math.sin(th)))
    return out


def _tile_plane(rng):
    s = TILE_PX * SS
    t = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(t)
    mean = np.array([.24, .40, .13])
    for k in range(13):                              # back to front: the inner ones darker
        depth = k / 12
        a = rng.uniform(0, 2 * math.pi)
        r0 = rng.uniform(.18, .62) * (1 - .3 * depth) * s * .26
        org = (s / 2 + r0 * math.cos(a), s / 2 + r0 * math.sin(a))
        ang = a + rng.normal(0, .5)
        R = rng.uniform(.30, .40) * s * .52
        poly = _rot(_plane_leaf(R, rng), ang, org)
        col = np.clip(mean * (.72 + .45 * depth) * rng.uniform(.9, 1.15, 3) + [0, .02 * depth, 0], 0, 1)
        d.polygon(poly, fill=tuple(int(c * 255) for c in col) + (255,))
        vein = tuple(int(c * 255) for c in np.clip(col + .13, 0, 1)) + (255,)
        for off in (-.62, 0, .62):                   # midrib and two side veins
            tip = _rot([(R * (.9 if off == 0 else .72), 0)], ang + off, org)[0]
            d.line([org, tip], fill=vein, width=max(2, SS * 2))
    return t


def _leaflet(d, q, ang, r, col):
    """One small elliptic leaflet from q along ang, length r."""
    w = r * .32
    ca, sa = math.cos(ang), math.sin(ang)
    pts = [(q[0] + ca * r * t - sa * w * math.sin(math.pi * t) * k, q[1] + sa * r * t + ca * w * math.sin(math.pi * t) * k)
           for t, k in ((0, 0), (.3, 1), (.7, 1), (1, 0), (.7, -1), (.3, -1))]
    d.polygon(pts, fill=col)


def _frond(d, org, ang, length, bend, col, rng, leaflet=7.):
    """A bipinnate (fern-like) jacaranda frond: a curved rachis with pairs of pinnae, each a row of small leaflet pairs."""
    def at(u):          # point and direction on the curved rachis, u in 0..1
        a = ang + bend * u
        return (org[0] + length * (math.cos(ang) * u + .5 * bend * math.cos(ang + math.pi / 2) * u * u),
                org[1] + length * (math.sin(ang) * u + .5 * bend * math.sin(ang + math.pi / 2) * u * u)), a
    dark = tuple(int(v * .7) for v in col[:3]) + (255,)
    d.line([at(u)[0] for u in np.linspace(0, 1, 12)], fill=dark, width=SS * 2)
    for u in np.linspace(.08, 1, 12):
        p, a = at(u)
        plen = length * .27 * (1 - .55 * abs(u - .5))
        for side in (-1, 1):
            pa = a + side * (1.2 - .35 * u)
            d.line([p, (p[0] + math.cos(pa) * plen, p[1] + math.sin(pa) * plen)], fill=dark, width=SS)
            for w in np.linspace(.1, 1, 11):
                q = (p[0] + math.cos(pa) * plen * w, p[1] + math.sin(pa) * plen * w)
                for sd in (-1, 1):
                    r = leaflet * (1 - .4 * w) * SS * rng.uniform(.8, 1.2)
                    c = tuple(int(min(255, v * rng.uniform(.88, 1.12))) for v in col[:3]) + (255,)
                    _leaflet(d, q, pa + sd * 1.15, r, c)


GREENS = ((.27, .46, .19), (.22, .40, .16), (.33, .52, .22))
LILACS = ((.55, .43, .78), (.68, .56, .86), (.78, .60, .86), (.42, .33, .68))      # violet, lilac, pink-lilac, deep


def _tile_jac(rng, bloom: float):
    """Fern-like fronds; with bloom > 0 lilac-violet panicles of trumpet flowers over them, fronds showing through."""
    s = TILE_PX * SS
    t = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(t)
    nfr = 8 if bloom < .5 else 4
    for _ in range(nfr):
        a = rng.uniform(0, 2 * math.pi)
        org = (s / 2 + rng.normal(0, s * .06), s / 2 + rng.normal(0, s * .06))
        g = np.array(GREENS[int(rng.integers(3))])
        col = tuple(int(c * 255) for c in np.clip(g * rng.uniform(.9, 1.12, 3), 0, 1)) + (255,)
        _frond(d, org, a, s * rng.uniform(.34, .44), rng.uniform(-.8, .8), col, rng)
    if bloom > 0:
        for _ in range(int(6 + 5 * bloom)):
            a = rng.uniform(0, 2 * math.pi)
            r0 = rng.uniform(0, s * .24)
            org = (s / 2 + r0 * math.cos(a), s / 2 + r0 * math.sin(a))
            ang = rng.uniform(0, 2 * math.pi)
            plen = s * rng.uniform(.22, .32)
            base = np.array(LILACS[int(rng.integers(4))]) * rng.uniform(.92, 1.08)
            for _ in range(int(110 + 50 * bloom)):    # a cone: wide at the base, narrowing to the tip
                u = rng.uniform(0, 1) ** .8
                wdt = (1 - u) * plen * .34 * rng.uniform(-1, 1)
                px = org[0] + math.cos(ang) * plen * u - math.sin(ang) * wdt
                py = org[1] + math.sin(ang) * plen * u + math.cos(ang) * wdt
                fa = ang + rng.normal(0, 1.2)
                r = rng.uniform(5, 9) * SS
                tone = base * (1 + .12 * (1 - u)) + rng.normal(0, .06, 3)       # fresher at the tip, speckled
                col = tuple(int(c * 255) for c in np.clip(tone, 0, 1)) + (255,)
                d.ellipse([px - r * .5, py - r * .5, px + r * .5, py + r * .5], fill=col)
                d.line([(px, py), (px + math.cos(fa) * r, py + math.sin(fa) * r)], fill=col, width=int(SS * 3))
        for _ in range(1):                           # a frond or two over the flowers: green showing through
            org = (s / 2 + rng.normal(0, s * .1), s / 2 + rng.normal(0, s * .1))
            g = np.array(GREENS[int(rng.integers(3))])
            _frond(d, org, rng.uniform(0, 6.28), s * rng.uniform(.2, .3), rng.uniform(-.8, .8),
                   tuple(int(c * 255) for c in g) + (255,), rng)
    return t


def _atlas(tiles) -> Image.Image:
    """2 x 2 tiles, downsampled; transparent texels take the tile's mean colour."""
    out = Image.new("RGBA", (TILE_PX * 2, TILE_PX * 2), (0, 0, 0, 0))
    for i, t in enumerate(tiles):
        t = t.resize((TILE_PX, TILE_PX), Image.LANCZOS)
        a = np.asarray(t, np.float64)
        w = a[..., 3:4] / 255
        mean = (a[..., :3] * w).sum((0, 1)) / max(w.sum(), 1e-6)
        rgb = a[..., :3] * w + mean * (1 - w)
        out.paste(Image.fromarray(np.dstack([rgb, a[..., 3:]]).astype(np.uint8), "RGBA"),
                  ((i % 2) * TILE_PX, (i // 2) * TILE_PX))
    return out


def leaves_plane(seed: int = 3) -> Image.Image:
    rng = np.random.default_rng(seed)
    return _atlas([_tile_plane(rng) for _ in range(4)])


def leaves_jacaranda(seed: int = 4) -> Image.Image:
    rng = np.random.default_rng(seed)
    return _atlas([_tile_jac(rng, 0.) for _ in range(4)])


def bloom_jacaranda(seed: int = 5) -> Image.Image:
    rng = np.random.default_rng(seed)
    return _atlas([_tile_jac(rng, b) for b in (1., .8, .55, 1.)])


def _tile_small(rng, palette, pinnate: bool, n: int, r: float):
    """Small leaves round a few twigs: pinnate leaves (box elder, falsa acacia: a rachis with leaflet pairs) or
    single ovate ones (plum, quillay); back to front, the inner ones darker."""
    s = TILE_PX * SS
    t = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(t)
    for k in range(n):
        depth = k / max(n - 1, 1)
        a = rng.uniform(0, 2 * math.pi)
        r0 = rng.uniform(0, .36) * s * (1 - .3 * depth)
        org = (s / 2 + r0 * math.cos(a), s / 2 + r0 * math.sin(a))
        ang = a + rng.normal(0, .7)
        base = np.array(palette[int(rng.integers(len(palette)))]) * (.72 + .4 * depth)
        col = tuple(int(c * 255) for c in np.clip(base * rng.uniform(.9, 1.1, 3), 0, 1)) + (255,)
        ln = r * s * rng.uniform(.8, 1.2)
        if pinnate:
            tip = (org[0] + math.cos(ang) * ln, org[1] + math.sin(ang) * ln)
            d.line([org, tip], fill=tuple(int(v * .7) for v in col[:3]) + (255,), width=SS * 2)
            for u in np.linspace(.15, 1, 5):
                q = (org[0] + math.cos(ang) * ln * u, org[1] + math.sin(ang) * ln * u)
                for sd in ((-1, 1) if u < 1 else (0,)):
                    _leaflet(d, q, ang + sd * 1.0, ln * .32, col)
        else:
            _leaflet(d, org, ang, ln, col)
    return t


PLUMS = ((.42, .16, .20), (.50, .20, .24), (.34, .12, .17), (.55, .27, .28))        # Prunus cerasifera 'Nigra'
NATIVES = ((.20, .32, .16), (.24, .36, .18), (.17, .28, .15))                        # quillay: dark glossy evergreen


def leaves_street(seed: int = 8) -> Image.Image:
    rng = np.random.default_rng(seed)
    return _atlas([_tile_small(rng, GREENS, True, 26, .22) for _ in range(4)])


def leaves_plum(seed: int = 9) -> Image.Image:
    rng = np.random.default_rng(seed)
    return _atlas([_tile_small(rng, PLUMS, False, 150, .085) for _ in range(4)])


def leaves_native(seed: int = 10) -> Image.Image:
    rng = np.random.default_rng(seed)
    return _atlas([_tile_small(rng, NATIVES, False, 230, .06) for _ in range(4)])


# name -> (maker, has alpha)
TEXTURES = {"bark_plane": (bark_plane, False), "bark_jacaranda": (bark_jacaranda, False),
            "leaf_plane": (leaves_plane, True), "leaf_jacaranda": (leaves_jacaranda, True),
            "bloom_jacaranda": (bloom_jacaranda, True), "bark_street": (bark_street, False),
            "bark_native": (bark_native, False), "leaf_street": (leaves_street, True), "leaf_plum": (leaves_plum, True),
            "leaf_native": (leaves_native, True)}


def write(out, name: str) -> None:
    """<name>.color.png (RGB) and, for a leaf atlas, <name>.data.png (the opacity, 8-bit grey)."""
    from pathlib import Path
    out = Path(out)
    make, alpha = TEXTURES[name]
    im = make()
    if alpha:
        im.getchannel("A").save(out / f"{name}.data.png", optimize=True)
        im = im.convert("RGB")
    im.save(out / f"{name}.color.png", optimize=True)
