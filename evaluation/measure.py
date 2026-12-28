"""Recompute rigid fits against the fixed PETG scenario and solid intersections."""

import copy
from pathlib import Path
from functools import lru_cache
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "recomputed"

import geometry as g
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.BOPAlgo import BOPAlgo_Options
from OCP.TopTools import TopTools_ListOfShape
from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
from OCP.gp import gp_Trsf
from scipy.spatial import cKDTree
import cadquery as cq
from link_sections import link_intersection

BOPAlgo_Options.SetParallelMode_s(False)


def shape_union(s):
    solids = s.Solids()
    if len(solids) == 1:
        return solids[0]
    return solids[0].fuse(*solids[1:])


def aligned(s, r, t):
    tr = gp_Trsf()
    assert np.allclose(np.array(r).T @ r, np.eye(3)) and np.isclose(np.linalg.det(r), 1)
    tr.SetValues(*np.column_stack((r, t)).ravel())
    return cq.Shape.cast(BRepBuilderAPI_Transform(s.wrapped, tr, True).Shape())


def common(a, b):
    va, vb = a.Volume(), b.Volume()
    # Use the validated section integral for the link and recessed plate.
    # Outside that geometry, preserve the original Boolean method.
    overlap = link_intersection(a, b, va, vb)
    if overlap is None:
        overlap = link_intersection(b, a, vb, va)
    if overlap is not None:
        return overlap / (va + vb - overlap)

    args = TopTools_ListOfShape()
    args.Append(a.wrapped)
    tool = TopTools_ListOfShape()
    tool.Append(b.wrapped)
    op = BRepAlgoAPI_Common()
    op.SetArguments(args)
    op.SetTools(tool)
    op.SetRunParallel(False)
    op.Build()
    if not op.IsDone():
        raise RuntimeError("Boolean common failed")
    inter = sum(s.Volume() for s in cq.Shape.cast(op.Shape()).Solids())
    if not -1e-7 <= inter <= min(va, vb) + 1e-6 * min(va, vb):
        raise ValueError((va, vb, inter))
    return min(1.0, max(0.0, inter / (va + vb - inter)))


@lru_cache(maxsize=8)
def reference(path):
    shape = g.load_step(ROOT / path)
    geo = g.Geometry(shape)
    shr = copy.copy(geo)
    # Use corresponding sample locations on both reference geometries.
    shr.shape = shape.scale(0.998)
    shr.center = geo.center * 0.998
    shr.size = geo.size * 0.998
    shr.points = geo.points * 0.998
    shr.tree = cKDTree(shr.points)
    shr.coarse = cKDTree(shr.points[:1024])
    return shape_union(shape), shape_union(shr.shape), shr
