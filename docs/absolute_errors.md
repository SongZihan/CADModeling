# Absolute dimensional errors

The [task records](../results/absolute_errors/spans.csv) and [summary](../results/absolute_errors/summary.csv) report the post hoc analysis in Section 4.4 and Table 6. They cover the 360 main tasks in experiments A and B. Experiment C is excluded.

## Reproduce the tables

From the repository root, use Python 3.12 and the archived STEP files. The photographs are optional for this analysis.

~~~sh
python -m pip install -r requirements.txt
python evaluation/verify.py
python evaluation/check_p21.py
python evaluation/screen_spans.py
~~~

The last command rebuilds both CSV files in `recomputed/absolute_errors/` and compares them with the archived rows. The script also checks each valid reconstruction against the recorded MRE within 0.00001 percentage points. Use `--out PATH` to choose another output directory.

## Read the columns

Join [the task index](../data/task_index.csv) to the per-task table by `system`, `part` and `condition`. The two conditions are `without_ruler` and `with_ruler`. All lengths are in millimeters. The reference is the original design at nominal scale.

* The design coordinate system defines x, y and z. The script applies the [archived rigid pose](../data/registration.csv) to each reconstructed solid without rescaling or refitting it.
* For each axis, the absolute error is the absolute difference between the design and reconstructed bounding-box spans. The mean relative error (`mre_percent`) averages the three absolute errors divided by their respective design spans and multiplies the result by 100.
* The maximum absolute error is rounded once to six decimal places. Each `within_*` flag is 1 only when all three dimensions of a valid solid meet the corresponding inclusive limit of 0.5, 1 or 2 mm.
* Failed tasks have zero success and threshold flags. Reconstructed dimensions and errors are blank. Counts use all 30 tasks per group, while medians use valid reconstructions only.

These limits describe overall dimensions. They do not establish tolerances for hole locations, mating features or assembly fit. The [P21 correction](p21.md) changed the overlap calculation only. All registered spans are unchanged.
