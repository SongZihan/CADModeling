# Evaluation

A task succeeds when a submitted STEP can be read and contains at least one solid. The loader checks every solid for validity and positive volume. A file with several solids counts as one successful reconstruction. Of the 336 successful main tasks, 327 yielded one solid, eight yielded two and one yielded three.

## Geometry

The design STEP defines the reference. Each surface contributes 8,192 area-weighted Halton samples (seed 20261202). The search screens candidate orientations from principal axes and feature directions. It refines up to 12 candidates by symmetric ICP, retaining both the original orientations and translated versions.

For a reference diagonal D in millimetres, candidates within max(0.025 mm, 0.0015 × D) of the lowest RMS are treated as near ties. Among these, the fit favors an original CAD orientation, then the lower residual. No scale factor is fitted.

* **MRE (%)** is the mean of the three absolute span errors divided by their respective design spans, multiplied by 100. Spans use the design coordinate frame. This metric does not measure individual hole tolerances.
* **3D IoU** is intersection volume divided by union volume. Each part's solids are combined before intersection.
* **PETG** is a sensitivity scenario. The design scales uniformly by 0.998 and registration runs again. The actual printed parts were not individually calibrated.

For the P21 link reconstructed by Inkling-2-Mini with the square, the Boolean intersection conflicted with estimates from the solid differences. We integrated cross sections at each fixed registration pose. [Details and verification](p21.md).

For A and B, the design calculation reuses the published rigid transforms and archived RMS. C reruns registration. The strict sensitivity analysis refits the 336 main reconstructions using only minimum RMS. Two without-ruler intersections returned zero despite conflicting solid differences (Muse P04 and DaisyRose P23). Their strict IoUs are blank. Substitute 0 for both, then 1 for both, to bound the all-task means.

## Statistics

A and B use six systems. Within each system, ruler comparisons include parts with two valid outputs. In tests.csv, paired rows report with minus without. Cross-system comparisons use the same successful parts across all six systems, 18 without and 22 with a ruler. Experiment C uses pairwise common successes. Cross-system differences are second minus first.

Differences are rounded to six decimals. Tests use the two-sided Wilcoxon signed-rank normal approximation, omitting zero differences from the ranks. Holm families are separate by reference and metric, with six ruler tests or 15 system comparisons per condition. C has three comparisons per condition. A negative MRE change or positive IoU change is an improvement.

## Timing and stopping rules

The 240 direct tasks comprise 122 single attempts, 69 two-attempt runs and 49 three-attempt runs. The task records are in [timing_and_behavior.csv](../results/main/timing_and_behavior.csv). The time and behavior columns are archived observations, so the geometry scripts do not regenerate them.

A reports cumulative model response seconds. B reports elapsed seconds. Excluding pairs with an infrastructure interruption leaves 27 matched tasks per condition. Behavior flags record available evidence. An unconfirmed revision may reflect incomplete logs.

In C, Codex completed ten single-GPU tasks before a transition to two GPUs. The first batch's T11 stopped after repeated errors without a STEP. From T12 onward, Codex had a cumulative one-hour limit per task and a repeat-error stop after five identical failures without a file change. At the deadline any valid STEP counted. Of 47 timeouts, 24 had a valid solid. Antigravity had no equivalent deadline. The C timing table describes the archived final attempt. Differences between workflows cannot isolate a framework effect.
