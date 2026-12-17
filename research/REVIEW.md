# Revisit a proposed fiber

A line can run through a solid mask while the underlying scan has a break. The inspection sheet shows both at the same sample. A mark records one place to look again in a full volume viewer. Nothing here edits the input, adds an annotation or assigns a winding number.

## Try a gap you can verify

Open the [synthetic page](https://a88132100.github.io/papyrus-loomline/) or [download the HTML](https://github.com/a88132100/papyrus-loomline/raw/main/docs/index.html) for offline use. It uses analytic tubes and seeded noise. There are no scan samples from the challenge in that file.

![At sample 110 the simulated tube is interrupted. The selector, two longitudinal images, a cross section and review controls remain visible.](demo.png)

1. Select **Find the gap** to return to Path 05, sample 110 of 215. Compare **Simulated scan** and **Mask**. The coordinate stays fixed. The synthetic signal has a 14-voxel interruption even though the mask path has 100% interior support.
2. Drag across either strip or move along the path with the slider. Toggle **Guides** to see the image underneath. Mark **Uncertain** and switch to a different path.
3. Choose **Save review log**. Keep the JSON file. Reload the page, choose **Open log**, and select the marked path again. The mark restores its sample. A new mark replaces the previous point on the same path.
4. To send locations back to your own viewer, use the command below. The example assumes you saved the log as `scratch/log.json`. The CSV lists volume coordinates in XYZ order, rounded to 0.001 voxel. The UI counts from 1, while the CSV's `index0` and the log count from 0. A synthetic result should never be used as a scroll coordinate.

~~~sh
python research/locate.py docs/index.html scratch/log.json scratch/locations.csv
~~~

The log binds the path UUIDs and marks to a particular sheet using the SHA-256 digest of its embedded data. Generate the CSV with the original sheet, even if you still have the same mask. A new crop, intensity window or build can change the digest. It guards against mixed-up files, and does not authenticate their source. Only open trusted HTML.

## Inspect your own data

From the repository root, follow the [installation and sample commands](../README.md#run-a-real-cube). Use a fresh HTML name. The first example runs without CT. The second takes a locally prepared intensity array. The last command makes a new copy of the simulated example.

~~~sh
python research/inspect_paths.py scratch/mask.html --mask ../scrollgt/data/fibers_s1_00497_01497_03997_256/mask.npz --origin-zyx 497 1497 3997 --volume-id s1
python research/inspect_paths.py scratch/scan.html --mask ../scrollgt/data/fibers_s1_00497_01497_03997_256/mask.npz --origin-zyx 497 1497 3997 --volume-id s1 --ct scratch/ct.npy
python research/inspect_paths.py scratch/demo.html --demo
~~~

- Use the **same mask, origin and volume identifier** as for the geometry export. The reader recomputes the shortlist. Matching paths carry the UUID of the corresponding VC3D proposal. If the shortlist is empty, no sheet is written.
- Supply a finite scalar CT array on the same isotropic grid in ZYX order. A shape check cannot verify axis order, orientation, crop origin or voxel size. Confirm all four before interpreting the images. Only the mask enters the tracer.
- To convert the [corresponding example TIFF](https://dl.ash2txt.org/datasets/fiber-skeletons/Dataset004_sk-fibers-binary-20250728/imagesTr/) locally, install `tifffile` and use the following snippet with a trusted source file. Review the [data terms](https://scrollprize.org/data#licenses) first.

~~~python
from pathlib import Path
import numpy as np
import tifffile

src = Path("scratch/s1_00497_01497_03997_256_0000.tif")
ct = tifffile.imread(src, maxworkers=1)
assert ct.shape == (256, 256, 256)
with Path("scratch/ct.npy").open("xb") as f:
    np.save(f, ct, allow_pickle=False)
~~~

Each sheet embeds 33 × 33 samples per point and layer. Two strips cut through the center of the stack along perpendicular directions. The axes follow the curve to limit unwanted rotation. The horizontal scale stretches to fit each path. The mask uses nearest-neighbor interpolation and the scan uses trilinear interpolation with fixed windowing across the crop. Blue-gray pixels lie outside the crop. A weak signal can indicate damage, a tracking error or the acquisition itself.

**Keep real sheets, geometry, logs and location tables local.** A sheet can include cropped scan data and precise coordinates. The viewer has no server and makes no network requests. Closing without a saved log can lose changes. Confirm a download completed before leaving. Use the original scan and nearby slices to judge continuity, especially at junctions and crop edges.

## Verification

On the first Scroll 1 development cube, a separate readback compared the 24 exported UUIDs and every displayed point against the proposal files. It checked all 5,412 center intensities against direct interpolation of the source TIFF at the unrounded coordinates, applying the same contrast window. All matched. This is a consistency check within one coordinate frame. Physical continuity, correct registration and time saved by an annotator remain unmeasured.

The [representation tests](test_inspection.py) cover normal planes, oblique intensity interpolation, crop boundaries, flat inputs and the synthetic gap. The [handoff tests](test_locate.py) cover sample and sheet mismatches, duplicate marks and safe output. Run from the repository root.

~~~sh
python -m unittest discover -s research
~~~

See [data credit and scope](../README.md#credit-and-scope). This inspection aid was developed with OpenAI Codex after freezing the tracer. It has no effect on benchmark scores.
