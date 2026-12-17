# All results

These are unweighted means of the displayed v3 scores within one split and cube size. The scorer uses a tolerance of 2 voxels. ERL divides the sum of squared run lengths by the ground-truth length. The penalized version removes runs assigned to merging IDs from the numerator. Higher scores are better. CC denotes 26-connected components.

[All seven methods](metrics.csv) · [Paired changes](paired.csv) · [Proposals](proposals.csv) · [Input revision](https://github.com/jonmarrs/scrollgt/tree/c7b2f6f22566c33c6adaa39a03fa46f826f5318a) · [Protocol](../research/PROTOCOL.md)

Every linked target opens its primary scorecard. The controls link contains two further scorecards, the mask hash and the proposal check. The three reference tracers and original CC numbers come from the pinned target metadata. They were not rerun here. The reference tracers use different voxel support. Only compare methods within a size and split.

## 256³ cubes

![Paired raw and merge-penalized expected run lengths on 256³ cubes](paired-256.svg)

### Development · Scroll 1

The mean change in raw and penalized ERL is **-17.81 / +51.12** voxels. The medians are -17.27 / +51.08. Wins on raw, penalized and both are 0/5, 5/5 and 0/5.

| Method | ERL | Penalized | Coverage | Precision | Splits | Merges | Labeled voxels |
|---|---:|---:|---:|---:|---:|---:|---:|
| Connected components | 163.74 | 43.79 | 0.8354 | 0.2698 | 198.8 | 73.0 | 897,325 |
| Loomline | 145.93 | 94.92 | 0.8354 | 0.2698 | 326.6 | 59.2 | 897,325 |
| Wider Loomline | 164.30 | 92.56 | 0.8854 | 0.1231 | 289.6 | 77.2 | 2,545,182 |
| Wider components | 195.36 | 5.46 | 0.8854 | 0.1231 | 120.2 | 107.6 | 2,545,182 |
| ScrollGT tracer | 27.72 | 22.39 | 0.6037 | 0.3017 | 1383.0 | 39.6 | 180,404 |
| Villa neural | 9.15 | 7.82 | 0.2454 | 0.4600 | 677.4 | 11.6 | 17,541 |
| Villa neural + context | 16.40 | 14.23 | 0.4547 | 0.4415 | 1312.6 | 22.4 | 34,357 |

Each pair below gives raw / penalized ERL. Changes are against original CC.

| Primary card | CC | Loomline | Change | Wider Loomline | Wider CC |
|---|---:|---:|---:|---:|---:|
| [s1_00497_01497_03997](exact/fibers_s1_00497_01497_03997_256.json) | 183.97 / 34.04 | 153.53 / 103.11 | -30.44 / +69.07 | [168.38 / 104.51](controls/fibers_s1_00497_01497_03997_256.json) | 221.30 / 1.37 |
| [s1_00497_02497_02997](exact/fibers_s1_00497_02497_02997_256.json) | 160.98 / 37.19 | 143.71 / 79.44 | -17.27 / +42.25 | [165.97 / 77.68](controls/fibers_s1_00497_02497_02997_256.json) | 191.07 / 10.84 |
| [s1_00997_02497_02997](exact/fibers_s1_00997_02497_02997_256.json) | 169.31 / 50.02 | 156.54 / 101.10 | -12.77 / +51.08 | [173.99 / 100.22](controls/fibers_s1_00997_02497_02997_256.json) | 195.09 / 8.96 |
| [s1_08997_02997_02497](exact/fibers_s1_08997_02997_02497_256.json) | 132.73 / 47.92 | 122.22 / 69.13 | -10.51 / +21.21 | [143.61 / 63.16](controls/fibers_s1_08997_02997_02497_256.json) | 165.30 / 1.61 |
| [s1_10997_02997_02997](exact/fibers_s1_10997_02997_02997_256.json) | 171.71 / 49.80 | 153.65 / 121.80 | -18.06 / +72.00 | [169.53 / 117.25](controls/fibers_s1_10997_02997_02997_256.json) | 204.05 / 4.53 |

Counts pool proposals within this group. The shortlist is a subset of all paths. Flags may overlap. The paths share input masks and cannot be treated as independent trials.

| Queue | Same fiber ≥80% | Multiple IDs with ≥8 samples | Best ID <20% |
|---|---:|---:|---:|
| All | 333/684 (48.7%) | 58/684 (8.5%) | 147/684 (21.5%) |
| Shortlist | 98/125 (78.4%) | 4/125 (3.2%) | 6/125 (4.8%) |

### Cross-scroll · Scroll 5

The mean change in raw and penalized ERL is **-12.43 / +62.51** voxels. The medians are -11.12 / +64.32. Wins on raw, penalized and both are 0/3, 3/3 and 0/3.

| Method | ERL | Penalized | Coverage | Precision | Splits | Merges | Labeled voxels |
|---|---:|---:|---:|---:|---:|---:|---:|
| Connected components | 162.03 | 48.86 | 0.8657 | 0.2737 | 169.0 | 70.0 | 725,914 |
| Loomline | 149.60 | 111.37 | 0.8657 | 0.2737 | 254.7 | 51.3 | 725,914 |
| Wider Loomline | 175.08 | 119.03 | 0.9187 | 0.1251 | 226.3 | 69.7 | 2,171,519 |
| Wider components | 197.45 | 6.28 | 0.9187 | 0.1251 | 104.0 | 96.7 | 2,171,519 |
| ScrollGT tracer | 28.10 | 23.39 | 0.6307 | 0.3255 | 1026.3 | 35.7 | 146,348 |
| Villa neural | 6.83 | 6.43 | 0.2101 | 0.4504 | 538.3 | 7.7 | 12,935 |
| Villa neural + context | 14.42 | 13.63 | 0.4467 | 0.4361 | 1124.3 | 13.7 | 28,516 |

Each pair below gives raw / penalized ERL. Changes are against original CC.

| Primary card | CC | Loomline | Change | Wider Loomline | Wider CC |
|---|---:|---:|---:|---:|---:|
| [s5_03997_01497_03997](exact/fibers_s5_03997_01497_03997_256.json) | 157.94 / 46.95 | 146.82 / 138.96 | -11.12 / +92.01 | [174.28 / 154.41](controls/fibers_s5_03997_01497_03997_256.json) | 194.39 / 7.62 |
| [s5_07997_02997_05497](exact/fibers_s5_07997_02997_05497_256.json) | 187.17 / 79.76 | 179.71 / 144.08 | -7.46 / +64.32 | [206.74 / 158.20](controls/fibers_s5_07997_02997_05497_256.json) | 217.38 / 9.13 |
| [s5_14997_01497_01497](exact/fibers_s5_14997_01497_01497_256.json) | 140.99 / 19.88 | 122.28 / 51.07 | -18.71 / +31.19 | [144.23 / 44.47](controls/fibers_s5_14997_01497_01497_256.json) | 180.57 / 2.09 |

Counts pool proposals within this group. The shortlist is a subset of all paths. Flags may overlap. The paths share input masks and cannot be treated as independent trials.

| Queue | Same fiber ≥80% | Multiple IDs with ≥8 samples | Best ID <20% |
|---|---:|---:|---:|
| All | 191/370 (51.6%) | 29/370 (7.8%) | 70/370 (18.9%) |
| Shortlist | 47/65 (72.3%) | 1/65 (1.5%) | 3/65 (4.6%) |

### Mask held out · Scroll 5

The mean change in raw and penalized ERL is **-12.99 / +6.84** voxels. The medians are -12.99 / +6.84. Wins on raw, penalized and both are 0/2, 2/2 and 0/2.

| Method | ERL | Penalized | Coverage | Precision | Splits | Merges | Labeled voxels |
|---|---:|---:|---:|---:|---:|---:|---:|
| Connected components | 47.33 | 4.25 | 0.5859 | 0.1597 | 621.0 | 203.5 | 1,130,626 |
| Loomline | 34.34 | 11.09 | 0.5859 | 0.1597 | 959.5 | 251.0 | 1,130,626 |
| Wider Loomline | 40.66 | 8.94 | 0.6480 | 0.0942 | 1041.5 | 333.0 | 2,548,964 |
| Wider components | 63.38 | 1.52 | 0.6480 | 0.0942 | 565.0 | 204.5 | 2,548,964 |
| ScrollGT tracer | 8.89 | 7.44 | 0.3166 | 0.2029 | 925.0 | 66.0 | 168,973 |
| Villa neural | 4.97 | 4.25 | 0.1152 | 0.3733 | 317.0 | 10.5 | 12,554 |
| Villa neural + context | 14.45 | 10.64 | 0.3005 | 0.4317 | 721.0 | 27.0 | 29,255 |

Each pair below gives raw / penalized ERL. Changes are against original CC.

| Primary card | CC | Loomline | Change | Wider Loomline | Wider CC |
|---|---:|---:|---:|---:|---:|
| [s5_13497_01497_02497](exact/fibers_s5_13497_01497_02497_256.json) | 53.29 / 4.73 | 38.57 / 12.16 | -14.72 / +7.43 | [47.04 / 11.18](controls/fibers_s5_13497_01497_02497_256.json) | 73.65 / 1.86 |
| [s5_16997_03997_04497](exact/fibers_s5_16997_03997_04497_256.json) | 41.37 / 3.76 | 30.11 / 10.02 | -11.26 / +6.26 | [34.29 / 6.70](controls/fibers_s5_16997_03997_04497_256.json) | 53.10 / 1.17 |

Counts pool proposals within this group. The shortlist is a subset of all paths. Flags may overlap. The paths share input masks and cannot be treated as independent trials.

| Queue | Same fiber ≥80% | Multiple IDs with ≥8 samples | Best ID <20% |
|---|---:|---:|---:|
| All | 80/381 (21.0%) | 61/381 (16.0%) | 138/381 (36.2%) |
| Shortlist | 5/5 (100.0%) | 0/5 (0.0%) | 0/5 (0.0%) |

## 512³ cubes

![Paired raw and merge-penalized expected run lengths on 512³ cubes](paired-512.svg)

### Cross-scroll · Scroll 5

The mean change in raw and penalized ERL is **-43.66 / +80.33** voxels. The medians are -49.17 / +77.02. Wins on raw, penalized and both are 0/3, 3/3 and 0/3.

| Method | ERL | Penalized | Coverage | Precision | Splits | Merges | Labeled voxels |
|---|---:|---:|---:|---:|---:|---:|---:|
| Connected components | 232.74 | 12.14 | 0.8412 | 0.2571 | 2506.7 | 490.7 | 7,616,683 |
| Loomline | 189.08 | 92.47 | 0.8412 | 0.2571 | 3889.7 | 645.0 | 7,616,683 |
| Wider Loomline | 248.22 | 91.32 | 0.9110 | 0.1207 | 3315.7 | 855.3 | 23,645,127 |
| Wider components | 346.98 | 1.21 | 0.9110 | 0.1207 | 1312.7 | 514.7 | 23,645,127 |
| ScrollGT tracer | 28.07 | 22.64 | 0.6072 | 0.3005 | 11553.7 | 411.7 | 1,605,620 |
| Villa neural | 11.96 | 10.15 | 0.3520 | 0.4231 | 9367.0 | 145.7 | 242,847 |
| Villa neural + context | 15.99 | 13.50 | 0.4648 | 0.4134 | 12352.3 | 189.3 | 328,655 |

Each pair below gives raw / penalized ERL. Changes are against original CC.

| Primary card | CC | Loomline | Change | Wider Loomline | Wider CC |
|---|---:|---:|---:|---:|---:|
| [s5_06494_01994_03994](exact/fibers_s5_06494_01994_03994_512.json) | 286.00 / 13.85 | 236.61 / 131.78 | -49.39 / +117.93 | [290.60 / 122.80](controls/fibers_s5_06494_01994_03994_512.json) | 395.12 / 0.43 |
| [s5_06994_00994_04994](exact/fibers_s5_06994_00994_04994_512.json) | 199.38 / 8.57 | 150.21 / 54.61 | -49.17 / +46.04 | [196.10 / 49.97](controls/fibers_s5_06994_00994_04994_512.json) | 306.95 / 0.55 |
| [s5_07994_01994_05494](exact/fibers_s5_07994_01994_05494_512.json) | 212.83 / 14.00 | 180.41 / 91.02 | -32.42 / +77.02 | [257.96 / 101.19](controls/fibers_s5_07994_01994_05494_512.json) | 338.87 / 2.66 |

Counts pool proposals within this group. The shortlist is a subset of all paths. Flags may overlap. The paths share input masks and cannot be treated as independent trials.

| Queue | Same fiber ≥80% | Multiple IDs with ≥8 samples | Best ID <20% |
|---|---:|---:|---:|
| All | 1199/3200 (37.5%) | 372/3200 (11.6%) | 1024/3200 (32.0%) |
| Shortlist | 190/251 (75.7%) | 9/251 (3.6%) | 18/251 (7.2%) |

### Mask held out · Scroll 3

The mean change in raw and penalized ERL is **-53.44 / +48.17** voxels. The medians are -55.95 / +49.52. Wins on raw, penalized and both are 0/8, 8/8 and 0/8.

| Method | ERL | Penalized | Coverage | Precision | Splits | Merges | Labeled voxels |
|---|---:|---:|---:|---:|---:|---:|---:|
| Connected components | 198.64 | 15.39 | 0.8266 | 0.2476 | 2771.8 | 666.8 | 9,127,254 |
| Loomline | 145.20 | 63.56 | 0.8266 | 0.2476 | 5322.5 | 1103.8 | 9,127,254 |
| Wider Loomline | 164.69 | 53.06 | 0.8812 | 0.1118 | 5564.5 | 1468.1 | 26,454,045 |
| Wider components | 257.57 | 0.34 | 0.8812 | 0.1118 | 2097.9 | 659.2 | 26,454,045 |
| ScrollGT tracer | 27.20 | 21.66 | 0.5543 | 0.3048 | 11584.9 | 442.5 | 1,630,113 |
| Villa neural | 31.88 | 26.79 | 0.4845 | 0.5674 | 8515.4 | 177.9 | 279,561 |
| Villa neural + context | 40.56 | 34.16 | 0.6183 | 0.5561 | 10833.0 | 210.8 | 364,857 |

Each pair below gives raw / penalized ERL. Changes are against original CC.

| Primary card | CC | Loomline | Change | Wider Loomline | Wider CC |
|---|---:|---:|---:|---:|---:|
| [s3_00994_00494_01994](exact/fibers_s3_00994_00494_01994_512.json) | 187.41 / 15.26 | 139.12 / 67.22 | -48.29 / +51.96 | [156.03 / 56.02](controls/fibers_s3_00994_00494_01994_512.json) | 233.91 / 0.34 |
| [s3_00994_01994_00494](exact/fibers_s3_00994_01994_00494_512.json) | 200.48 / 23.81 | 152.57 / 58.61 | -47.91 / +34.80 | [178.02 / 44.63](controls/fibers_s3_00994_01994_00494_512.json) | 265.12 / 0.43 |
| [s3_00994_02494_01494](exact/fibers_s3_00994_02494_01494_512.json) | 175.80 / 6.24 | 113.14 / 33.98 | -62.66 / +27.74 | [127.79 / 27.97](controls/fibers_s3_00994_02494_01494_512.json) | 238.27 / 0.19 |
| [s3_01994_01494_00994](exact/fibers_s3_01994_01494_00994_512.json) | 195.64 / 15.48 | 135.00 / 71.35 | -60.64 / +55.87 | [150.89 / 59.93](controls/fibers_s3_01994_01494_00994_512.json) | 253.13 / 0.44 |
| [s3_01994_01994_01494](exact/fibers_s3_01994_01994_01494_512.json) | 192.39 / 12.99 | 132.05 / 74.29 | -60.34 / +61.30 | [146.28 / 65.92](controls/fibers_s3_01994_01994_01494_512.json) | 243.40 / 0.43 |
| [s3_02994_02494_01994](exact/fibers_s3_02994_02494_01994_512.json) | 266.75 / 14.83 | 215.20 / 108.12 | -51.55 / +93.29 | [241.81 / 95.03](controls/fibers_s3_02994_02494_01994_512.json) | 331.22 / 0.18 |
| [s3_03494_01494_00494](exact/fibers_s3_03494_01494_00494_512.json) | 158.40 / 25.93 | 126.08 / 39.25 | -32.32 / +13.32 | [148.78 / 27.59](controls/fibers_s3_03494_01494_00494_512.json) | 222.03 / 0.46 |
| [s3_04494_00994_01494](exact/fibers_s3_04494_00994_01494_512.json) | 212.27 / 8.58 | 148.44 / 55.65 | -63.83 / +47.07 | [167.96 / 47.36](controls/fibers_s3_04494_00994_01494_512.json) | 273.50 / 0.23 |

Counts pool proposals within this group. The shortlist is a subset of all paths. Flags may overlap. The paths share input masks and cannot be treated as independent trials.

| Queue | Same fiber ≥80% | Multiple IDs with ≥8 samples | Best ID <20% |
|---|---:|---:|---:|
| All | 4715/12918 (36.5%) | 1541/12918 (11.9%) | 4389/12918 (34.0%) |
| Shortlist | 107/127 (84.3%) | 2/127 (1.6%) | 9/127 (7.1%) |

## Reading the files

The paired CSV uses primary minus original CC. A negative split or merge change means fewer events. The foreground should have zero change in coverage, precision and voxel count. Wider CC and wider Loomline share an expanded support, so use the wider control to separate the role of the voxel footprint from identity assignment. The original CC result is repeated in the floors of every card, including the wider cards.

Proposal counts use the closest reference sample within four voxels. See the [protocol](../research/PROTOCOL.md) for the denominators. An empty shortlist is reported as 0/0. These scores cannot establish physical continuity or a correct wrap number.
