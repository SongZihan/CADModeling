"""Measure the published STEP files and compare them with the archived results."""

import csv, json
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import geometry as g
from measure import ROOT, OUT, common, aligned, reference, shape_union


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def key(row):
    return row["system"], row["part"], row["condition"]


def calculate(job):
    row, pose, strict = job
    model, part, condition = key(row)
    base = dict(system=model, part=part, condition=condition)
    modes = ["strict"] if strict else ["design", "petg"]
    if not row["reconstructed_step"]:
        return [
            dict(**base, reference=m, success=0, mre_pct="", iou=0, rms_mm="")
            for m in modes
        ]
    rec = g.load_step(ROOT / row["reconstructed_step"])
    design, shrunk, petg = reference(row["design_step"])
    geom = g.Geometry(rec)
    solid = shape_union(rec)
    results = []
    for mode in modes:
        target = shrunk if mode == "petg" else design
        # Only A and B have archived design poses. Refit the shrunken reference
        # and the extra Muse runs because those targets or inputs differ.
        if mode == "design" and pose:
            rot = json.loads(pose["rotation"])
            shift = json.loads(pose["translation"])
            rms = float(pose["rms_mm"])
            size = g.extents(rec, rot, shift)
            refsize = petg.size / 0.998
        else:
            ref = (
                petg
                if mode == "petg"
                else g.Geometry(g.load_step(ROOT / row["design_step"]))
            )
            fit = g.register(geom, ref, strict=strict)
            rot, shift, rms = fit["rotation"], fit["translation"], fit["rms_mm"]
            size, refsize = np.array(fit["size"]), ref.size
        mre = 100 * np.mean(abs(size / refsize - 1))
        placed = aligned(solid, rot, shift)
        iou = common(target, placed)
        # In a strict fit a zero intersection can conflict with both cuts.
        # Leave such scores blank so they cannot be counted as failures.
        if strict and iou == 0:
            estimates = [
                x.Volume() - x.cut(y).Volume()
                for x, y in [(target, placed), (placed, target)]
            ]
            if max(map(abs, estimates)) > 1e-6:
                iou = ""
        results.append(
            dict(**base, reference=mode, success=1, mre_pct=mre, iou=iou, rms_mm=rms)
        )
    return results


def main(strict=False):
    tasks = read(ROOT / "data/task_index.csv")
    poses = {key(r): r for r in read(ROOT / "data/registration.csv")}
    jobs = []
    for r in tasks:
        if strict and (r["experiment"] == "C" or r["success"] == "0"):
            continue
        pose = poses[key(r)] if r["experiment"] != "C" and r["success"] == "1" else None
        jobs.append((r, pose, strict))
    groups = {"sensitivity": []} if strict else {"main": [], "supplementary": []}
    with ProcessPoolExecutor(5) as pool:
        for i, values in enumerate(pool.map(calculate, jobs)):
            row = jobs[i][0]
            if strict:
                for v in values:
                    del v["reference"], v["success"]
                groups["sensitivity"].extend(values)
            elif row["experiment"] == "C":
                groups["supplementary"].extend(values)
            else:
                groups["main"].extend(values)
                # The direct Muse control is shared with C and was run only once.
                if row["system"] == "Muse-Glimmer-30B":
                    groups["supplementary"].extend(values)
            if (i + 1) % 40 == 0:
                print(i + 1, flush=True)
    for name, rows in groups.items():
        rel = Path(name) / ("strict.csv" if strict else "metrics.csv")
        path = OUT / rel
        path.parent.mkdir(exist_ok=True, parents=True)
        with path.open("w", encoding="utf8", newline="") as f:
            writer = csv.DictWriter(f, rows[0])
            writer.writeheader()
            writer.writerows(rows)
        expected = {
            (key(r), r.get("reference")): r for r in read(ROOT / "results" / rel)
        }
        assert len(rows) == len(expected)
        for r in rows:
            original = expected[key(r), r.get("reference")]
            for field in ["mre_pct", "iou", "rms_mm"]:
                if original[field] == r[field]:
                    continue
                if not np.isclose(
                    float(original[field]), float(r[field]), atol=1e-6, rtol=1e-6
                ):
                    raise ValueError((key(r), field, original[field], r[field]))
        print("Verified", rel, len(rows))


if __name__ == "__main__":
    main()
