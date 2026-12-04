"""Iglesia de la Gratitud Nacional (Alameda / Ricardo Cumming, Cremonesi 1883, rebuilt by Belloni 1929): its own
bands (sheet bne_urbiq_scl_lm_b_c), in their real colours.

From the references (MAIN data/landmark_refs/19_gratitud_nacional: Commons photos 2022-24, Cremonesi's project
elevations (CC0), look only): neo-Gothic in ivory render with olive-green piers, string courses and frames; the
front a square tower base that was never finished (the spire of the project was dropped after 1906): the tall
pointed portal under a gabled archivolt, above it a pointed arch framing a round window and two lancets, olive
corner piers to a plain cornice; the aisles with olive buttresses, pointed windows and a pierced parapet; a
clerestory of paired lancets under the green roof."""
import numpy as np

from urbiq.textures import prims as P
from urbiq.textures.bands import lm_b_util as B
from urbiq.textures.bands._base import _seed, band

IVORY = (0.92, 0.89, 0.79)
OLIVE = (0.55, 0.57, 0.42)
OLIVE_DK = (0.44, 0.46, 0.33)
PLINTH = (0.60, 0.60, 0.56)


def _pier(c, x, z0, z1, w=1.0):
    c.rect(x - w / 2, z0, x + w / 2, z1, color=OLIVE, height=0.25, rough=0.8)
    c.rect(x - w / 2, z0, x - w / 2 + 0.05, z1, mul=1.08)
    c.rect(x + w / 2 - 0.08, z0, x + w / 2, z1, mul=0.78)


def _frame_arch(c, cx, half, z0, zs, t=0.45):
    """A pointed archivolt in olive round an ivory recess."""
    so = B.pointed_sdf(cx - half - t, cx + half + t, z0, zs, 1.0)
    c.shape(so, cx - half - t, z0, cx + half + t, so.top, color=OLIVE, height=0.12, rough=0.8)
    si = B.pointed_sdf(cx - half, cx + half, z0, zs, 1.0)
    c.shape(si, cx - half, z0, cx + half, si.top, color=P.scale(IVORY, 0.92), height=-0.25)
    return si.top


@band
def gn_front(c, b, var):
    """The tower base's front, 12 m wide and 26 m: the great pointed portal with its gabled archivolt, a pointed
    frame with a round window and two lancets above, olive corner piers, cornice."""
    w, h = c.w_m, c.h_m
    B.base(c, IVORY, _seed(c, "wall"), grime=0.15)
    P.flat(c, 0, 0, w, 1.0, PLINTH, _seed(c, "plinth"), var=0.05, height=0.04)
    cx = w / 2
    top = _frame_arch(c, cx, 2.8, 1.0, 7.5, t=0.6)
    B.lancet(c, cx - 1.6, cx + 1.6, 1.0, 5.6, _seed(c, "door"), OLIVE_DK, fill="door", t=0.3)
    gab = [(cx - 3.8, 9.5), (cx + 3.8, 9.5), (cx, top + 1.8)]
    c.shape(lambda X, Z: np.abs(B.sd_poly(X, Z, gab)) - 0.18, cx - 4.0, 9.3, cx + 4.0, top + 2.0, color=OLIVE,
            height=0.15)
    B.string(c, 13.2, OLIVE, h=0.35)
    t2 = _frame_arch(c, cx, 3.0, 14.0, 19.5, t=0.5)
    B.oculus(c, cx, 20.6, 0.9, _seed(c, "oc"), OLIVE)
    for sx in (-1, 1):
        B.lancet(c, cx + sx * 1.5 - 0.55, cx + sx * 1.5 + 0.55, 14.6, 18.0, _seed(c, "l", sx), OLIVE, t=0.15)
    for x in (0.6, w - 0.6):
        _pier(c, x, 1.0, h - 1.0, 1.2)
    B.cornice(c, h - 1.0, OLIVE, h=0.9, dent=False)
    B.soot(c, 0, w, h - 1.0, _seed(c, "soot"), 0.08, 3.0)
    B.U.tags(c, 0.0, w, 2.2, _seed(c, "tags"), n=6, zmin=0.4)


