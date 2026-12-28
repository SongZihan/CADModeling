"""Check the published inventory, optionally including photos and local results."""

import argparse, csv, hashlib, math
from pathlib import Path

root = Path(__file__).resolve().parents[1]


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def compare(original, new):
    expected, actual = read(original), read(new)
    assert len(expected) == len(actual), original
    identity = ["reference", "system", "part", "condition", "metric", "first", "second"]

    def key(row):
        return tuple(row.get(k, "") for k in identity)

    for a, b in zip(sorted(expected, key=key), sorted(actual, key=key)):
        assert a.keys() == b.keys() and key(a) == key(b), (original, key(a), key(b))
        for k in a:
            if a[k] != b[k]:
                assert math.isclose(
                    float(a[k]), float(b[k]), abs_tol=1e-6, rel_tol=1e-6
                ), (original, key(a), k)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--photos", action="store_true")
    parser.add_argument("--results", action="store_true")
    args = parser.parse_args()
    if not __debug__:
        raise SystemExit("Verification requires assertions. Run Python without -O or -OO.")
    files = set()
    for line in (root / "SHA256SUMS.txt").read_text().splitlines():
        digest, name = line.split("  ", 1)
        files.add(name)
        if name.startswith("data/photos/") and not args.photos:
            continue
        assert hashlib.sha256((root / name).read_bytes()).hexdigest() == digest, name
    tasks = read(root / "data/task_index.csv")
    assert (
        len(tasks)
        == len(
            {(r["experiment"], r["system"], r["part"], r["condition"]) for r in tasks}
        )
        == 480
    )
    for field, count in [("design_step", 30), ("reconstructed_step", 420)]:
        paths = {r[field] for r in tasks if r[field]}
        assert len(paths) == count and paths <= files
    photos = {r[k] for r in tasks for k in ["V01", "V02", "V03"]}
    assert len(photos) == 180 and photos <= files
    for r in tasks:
        assert bool(r["reconstructed_step"]) == bool(int(r["success"]))
    print("Verified 480 tasks, 30 designs and 420 reconstructions.")
    if args.photos:
        print("Verified 180 photographs.")
    if args.results:
        for name in ["main", "supplementary", "sensitivity"]:
            for file in (root / "results" / name).glob("*.csv"):
                # Run times and log annotations cannot be derived from geometry.
                if file.name not in ["runs.csv", "timing_and_behavior.csv"]:
                    compare(file, root / "recomputed" / name / file.name)
        print("Recomputed tables match the archived results.")


if __name__ == "__main__":
    main()
