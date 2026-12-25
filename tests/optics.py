"""Run from repository root in Blender background with factory startup."""
import os, sys, bpy
import numpy as np
from pathlib import Path
sys.path.insert(0,os.getcwd())
import ne_lens as ne
from ne_lens import optics
if not bpy.app.background or bpy.data.filepath:
    raise RuntimeError('Use a clean background startup')
plate=np.ones((101,151,4),dtype=np.float32)
assert np.array_equal(plate,optics.develop(plate,0,0,0,0))
v=optics.develop(plate,0,0,2,0)
assert v[0,0,0]==.25 and v[50,75,0]==1
assert optics.develop(plate,0,0,0,.2)[50,75,0]>1
grid=plate.copy()
grid[:,::5,:3]=0
assert not np.array_equal(grid,optics.develop(grid,.05,0,0,0))
rgb=optics.develop(grid,0,.01,0,0)
assert np.any(rgb[:,:,0]!=rgb[:,:,2])
plate[1,2,3]=0
try:
    optics.develop(plate,0,0,0,0)
except ValueError:
    pass
else:
    raise AssertionError('alpha accepted')
example=Path('tests/example.py').read_text()
exec(example.split('bpy.ops.ne.compare_lenses()')[0])
s.render.resolution_x=560
s.render.resolution_y=480
s.cycles.samples=96
s.camera.location.y=-4.1
s.ne_mode='FIXED'
s.ne_iris='COMMON'
s.ne_fstop=1.2
for k,shape in zip('abc',('CLEAR','OVAL','TRI')):
    setattr(s,'ne_shape_'+k,shape)
    setattr(s,'ne_id_'+k,'L3_50')
cams=ne.build(bpy.context,o)
assert [c.data.dof.aperture_blades for c in cams]==[0,8,3]
assert abs(cams[1].data.dof.aperture_ratio-1.65)<1e-5
em=mat('Lamp',(1,.6,.2))
em.use_nodes=True
bsdf=em.node_tree.nodes.get('Principled BSDF')
bsdf.inputs['Emission Color'].default_value=(1,.45,.12,1)
bsdf.inputs['Emission Strength'].default_value=25
for x in (-2.4,-1.7,-.5,.5,1.7,2.4):
    for z in (1.3,2.2):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.035,location=(x,5,z))
        bpy.context.object.data.materials.append(em)
s.camera=cams[0]
fmt=s.render.image_settings
original=(fmt.file_format,fmt.color_mode,fmt.color_depth,fmt.exr_codec)
bpy.ops.render.render()
before=optics.render_pixels(s)
count=len(bpy.data.scenes)
for key in ('CLEAR','AMBER','OVAL','TRI','CUSTOM'):
    s.ne_finish=key
    assert bpy.ops.ne.develop()=={'FINISHED'}
    im=bpy.data.images[s.ne_output]
    buf=np.empty(before.size,dtype=np.float32)
    im.pixels.foreach_get(buf)
    assert np.isfinite(buf).all()
    diff=np.abs(buf-before.ravel()).mean()
    print('DIFF',key,diff)
    assert diff==0 if key in ('CLEAR','CUSTOM') else diff>.005
    if key in ('CLEAR','AMBER','TRI'):
        im.save_render(os.path.abspath('docs/'+key+'.png'),scene=s)
assert len(bpy.data.scenes)==count and np.array_equal(before,optics.render_pixels(s))
assert original==(fmt.file_format,fmt.color_mode,fmt.color_depth,fmt.exr_codec)
s.cycles.samples=8
irises=[]
for cam in cams:
    s.camera=cam
    bpy.ops.render.render()
    irises.append(optics.render_pixels(s))
assert all(not np.array_equal(a,b) for a,b in zip(irises,irises[1:]))
ne.unregister()
print('OPTICS PASS')
