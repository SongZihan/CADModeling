"""Summarize each reference separately and adjust within each comparison family."""

from collections import defaultdict
from itertools import combinations
from pathlib import Path
import csv
import numpy as np
from scipy.stats import rankdata, wilcoxon

ROOT = Path(__file__).resolve().parents[1]
CONDITIONS = ["without_ruler", "with_ruler"]


def write(path, rows):
    with path.open("w", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def test(values, metric):
    # Decide ties at the precision used for the archived paired differences.
    v = np.round(values, 6)
    nz = v[v != 0]
    ranks = rankdata(abs(nz))
    p = wilcoxon(v, alternative="two-sided", method="approx").pvalue if len(nz) else 1.0
    effect = sum(ranks * np.sign(nz)) / sum(ranks) if len(nz) else 0.0
    return dict(
        n=len(v),
        median=np.median(v),
        q1=np.quantile(v, 0.25),
        q3=np.quantile(v, 0.75),
        improved=sum(v < 0 if metric == "mre_pct" else v > 0),
        ties=sum(v == 0),
        rank_biserial=effect,
        p=p,
    )


def adjust(family):
    previous = 0
    for i, row in enumerate(sorted(family, key=lambda x: x["p"])):
        previous = max(previous, min(1.0, row["p"] * (len(family) - i)))
        row["holm_p"] = previous


def analyze(group, source, destination):
    main = group == "main"
    with (source / group / "metrics.csv").open(encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    models = list(dict.fromkeys(r["system"] for r in rows))
    sets = defaultdict(dict)
    for r in rows:
        if int(r["success"]):
            sets[r["reference"], r["system"], r["condition"]][r["part"]] = {
                k: float(r[k]) for k in ["mre_pct", "iou", "rms_mm"]
            }
    summary = []
    tests = []
    details = []
    for ref in ["design", "petg"]:
        for c in CONDITIONS:
            valid = {s: sets[ref, s, c] for s in models}
            shared = set.intersection(*(set(v) for v in valid.values()))
            for model, v in valid.items():
                # MRE needs a valid shape. Failed tasks contribute zero to IoU,
                # so its denominator stays at 30 even when some outputs are missing.
                summary.append(
                    dict(
                        reference=ref,
                        condition=c,
                        system=model,
                        success=len(v),
                        tasks=30,
                        mean_mre_pct=np.mean([r["mre_pct"] for r in v.values()]),
                        all_task_iou=sum(r["iou"] for r in v.values()) / 30,
                    )
                )
            for metric in ["mre_pct", "iou"]:
                family = []
                for a, b in combinations(models, 2):
                    # Use the same part set for all 15 main contrasts in a condition.
                    # Appendix C uses the successes shared by each pair of workflows.
                    parts = shared if main else valid[a].keys() & valid[b].keys()
                    delta = [
                        valid[b][p][metric] - valid[a][p][metric] for p in sorted(parts)
                    ]
                    family.append(
                        dict(
                            reference=ref,
                            condition=c,
                            metric=metric,
                            first=a,
                            second=b,
                            **test(delta, metric),
                        )
                    )
                    for p, d in zip(sorted(parts), delta):
                        details.append(
                            dict(
                                reference=ref,
                                condition=c,
                                metric=metric,
                                first=a,
                                second=b,
                                part=p,
                                difference=round(d, 6),
                            )
                        )
                adjust(family)
                tests.extend(family)
        if main:
            for metric in ["mre_pct", "iou"]:
                family = []
                for s in models:
                    a, b = [sets[ref, s, c] for c in CONDITIONS]
                    delta = [
                        b[p][metric] - a[p][metric] for p in sorted(a.keys() & b.keys())
                    ]
                    family.append(
                        dict(
                            reference=ref,
                            condition="paired",
                            metric=metric,
                            first=s,
                            second=s,
                            **test(delta, metric),
                        )
                    )
                adjust(family)
                tests.extend(family)
    dest = destination / group
    dest.mkdir(parents=True, exist_ok=True)
    write(dest / "summary.csv", summary)
    write(dest / "tests.csv", tests)
    write(dest / "paired_differences.csv", details)


if __name__ == "__main__":
    for group in ["main", "supplementary"]:
        analyze(group, ROOT / "recomputed", ROOT / "recomputed")
