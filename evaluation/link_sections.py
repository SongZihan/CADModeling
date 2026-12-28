"""Independent section integration for the audited P21 link / recessed plate.

All values entering the integral come from the two solids in the registered
frame. The applicability check is intentionally narrow. No model name,
task ID, measured overlap, or expected improvement enters the calculation.
"""
from math import pi, sqrt, isclose, isfinite
import numpy as np
from scipy.integrate import quad
from numpy.polynomial.legendre import leggauss


def _arc(radius, x):
    return sqrt(max(0.0, radius * radius - x * x))


def _cylinders(shape):
    surfaces = []
    for face in shape.Faces():
        kind = face.geomType()
        if kind == "CYLINDER":
            cyl = face._geomAdaptor().Cylinder()
            surfaces.append((cyl.Radius(), np.array(cyl.Location().Coord()),
                             np.array(cyl.Axis().Direction().Coord()), face.Area()))
        elif kind != "PLANE":
            return []
    return sorted(surfaces, key=lambda f: (round(f[0], 7), f[1][0]))


def _require(condition, message):
    if not condition:
        raise ValueError("Link section check failed: " + message)


def link_intersection(design, model, va, vb):
    """Return overlap in mm³, or None if the archived profiles do not match."""
    # Restrict the method to the audited section geometry. The remaining
    # registrations keep the original Boolean integration method.
    reference_volume = 10 * (46 * 26 + pi * (13**2 - 2 * 5**2))
    plate_volume = 8 * (60 * 35 + pi * 17.5**2 / 2) - 9 * pi * 6.5**2
    if not isclose(vb, plate_volume, abs_tol=1e-6, rel_tol=1e-10):
        return None
    if not any(isclose(va, reference_volume * k**3, abs_tol=1e-6, rel_tol=1e-10)
               for k in (1.0, 0.998)):
        return None
    ref, rec = _cylinders(design), _cylinders(model)
    _require(len(ref) == 4 and len(rec) == 3, "cylinder count")
    _require(len(design.Faces()) == 8 and len(model.Faces()) == 10, "face count")
    def close(a, b):
        return np.allclose(a, b, rtol=1e-9, atol=2e-7)
    hole, outer = ref[0][0], ref[-1][0]
    k = outer / 13
    half = (ref[3][1][0] - ref[2][1][0]) / 2
    for i, (rad, loc, axis, area) in enumerate(ref):
        _require(close(rad, k * (5 if i < 2 else 13)), "link radii")
        _require(close(loc, [half * (-1 if i % 2 == 0 else 1), 0, 0]), "link centres")
        _require(close(abs(axis[2]), 1), "link orientation")
    _require(close(half, 23 * k), "link length")
    thickness = ref[0][3] / (2 * pi * hole)
    _require(close(thickness, 10 * k), "link thickness")

    # Origin is the bottom of the rounded end's axis. Local u follows the
    # plate length, w follows the cylinder axes, and v is parallel to world Y.
    radius, origin, direction, area = rec[-1]
    bore = rec[0][0]
    normal = direction if direction[2] > 0 else -direction
    s, c = float(normal[0]), float(normal[2])
    _require(abs(normal[1]) < 1e-10 and c > 0.999, "unsupported tilt")
    along = np.array([c, 0., -s])
    length = float((rec[1][1] - rec[0][1]) @ along)
    height = area / (pi * radius)
    floor = float((rec[0][1] - origin) @ normal)
    _require(close([radius, bore, rec[1][0], length, height, floor],
                   [17.5, 6.5, 6.5, 60, 8, 2]), "recess dimensions")
    for i, (rad, center, axis, wall_area) in enumerate(rec[:2]):
        _require(close(center, origin + i * length * along + floor * normal),
                 "recess position")
        _require(close(abs(axis @ normal), 1), "recess axis")
        _require(close(wall_area, (2-i)*pi*bore*(height-floor)), "recess depth")
    tx, ty, tz = map(float, origin)
    for u in (-radius, length):
        for w in (0, height):
            _require(0 < tz - s*u + c*w < thickness, "plate outside link slab")

    def shared(d, b):
        return max(0., min(d, ty + b) - max(-d, ty - b))

    def section(w, recessed):
        shift = tx + s * w
        def width(u):
            dx = abs(c*u + shift) - half
            wall = _arc(radius, min(u, 0.))
            cut = _arc(bore, min(abs(u), abs(length-u))) if recessed else 0.
            outside = _arc(outer, max(0., dx))
            inside = _arc(hole, dx)
            return (shared(outside, wall) - shared(inside, wall)
                    - shared(outside, cut) + shared(inside, cut))

        points = [-bore, 0., bore, length-bore]
        points.extend((sign*x-shift)/c for sign in (-1, 1)
                      for x in (half+outer, half+hole, half, half-hole))
        # The half recess at the flat end can meet the outer arc twice.
        points.extend(np.linspace(length-bore, length, 66, endpoint=False))
        breaks = sorted(set(p for p in points if -radius < p < length))
        value, error = quad(width, -radius, length, points=breaks,
                            epsabs=1e-8, epsrel=1e-11, limit=1200)
        _require(isfinite(value) and error < 1e-6, "cross-section convergence")
        return value

    def integrate(order):
        nodes, weights = leggauss(order)
        total = 0.
        for lo, hi, recessed in ((0., floor, False), (floor, height, True)):
            for node, weight in zip(nodes, weights):
                w = (lo + hi + (hi-lo)*float(node)) / 2
                total += float(weight) * (hi-lo)/2 * section(w, recessed)
        return total

    coarse, fine = integrate(8), integrate(16)
    _require(abs(coarse-fine) < 1e-6 and 0 < fine <= min(va, vb),
             "volume convergence or bounds")
    return fine

