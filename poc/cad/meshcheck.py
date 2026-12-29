"""Mesh checks on the exported STL files."""
import struct
import numpy as np


def read_stl(f):
    b = open(f, 'rb').read(); n = struct.unpack('<I', b[80:84])[0]
    a = np.frombuffer(b[84:84 + 50 * n], dtype=np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')]))
    return a['v'].astype(float)


def manifold(v):
    """Independent mesh check: every edge used once in each direction."""
    key = np.round(v.reshape(-1, 3) * 1e4).astype(np.int64)
    _, idx = np.unique(key, axis=0, return_inverse=True); t = idx.reshape(-1, 3)
    t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]
    e = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
    u, c = np.unique(e, axis=0, return_counts=True); s = set(map(tuple, u))
    return bool((c == 1).all() and all((b, a) in s for a, b in s))


def pieces(v):
    """Number of separate bodies in a mesh."""
    _, t = np.unique(np.round(v.reshape(-1, 3) * 1e4).astype(np.int64), axis=0, return_inverse=True); t = t.reshape(-1, 3); lab = np.arange(t.max() + 1)
    while True:
        m = lab[t].min(1); new = lab.copy(); np.minimum.at(new, t.ravel(), np.repeat(m, 3))
        if (new == lab).all(): return int(len(np.unique(lab)))
        lab = new


def overhangs(v, limit=.72):
    """Undersides flatter than 45 degrees, grouped into patches. x, y, z ranges in print position."""
    n = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]); ar = np.linalg.norm(n, axis=1); ok = ar > 1e-9
    v, n = v[ok], n[ok] / ar[ok, None]; d = v[(n[:, 2] < -limit) & (v[:, :, 2].min(1) > .15)]
    if not len(d): return []
    _, idx = np.unique(np.round(d.reshape(-1, 3) * 100).astype(int), axis=0, return_inverse=True); t = idx.reshape(-1, 3); lab = np.arange(t.max() + 1)
    while True:
        m = lab[t].min(1); new = lab.copy(); np.minimum.at(new, t.ravel(), np.repeat(m, 3))
        if (new == lab).all(): break
        lab = new
    out = []
    for g in np.unique(lab[t[:, 0]]):
        q = d[lab[t[:, 0]] == g].reshape(-1, 3); lo, hi = q.min(0), q.max(0); out.append([[round(float(a), 1), round(float(b), 1)] for a, b in zip(lo, hi)])
    return sorted(out, key=lambda o: -min(o[0][1] - o[0][0], o[1][1] - o[1][0]))
