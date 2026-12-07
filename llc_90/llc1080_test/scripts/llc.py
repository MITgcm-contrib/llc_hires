"""LLC compact-format helpers: face I/O, face-edge connectivity, lake removal, block averaging.

Compact file: big-endian float32, Fortran (nx, 13*nx). In numpy C order, faces are
  F1, F2: shape (3n, n)  indexed [j, i]
  F3    : shape (n, n)
  F4, F5: shape (n, 3n)
Faces 1, 2, 4, 5 form a band, laid out as in llc2rect.m (0-based):
  F1: X=i, Y=j      F2: X=n+i, Y=j      F4: X=2n+j, Y=3n-1-i      F5: X=3n+j, Y=3n-1-i
The band (4n x 3n, X periodic) is contiguous. Face 3 (Arctic cap) joins:
  F2 top    (j=3n-1, i)  <-> F3 (j3=0,    i3=i)
  F1 top    (j=3n-1, i)  <-> F3 (j3=n-1-i, i3=0)
  F4 top    (j4, i4=0)   <-> F3 (j3=j4,   i3=n-1)
  F5 top    (j5, i5=0)   <-> F3 (j3=n-1,  i3=n-1-j5)
"""
import numpy as np
from scipy import ndimage

SHAPES = lambda n: [(3 * n, n), (3 * n, n), (n, n), (n, 3 * n), (n, 3 * n)]


def read_faces(path, n, dtype='>f4'):
    m = np.fromfile(path, dtype=dtype)
    assert m.size == 13 * n * n, (path, m.size)
    out, o = [], 0
    for s in SHAPES(n):
        k = s[0] * s[1]
        out.append(m[o:o + k].reshape(s).astype(np.float32))
        o += k
    return out


def write_faces(path, faces):
    with open(path, 'wb') as f:
        for a in faces:
            np.asarray(a, dtype='>f4').tofile(f)


def to_band(faces):
    """faces -> band array B[X, Y] of shape (4n, 3n) and face 3 [j3, i3]."""
    f1, f2, f3, f4, f5 = faces
    n = f3.shape[0]
    B = np.empty((4 * n, 3 * n), dtype=f1.dtype)
    B[0:n, :] = f1.T                       # B[i, j]
    B[n:2 * n, :] = f2.T
    B[2 * n:3 * n, :] = f4[:, ::-1]        # B[2n+j, 3n-1-i] = f4[j, i]
    B[3 * n:4 * n, :] = f5[:, ::-1]
    return B, f3


def from_band(B, f3):
    n = f3.shape[0]
    return [np.ascontiguousarray(B[0:n].T), np.ascontiguousarray(B[n:2 * n].T), f3,
            np.ascontiguousarray(B[2 * n:3 * n, ::-1]), np.ascontiguousarray(B[3 * n:4 * n, ::-1])]


def cap_pairs(n):
    """Index pairs (band X, band Y) <-> (face3 j3, i3) across the face-3 edges."""
    k = np.arange(n)
    top = 3 * n - 1
    pairs = []
    pairs.append(((n + k, np.full(n, top)), (np.zeros(n, int), k)))            # F2 top
    pairs.append(((k, np.full(n, top)), (n - 1 - k, np.zeros(n, int))))        # F1 top
    pairs.append(((2 * n + k, np.full(n, top)), (k, np.full(n, n - 1))))       # F4 top (i4=0 -> Y=3n-1)
    pairs.append(((3 * n + k, np.full(n, top)), (np.full(n, n - 1), n - 1 - k)))  # F5 top
    return pairs


def keep_main_ocean(wet_faces, report=10):
    """4-connected components across all faces; keep the largest. Returns (mask faces, removed sizes)."""
    Bw, w3 = to_band([w.astype(bool) for w in wet_faces])
    st = ndimage.generate_binary_structure(2, 1)
    Lb, nb = ndimage.label(Bw, structure=st)
    # periodic in X: join column 0 with column 4n-1
    L3, n3 = ndimage.label(w3, structure=st)
    parent = np.arange(nb + n3 + 1)

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[max(ra, rb)] = min(ra, rb)

    a, b = Lb[0, :], Lb[-1, :]
    for p, q in set(zip(a[(a > 0) & (b > 0)].tolist(), b[(a > 0) & (b > 0)].tolist())):
        union(p, q)
    n = w3.shape[0]
    for (bx, by), (cj, ci) in cap_pairs(n):
        a = Lb[bx, by]
        c = L3[cj, ci]
        ok = (a > 0) & (c > 0)
        for p, q in set(zip(a[ok].tolist(), (c[ok] + nb).tolist())):
            union(p, q)
    root = np.array([find(i) for i in range(nb + n3 + 1)])
    sizes = np.bincount(root[Lb.ravel()], minlength=nb + n3 + 1) + \
        np.bincount(root[np.where(L3 > 0, L3 + nb, 0).ravel()], minlength=nb + n3 + 1)
    sizes[0] = 0
    main = np.argmax(sizes)
    keepB = root[Lb] == main
    keep3 = root[np.where(L3 > 0, L3 + nb, 0)] == main
    removed = np.sort(sizes[(sizes > 0) & (np.arange(sizes.size) != main)])[::-1]
    return from_band(keepB, keep3), sizes[main], removed


def block_mean(a, k, w=None):
    """Area-weighted mean over k x k blocks of a 2-D face array."""
    if w is None:
        r = a.reshape(a.shape[0] // k, k, a.shape[1] // k, k).astype(np.float64)
        return r.mean(axis=(1, 3))
    num = (a.astype(np.float64) * w).reshape(a.shape[0] // k, k, a.shape[1] // k, k).sum(axis=(1, 3))
    den = w.astype(np.float64).reshape(a.shape[0] // k, k, a.shape[1] // k, k).sum(axis=(1, 3))
    return num / den


def block_sum(a, k):
    return a.reshape(a.shape[0] // k, k, a.shape[1] // k, k).sum(axis=(1, 3))
