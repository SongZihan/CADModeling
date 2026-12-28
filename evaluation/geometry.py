"""Rigid surface registration. All coordinates and distances are in millimetres."""

import itertools
from pathlib import Path

import cadquery as cq
import numpy as np
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
from OCP.IFSelect import IFSelect_RetDone
from OCP.STEPControl import STEPControl_Reader
from OCP.gp import gp_Trsf
from scipy.spatial import cKDTree
from scipy.stats import qmc


def load_step(path):
    if not Path(path).is_file():
        raise FileNotFoundError(path)
    reader = STEPControl_Reader()
    if reader.ReadFile(str(path)) != IFSelect_RetDone:
        raise ValueError(f"Cannot read STEP: {path}")
    reader.SetSystemLengthUnit(1.0)
    if not reader.TransferRoots():
        raise ValueError("STEP has no transferable roots")
    solids = cq.Shape.cast(reader.OneShape()).Solids()
    if not solids or any(not s.isValid() or s.Volume() <= 0 for s in solids):
        raise ValueError("Invalid or empty solid")
    return cq.Compound.makeCompound(solids)


def extents(shape, rotation=None, shift=None):
    obj = shape.wrapped
    if rotation is not None:
        tr = gp_Trsf()
        tr.SetValues(*np.column_stack((rotation, shift)).ravel())
        obj = BRepBuilderAPI_Transform(obj, tr, False).Shape()
    box = Bnd_Box()
    BRepBndLib.AddOptimal_s(obj, box, False, False)
    limits = np.asarray(box.Get())
    return limits[3:] - limits[:3]


def proper(frame):
    frame = frame.copy()
    if np.linalg.det(frame) < 0:
        frame[:, -1] *= -1
    return frame


# Axis order alone gives six frames. Keep the four sign choices per order
# that preserve handedness, so mirrored parts cannot match by reflection.
PERMS = [
    np.eye(3)[:, p] * s
    for p in itertools.permutations(range(3))
    for s in itertools.product((-1, 1), repeat=3)
    if np.linalg.det(np.eye(3)[:, p] * s) > 0
]
HALTON = qmc.Halton(3, scramble=True, seed=20261202).random(8192)


def frames(shape, inertia):
    axes = []
    for face in shape.Faces():
        if face.geomType() == "PLANE":
            normal = np.array(face.normalAt().toTuple())
        elif face.geomType() == "CYLINDER":
            normal = np.array(face._geomAdaptor().Cylinder().Axis().Direction().Coord())
        else:
            continue
        for i, (area, axis) in enumerate(axes):
            if abs(axis @ normal) > 0.99999:
                axes[i] = (area + face.Area(), axis)
                break
        else:
            axes.append((face.Area(), normal))
    principal = proper(np.linalg.eigh(inertia)[1])
    all_frames = [principal, np.eye(3)]
    normals = [n for _, n in sorted(axes, key=lambda a: -a[0])[:6]]
    for normal in normals:
        # Also fixes the axial direction of turned parts with a degenerate inertia plane.
        partner = min(
            [*normals, *principal.T, *np.eye(3)], key=lambda n: abs(n @ normal)
        )
        for candidate in [partner, *normals]:
            if abs(candidate @ normal) > 0.15:
                continue
            y = candidate - normal * (candidate @ normal)
            y /= np.linalg.norm(y)
            all_frames.append(np.column_stack((normal, y, np.cross(normal, y))))
    distinct = []
    for f in all_frames:
        if not any(np.all(np.max(abs(g.T @ f), axis=0) > 0.99999) for g in distinct):
            distinct.append(f)
    return distinct[:6]


class Geometry:
    def __init__(self, shape):
        self.shape = shape
        self.size = extents(shape)
        self.center = np.asarray(shape.Center().toTuple())
        self.frames = frames(shape, cq.Shape.matrixOfInertia(shape))
        vertices, triangles = shape.tessellate(0.04, 0.075)
        verts = np.asarray([v.toTuple() for v in vertices]) - self.center
        tri = verts[np.asarray(triangles)]
        areas = np.linalg.norm(
            np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1
        )
        tri = tri[areas > 0]
        cdf = np.cumsum(areas[areas > 0])
        chosen = tri[np.searchsorted(cdf, HALTON[:, 0] * cdf[-1])]
        u = np.sqrt(HALTON[:, 1:2])
        v = HALTON[:, 2:3]
        self.points = (1 - u) * chosen[:, 0] + u * (
            (1 - v) * chosen[:, 1] + v * chosen[:, 2]
        )
        self.tree = cKDTree(self.points)
        self.coarse = cKDTree(self.points[:1024])


