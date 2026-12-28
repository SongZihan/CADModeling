"""Recalculate P21 using the archived STEP geometry at three fixed poses."""
import csv
import json
from math import isclose
from pathlib import Path

import geometry as g
from measure import ROOT, common, reference, aligned, shape_union
from link_sections import link_intersection


def select(path, condition="with_ruler", **fields):
    fields.update(system="Inkling-2-Mini", part="P21", condition=condition)
    with (ROOT / path).open(encoding="utf-8-sig") as file:
        matches = [r for r in csv.DictReader(file)
                   if all(r[k] == v for k, v in fields.items())]
    if len(matches) != 1:
        raise ValueError((path, fields, len(matches)))
    return matches[0]


def check():
    task = select("data/task_index.csv", experiment="A", batch="P11-P30", task="T04")
    nominal, reduced, reduced_geo = reference(task["design_step"])
    body = g.load_step(ROOT / task["reconstructed_step"])
    raw = shape_union(body)
    saved = select("data/registration.csv")
    # Use the no-square run as the fixed baseline for the paired change.
    baseline = float(select("results/main/metrics.csv",
                            condition="without_ruler", reference="design")["iou"])
    for mode in ("design", "petg", "strict"):
        target = reduced if mode == "petg" else nominal
        if mode == "design":
            r, t = (json.loads(saved[name]) for name in ("rotation", "translation"))
        else:
            ref = reduced_geo if mode == "petg" else g.Geometry(g.load_step(ROOT / task["design_step"]))
            pose = g.register(g.Geometry(body), ref, strict=(mode == "strict"))
            r, t = pose["rotation"], pose["translation"]
        placed = aligned(raw, r, t)
        va, vb = target.Volume(), placed.Volume()
        overlap = link_intersection(target, placed, va, vb)
        if overlap is None:
            raise ValueError("The archived profiles did not match")
        score = common(target, placed)
        if mode == "strict":
            archived = select("results/sensitivity/strict.csv")
        else:
            archived = select("results/main/metrics.csv", reference=mode)
        if not (isclose(score, float(archived["iou"]), abs_tol=1e-7)
                and isclose(score, overlap/(va+vb-overlap), abs_tol=1e-9)):
            raise ValueError((mode, score, archived["iou"]))
        print(f"{mode:8s} intersection = {overlap:.6f} mm^3   IoU = {score:.9f}")
        if mode == "design":
            print(f"Design IoU change from the photograph set without the square = {score-baseline:+.9f}")


if __name__ == "__main__":
    check()

