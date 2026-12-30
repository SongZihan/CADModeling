# CAD modeling from multi-view photographs of mechanical parts

Each of the 30 PETG parts has two sets of three photographs, one with a steel square and one without. We measured the reconstructed STEP models against the original designs in millimetres. Alignment uses rotation and translation only.

![One photograph of P10, its design and the reconstruction from Qwen3.8-27B](figures/P10.png)

For P10, the reconstructed base has the correct length, but the part is 5 mm too short along the vertical axis. Its mean relative error across three dimensions is 8.96%. The two solids overlap with a 3D IoU of 0.592. [Design STEP](data/design/P10.step) · [Reconstruction](data/reconstructions/experiment_a/Qwen3.8-27B/P10/with_ruler.step)

## Dataset

The [task index](data/task_index.csv) links each task to three views, a design and, when available, a reconstructed STEP file. The repository includes 30 designs and 420 reconstructions. The [180 photographs](https://github.com/SongZihan/CADModeling/releases/download/v1.1.0/photos.zip) are a separate download. [File layout and capture notes](docs/dataset.md)

## Experiments

* **A** — Four open-weight models wrote CadQuery programs. Each could make up to two repairs after an execution, export or validation error.
* **B** — Codex and Antigravity could measure the images, run code, inspect the output and revise it. Each used its own underlying model.
* **C** — We connected both agents to Muse-Glimmer-30B and reused the 60 direct Muse tasks from A as controls. These 120 additional runs are reported [separately](results/supplementary/summary.csv). Hardware and stopping rules differed between workflows.

[Original prompts and translations](experiments/prompts/) · [Model configurations](experiments/configurations/)

## Main results

The [P21 correction](docs/p21.md) changes the with-square IoU for one Inkling-2-Mini reconstruction from 0.417479 to 0.515135. The mean for those 30 tasks is now 0.428 (0.425 in v1.0.0). The STEP files and poses are unchanged.

Each cell gives **without ruler / with ruler** for the same 30 parts. MRE averages successful reconstructions. IoU averages all 30 tasks, with zero for a failed delivery.

| System | Valid STEP | MRE (%) | 3D IoU |
|---|---:|---:|---:|
| Qwen3.8-27B | 25 / 28 | 26.44 / 23.35 | 0.328 / 0.454 |
| DaisyRose-27B | 27 / 29 | 28.70 / 20.45 | 0.363 / 0.527 |
| Inkling-2-Mini | 24 / 25 | 47.32 / 21.79 | 0.262 / 0.428 |
| Muse-Glimmer-30B | 28 / 30 | 38.36 / 33.11 | 0.371 / 0.409 |
| Codex | 30 / 30 | 22.92 / 1.59 | 0.548 / 0.938 |
| Antigravity | 30 / 30 | 13.26 / 0.96 | 0.752 / 0.958 |

Only Codex and Inkling-2-Mini showed significant paired improvements on both metrics after Holm correction. For Antigravity, the mean error fell sharply while the median paired change was zero. [Per-task measurements](results/main/metrics.csv) · [Paired tests](results/main/tests.csv)

## Absolute errors in the three overall dimensions

The [per-task table](results/absolute_errors/spans.csv) contains the design dimensions, registered dimensions and absolute errors for the 360 tasks in experiments A and B. The [summary](results/absolute_errors/summary.csv) gives the counts for Table 6. With the square, all three errors were at most 1 mm for 22 of 30 Codex reconstructions and 30 of 30 Antigravity reconstructions.

See [how to reproduce the absolute errors](docs/absolute_errors.md) for the measurement procedure, thresholds and treatment of failed tasks.

## Reproduce the measurements

The scripts score the archived STEP models. They do not call the models or rerun the agents. Task-level timing and behavior records are inputs, as described in the [evaluation notes](docs/evaluation.md).

Use Python 3.12 in a fresh virtual environment. Run these commands from the repository root. The geometry calculations use the bundled STEP files and run on CPU.

```sh
python -m pip install -r requirements.txt
python evaluation/verify.py
python evaluation/check_p21.py
python evaluation/screen_spans.py
python evaluation/recompute.py
python evaluation/statistics_analysis.py
python evaluation/sensitivity.py
python evaluation/verify.py --results
```

New tables go to `recomputed/`. The [evaluation notes](docs/evaluation.md) describe the saved transforms, the PETG shrinkage scenario and the two unresolved Boolean intersections in the sensitivity check.

## Photographs

Download [photos.zip](https://github.com/SongZihan/CADModeling/releases/download/v1.1.0/photos.zip) and place it in the repository root. Extract it once and verify the individual files.

```sh
python -m zipfile -e photos.zip .
python evaluation/verify.py --photos
```

The [v1.1.0 release](https://github.com/SongZihan/CADModeling/releases/tag/v1.1.0) includes [the checksum for photos.zip](https://github.com/SongZihan/CADModeling/releases/download/v1.1.0/photos.zip.sha256). The public photographs retain the original decoded pixels and orientation. Location and device metadata have been removed.
