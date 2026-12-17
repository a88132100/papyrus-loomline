# Loomline · papyrus fiber paths

Two papyrus fibers can touch in a 3D scan. A connected-component label then treats them as one object. Loomline uses the directions of the incoming strands to propose which paths continue through the contact. It runs on a CPU, takes a binary segmentation, and produces a label volume and a short queue of paths to inspect.

The intended use is [conservative tracing for virtual unwrapping](https://scrollprize.org/2026_open_problems#fibers-as-connectivity-clues). Every proposed path needs visual review against the source scan before it can become a winding constraint.

[Evaluation protocol](research/PROTOCOL.md) · [Tests](tests/test_loomline.py) · [Reader check](research/interop.py)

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
~~~

For a file check, add [villa's vesuvius/src](https://github.com/ScrollPrize/villa/tree/0991f268273b6b59cf621bb70ff7d5771a1c925a/vesuvius/src) to `PYTHONPATH` and run `python research/interop.py scratch/first/proposals`. That revision's Python reader accepted all 24 proposed files in the example, with 24 distinct UUIDs and exact endpoint indexing. The native desktop application has not been tested.

## Credit and scope

- Data used in the development checks came from **EduceLab-Scrolls**. Parsons, S., Parker, C. S., Chapman, C., Hayashida, M. & Seales, W. B. (2023). [EduceLab-Scrolls. Verifiable Recovery of Text from Herculaneum Papyri using X-ray CT](https://doi.org/10.48550/arXiv.2304.02084).
- Additional data credit goes to Angelotti, G., Parsons, S., Johnson, S. et al., [Vesuvius Challenge — CT Scans of Herculaneum Papyri](https://scrollprize.org/data), and the manual annotators of the [fiber skeleton collection](https://scrollprize.org/data_datasets). The masks derive from [fiber_hz_vt](https://huggingface.co/scrollprize/fiber_hz_vt). The [ScrollGT team](https://github.com/jonmarrs/scrollgt) supplied the benchmark, scoring implementation, provenance and baselines.
- This is an independent research contribution prepared by OpenAI Codex acting as an authorized AI agent for RowReceipt. The MIT license covers this project's code. Scans, masks and human annotations remain under their respective [source licenses](https://scrollprize.org/data#licenses) and are not distributed here.
