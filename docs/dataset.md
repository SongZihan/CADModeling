# Dataset

P01 through P30 are white PETG prints of mechanical parts. Their design spans range from 8 to 74 mm. V01, V02 and V03 index the three views. The nominal azimuths are 0°, 90° and 180°. For P26 the pulley lies on its side in V02 in both sets, exposing the groove in profile. The steel square has 1 mm graduations.

The two conditions describe the capture setup. In the without-ruler set, a finger appears in P12 V02 and part of a background ruler appears in P23. The Antigravity logs mention both as incidental scale cues.

The archive contains 109 images at 3072 × 4096 pixels and 71 at 1080 × 1440. The two conditions differ in resolution for P10 V01–V02 and P21 V01–V03. The photographs are separate captures.

## Finding a task

Use the combination of experiment, system, part and condition. Task numbers restart in the second batch. The first batch covers P01–P10 and the second covers P11–P30.

| Path | Contents |
|---|---|
| `data/task_index.csv` | 240 direct generations, 120 agent runs and 120 additional Muse agent runs |
| `data/photos/P10/with_ruler/` | Three JPEG files after extracting the release archive |
| `data/design/P10.step` | Design shared by both conditions and all systems |
| `data/reconstructions/experiment_a/Qwen3.8-27B/P10/with_ruler.step` | Reconstruction shown on the home page |
| `data/registration.csv` | Design-reference transforms for the 336 successful main tasks |

An empty reconstruction path indicates a failed delivery. Failure messages summarize the archived diagnostics. In experiment C, the system column names the agent and both agents use Muse. In the supplementary metrics, Muse-Glimmer-30B identifies the direct control from experiment A.

## Repair messages

[A_repair.txt](../experiments/prompts/A_repair.txt) preserves the archived template. It gives a 3,000-character limit for both diagnostics. Appendix A.2 of the paper reports a 4,000-character limit for execution errors and 3,000 for STEP validation. The task index records outcomes, not the individual repair messages.

## Provenance

The original prompts were in Chinese. The two conditions used the same prompt within each workflow. English translations are for readers. The configuration files retain model and inference settings by batch. The evaluation scripts operate on archived outputs. The archive provides STEP outputs and task summaries. It does not include the per-task modeling scripts, full session logs or model weights.

The photo archive omits EXIF fields other than orientation. STEP headers use generic author information. File checksums refer to these public copies. All distances are in millimetres.
