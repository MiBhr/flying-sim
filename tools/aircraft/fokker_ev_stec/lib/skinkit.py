"""Drawing of an aircraft's skin atlas: regions in metres, and the layers painted into them.

An aircraft's skin.py names the surfaces it covers (`Atlas`), draws each one in metres (`Paint`) and
gets three textures that share the atlas: Tex_Skin (colour), Tex_Skin_Normal (relief) and Tex_Skin_ORM
(G roughness, B metalness, glTF packing; half the size, R is not used).

Pure numpy; image row 0 is the bottom (v = 0). Fixed seeds: the same bytes on every run.
"""

import math

import numpy as np

GAP_PX = 6  # between regions, so that they do not run into each other in the smaller mip levels

# fabric covering; assumed, as no source of any of the aircraft shows them (each README, "Surface")
SAG_M = 0.006  # dip of the fabric midway between ribs SAG_BAY_M apart
SAG_BAY_M = 0.37
TAPE_M = 0.040  # width of the tape over a rib
TAPE_RISE_M = 0.0006
STITCH_PITCH_M = 0.075
STITCH_RISE_M = 0.0009

MUD = np.array((0.40, 0.33, 0.23))
OIL = np.array((0.10, 0.08, 0.05))
SOOT = np.array((0.07, 0.065, 0.06))
BARE = np.array((0.62, 0.62, 0.61))  # aluminium where the paint is worn off


# ------------------------------------------------------------------------------------------------------
# Atlas
# ------------------------------------------------------------------------------------------------------
class Region:
    """Rectangle of the atlas in pixels, showing [a0, a1] x [b0, b1] metres (a to the right, b up)."""

    def __init__(self, size, x, y, w, h, a0, a1, b0, b1):
        self.size, self.x, self.y, self.w, self.h = size, x, y, w, h
        self.a0, self.a1, self.b0, self.b1 = a0, a1, b0, b1

    def uv(self, a, b):
        u = self.x + (a - self.a0) / (self.a1 - self.a0) * self.w
        v = self.y + (b - self.b0) / (self.b1 - self.b0) * self.h
        return (min(max(u, self.x + 0.5), self.x + self.w - 0.5) / self.size,
                min(max(v, self.y + 0.5), self.y + self.h - 0.5) / self.size)

    def grid(self):
        a = self.a0 + (np.arange(self.w) + 0.5) / self.w * (self.a1 - self.a0)
        b = self.b0 + (np.arange(self.h) + 0.5) / self.h * (self.b1 - self.b0)
        return np.meshgrid(a, b)

    @property
    def step(self):
        return (self.a1 - self.a0) / self.w, (self.b1 - self.b0) / self.h


def _pack(size, boxes):
    """Places (name, w, h) in the given order by the skyline method; None if they do not fit."""
    sky = [(0, 0, size)]  # x, y, width
    out = {}
    for name, w, h in boxes:
        w, h = w + GAP_PX, h + GAP_PX
        best = None
        for i, (x, _, _) in enumerate(sky):
            if x + w > size:
                break
            y, k, left = 0, i, w
            while left > 0:
                y = max(y, sky[k][1])
                left -= sky[k][2]
                k += 1
            if y + h <= size and (best is None or (y, x) < best):
                best = (y, x)
        if best is None:
            return None
        y, x = best
        out[name] = (x, y)
        rest = []
        for sx, sy, sw in sky:
            if sx + sw <= x or sx >= x + w:
                rest.append((sx, sy, sw))
                continue
            if sx < x:
                rest.append((sx, sy, x - sx))
            if sx + sw > x + w:
                rest.append((x + w, sy, sx + sw - x - w))
        sky = sorted(rest + [(x, y + h, w)])
    return out


