"""Generate 24 numbered EXRs for sequence and optics testing in a fresh Blender."""
from pathlib import Path
import tempfile
import runpy,bpy
ctx=runpy.run_path('tests/lamp_scene.py')
s,cams=ctx['s'],ctx['cams']
s.camera=cams[0]
s.render.resolution_x=512
s.render.resolution_y=320
s.cycles.samples=10
s.render.image_settings.file_format='OPEN_EXR'
s.render.image_settings.color_depth='16'
path=Path(tempfile.mkdtemp(prefix='ne-motion-'))
print('TEST INPUT',path,flush=True)
for f in range(1,25):
    s.frame_set(f)
    s.render.filepath=str(path/f'frame-{f:04d}.exr')
    bpy.ops.render.render(write_still=True)
