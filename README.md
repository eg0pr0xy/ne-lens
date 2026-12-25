![NE Lens — Neue Episteme, virtual cinematography](docs/cover.svg)

**Blender add-on　 /　 1.0.0 RC1**　 ·　 [Download installer ↓](https://github.com/eg0pr0xy/ne-lens/raw/refs/heads/main/docs/download/NE_Lens_1_0_0_rc1.zip)　 ·　 [Install](#install)　 ·　 [Field guide](docs/guide.md)

## What changes when you move the camera?

Compare three lenses from a fixed camera, then move the camera to match subject height. Watch how the blue pawn and the gold ring shift relative to the red pawn.

![24, 50 and 85 mm with a fixed camera above and matched framing below](docs/framing.jpg)

[User guide](docs/guide.md) · [Test results and limits](docs/verification.md) · [Lens references](ne_lens/lenses.json) · [Credits](ne_lens/stage_assets/CREDITS.md)

## Install

1. Use the installer **NE_Lens_1_0_0_rc1.zip**. To build it from source, extract the repository and run `python3 build.py` from its root. GitHub's automatic source ZIP has a different layout.
2. Disable and remove an older NE Lens installation before upgrading. In Blender 4.3.2 go to Edit → Preferences → Add-ons → Install from Disk, select the installer ZIP and enable NE Lens.
3. In the 3D Viewport press **N** and open **NE Lens**. The add-on works offline. The source buttons open external reference pages on request.

## First comparison

Select the default cube. Under **Shot Compare**, leave **Locked** selected and click **Create A / B / C**. Use A/B to toggle cameras. A longer focal length crops more tightly. Choose the original camera button before starting the next comparison.

Switch to **Dolly**, set 65% and repeat. NE Lens moves each camera until the mesh's projected bounding box fills that fraction of the frame height. Framing checks use the box before image processing. Switching views also changes the render camera. Each run creates a new collection.

**Export both rows in your own scene.** Select your mesh with the original render camera active. In **Shootout & Sequences**, choose Output and click **A / B / C • Fixed + Dolly**. You get six renders, Contact.png and complete.json. Manual focal lengths work too. The two rows share slot A’s iris shape.

| Tool | Try it |
|---|---|
| Lens Browser | Choose A, B or C and filter 66 entries. Switch between six reference cards per page, the last shootout and a compact list. The 32 framing previews are shared by focal length. |
| Portrait stage | Create a separate scene. Render frames 1, 32 and 72 to see focus shift from chrome and glass to the face and the chart. |
| Shootout & Sequences | Select twelve lenses, save a set and export a contact sheet. Process numbered PNG or EXR frames into a separate directory. |
| Lens DNA | Render with F12 and develop an opaque still into a new float image. Save it from the Image Editor. |

## Portrait showcase

![Portrait stage with locked and matched camera positions](docs/stage.jpg)

The stage includes a 72-frame rack focus, an optional breathing camera and three controlled 50 mm studies. The manufacturer names identify catalog references. Optical character is an artistic approximation. No physical lens samples have been calibrated. The test chart supports visual comparisons only.

**Infinite, 3D Head Scan by Lee Perry-Smith** via three.js, [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/). New shading, scene, lighting and cameras. See [asset credits](ne_lens/stage_assets/CREDITS.md) before sharing renders.

## Before production use

Tested in Blender 4.3.2 on Linux in background mode. Interactive layout and other Blender versions remain unverified. Long checks, renders and frame processing run synchronously. Start with a short range. Save Render Result before batch work.

## Development

Run `python3 check.py` with Blender on PATH or set the BLENDER environment variable to an executable. The runner builds an installer, checks it in a temporary profile and runs all eight test groups. For CPU timings run `blender -b --factory-startup -t 8 --python-exit-code 1 -P tests/bench.py`.

When contributing a catalog entry, include the exact variant, stop type and a public specification link. Keep existing identifiers stable for saved scenes. For issue reports include the operating system, Blender version, steps, expected result and a small scene you can share.

Independent project inspired by [STAGES Lens Lab](https://github.com/STAGES-AI/lens-lab). No STAGES code or assets included. No manufacturer endorsement. [GPL-3.0-only](LICENSE) for code. The head scan and textures retain their separate license.
