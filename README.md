# NE Lens · Shot Compare

**Blender add-on · v0.3.0 development preview · 66 lens references · offline**

Compare three camera setups before committing to a shot. Lock the camera to compare framing or move it to hold a subject at the same projected height. Scrub a moving subject, then check when each camera loses the frame.

| ARRI Signature Prime 25 mm | RED Pro Prime 50 mm | Jupiter-9 85 mm |
|---|---|---|
| ![25 mm](docs/lens25.png) | ![50 mm](docs/lens50.png) | ![85 mm](docs/lens85.png) |

Cycles renders with matched bounding-box height and approximate wide-open settings. Camera distance changes across the row. The visible perspective differences come from those positions.

## First shot

1. Download NE_Lens_0_3_0.zip from Releases or run `python build.py` in the source directory. Use the installer zip directly. Disable older versions first.
2. In Blender 4.3.2 open Edit → Preferences → Add-ons → Install from Disk, select the installer and enable NE Lens. Open a default cube scene.
3. Select the cube and press N in the 3D Viewport. Open NE Lens. Use the magnifier to search each slot by name or focal length. The link opens the external source in your browser. Custom mm accepts manual values.
4. Choose Match subject height at 65% and Create comparison. Click each camera name to switch the active render camera. The first button restores the camera active when this group was created. Each run adds a collection and the panel controls the latest one.
5. Restore the original camera and try Keep camera position. This preserves orientation and shift. A long lens may crop the cube. For an even comparison choose Shared f-number. Wide open uses each listed number as an approximation and the fallback for custom lenses.
6. Animate the cube sideways. Set a short frame range and click Check frame range. The check runs synchronously. Long shots or simulations can block the interface. Rerun after edits. Camera markers can switch cameras during playback.

## Read the data

Open NE Shot Report.json in Blender's Text Editor and Save As to export. New checks create numbered text blocks. The report stores the original selection alongside evaluated focal lengths and focus distances in Blender units. Height and margin are frame fractions. Center uses a bottom-left origin. EDGE means under 5% clearance, OUT means a clipped bounding box and DEPTH flags a near or far plane crossing.

## Scope

- 16 ARRI Signature, 13 ARRI/ZEISS Master, 15 Ultra, 6 RED Pro, 6 Canon K35 TLS, 5 ZEISS Super Speed Mk III and 5 Soviet references. These are selections. Each record in [lenses.json](ne_lens/lenses.json) links to a manufacturer or rental listing. Vintage sets can vary.
- Native perspective projection and thin-lens DOF only. Transmission stops are not geometric f-numbers. The proxy uses their numerical values without an exposure adjustment. Shared aperture can exceed physical limits. Equal focal length and f-number produce identical optics. No optical fingerprints, distortion, swirl, coating response, film simulation, mount checks, coverage or minimum focus validation.
- One active visible mesh and a scene perspective camera. Static cameras use the source sensor settings and clipping planes. Matched mode resets shift, aims at the box center and solves distance using the eight projected corners. Focus stays on the starting plane. No tracking, copied animation, occlusion tests, silhouette detection, instancing or compositor crop support.

## Development

Run from the root with a clean Blender configuration.

```sh
blender -b --factory-startup --python-exit-code 1 -P tests/smoke.py
blender -b --factory-startup --python-exit-code 1 -P tests/example.py
```

The example rebuilds the scene in a background process and replaces the three PNG files under docs. The smoke test exercises 66 catalog choices, 147 frame samples, custom focal length and search selection. Tested headless on Linux with Blender 4.3.2. Interactive UI and other versions need verification.

Contributions should include an exact model variant, public specification link, stop type and test evidence. Keep catalog identifiers stable for saved scenes. Please report issues with Blender version, OS, steps and a minimal shareable scene.

Independent project by Neue Episteme. Inspired by [STAGES Lens Lab](https://github.com/STAGES-AI/lens-lab). No upstream source or assets bundled. Brand names identify equipment only. No manufacturer endorsement. Released under GPL-3.0-only. See [LICENSE](LICENSE).

## Lens Browser

Expand Lens Browser below Shot Compare. Filter by family, type terms such as `Helios 58`, select slot A, B or C and click a result. The list sorts by focal length. Generate a fresh comparison after changing a selection.

Gate defaults to the source camera. Choosing 36 mm, 25 mm or a custom width sets horizontal fit on the three copies. Output aspect ratio determines their vertical framing. These are generic gate widths. No brand-specific sensor calibration or lens coverage check is implied.