class Atlas:
    """Regions by name, packed at the largest common scale at which they all fit.

    `specs`: name -> (density along a, density along b, a0, a1, b0, b1); densities are relative, the
    scale found is `ppm` (pixels a metre at density 1)."""

    def __init__(self, size, specs):
        self.size = size

        def boxes(ppm):
            return [(n, math.ceil((a1 - a0) * da * ppm), math.ceil((b1 - b0) * db * ppm))
                    for n, (da, db, a0, a1, b0, b1) in specs.items()]

        # the order decides how well they fit: tries the tallest first, then 300 random ones
        first = sorted(range(len(specs)), key=lambda i: -boxes(100)[i][2])
        rng = np.random.default_rng(1)
        ppm = 20
        for order in [first] + [rng.permutation(len(specs)) for _ in range(300)]:
            while (found := _pack(size, [boxes(ppm + 2)[i] for i in order])) is not None:
                ppm, at = ppm + 2, found
        self.ppm = ppm
        self.regions = {n: Region(size, *at[n], w, h, *specs[n][2:]) for n, w, h in boxes(ppm)}

    def __getitem__(self, name):
        return self.regions[name]

    def assemble(self, parts, seed=7):
        """The three textures from [(region name, Paint)]: float RGBA arrays, row 0 at the bottom."""
        size = self.size
        col = np.ones((size, size, 4), np.float32)
        col[..., :3] = np.mean([p.c.mean(axis=(0, 1)) for _, p in parts], axis=0)
        nrm = np.ones((size, size, 4), np.float32)
        nrm[..., :3] = (0.5, 0.5, 1.0)
        orm = np.ones((size, size, 4), np.float32)
        orm[..., :3] = (1.0, 0.65, 0.0)
        rng = np.random.default_rng(seed)
        missing = set(self.regions) - {name for name, _ in parts}
        if missing:
            raise ValueError(f"skin regions without paint: {sorted(missing)}")
        for name, p in parts:
            r = self[name]
            at = np.s_[r.y:r.y + r.h, r.x:r.x + r.w]
            nrm[at][..., :3] = relief(p.h, *r.step, rng)
            col[at][..., :3] = np.clip(p.c, 0.02, 0.98)
            orm[at][..., 1] = np.clip(p.rough, 0.15, 1.0)
            orm[at][..., 2] = np.clip(p.metal, 0.0, 1.0)
        return {"Tex_Skin": col, "Tex_Skin_Normal": nrm, "Tex_Skin_ORM": halved(orm)}