def fit(src, dst):
    a, b = src.mean(0), dst.mean(0)
    u, _, v = np.linalg.svd((src - a).T @ (dst - b))
    rot = v.T @ np.diag([1, 1, np.sign(np.linalg.det(v.T @ u.T))]) @ u.T
    return rot, b - rot @ a


def distances(m, g, r, t, n, coarse=False):
    a, b = m.points[:n], g.points[:n]
    mt, gt = (m.coarse, g.coarse) if coarse else (m.tree, g.tree)
    d1, j = gt.query(a @ r.T + t)
    d2, i = mt.query((b - t) @ r)
    return np.sqrt((np.mean(d1 * d1) + np.mean(d2 * d2)) * 0.5), i, j


def register(m, g, strict=False):
    rotations = {}
    for a, b, p in itertools.product(m.frames, g.frames, PERMS):
        r = b @ p @ a.T
        rotations.setdefault(tuple(r.round(5).ravel()), r)
    zero = np.zeros(3)
    ranked = sorted(
        rotations.values(), key=lambda r: distances(m, g, r, zero, 256, True)[0]
    )
    options = []
    for r in ranked[:12]:
        original = r
        t = zero.copy()
        options.append((distances(m, g, r, t, 4096)[0], r, t, True))
        for _ in range(18):
            _, i, j = distances(m, g, r, t, 768)
            nr, nt = fit(
                np.vstack((m.points[:768], m.points[i])),
                np.vstack((g.points[j], g.points[:768])),
            )
            delta = np.linalg.norm(nr - r) + np.linalg.norm(nt - t) / max(g.size)
            r, t = nr, nt
            if delta < 1e-5:
                break
        options.append((distances(m, g, r, t, 4096)[0], r, t, False))
        # Retain exact feature axes with the translation estimated by ICP as well.
        options.append((distances(m, g, original, t, 4096)[0], original, t, True))
    best = min(x[0] for x in options)
    # Sampling cannot reliably resolve sub-tessellation improvements. Prefer a CAD
    # frame in a near-tie, without consulting the target dimensions or the MRE.
    tie = max(0.025, 0.0015 * np.linalg.norm(g.size))
    chosen = min(
        (x for x in options if x[0] <= best + tie), key=lambda x: (not x[3], x[0])
    )
    if strict:
        chosen = min(options, key=lambda x: x[0])
    residual, r, t, _ = chosen
    # ICP works on centered samples. Apply the pose to the original STEP coordinates.
    shift = g.center + t - r @ m.center
    dims = extents(m.shape, r, shift)
    diag = np.linalg.norm(g.size)
    reasons = []
    if residual / diag > 0.08:
        reasons.append("High residual")
    mre_candidates = [float(100 * np.mean(abs(dims / g.size - 1)))]
    spans = {tuple(r.round(8).ravel()): dims}
    for score, ar, at, _ in options:
        if score > best + max(tie, 0.03 * best):
            continue
        key = tuple(ar.round(8).ravel())
        if key in spans:
            continue
        other = extents(m.shape, ar, g.center + at - ar @ m.center)
        spans[key] = other
        mre_candidates.append(float(100 * np.mean(abs(other / g.size - 1))))
        if (
            np.any(abs(other - dims) > 0.025 * g.size)
            and "Ambiguous dimensions" not in reasons
        ):
            reasons.append("Ambiguous dimensions")
    return dict(
        rotation=r.tolist(),
        translation=shift.tolist(),
        size=dims.tolist(),
        reference=g.size.tolist(),
        rms_mm=float(residual),
        relative_rms=float(residual / diag),
        mre_range=[min(mre_candidates), max(mre_candidates)],
        flags=reasons,
        solids=len(m.shape.Solids()),
    )