@band
def gn_tower(c, b, var):
    """The tower base's sides, 10 m wide and 26 m: ivory with olive corner piers, a pointed window in an olive
    frame high up, a string course, cornice."""
    w, h = c.w_m, c.h_m
    B.base(c, IVORY, _seed(c, "wall"), grime=0.15)
    P.flat(c, 0, 0, w, 1.0, PLINTH, _seed(c, "plinth"), var=0.05, height=0.04)
    cx = w / 2
    B.string(c, 13.2, OLIVE, h=0.35)
    _frame_arch(c, cx, 1.8, 15.0, 19.5, t=0.4)
    B.lancet(c, cx - 0.9, cx + 0.9, 15.6, 19.2, _seed(c, "w"), OLIVE, t=0.15)
    for x in (0.6, w - 0.6):
        _pier(c, x, 1.0, h - 1.0, 1.2)
    B.cornice(c, h - 1.0, OLIVE, h=0.9, dent=False)
    B.soot(c, 0, w, h - 1.0, _seed(c, "soot"), 0.08, 3.0)


@band(period=2)
def gn_side(c, b, var):
    """The aisles, two 4.5 m bays, 10 m: olive buttresses, a pointed window per bay (bay 1 a side door), a
    pierced parapet."""
    w, h = c.w_m, c.h_m
    B.base(c, IVORY, _seed(c, "wall"), grime=0.18)
    P.flat(c, 0, 0, w, 0.9, PLINTH, _seed(c, "plinth"), var=0.05, height=0.04)
    bw = w / 2
    for k in range(2):
        cx = bw * (k + 0.5)
        if k == 0:
            B.lancet(c, cx - 0.9, cx + 0.9, 3.0, 6.3, _seed(c, "w"), OLIVE, t=0.25)
        else:
            B.lancet(c, cx - 1.0, cx + 1.0, 0.9, 3.8, _seed(c, "d"), OLIVE, fill="door", t=0.3)
            B.lancet(c, cx - 0.4, cx + 0.4, 6.4, 7.2, _seed(c, "w2"), OLIVE, t=0.12)
    for k in range(3):
        B.buttress(c, k * bw, 0.9, h - 1.6, 0.9, OLIVE, steps=2)
    B.string(c, h - 1.6, OLIVE, h=0.3)
    zt = h - 1.3
    n = int(w / 0.75)
    for i in range(n):
        x = (i + 0.5) * w / n
        sd = B.pointed_sdf(x - 0.22, x + 0.22, zt + 0.15, zt + 0.7, 0.8)
        c.shape(sd, x - 0.25, zt, x + 0.25, zt + 1.0, color=(0.30, 0.30, 0.28), height=-0.1)
    c.rect(0, h - 0.22, w, h, color=OLIVE, height=0.12)
    B.soot(c, 0, w, h - 1.6, _seed(c, "soot"), 0.08, 2.5)
    B.U.tags(c, 0.0, w, 2.3, _seed(c, "tags"), n=5, zmin=0.3)


@band(period=2)
def gn_clere(c, b, var):
    """The clerestory, two 4.5 m bays, 7 m: paired lancets per bay between olive pilaster strips, a cornice."""
    w, h = c.w_m, c.h_m
    B.base(c, IVORY, _seed(c, "wall"), grime=0.0)
    bw = w / 2
    for k in range(2):
        cx = bw * (k + 0.5)
        for sx in (-1, 1):
            B.lancet(c, cx + sx * 0.65 - 0.45, cx + sx * 0.65 + 0.45, 1.5, 4.8, _seed(c, "l", k, sx), OLIVE, t=0.12)
    for k in range(3):
        _pier(c, k * bw, 0.0, h - 0.6, 0.7)
    B.cornice(c, h - 0.6, OLIVE, h=0.6, dent=False)
    B.soot(c, 0, w, h - 0.6, _seed(c, "soot"), 0.08, 2.0)
