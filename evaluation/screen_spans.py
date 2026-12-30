"""Recompute the three overall dimensions and verify the Table 6 counts."""
import argparse
import csv
from functools import lru_cache
import json
from pathlib import Path
import statistics
import numpy as np

LIMITS = (0.5, 1.0, 2.0)
LABELS = ("within_0p5_mm", "within_1_mm", "within_2_mm")
AXES = ("x", "y", "z")


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def save(path, keys, data):
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys, lineterminator="\n")
        w.writeheader()
        w.writerows(data)


def main(root, out):
    from geometry import load_step, extents

    @lru_cache(maxsize=30)
    def reference(path):
        return extents(load_step(root / path))

    def key(r):
        return (r["system"], r["part"], r["condition"])

    tasks = [r for r in rows(root / "data/task_index.csv") if r["experiment"] in ("A", "B")]
    fit = {key(r): r for r in rows(root / "data/registration.csv")}
    metrics = {key(r): r for r in rows(root / "results/main/metrics.csv")
               if r["reference"] == "design"}
    if len(tasks) != 360 or len(set(map(key, tasks))) != 360 or len(fit) != 336:
        raise ValueError("Unexpected task index or registration file.")
    records = []
    for task in tasks:
        r = {k: task[k] for k in ("experiment", "system", "part", "condition", "success")}
        base = reference(task["design_step"])
        for axis, length in zip(AXES, base):
            r["design_" + axis + "_mm"] = f"{length:.9f}"
        if r["success"] == "1":
            reg = fit[key(r)]
            rotation = np.asarray(json.loads(reg["rotation"]))
            translation = np.asarray(json.loads(reg["translation"]))
            shape = load_step(root / task["reconstructed_step"])
            measured = extents(shape, rotation, translation)
            err = np.abs(base - measured)
            mre = float(100 * np.mean(err / base))
            if abs(mre - float(metrics[key(r)]["mre_pct"])) > 0.00001:
                raise ValueError(f"Check registration or units for {key(r)}")
            for axis, length, delta in zip(AXES, measured, err):
                r["reconstructed_" + axis + "_mm"] = f"{length:.9f}"
                r["abs_error_" + axis + "_mm"] = f"{delta:.9f}"
            r["mre_percent"] = f"{mre:.9f}"
            # Round the maximum once to avoid numerical noise at exact limits.
            worst = round(float(max(err)), 6)
            r["max_abs_error_mm"] = f"{worst:.6f}"
            for label, limit in zip(LABELS, LIMITS):
                r[label] = int(worst <= limit)
        else:
            # A missing solid cannot satisfy a dimension screen.
            r.update(dict.fromkeys(LABELS, 0))
        records.append(r)
    header = ["experiment", "system", "part", "condition", "success"]
    for prefix in ("design", "reconstructed", "abs_error"):
        header.extend(f"{prefix}_{axis}_mm" for axis in AXES)
    header += ["mre_percent", "max_abs_error_mm", *LABELS]
    out.mkdir(parents=True, exist_ok=True)
    save(out / "spans.csv", header, records)

    summary = []
    for system in dict.fromkeys(r["system"] for r in records):
        for condition in ("without_ruler", "with_ruler"):
            part_rows = [r for r in records if r["system"] == system and r["condition"] == condition]
            if len(part_rows) != 30:
                raise ValueError((system, condition))
            valid = [float(r["max_abs_error_mm"]) for r in part_rows if r["success"] == "1"]
            item = dict(system=system, condition=condition, tasks=len(part_rows),
                        valid_solids=len(valid), median_max_error_valid_mm=statistics.median(valid))
            for label in LABELS:
                item[label] = sum(r[label] for r in part_rows)
            summary.append(item)
    save(out / "summary.csv", list(summary[0]), summary)
    for name in ("spans.csv", "summary.csv"):
        archived = rows(root / "results" / "absolute_errors" / name)
        new = rows(out / name)
        if len(archived) != len(new):
            raise ValueError(f"Row count mismatch in {name}")
        for line, (saved, actual) in enumerate(zip(archived, new), 2):
            if saved.keys() != actual.keys():
                raise ValueError(f"Column mismatch in {name}")
            for k, expected in saved.items():
                if actual[k] == expected:
                    continue
                if k.endswith("_mm") or k == "mre_percent":
                    if expected and actual[k] and abs(float(actual[k]) - float(expected)) <= 1e-6:
                        continue
                raise ValueError(f"{name} row {line} differs in {k}")
    print(f"Verified {len(records)} tasks and {len(summary)} groups.")


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=root / "recomputed" / "absolute_errors")
    output = parser.parse_args().out.resolve()
    if output == (root / "results" / "absolute_errors").resolve():
        parser.error("Choose an output directory separate from the archived tables.")
    main(root, output)
