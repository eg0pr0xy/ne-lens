"""Run in Blender background with factory startup."""
import bpy,sys,os,json,tempfile
from pathlib import Path
sys.path.insert(0,os.getcwd())
import ne_lens as ne
assert bpy.app.background and not bpy.data.filepath
ne.register()
ctx=bpy.context
original=ctx.scene
before=(original.camera,tuple(original.objects),original.frame_current)
assert bpy.ops.ne.create_stage()=={'FINISHED'}
s=ctx.scene
assert s!=original and s.ne_stage_head==ctx.active_object
assert s.frame_current==32 and len(s.ne_stage_head.data.polygons)==17684
assert before==(original.camera,tuple(original.objects),original.frame_current)
for f,dist in [(1,.85),(32,1.124),(72,1.86)]:
    assert bpy.ops.ne.stage_focus(mark=f)=={'FINISHED'}
    assert abs(s.camera.data.dof.focus_distance-dist)<.001
assert bpy.ops.ne.stage_focus(mark=32)=={'FINISHED'}
s.ne_destination=tempfile.mkdtemp(prefix='stage-')
s.ne_samples=int(os.getenv('NE_TEST_SAMPLES','4'))
state=(s.camera,s.ne_mode,len(s.objects),s.frame_current)
assert bpy.ops.ne.stage_proof()=={'FINISHED'}
assert state==(s.camera,s.ne_mode,len(s.objects),s.frame_current)
dest=Path(s.ne_last_folder)
print('OUTPUT',dest,flush=True)
d=json.loads((dest/'complete.json').read_text())
assert len(list(dest.glob('*.png')))==7
a,b,c,*dolly=d['shots']
assert abs(c['box_fraction']/a['box_fraction']-85/24)<.001
assert all(abs(r['box_fraction']-.65)<.001 for r in dolly)
assert all(abs(r['focus']-1.124)<.003 for r in (a,b,c))
assert bpy.ops.ne.compare_lenses()=={'FINISHED'}
file=dest/'NE_Lens_07_Stage.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(file),compress=True)
bpy.ops.wm.open_mainfile(filepath=str(file))
assert ctx.scene.ne_stage_camera and ctx.scene.ne_stage_head
assert len([im for im in bpy.data.images if im.packed_file])>=2
ne.unregister()
print('STAGE PASS')