def relief(h, da, db, rng):
    """Normal map (0..1) of a height field in metres with pixels of da x db metres."""
    gb, ga = np.gradient(h, db, da)
    n = np.stack([-ga, -gb, np.ones_like(ga)], axis=-1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    out = n * 0.5 + 0.5
    # half a step of noise: slow slopes are only a few steps of 8 bits deep
    dither = rng.uniform(-0.5, 0.5, h.shape + (2,)) / 255.0
    dither[np.abs(ga) + np.abs(gb) < 1e-6] = 0.0
    out[..., :2] += dither
    return np.clip(out, 0, 1).astype(np.float32)


def halved(img):
    h, w, c = img.shape
    return img.reshape(h // 2, 2, w // 2, 2, c).mean(axis=(1, 3))


# ------------------------------------------------------------------------------------------------------
# Drawing
# ------------------------------------------------------------------------------------------------------
def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def noise(a, b, cell_a, cell_b, seed, octaves=3):
    """Smooth value noise, about -1..1; cells in metres."""
    rng = np.random.default_rng(seed)
    out = np.zeros(a.shape)
    amp, total = 1.0, 0.0
    for _ in range(octaves):
        x, y = (a - a.min()) / cell_a, (b - b.min()) / cell_b
        i, j = np.floor(x).astype(int), np.floor(y).astype(int)
        g = rng.uniform(-1, 1, (j.max() + 2, i.max() + 2))
        s, t = smooth(0, 1, x - i), smooth(0, 1, y - j)
        out += amp * ((g[j, i] * (1 - s) + g[j, i + 1] * s) * (1 - t)
                      + (g[j + 1, i] * (1 - s) + g[j + 1, i + 1] * s) * t)
        total += amp
        amp *= 0.5
        cell_a, cell_b = cell_a / 2, cell_b / 2
    return out / total


def band(d, width, soft):
    """1 within width / 2 of a line, falling to 0 over `soft`."""
    return 1.0 - smooth(width / 2 - soft / 2, width / 2 + soft / 2, np.abs(d))


def sag(x, ribs):
    """Depth of the fabric between neighbouring ribs, as a part of SAG_M; grows with the bay."""
    out = np.zeros(x.shape)
    for a, b in zip(ribs, ribs[1:]):
        t = (x - a) / (b - a)
        m = (t > 0) & (t < 1)
        out[m] = (4 * t * (1 - t))[m] * min((b - a) / SAG_BAY_M, 1.3)
    return out


def along(row, fn):
    """fn of every value in the first row of a grid, as one row that broadcasts over the grid."""
    return np.array([fn(v) for v in row[0]])[None, :]


def tiled(img, a, b, metres):
    """Colours of a repeating picture that is `metres` wide, laid over the plane (a, b)."""
    n = img.shape[0] // 4  # averaged 4 x 4: the atlas is coarser than the picture
    small = img[..., :3].reshape(n, 4, n, 4, 3).mean(axis=(1, 3))
    x, y = a / metres * n - 0.5, b / metres * n - 0.5
    i, j = np.floor(x).astype(int), np.floor(y).astype(int)
    s, t = (x - i)[..., None], (y - j)[..., None]
    i0, i1, j0, j1 = i % n, (i + 1) % n, j % n, (j + 1) % n
    return ((small[j0, i0] * (1 - s) + small[j0, i1] * s) * (1 - t)
            + (small[j1, i0] * (1 - s) + small[j1, i1] * s) * t)


class Paint:
    """Layers of one region while it is drawn: relief (m, outwards), colour, roughness, metalness."""

    def __init__(self, base, rough, metal, a, b, seed):
        self.a, self.b, self.seed = a, b, seed
        self.px = max(abs(a[0, 1] - a[0, 0]), abs(b[1, 0] - b[0, 0]))  # metres a pixel
        self.h = np.zeros(a.shape)
        self.c = np.ones(a.shape + (3,)) * base
        self.rough = np.full(a.shape, rough)
        self.metal = np.full(a.shape, metal)

    def shade(self, f):
        self.c *= (1.0 + f)[..., None]

    def mix(self, rgb, alpha, rough=None, metal=None):
        alpha = np.clip(alpha, 0, 1)
        self.c = self.c * (1 - alpha[..., None]) + rgb * alpha[..., None]
        if rough is not None:
            self.rough = self.rough * (1 - alpha) + rough * alpha
        if metal is not None:
            self.metal = self.metal * (1 - alpha) + metal * alpha

    # --- fabric ---------------------------------------------------------------------------------------
    def tape(self, d, along=None, where=1.0, width=TAPE_M):
        """A tape at distance d from its middle; `along`: position along it, for the stitches."""
        t = band(d, width, 0.006) * where
        self.h += TAPE_RISE_M * t
        # the edges catch dirt, the tape itself is a coat of dope lighter
        edge = band(np.abs(d) - width / 2, 0.006, 0.010) * where
        self.shade(0.07 * t - 0.12 * edge)
        self.rough += 0.05 * edge
        if along is not None:
            k = along / STITCH_PITCH_M
            q = (k - np.round(k)) * STITCH_PITCH_M
            self.h += STITCH_RISE_M * np.exp(-(q / 0.004) ** 2) * band(d, 0.020, 0.010) * where

    def covering(self, x, ribs, c, le, te, sagging=1.0):
        """Fabric over ribs at `ribs` (its ends are edges, not ribs), from c = le to c = te, with taped ribs."""
        self.h -= SAG_M * smooth(0.0, 0.12, c - le) * smooth(0.0, 0.10, te - c) * sag(x, ribs) * sagging
        inside = smooth(-0.002, 0.004, c - le) * smooth(-0.002, 0.004, te - c)
        for r in ribs[1:-1]:
            self.tape(x - r, c, inside)

    def edges(self, c, le, te, wear):
        """Dirt where the covering meets the trailing edge, wear (or dirt, < 0) along the leading edge."""
        a, b, s = self.a, self.b, self.seed
        self.shade(-0.10 * smooth(0.25, 0.0, te - c) * (0.6 + 0.4 * noise(a, b, 0.15, 0.4, s + 7)))
        self.shade(wear * smooth(0.10, 0.0, c - le) * (0.6 + 0.4 * noise(a, b, 0.08, 0.05, s + 8)))

    def streaks(self, alpha, seed, rgb=OIL, rough=0.35, long=0.8, wide=0.04):
        """Oil or soot carried along a."""
        self.mix(rgb, alpha * smooth(-0.2, 0.7, noise(self.a, self.b, long, wide, seed)), rough)

    def streaks_b(self, alpha, seed, rgb=OIL, rough=0.30, long=0.5, wide=0.04):
        """The same along b."""
        self.mix(rgb, alpha * smooth(-0.2, 0.7, noise(self.a, self.b, wide, long, seed)), rough)

    def lacing(self, d, along, where=1.0):
        """Two edges of fabric laced together along the line d = 0."""
        k = along / 0.035
        cord = np.exp(-((k - np.round(k)) * 0.035 / 0.004) ** 2) * band(d, 0.036, 0.008) * where
        seam = band(d, 0.004, 0.006) * where
        self.h += 0.0022 * cord - 0.0012 * seam
        self.mix(np.array((0.55, 0.50, 0.38)), 0.55 * cord, 0.85)
        self.shade(-0.35 * seam)

    def cloth(self, amount=0.05):
        """Uneven fading."""
        self.shade(amount * noise(self.a, self.b, 0.9, 0.9, self.seed, 4))
        self.rough += 0.05 * noise(self.a, self.b, 0.4, 0.4, self.seed + 1, 3)

    def specks(self, alpha, seed, rgb=MUD, cell=0.012, rough=0.9):
        n = noise(self.a, self.b, cell, cell, seed, 2)
        self.mix(rgb, alpha * smooth(0.25, 0.6, n), rough)

    # --- sheet metal and plywood ----------------------------------------------------------------------
    def sheet(self, amount=0.05, waves=0.0007):
        """Uneven paint on hand-beaten sheet."""
        self.shade(amount * noise(self.a, self.b, 0.3, 0.3, self.seed, 4))
        self.h += waves * noise(self.a, self.b, 0.16, 0.16, self.seed + 1, 2)
        self.rough += 0.10 * noise(self.a, self.b, 0.10, 0.10, self.seed + 2, 3)

    def seam(self, d, where=1.0, dirt=0.30):
        """Joint of two sheets along d = 0; at least a pixel and a half wide, to stay in one piece."""
        w = max(0.003, 1.5 * self.px)
        g = band(d, w, w) * where
        self.h -= 0.0012 * g
        self.shade(-dirt * g - 0.06 * band(d, 0.03, 0.03) * where)
        self.rough += 0.08 * g

    def rivets(self, d, along, pitch, where=1.0):
        """A row of flush rivets along d = 0: a little dimple and a ring of dirt each."""
        q = (along / pitch - np.round(along / pitch)) * pitch
        r = max(0.0035, 0.8 * self.px)
        dot = np.exp(-(d * d + q * q) / (r * r)) * where
        self.h -= 0.0005 * dot
        self.shade(-0.16 * dot)


def preview(images, folder):
    """Writes the textures as PNG for a quick look, with Pillow: python3 skin.py <folder>."""
    from PIL import Image

    for name, img in images.items():
        Image.fromarray((np.clip(img[::-1, :, :3], 0, 1) * 255 + 0.5).astype(np.uint8), "RGB").save(
            f"{folder}/{name}.png")
