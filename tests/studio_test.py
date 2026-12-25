"""Framing and scene persistence tests for Blender 4.3."""
import bpy,sys,os,tempfile
from pathlib import Path
sys.path.insert(0, os.getcwd())
import ne_lens as ne
if not bpy.app.background or bpy.data.filepath:
    raise RuntimeError('Run in a clean background process')
ne.register()
s=bpy.context.scene
assert s.ne_mode=='FIXED'
source=s.camera
s.ne_id_a,s.ne_id_b,s.ne_id_c='L4_24','L3_50','L6_85'
assert bpy.ops.ne.compare_lenses()=={'FINISHED'}
a,b,c=ne.variants(s)
assert all((cam.location-source.location).length<1e-5 for cam in [a,b,c])
assert abs(c['ne_box']/a['ne_box']-85/24)<1e-4
for cam in (a,b,a):
    assert bpy.ops.ne.switch_lens(camera_name=cam.name)=={'FINISHED'} and s.camera==cam
s.camera=source
s.ne_mode='MATCH'
for gate in ('27.99','36.70','27.03','40.96'):
    s.ne_gate=gate
    cams=ne.build(bpy.context,bpy.context.active_object)
    assert all(abs(cam.data.sensor_width-float(gate))<1e-4 and abs(cam['ne_box']-.65)<.0001 for cam in cams)
    assert cams[0].data.dof.focus_distance<cams[1].data.dof.focus_distance<cams[2].data.dof.focus_distance
assert bpy.ops.ne.library(action='FAVORITE',key='L6_58')=={'FINISHED'}
s.ne_shelf='FAV'
assert [k for k,_ in ne.matches(s)]==['L6_58']
s.ne_shelf='OLD'
assert len(ne.matches(s))==16
s.ne_shelf='MOD'
assert len(ne.matches(s))==50
s.ne_kit_name='Travel'
assert bpy.ops.ne.library(action='SAVE')=={'FINISHED'}
keys=s.ne_queue
s.ne_queue=''
with tempfile.TemporaryDirectory() as d:
    name=str(Path(d)/'travel.blend')
    bpy.ops.wm.save_as_mainfile(filepath=name)
    bpy.ops.wm.open_mainfile(filepath=name)
    s=bpy.context.scene
    assert s.ne_stars=='L6_58' and s.ne_mode=='MATCH'
    assert bpy.ops.ne.library(action='LOAD',key='Travel')=={'FINISHED'}
    assert s.ne_queue==keys
    assert bpy.ops.ne.library(action='REMOVE',key='Travel')=={'FINISHED'}
ne.studio.load_previews()
assert len(ne.studio.previews)==32
ne.unregister()
print('STUDIO PASS')
