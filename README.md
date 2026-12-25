# NE Lens · Shot Compare

**Blender add-on · v0.8.0 development preview · 66 lens references · offline**

Compare three camera setups before committing to a shot. Lock the camera to compare framing or move it to hold a subject at the same projected height. Scrub a moving subject, then check when each camera loses the frame.

## 0.8 • Controlled 50 mm studies

![Three creative 50 mm studies](docs/studies.jpg)

In a fresh portrait stage, choose an output directory and **Render three 50 mm studies**. This dedicated comparison uses a fixed stage pose, 36 mm horizontal gate, 640 × 360 frame, focus at 1.124 m and geometric f/2. The scene lighting stays the same across all three shots. The test bypasses A/B/C slot settings. Save Render Result first. The operation runs synchronously in Cycles and can take several minutes.

The catalog names are references only. The following values are artistic choices. No lens specimens or manufacturer response curves were measured. The three recipes apply only to this comparison. Selecting these brands in the general catalog still uses the geometry workflow.

| Study | Reference | Iris blades | Secondary stop offset | Radial coefficient |
|---|---|---:|---:|---:|
| Clean | ARRI / ZEISS Master Prime | 11 | none | −0.003 |
| Facet | RED Pro Prime | 6 | 18 mm | 0.012 |
| Vintage | Canon K35 TLS | 8 | 37 mm | 0.039 |

Cycles computes defocus from scene depth. A temporary black annulus in front of the virtual pupil intercepts off-axis camera rays. Its effect on the blue highlights near the frame edge comes with light loss. Disable **Off-axis pupil clipping** and repeat to isolate the stop within one recipe. Blades remain unchanged. This two-aperture approximation omits refractive lens elements.

**Creative finish** scales radial distortion, chromatic separation, corner shading and warm glow. At zero you see only the Cycles render. Positive displacement can introduce a small crop. Each run produces linear pupil-only EXRs, finished PNGs, a comparison sheet and complete.json. For a stable comparison use 128 samples or more. The sample sheet used 144. The portrait uses millimeter-scale subsurface scattering, micro-roughness and a revised key and rim balance. Existing scenes retain their materials.

**Bake new breathing camera** creates a separate camera that copies the focus distances at each frame of the original 72-frame stage. It holds the source pose at bake time. The focal length varies linearly with reciprocal distance between 0.85 m and 1.86 m and clamps outside that range. The default +4% moves from 52 mm to 50 mm. The near change can be set between −12% and +12%. This is a user-defined demonstration curve. Use Face to switch back to the original 50 mm camera. The still comparison and the breathing animation are separate experiments.


## Portrait stage

![Fixed camera and matched portrait framing](docs/stage.jpg)

