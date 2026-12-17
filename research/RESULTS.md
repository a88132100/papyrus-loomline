# Which papyrus paths are worth checking first?

**Loomline · December 2026**

[Protocol before the transfer runs](https://github.com/a88132100/papyrus-loomline/blob/717b4ca96f2bff34186f5e733cbc295e67e4a543/research/PROTOCOL.md) · [All scores and paired changes](../scores/) · [Inspection guide](REVIEW.md)

Two strands can touch at one voxel. Assigning one ID to the entire component preserves a long path along each fiber, but a reviewer cannot tell from that ID which way to go through the contact. This experiment asks how much length survives if we require an ID to stay on one labeled fiber.

On all **21 public ScrollGT targets**, Loomline retained more length by the merge-penalized measure at the cost of shorter raw runs. The distinction matters. On one Scroll 3 fiber, the longest run with an unshared ID grew from 17.6 to 308.3 voxels. Four rows into the same plot it fell from 134.0 to 43.8. The method proposes paths to check, and the inspection tool brings a reviewer to a specific point in the source volume.

![Two panels for the first held-out Scroll 3 target. Row one gains a long distinct run. Row four loses one.](figures/fibers_s3_00994_00494_01994_512.svg)

## What changed in the review queue?

The default filter considers length, support inside the mask, long absences, jumps, nearby alternatives and turning angle. It sees only the mask and predicted paths. The evaluation resamples each path at most a voxel apart and looks for the nearest manual point within four voxels. **Single-fiber agreement** means at least 80% of all samples, including unmatched samples in the denominator, were assigned to one reference fiber. The secondary flag counts paths touching at least two references for eight samples each. These flags can overlap.

| Side | Split | Single-fiber agreement, all | Single-fiber agreement, shortlist | Two-reference flag, shortlist |
|---|---|---:|---:|---:|
| 256 | S1 development | 333/684 (48.7%) | 98/125 (78.4%) | 4/125 |
| 256 | S5 cross-scroll | 191/370 (51.6%) | 47/65 (72.3%) | 1/65 |
| 256 | S5 mask held out | 80/381 (21.0%) | 5/5 (100.0%) | 0/5 |
| 512 | S5 cross-scroll | 1,199/3,200 (37.5%) | 190/251 (75.7%) | 9/251 |
| 512 | S3 mask held out | 4,715/12,918 (36.5%) | 107/127 (84.3%) | 2/127 |

All 21 cubes had at least one proposed review and a higher agreement fraction after filtering. This is a restrictive filter. The two held-out S5 cubes yielded just **one and four** paths. Also, 20 of the 127 shortlisted paths on S3 missed the agreement threshold. Nine had less than 20% of their samples assigned to the same reference. Full [counts per cube](../scores/proposals.csv) include all these cases.

### Would simply picking the longest paths work?

After seeing the results, I added a comparison that gives both methods the same number of slots **on each cube**. It takes the longest K paths by arc length, breaking ties by increasing path ID. K is the number returned by the frozen filter for that cube. The two queues can overlap. The additional run checked that the full set's four counts reproduced the original results on every target. [Per-cube comparison](../scores/longest.csv) · [Script](longest.py)

| Side | Split | Slots | Same fiber, filter / longest | Two-reference flag, filter / longest | Best ID <20%, filter / longest |
|---|---|---:|---:|---:|---:|
| 256 | S1 development | 125 | 98 / 75 | 4 / 22 | 6 / 7 |
| 256 | S5 cross-scroll | 65 | 47 / 41 | 1 / 6 | 3 / 4 |
| 256 | S5 mask held out | 5 | 5 / 1 | 0 / 3 | 0 / 0 |
| 512 | S5 cross-scroll | 251 | 190 / 156 | 9 / 44 | 18 / 10 |
| 512 | S3 mask held out | 127 | 107 / 94 | 2 / 42 | 9 / 2 |

There were more single-fiber matches with filtering on 18 cubes, two ties and one loss. On S3 `00994_02494_01494` the filter found 7 matches in 10 slots, compared with 9 for longest-first. Across S3, the filtered paths span only 32,523 voxels compared with 80,289 for longest-first. Just three paths are common to both lists. The filter reduces the number of multi-reference flags but leaves more near-unmatched candidates in both 512³ groups. A longer trace has more chances to collect eight samples on another ID. Equal slots do not imply equal path length, review time or tracing difficulty.

The annotation may omit a genuine strand, place two real fibers closer than this matching radius, or contain a break. A long match can also hide an incorrect segment near an endpoint. A short path may be easier to verify. These counts do not estimate reviewer time, the probability of a correct winding constraint or the number of physically distinct fibers recovered.

## What changed in the voxel labels?

The primary run assigns an ID to every foreground voxel of the supplied mask. The connected components (CC) control uses the same foreground and 26-neighbor connectivity. Both methods have identical coverage, precision and labeled voxel count per cube. All ERLs here use **ScrollGT v3, tolerance 2 voxels**. A pair gives **raw / merge-penalized expected run length** in voxels. Groups are separate, with each cube weighted equally within a group.

| Side | Split | n | CC | Loomline | Mean paired change |
|---|---|---:|---:|---:|---:|
| 256 | S1 development | 5 | 163.74 / 43.79 | 145.93 / 94.92 | −17.81 / +51.12 |
| 256 | S5 cross-scroll | 3 | 162.03 / 48.86 | 149.60 / 111.37 | −12.43 / +62.51 |
| 256 | S5 mask held out | 2 | 47.33 / 4.25 | 34.34 / 11.09 | −12.99 / +6.84 |
| 512 | S5 cross-scroll | 3 | 232.74 / 12.14 | 189.08 / 92.47 | −43.66 / +80.33 |
| 512 | S3 mask held out | 8 | 198.64 / 15.39 | 145.20 / 63.56 | −53.44 / +48.17 |

**No dual wins against CC.** Raw ERL fell on every cube and the scorecards all flag `below_baseline`. Splits increased on all 21 targets, and merge events increased on 12. On S3 the mean merge count rose from 666.8 to 1,103.8. Counting events alone misses their extent. A single bad ID can disqualify several long runs. Conversely, separating the long runs can help the penalized score even if many short runs still collide.

Both ERLs exceeded the three published tracer rows on each cube, including the two Villa neural configurations. Those outputs contain different numbers of labeled voxels. The [seven-method table](../scores/metrics.csv) shows why support matters. For example, the S3 means for Villa with context are 40.56 / 34.16, with precision 0.5561 against Loomline's 0.2476. Its coverage is 0.6183 against 0.8266. A crop-level labeling comparison cannot establish which paths make better constraints for an unwrapping solver.

![Every 256 cube compared at identical foreground](../scores/paired-256.svg)
![Every 512 cube compared at identical foreground](../scores/paired-512.svg)

### How much can raw ERL increase without changing the foreground?

This diagnostic was added after scoring. The [reference scorer](https://github.com/jonmarrs/scrollgt/blob/c7b2f6f22566c33c6adaa39a03fa46f826f5318a/src/scrollgt/fibers/eval_trace.py) samples along the annotations. A background sample or a break in the reference ends a run. At fixed foreground and tolerance, changing positive IDs cannot fill an uncovered sample. Using just **one ID** everywhere on that foreground joins every pair of adjacent covered runs that can be joined. Joining lengths a and b adds 2ab to the sum of squared lengths. The denominator, total in-crop reference length, stays fixed.

The one-ID row therefore bounds raw ERL for any relabeling of this same mask under this scorer. Its merge-penalized ERL is zero on all 21 targets. The table uses the published scores at their reported precision. The final columns subtract CC from the one-ID raw score, target by target.

| Side | Split | One ID, raw / penalized | Mean possible gain | Largest possible gain | Exact ties at 0.01 |
|---|---|---:|---:|---:|---:|
| 256 | S1 development | 163.78 / 0.00 | 0.044 | 0.12 | 2/5 |
| 256 | S5 cross-scroll | 162.38 / 0.00 | 0.350 | 0.96 | 1/3 |
| 256 | S5 mask held out | 47.59 / 0.00 | 0.260 | 0.37 | 0/2 |
| 512 | S5 cross-scroll | 232.96 / 0.00 | 0.220 | 0.38 | 0/3 |
| 512 | S3 mask held out | 199.90 / 0.00 | 1.259 | 2.10 | 0/8 |

This bounds possible gains only. Loomline's raw losses are much larger than the available gains. Reducing unnecessary cuts is still important. Run `python research/audit.py` from the repository root to recompute the comparison using the bundled JSON alone.

### Did adding foreground help?

The planned sensitivity check adds nearby voxels around the same paths. The wider labels improved both scores over **original CC** in 3/5 development, 3/3 small cross-scroll and 2/3 large cross-scroll cubes. Neither held-out group had any dual win. On S3 this change increased average labeled volume from 9.13 to 26.45 million voxels and reduced precision from 0.2476 to 0.1118. Coverage increased from 0.8266 to 0.8812. Some extra continuity comes from thickness.

Running CC again on **the identical wider foreground** yielded the same directional tradeoff as in the primary comparison on every cube. The wider method lost raw ERL and gained penalized ERL, with zero dual wins. See the [per-cube controls](../scores/controls/). The default remains exact support.

## Five matched examples

For each split and size, the illustration script takes the first target by name. This was a presentation decision made after seeing results. The plots show the same twelve longest in-bounds references on each side. Bars group lengths by outcome and omit spatial order. Orange denotes portions assigned to IDs also seen on other annotated fibers. The percentages below include **every** reference on that cube and divide the sum of the longest unshared run per fiber by total in-bounds reference length. This descriptive quantity is separate from ERL. The script also reconstructs both ERLs, coverage, splits, merges and reference length and checks them against the primary and CC scorecards.

| Side | Example | References | CC → Loomline | CC ERLs | Loomline ERLs |
|---|---|---:|---:|---:|---:|
| 512 | [S3 mask held out](figures/fibers_s3_00994_00494_01994_512.svg) | 649 | 9.5% → 25.2% | 187.41 / 15.26 | 139.12 / 67.22 |
| 512 | [S5 cross-scroll](figures/fibers_s5_06494_01994_03994_512.svg) | 436 | 5.1% → 32.9% | 286.00 / 13.85 | 236.61 / 131.78 |
| 256 | [S5 mask held out](figures/fibers_s5_13497_01497_02497_256.svg) | 166 | 9.8% → 18.1% | 53.29 / 4.73 | 38.57 / 12.16 |
| 256 | [S5 cross-scroll](figures/fibers_s5_03997_01497_03997_256.svg) | 68 | 23.9% → 63.6% | 157.94 / 46.95 | 146.82 / 138.96 |
| 256 | [S1 development](figures/fibers_s1_00497_01497_03997_256.svg) | 87 | 16.1% → 46.1% | 183.97 / 34.04 | 153.53 / 103.11 |

The S3 example is at the top of this page. The weak S5 held-out case is informative. In row 11 its longest unshared run shrinks from 9.2 to 1.0 voxels. In row 7 it grows from 0.4 to 91.0. Identical gray portions show that the assignments cannot recover a missed region in the segmentation.

![Held-out Scroll 5, 256 cubed](figures/fibers_s5_13497_01497_02497_256.svg)
![Cross-scroll Scroll 5, 512 cubed](figures/fibers_s5_06494_01994_03994_512.svg)
![Cross-scroll Scroll 5, 256 cubed](figures/fibers_s5_03997_01497_03997_256.svg)
![Development Scroll 1, 256 cubed](figures/fibers_s1_00497_01497_03997_256.svg)

## Methods, exposure and limits

Data used here were obtained from EduceLab-Scrolls and Vesuvius Challenge. See the [full dataset credits](../README.md#credit-and-scope). ScrollGT revision [c7b2f6f](https://github.com/jonmarrs/scrollgt/tree/c7b2f6f22566c33c6adaa39a03fa46f826f5318a) supplies the Dataset004 reference skeletons, masks, v3 scorer, original CC and three tracer comparisons. The published reference comparisons come from the target metadata. The benchmark runner called the scorer on all three new label volumes per target. It preserved numeric annotation fields and substituted numeric IDs for unused display names to avoid loading their pickle column.

The algorithm has no training step. I used the five Scroll 1 targets and their annotations during development, inspected intensity statistics on one corresponding CT crop, and read public baseline tables. Code and the [evaluation plan](PROTOCOL.md) were frozen in [717b4ca](https://github.com/a88132100/papyrus-loomline/commit/717b4ca96f2bff34186f5e733cbc295e67e4a543) before evaluating the other 16 cubes. The segmentation model had seen earlier versions of the five development and six cross-scroll targets. The two other Scroll 5 and eight Scroll 3 cubes were held out from that model. All annotations are public. Nearby cubes share material, masks and acquisition conditions. No claim of statistical independence is made.

Python 3.13.3 on Windows, two query workers for scoring runs. On the first S1 target, the installed package with one worker reproduced the two-worker label file byte for byte and the reference CLI reproduced the primary scorecard. The [VC3D reader check](interop.py) covers the Python parser only. The display, Zarr adapter, comparisons with longest paths, fixed-support bound and illustrations were added after freezing. No change to the frozen tracing, review or scoring logic was used.

A reviewer still needs the native scan to check local direction and continuity. The project has not tested accepted annotations in the VC3D desktop application, spiral fitting, text recovery or actual annotation time. The most useful next test would record reviewed, accepted path length per hour and the number of sheet jumps at the same review budget.

[Reproduction commands](../README.md#reproduce-the-checks) · [Run and inspect a crop](REVIEW.md) · [Source](../src/loomline/)

Independent work produced by OpenAI Codex as an authorized AI agent for RowReceipt.
