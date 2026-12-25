# NE Lens 1.0.0 RC1

All eight background test groups passed on Linux with Blender 4.3.2. The paired export regression checks a custom 24 mm slot and two catalog lenses, camera position, projected height, output files and scene cleanup. Interactive Blender testing and version 5.x remain open.

Across 44 shared entries in [Lens Lab](https://github.com/STAGES-AI/lens-lab/blob/main/lens_lab/library.json) (blob 5f75635), focal length and listed T-stop matched for 16 Signature, 13 Master and 15 Ultra primes. The comparison covers catalog data only. The upstream 1.2.0 manifest requires Blender 5.2, so no side-by-side image test was run.

# NE Lens 0.9.0 • Integration review

The integration branch combines the seven preview changes for one review against main. The starting main commit was `4d1e918`. Each draft base matched the preceding head. Each local source tree matched the corresponding GitHub tree recorded at upload. This is a maintainer review and automated regression run. Independent user acceptance remains open.

| Draft | Head | Review focus | Result in 0.9 |
|---|---|---|---|
| #1 | 0f6eed7 | Framing and timeline | Camera math is separate from the UI. Range checks restore the original camera, frame and subframe. |
| #2 | 17d5843 | Catalog and sensor fit | Tested rotated subjects, landscape, square, portrait and both sensor-fit axes. The solver now projects in camera space and verifies the result in Blender. |
| #3 | 0f27609 | Still processing | Neutral pass preserved input and output settings in the fixture. The test runner now writes its render samples outside tracked files. |
| #4 | 1c327b8 | Batch output | Temporary renders request extensions explicitly. The shootout rejects non-square pixels to avoid distorted sheets. Sequence tests cover missing frame numbers. |
| #5 | 1233762 | Browser and storage | Removed the duplicate full list under cards. Six cards or twelve rows per page. Favorites and kits survived save and reload. |
| #6 | c3869b1 | Portrait stage | Source scene preserved, six-view sheet generated, scan textures packed and reopened. |
| #7 | 7ddb544 | Pupil and breathing | Measured camera marks and original lens preservation. Compared center and edge behavior with the stop enabled and disabled. No optical calibration claim. |

## Test environment

Linux x86-64, Blender 4.3.2, factory startup, eight requested CPU threads. The local `python3 check.py` run passed eight groups. The installed ZIP group used an isolated add-on directory. The remaining groups use the source checkout. The UI test exercises panel draw branches through a layout substitute and checks Blender RNA properties, icons and operators. It cannot verify click targets, thumbnail drawing or visual layout.

## Manual acceptance still required

1. On a clean interactive Blender profile install the ZIP. Inspect narrow and wide sidebars. Check readable labels, dropdowns, all five panels and thumbnail loading.
2. Select a mesh. Compare A/B/C in Locked and Dolly, then restore the original render camera. Confirm viewport and render agree.
3. Pick a lens from the last page, favorite it, filter by name, assign it to C and save a 12-lens kit. Reopen the file. Check the favorite and kit.
4. Save Render Result. Create the portrait stage, try Near, Face and Chart, then export both comparison sheets. Inspect the files and return to the original scene.
5. Repeat on each additional supported Blender version and operating system before advertising compatibility. No comparative performance test against STAGES Lens Lab has been run.

## Limitations

Heavy processing runs on the main thread. Performance at HD and 4K is unverified. Only opaque, consistently sized input frames are supported. The last shootout preview belongs to the current session. New studio assets apply to newly created stages. Static A/B/C cameras do not inherit constraints or source animation.

## CPU measurements

Three alternating pairs of fresh Blender processes, first 0.8 then 0.9. Both used the same tests/bench.py. Each case had one warm-up per process. Reported values are pooled median milliseconds, with min and max in parentheses. Camera timings cover creating and removing three cameras on the default cube. The audit evaluates three cameras over 49 frames. Finishes process a seeded 640 × 360 float array without rendering or disk I/O.

| Operation | Samples per version | 0.8 ms | 0.9 ms |
|---|---:|---:|---:|
| FIXED | 15 | 1.979 (1.682–3.262) | 2.538 (1.619–12.292) |
| MATCH | 15 | 11.830 (10.243–33.245) | 2.224 (1.727–11.792) |
| audit147 | 9 | 8.796 (6.326–10.528) | 9.089 (6.907–10.428) |
| CLEAR | 9 | 0.454 (0.288–0.697) | 0.362 (0.250–1.188) |
| AMBER | 9 | 49.073 (40.474–68.828) | 46.037 (40.328–54.701) |
| SPIN | 9 | 857.254 (743.469–959.158) | 929.877 (838.982–1001.551) |

The matched-camera solver avoids per-iteration scene updates. The timings vary considerably. Do not extrapolate this result to all scenes or to GPU rendering.
