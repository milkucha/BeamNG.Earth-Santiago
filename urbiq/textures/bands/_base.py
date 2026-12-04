"""The band registry and the helpers every band module shares.

A band function draws one storey of a wall on a Canvas of the band's w_m x h_m (sheet layout:
packs/scl/sheets/README.md). Every band is `bays` equal bays (bay k from k * w / bays): the layout is the same in
each, only details vary by a hash of the bay (a shutter closed, a sign's colour). `var(k, *keys)` is that hash in
[0, 1); the tests call the functions with a var that ignores k to check the layout repeats.
Heights in m: z = 0 is the storey's floor line, z = h_m the next one's."""
from urbiq.textures import noise
from urbiq.textures.canvas import Canvas

DRAW = {}           # band name -> draw function (c: Canvas, b: atlas.Band, var)
LIGHT = {}          # band name -> bake_light() overrides
PERIOD = {}         # band name -> bays after which the layout repeats (1 if not listed): door / window alternations


def band(fn=None, *, period: int = 1, light: dict | None = None):
    """Register a band function under its own name: `@band`, or `@band(period=2, light={...})`."""
    def reg(f):
        name = f.__name__
        if name in DRAW:
            raise ValueError(f"band {name} is drawn twice ({DRAW[name].__module__} and {f.__module__})")
        DRAW[name] = f
        if period != 1:
            PERIOD[name] = int(period)
        if light is not None:
            LIGHT[name] = light
        return f
    return reg(fn) if fn is not None else reg


def bays(c: Canvas, n: int):
    w = c.w_m / n
    return [(k, k * w, w) for k in range(n)]


def _seed(c, *keys):
    return noise.seed_of(c.seed, *keys)
