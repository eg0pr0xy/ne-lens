import runpy, bpy
ctx=runpy.run_path('tests/pawn_scene.py')
s,ne,o,mat=(ctx[k] for k in ('s','ne','o','mat'))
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
