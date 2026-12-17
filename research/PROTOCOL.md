# Fiber connectivity evaluation, December 2026

This is a prospective check of an already developed method. The decision to try this benchmark followed a reading of its public documentation and baseline tables, including held-out numbers.

## Question

A 26-neighbor flood fill can turn two long fibers touching at one point into one object. Can a tangent-based assignment retain more uninterrupted length **on an individual annotated fiber**, using only a binary mask? Can a reviewer start with fewer, more dependable proposed lines?

## Inputs and separation

- Fix [ScrollGT](https://github.com/jonmarrs/scrollgt/tree/c7b2f6f22566c33c6adaa39a03fa46f826f5318a) at commit `c7b2f6f22566c33c6adaa39a03fa46f826f5318a` with the v3 scorer, Dataset004 skeletons, the shipped `fiber_hz_vt` masks and the published floors. The 21 targets are public.
- I used the five 256³ Scroll 1 targets for development. Choices informed by their annotations include thinning and link cutoffs, raster support, the review filter and its checks. I also checked intensity statistics on one corresponding CT cube. There is no fitting step, no external CT input, no padding with adjacent scans, and no reference annotation in the tracing package.
- Freeze the code and this plan in a public commit before running the other 16 targets. These include all six cross-scroll Scroll 5 targets (three 256³ and three 512³) as well as two held-out Scroll 5 targets (256³) and eight held-out Scroll 3 targets (512³). None will be omitted for poor results. The mask model saw earlier annotations on the five development and six cross-scroll targets. The other ten were held out from that model. This is neither a hidden competition test nor an independent test of the mask model.
- Report every target. Summarize within each split and size separately. Do not pool run lengths across cube sizes or mask exposure. State any later changes explicitly.

## Comparisons

1. **Primary**. Restrict strand IDs to exactly the shipped foreground. Measure unpenalized and merge-penalized expected run length (ERL in voxels), coverage, precision, splits, and merges with the official scorer at tolerance 2 voxels. Verify identical foreground and equal coverage, precision and predicted volume versus connected components. Compute the paired mean difference for both ERLs and count strict wins on both together. Report the individual changes and failures. A gain on the penalized metric alone is a tradeoff.
2. **Secondary**. Evaluate a larger uncertainty envelope computed from the same trajectories. It can add voxels up to three face-neighbor steps from the observed mask and within 7.5 voxels of a guide. This choice was explored on development data. More coverage can just reflect extra thickness. Report precision and size, and run connected components again on this exact wider support. Keep this separate from the primary result.
3. **Proposal inspection**. Sample each unextended path including both ends with spacing at most 1 voxel. Associate each sample to the nearest in-bounds manual polyline sample within 4 voxels (reference step 0.5). Count paths with at least 80% of their samples nearest to one manual fiber, paths with at least eight samples each on at least two different fibers, and paths with less than 20% assigned to any one fiber. The flags can overlap. Compare all paths to the subset selected from mask geometry alone. Report both counts and denominators, including any empty subset. This is an operational check of agreement with annotations. It cannot certify physical continuity or time saved. No proposal is automatically accepted.
4. **Attribution**. An extra check of interchange reads the exported proposals with the public VC3D Python parser. A file passing this check does not establish integration with the desktop editor or downstream improvement in unwrapping.

## Verification

The runner writes all predicted label arrays before reading reference data. It copies the numeric fields from `skeleton.npz` unchanged for scoring and uses the fiber IDs as the otherwise unused display names. This avoids decoding the pickle-backed object column. It calls the pinned scorer with these files. The stored JSON includes all three scorecards and hashes of the packed input files. There are no reference coordinates or intensity arrays in this repository.

Development used Python 3.13.3 on Windows. The implementation, experiments and text were produced with OpenAI Codex, acting as an authorized AI agent. This project is independent of the Vesuvius Challenge and ScrollGT teams.
