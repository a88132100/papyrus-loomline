# Loomline · papyrus fiber paths

Two papyrus fibers can touch in a 3D scan. A connected-component label then treats them as one object. Loomline uses the directions of the incoming strands to propose which paths continue through the contact. It runs on a CPU, takes a binary segmentation, and produces a label volume and a short queue of paths to inspect.

The intended use is [conservative tracing for virtual unwrapping](https://scrollprize.org/2026_open_problems#fibers-as-connectivity-clues). Every proposed path needs visual review against the source scan before it can become a winding constraint.

[Try the synthetic example](https://a88132100.github.io/papyrus-loomline/) · [Review guide](research/REVIEW.md) · [Results and failure cases](research/RESULTS.md) · [All 21 scorecards](scores/) · [Frozen protocol](research/PROTOCOL.md)

![Simulated scan showing an interruption on the fifth path beside the normal section and the list of proposals.](research/demo.png)

Click **Mask** and **Simulated scan** at sample 110 of Path 05. The mask suggests an uninterrupted tube. The simulated image has a gap at the same position. [Download the demonstration](https://github.com/a88132100/papyrus-loomline/raw/main/docs/index.html) to try a review without a server.

## What did it catch?

On eight 512³ Scroll 3 cubes held out from the mask model, **107 of 127 shortlisted paths** had at least 80% of their samples closest to the same annotated fiber within four voxels. The corresponding fraction among all 12,918 proposed paths was 36.5%. These are annotation matches. Check every candidate in the original scan.

The label volume trades length for separation. On all 21 ScrollGT cubes, at two-voxel tolerance, **merge-penalized expected run length rose and raw expected run length fell** against connected components on identical foreground. Neither the coverage nor the labeled voxel count changed. No cube met ScrollGT's two-metric win criterion against that baseline. The [paired charts](scores/) and [examples](research/RESULTS.md) show both gains and losses, including an increase in merge events on the eight Scroll 3 cubes.

![Raw and merge-penalized ERL against connected components across all eleven 512³ cubes. The left panel drops and the right panel improves.](scores/paired-512.svg)

## Try a crossing

Use a new Python environment. The measured setup used Python 3.13.3. The top-level requirements file pins the three direct inference dependencies.

~~~sh
python -m pip install -r requirements.txt
python -m pip install --no-deps .
python -m unittest discover -s tests
~~~

~~~python
import numpy as np
from scipy import ndimage as ndi
from loomline import rasterize, trace

z, y, x = np.ogrid[:40, :150, :150]
mask = ((z - 16) ** 2 + (y - 74) ** 2 <= 9) | ((z - 20) ** 2 + (x - 74) ** 2 <= 9)
assert ndi.label(mask, np.ones((3, 3, 3)))[1] == 1
labels = rasterize(mask, trace(mask))
assert np.array_equal(labels > 0, mask)
assert labels[16, 74, 9] == labels[16, 74, 140]
assert labels[20, 9, 74] == labels[20, 140, 74]
assert labels[16, 74, 9] != labels[20, 9, 74]
~~~

## Run a real cube

Clone [ScrollGT](https://github.com/jonmarrs/scrollgt) beside this project and check out the reference revision. Review the [data terms](https://scrollprize.org/data) before use.

~~~sh
git clone https://github.com/jonmarrs/scrollgt.git ../scrollgt
git -C ../scrollgt checkout c7b2f6f22566c33c6adaa39a03fa46f826f5318a
python -m loomline ../scrollgt/data/fibers_s1_00497_01497_03997_256/mask.npz scratch/first --origin-zyx 497 1497 3997 --volume-id s1 --workers 2
~~~

Use a fresh output directory for each run. A local, nonempty 3D Boolean or binary integer NPY file works too. Omit both origin and volume identifier to skip geometry export.

| File | What to check |
|---|---|
| `labels.npy` | The default preserves the exact foreground. Arrays are Z, Y, X. Zero means background. The path IDs correspond to rows in the CSV. Higher IDs without rows identify leftover connected components. |
| `review.csv` | One line per proposed strand. Review the shortlisted paths first. Length, gap and longest join are in voxels. |
| `proposals/fiber-*.json` | Optional VC3D v4 geometry for the shortlist. Positions are X, Y, Z in the original volume after adding the provided origin. Both endpoints are computed, tagged as unreviewed. No synthetic optimizer history is attached. |
| `envelope.npy` | Optional with `--mode both`. A wider support for a sensitivity check. It can connect interruptions but reduces voxel precision. |

The volume identifier contributes to reproducible UUIDs. Supply the real identifier and the crop's origin in the correct voxel grid. No registration, scale conversion, or validation against a volume catalog is performed. The example uses the benchmark's Scroll 1 frame. Keep proposals separate from accepted annotations.

## Trace directly from local Zarr

The optional [Zarr reader](research/zarr_paths.py) takes a box from a local binary array. It can load the same box from a co-registered intensity array for inspection. The example assumes two full-size arrays of the same shape, with the first voxel at the volume origin. Use trusted data on disk.

~~~sh
python -m pip install zarr==3.4.2
python research/zarr_paths.py mask.zarr/0 scratch/box --ct scan.zarr/0 --start-zyx 497 1497 3997 --shape-zyx 256 256 256 --volume-id s1
~~~

Provide an **array directory** such as a specific level of a pyramid. The reader handles local [Zarr](https://zarr.readthedocs.io/en/stable/user-guide/arrays/) v2 and v3 arrays with exactly three axes Z, Y, X. It checks the array's dimension names when provided. Confirm the order yourself when unspecified. Supply an integer or Boolean mask with values 0 or 1. The tool reads array indices and ignores group transforms, scale and units. Confirm that both arrays cover identical voxels in the desired orientation and that all expected chunks are present. A missing chunk can read as fill values.

For two 256³ arrays that are already cropped, use `--start-zyx 0 0 0 --shape-zyx 256 256 256 --array-origin-zyx 497 1497 3997` to recover that same example box. Offsets add in the selected level's voxel units. Use the native coordinate grid for VC3D. There is no coordinate mapping between pyramid levels.

Output includes a standalone Zarr v3 array `labels.zarr` with ZYX dimensions and a custom `origin_zyx` attribute, the CSV, and a directory of VC3D proposals. It creates `inspect.html` when CT or `--sheet` is supplied and the shortlist has at least one path. The [review guide](research/REVIEW.md) shows how to save decisions and recover their XYZ coordinates. Keep all real crops and derived files local.

The [Zarr tests](research/test_zarr_paths.py) use asymmetric crops that span chunks. In a separate round trip on the first Scroll 1 development cube, a v2 mask and a v3 intensity array produced the same labels, review CSV and 24 proposal files as the packed-mask run. Zarr is optional for both tracing NPY inputs and reading the benchmark.

## How it works

1. Smooth the mask at σ = 0.9 voxels and threshold at 0.37 for finding the skeleton. Lee thinning yields a graph with 26-neighbor edges.
2. Remove branch nodes and walk open chains of at least eight samples. Compare pairs of free ends within 28 voxels. Score forward alignment, turn, transverse displacement and distance. Greedy matching permits at most one join per tip and rejects cycles.
3. Interpolate in arc length and smooth the path. Short extrapolated tips help voxel assignment. They never enter the exported path. Voxels without a guide within 7.5 voxels fall back to local connected components.
4. Prioritize lines at least 64 voxels long with at least 95% of samples inside a full 3×3×3 foreground neighborhood, clipping neighborhoods at the image edge. Reject proposals with long absences, sharp turns, long joins or nearby alternatives from the shortlist. The [exact cutoffs](src/loomline/review.py) were chosen on the five Scroll 1 development cubes.

Closed cycles, intersecting strands, short traces, ends at crop faces and long mask gaps remain difficult. The default parameters assume isotropic samples close to the 7.91 µm benchmark pitch. A common label can span a gap in the input. Treat the ordered geometry as a hypothesis and check the original voxels. The code assigns neither a wrap number nor a reading of text.

## Reproduce the checks

The [protocol](research/PROTOCOL.md) defines the development and transfer sets. To score, install the reference package in the same environment. Results include the reference scorecard for each mode and the check of path identity. Allow several GB of RAM and local scratch space per running process for 512³ inputs. Run the benchmark once per results directory. Append `--resume` after an interruption with the same code and data.

~~~sh
python -m pip install ../scrollgt
python research/benchmark.py --data ../scrollgt/data --scratch scratch/eval --results scratch/cards
python research/collate.py --data ../scrollgt/data --results scratch/cards --out scratch/scored
python research/illustrate.py --data ../scrollgt/data --cards scratch/scored/exact --out scratch/figures
python research/longest.py --data ../scrollgt/data --controls scratch/scored/controls --output scratch/longest.csv
python -m unittest discover -s research
~~~

Run `python research/audit.py` to check the headline comparisons with only the bundled JSON and Python's standard library. The [original benchmark runner](research/benchmark.py) and tracer are unchanged from the frozen commit. The supporting viewer, format adapters and analysis scripts came later.

For a file check, add [villa's vesuvius/src](https://github.com/ScrollPrize/villa/tree/0991f268273b6b59cf621bb70ff7d5771a1c925a/vesuvius/src) to `PYTHONPATH` and run `python research/interop.py scratch/first/proposals`. That revision's Python reader accepted all 24 proposed files in the example, with 24 distinct UUIDs and exact endpoint indexing. The native desktop application has not been tested.

## Credit and scope

- Data used in this work were obtained from **EduceLab-Scrolls**. Parsons, S., Parker, C. S., Chapman, C., Hayashida, M. & Seales, W. B. (2023). [EduceLab-Scrolls. Verifiable Recovery of Text from Herculaneum Papyri using X-ray CT](https://doi.org/10.48550/arXiv.2304.02084).
- Giorgio Angelotti, Stephen Parsons, Sean Johnson, Elian Rafael Dal Prà, Johannes Rudolph, Paul Tafforeau, Alessandro Mirone, Paul Henderson, Hendrik Schilling, Forrest McDonald, David Josey, Youssef Nader, C. Seth Parker, W. Brent Seales. [Vesuvius Challenge — CT Scans of Herculaneum Papyri](https://scrollprize.org/data). Vesuvius Challenge.
- Additional credit goes to the manual annotators of the [fiber skeleton collection](https://scrollprize.org/data_datasets). The masks derive from [fiber_hz_vt](https://huggingface.co/scrollprize/fiber_hz_vt). [ScrollGT](https://github.com/jonmarrs/scrollgt) supplied the benchmark, scoring implementation, provenance and baselines.
- This is an independent research contribution prepared by OpenAI Codex acting as an authorized AI agent for RowReceipt. The MIT license covers this project's code. Scans, masks and human annotations remain under their respective [source licenses](https://scrollprize.org/data#licenses) and are not distributed here.
