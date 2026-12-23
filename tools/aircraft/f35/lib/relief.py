"""Relief, roughness and wear of a paint map: what the grooves drawn into the colour do to the light.

`Relief` is drawn along with the colour map (textures.Map): each panel joint, access panel and louvre
goes into a depth map as well. `finish` turns it into dirt along the joints on the colour map, a normal
map of half its size and a roughness/metalness map of a quarter (glTF packing: G roughness, B metalness).

Pure numpy; image row 0 is the bottom (v = 0). Fixed seeds: the same bytes on every run.
"""

import numpy as np

JOINT_M = 0.0012  # depth of a joint drawn at full strength; the drawn ones are wider than real ones
LOUVRE_M = 0.006
WAVE_M = 0.0008  # unevenness of the skin, cells of about WAVE_CELL_M
WAVE_CELL_M = 0.45
DIRT_M = 0.030  # reach of the dirt beside a joint
STREAK_M = 0.45  # length of the streaks behind a joint


class Relief:
    """Depth (0..1 of JOINT_M and of LOUVRE_M) and bare metal, in the pixels of the colour map."""

    def __init__(self, w, h):
        self.joint, self.louvre, self.metal = (np.zeros((h, w, 4), np.float32) for _ in range(3))


def _smooth(t):
    return t * t * (3 - 2 * t)


def noise(h, w, cell_y, cell_x, seed, octaves=3):
    """Smooth value noise, about -1..1; cells in pixels."""
    rng = np.random.default_rng(seed)
    out, amp, total = np.zeros((h, w), np.float32), 1.0, 0.0
    for _ in range(octaves):
        y, x = np.arange(h) / cell_y, np.arange(w) / cell_x
        j, i = np.floor(y).astype(int), np.floor(x).astype(int)
        g = rng.uniform(-1, 1, (j[-1] + 2, i[-1] + 2)).astype(np.float32)
        t, s = _smooth(y - j).astype(np.float32)[:, None], _smooth(x - i).astype(np.float32)[None, :]
        rows = g[:, i] * (1 - s) + g[:, i + 1] * s
        out += amp * (rows[j] * (1 - t) + rows[j + 1] * t)
        total += amp
        amp, cell_y, cell_x = amp / 2, cell_y / 2, cell_x / 2
    return out / total


def _box(a, r, axis):
    """Mean over 2 r + 1 pixels along one axis."""
    pad = [(0, 0), (0, 0)]
    pad[axis] = (r + 1, r)
    c = np.cumsum(np.pad(a, pad, mode="edge"), axis=axis, dtype=np.float64)
    n = 2 * r + 1
    hi, lo = (c[n:], c[:-n]) if axis == 0 else (c[:, n:], c[:, :-n])
    return ((hi - lo) / n).astype(np.float32)


def _blur(a, r):
    r = max(1, int(round(r)))
    for axis in (0, 1, 0, 1):
        a = _box(a, r, axis)
    return a


def _less(a, k):
    h, w = a.shape
    return a.reshape(h // k, k, w // k, k).mean(axis=(1, 3))


def finish(img, relief, dx, dy, seed, rough, metal, wave=1.0, dirt=1.0):
    """Wears the colour map `img` in place (pixels of dx x dy metres, x along the airflow) and returns its
    normal map and its roughness/metalness map."""
    joint, louvre, bare = relief.joint[..., 0], relief.louvre[..., 0], relief.metal[..., 0]
    h, w = joint.shape

    # dirt: held by the joints, and drawn out behind them by the airflow
    near = np.clip(_blur(joint, DIRT_M / dx / 2) * 3.0, 0, 1)
    n = max(1, int(STREAK_M / dx / 2))
    behind = np.roll(_box(joint, n, 1), n, axis=1) * 3.0
    behind[:, :n] = 0
    grain = np.clip(0.5 + 0.9 * noise(h, w, 0.035 / dy, 0.9 / dx, seed + 1), 0, 1)
    patch = noise(h, w, 0.6 / dy, 0.9 / dx, seed + 2, 4)
    soil = dirt * (0.10 * near * (0.7 + 0.3 * patch) + 0.10 * np.clip(behind, 0, 1) * grain)
    img[..., :3] *= (1.0 - soil + 0.018 * patch)[..., None]
    np.clip(img, 0, 1, out=img)

    # normal map, half size
    depth = -JOINT_M * joint - LOUVRE_M * louvre
    d2 = _less(depth, 2) + wave * WAVE_M * noise(h // 2, w // 2, WAVE_CELL_M / dy / 2, WAVE_CELL_M / dx / 2, seed + 3, 2)
    gy, gx = np.gradient(d2, 2 * dy, 2 * dx)
    v = np.stack([-gx, -gy, np.ones_like(gx)], axis=-1)
    v /= np.linalg.norm(v, axis=-1, keepdims=True)
    out = v * 0.5 + 0.5
    # half a step of noise: slow slopes are only a few steps of 8 bits deep
    out[..., :2] += np.random.default_rng(seed + 4).uniform(-0.5, 0.5, out.shape[:2] + (2,)) / 255.0
    normal = np.ones(out.shape[:2] + (4,), np.float32)
    normal[..., :3] = np.clip(out, 0, 1)

    # roughness: handled and cleaned skin is smoother in patches, dirt is dull, bare metal shines
    r = rough + 0.07 * patch + 0.6 * soil + 0.03 * (grain - 0.5)
    r = r * (1 - bare) + (0.36 + 0.10 * patch) * bare
    m = metal * (1 - bare) + 0.85 * bare
    orm = np.ones((h // 4, w // 4, 4), np.float32)
    orm[..., 1] = np.clip(_less(r, 4), 0.05, 1)
    orm[..., 2] = np.clip(_less(m, 4), 0, 1)
    return normal, orm