**Infinite, 3D Head Scan by Lee Perry-Smith, Infinite-Realities.** [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) via [three.js](https://github.com/mrdoob/three.js/tree/f2b6a71bdd088d9da387fcc62802323341099b92/examples/models/gltf/LeePerrySmith). Rendered in a new scene with custom shading and lighting. See [asset credits](ne_lens/stage_assets/CREDITS.md). Retain the credit when sharing renders.

In Object Mode open the 3D Viewport sidebar, then NE Lens → Portrait stage → Create portrait stage. Blender switches to a new scene. Use the scene selector to return. The scan has closed eyes. Use the brow and nose as detail references. The textured red ball is a procedural cloth sample.

With the stage camera selected render frames 1, 32 and 72 using F12. The shortcuts Near, Face and Chart restore the animated camera and jump to those frames. For animation, choose a render path and render frames 1–72 at 24 fps. The 50 mm camera holds f/1.8 while focus moves from the foreground samples (0.85 m) through the face (1.124 m) to the chart (1.86 m). The chart includes a Siemens star, slanted edges and line pairs for relative sharpness comparisons. It is not a calibrated MTF or ISO measurement.

Choose an existing output folder and **Render locked + dolly sheet**. This produces six PNGs, a contact sheet and a metadata file. The top row uses one camera position. The second row adjusts the position to match the projected bounding box of the entire bust. The default 85 mm setup crops the bust. The percentages describe the projected box, including any parts outside the frame. BU denotes axial focus distance. Captions list catalog stops. All six default cameras use a shared f/1.8 for an equal geometric comparison. To repeat with other lenses, pick three catalog entries in A/B/C. The test inherits the gate, iris settings, finish and target height from Shot Compare and Lens DNA. These comparison cameras focus at a fixed point on the scan, independently of the animated stage camera.


## One subject, two camera moves

![Fixed camera compared with matched box height at 24, 50 and 85 mm](docs/framing.jpg)

**Locked** is the new default. The red pawn stays 8.50 Blender units (BU) down the camera axis. The lens changes the field of view. At 24, 50 and 85 mm its projected box occupies 24%, 51% and 86% of frame height. Perspective stays constant.

**Dolly** changes the camera position to keep the projected box at 65%. Follow the blue pawn in front and the gold ring behind the subject. Their sizes relative to the red pawn change as the camera moves. The projected box encloses eight corners and can be larger than the visible silhouette.

The two rows use a 36 mm horizontal gate, a 16:10 frame, no depth of field and no finish. Under Shot Compare, choose a mode before creating cameras. The A/B button toggles the first two cameras in the viewport and changes the render camera. A/B reads the generated cameras, so regenerate after editing slots. The box percentages are snapshots before post-processing. Older files that relied on the previous default may need Dolly selected again.

## Camera widths and saved sets

The named gates set horizontal sensor width only. Output aspect ratio determines vertical framing. Sources are [ARRI ALEXA 35](https://www.arri.com/resource/blob/296424/812bdde50a7339a6748441a2983a90c9/alexa-35-recording-format-poster-data.pdf) at 27.99 mm, [ALEXA Mini LF](https://www.arri.com/resource/blob/261224/0654da7b1dda042b23b1b6c254c1f8c3/alexa-%20mini-lf-flyer-technical-data-sheet-data.pdf) at 36.70 mm, [RED KOMODO](https://docs.red.com/955-0190_v1.5/955-0196_V1.5%20Rev-A_RED_PS_KOMODO_Operation_Guide/Content/A_TechSpecs/Specs_KOMODO_6K.htm) at 27.03 mm and [V-RAPTOR VV](https://docs.red.com/955-0199/955-0199_V1.3_Rev-B_RED_PS_V-RAPTOR_8K_VV_Operation_Guide/Content/C_TechSpecs/Specs_V-RAPTOR.htm) at 40.96 mm.

Lens Browser includes 32 bundled fixed-position framing references across 66 entries. Lenses of the same focal length share one reference. Use the circle icon to favorite an entry. Modern and Vintage are browsing groups. Under Shootout & Sequences name a selection of 12 and click Save set. Click its name to reload it. Sets and favorites live in the scene and persist when saving the blend file.


## Twelve-camera shootout

![Same subject framed at twelve focal lengths](docs/shootout.jpg)

Select a visible mesh with a perspective camera in the scene. In NE Lens → Shootout & Sequences choose an existing output directory. Reset gives a twelve-lens selection from 12 to 125 mm. To change it, remove entries and tick replacements in Lens Browser. Search and assignment still work independently of the twelve checkboxes.

Choose matched height or fixed position in Shot Compare and set a shared gate. The shootout uses slot A's iris shape for every shot. For an equal-aperture comparison select Shared f-number. The captions identify **catalog** stops. Read complete.json for the actual f-numbers. Choose Clear for a geometry comparison. Click **Render 12 + contact sheet**. Each run creates a fresh folder with twelve PNGs, Contact.png and complete.json. Select Last shootout in the Lens Browser for previews from the last successful shootout in this session. Click one to assign it to the selected A/B/C slot. They remain snapshots until you render again.

This is a blocking preview operation at 384 pixels per camera across. Render Result may be replaced. Save it first. Preview scenes use the current frame with compositor, sequencer, transparent film, stamps and Cycles denoising disabled. Use a single view, square pixels and a height/width ratio of 0.25–2.5. Extremely close framing can put cameras inside objects. No collision checks.

## Develop a sequence

Set Frames to a directory containing a single contiguous numbered sequence such as shot_0001.exr through shot_0024.exr. Choose Output and a finish. Use Lens DNA to set strength or Custom parameters. Click **Develop sequence to EXR**. Input frames must be opaque, equally sized PNG or single-layer EXR stills up to 10 MP. A fresh subfolder holds half-float scene-linear EXRs with the original frame numbers. PNG uses Blender's default input interpretation. Prefer linear EXR for highlight effects. A complete.json file marks success. A failed operation may leave partial files in its own folder.

Three creative starting points add tangential blur, radial edge softness and horizontal blue streaks. These are deterministic screen-space effects. They have no depth or motion information and can soften in-focus edges. The Helios and Petzval labels indicate artistic references only. Render the iris in Blender for real depth-dependent blur. Processing is synchronous and memory intensive. Test a short proxy range first. Video encoding and audio are outside the add-on.

## Lens DNA · creative optics

| Clear | Amber | Triangle finish |
|---|---|---|
| ![Reference](docs/CLEAR.png) | ![Warm glow and falloff](docs/AMBER.png) | ![Opposite radial distortion](docs/TRI.png) |

All three images use **one** 50 mm Cycles render at f/1.2. Only the image processing changes. The example uses an unrestricted creative aperture. It does not represent a measured lens.

1. Choose Shared f-number or Wide open in Shot Compare. Pick an iris per slot before creating cameras. Clear is round, Amber uses six blades, Oval uses eight blades with a 1.65 aperture ratio and Triangle uses three blades. Render a camera with F12. The iris affects out-of-focus details at render time.
2. Open **Lens DNA · Still finish**. Choose a finish independently or tune Custom. Strength blends the parameter values toward zero. Click **Develop last render**. Switching cameras does not refresh the global Render Result. Render again when changing cameras or scenes.
3. In the Image Editor select the new NE image and use Image → Save As before closing Blender. Each pass creates a separate unsaved float image. Remove unused versions to reclaim memory. For multiple frames use the separate sequence action.

The finish applies inverse radial mapping with a small automatic crop, RGB separation, fourth-power corner falloff and a warm highlight glow. Frame checks describe pre-finish geometry. The Oval and Triangle finishes alone cannot change bokeh. The names identify creative recipes, independent of the catalog.

Use opaque single-view stills up to 10 MP with PNG, JPEG, TIFF or single-layer OpenEXR output selected. Processing is synchronous and can consume substantial RAM at 4K. A temporary float EXR transfers the current render using the active scene. The add-on restores the format, color mode, depth and EXR codec afterwards. Run `blender -b --factory-startup --python-exit-code 1 -P tests/optics.py` from the repository root to regenerate the three example PNGs and test processing.

## First shot

1. Run `python build.py` in the source directory to create NE_Lens_0_8_0.zip. Use the installer zip directly. Disable older versions first.
2. In Blender 4.3.2 open Edit → Preferences → Add-ons → Install from Disk, select the installer and enable NE Lens. Open a default cube scene.
3. Select the cube and press N in the 3D Viewport. Open NE Lens. Use the magnifier to search each slot by name or focal length. The link opens the external source in your browser. Custom mm accepts manual values.
4. Choose Dolly at 65% and Create comparison. Click each camera name to switch the active render camera. The first button restores the camera active when this group was created. Each run adds a collection and the panel controls the latest one.
5. Restore the original camera and try Locked. This preserves orientation and shift. A long lens may crop the cube. For an even comparison choose Shared f-number. Wide open uses each listed number as an approximation and the fallback for custom lenses.
6. Animate the cube sideways. Set a short frame range and click Check frame range. The check runs synchronously. Long shots or simulations can block the interface. Rerun after edits. Camera markers can switch cameras during playback.

## Read the data

Open NE Shot Report.json in Blender's Text Editor and Save As to export. New checks create numbered text blocks. The report stores the original selection alongside evaluated focal lengths and focus distances in Blender units. Height and margin are frame fractions. Center uses a bottom-left origin. EDGE means under 5% clearance, OUT means a clipped bounding box and DEPTH flags a near or far plane crossing.

## Scope

- 16 ARRI Signature, 13 ARRI/ZEISS Master, 15 Ultra, 6 RED Pro, 6 Canon K35 TLS, 5 ZEISS Super Speed Mk III and 5 Soviet references. These are selections. Each record in [lenses.json](ne_lens/lenses.json) links to a manufacturer or rental listing. Vintage sets can vary.
- Camera stage uses native perspective projection and thin-lens DOF. Transmission stops are not geometric f-numbers. The proxy uses their numerical values without an exposure adjustment. Shared aperture can exceed physical limits. No measured lens fingerprints, swirl, coating response, film simulation, mount checks, coverage or minimum focus validation.
- One active visible mesh and a scene perspective camera. Static cameras use the source sensor settings and clipping planes. Matched mode resets shift, aims at the box center and solves distance using the eight projected corners. Focus stays on the starting plane. No tracking, copied animation, occlusion tests, silhouette detection, instancing or compositor crop support.

## Development

Run from the root with a clean Blender configuration.

```sh
blender -b --factory-startup --python-exit-code 1 -P tests/smoke.py
blender -b --factory-startup --python-exit-code 1 -P tests/studio_test.py
blender -b --factory-startup --python-exit-code 1 -P tests/stage_test.py
blender -b --factory-startup --python-exit-code 1 -P tests/pupil_test.py
blender -b --factory-startup --python-exit-code 1 -P tests/batch_test.py
blender -b --factory-startup --python-exit-code 1 -P tests/sequence_test.py
blender -b --factory-startup --python-exit-code 1 -P tests/example.py
```

The example rebuilds the scene in a background process and replaces the three PNG files under docs. The smoke test exercises 66 catalog choices, 147 frame samples, custom focal length and search selection. Tested headless on Linux with Blender 4.3.2. Interactive UI and other versions need verification.

Contributions should include an exact model variant, public specification link, stop type and test evidence. Keep catalog identifiers stable for saved scenes. Please report issues with Blender version, OS, steps and a minimal shareable scene.

Independent project by Neue Episteme. Inspired by [STAGES Lens Lab](https://github.com/STAGES-AI/lens-lab). No STAGES source or assets bundled. Brand names identify equipment only. No manufacturer endorsement. Add-on code released under GPL-3.0-only. The portrait scan and maps retain CC BY 3.0. See [LICENSE](LICENSE).

## Lens Browser

Expand Lens Browser below Shot Compare. Filter by family, type terms such as `Helios 58`, select slot A, B or C and click a result. The list sorts by focal length. Generate a fresh comparison after changing a selection.

Gate defaults to the source camera. Choosing 36 mm, 25 mm or a custom width sets horizontal fit on the three copies. Output aspect ratio determines their vertical framing. These are generic gate widths. No brand-specific sensor calibration or lens coverage check is implied.
