"""Run in a clean Blender background session from the repository root."""
import sys,os,json,tempfile,bpy
from pathlib import Path
import numpy as np
sys.path.insert(0,os.getcwd())
import ne_lens as ne
from ne_lens import pupil,batch
assert bpy.app.background and not bpy.data.filepath
ne.register()
ctx=bpy.context
s=ne.stage.create(ctx)
src=s.camera
for pct in (-4,0,4):
    s.ne_breath=pct
    assert bpy.ops.ne.breathe()=={'FINISHED'}
    assert s.frame_current==32 and s.camera!=src
    for f,d in [(1,.85),(32,1.124),(72,1.86)]:
        s.frame_set(f)
        assert abs(s.camera.data.dof.focus_distance-d)<.001
        assert abs(s.camera.data.lens-pupil.focal_length(d,pct))<.001
        assert src.data.lens==50
    assert bpy.ops.ne.stage_focus(mark=32)=={'FINISHED'} and s.camera==src
def state():
    return (s.camera,s.frame_current,s.render.filepath,
            *(len(getattr(bpy.data,k)) for k in ('objects','meshes','materials','cameras','scenes')))
before=state()
s.ne_destination=tempfile.mkdtemp(prefix='test-pupil-')
s.ne_study_samples=4
s.ne_study_finish=0.
for enabled in (False,True):
    s.ne_cat_eye=enabled
    assert bpy.ops.ne.pupil()=={'FINISHED'}
    assert before==state()
    path=Path(s.ne_last_folder)
    manifest=json.loads((path/'complete.json').read_text())
    assert len(manifest['studies'])==3 and not manifest['calibrated']
    assert all(r['k1']==0 for r in manifest['studies'])
    pixels=batch.read(path/'VINTAGE-pupil.exr')
    assert np.isfinite(pixels).all()
    if not enabled:
        control=pixels
    else:
        assert np.mean(abs(pixels[:,:70,:3]-control[:,:70,:3]))>.001
        assert np.mean(abs(pixels[176:184,316:324,:3]-control[176:184,316:324,:3]))<.001
print('PUPIL PASS')
ne.unregister()
