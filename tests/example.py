import runpy,os,bpy
ctx=runpy.run_path('tests/pawn_scene.py')
s,ne=ctx['s'],ctx['ne']
s.ne_mode='MATCH'
bpy.ops.ne.compare_lenses()
bpy.ops.ne.audit_lenses()
print(s.ne_result)
for cam in ne.variants(s):
    s.camera=cam
    s.render.filepath=os.path.abspath('docs/lens%d.png'%cam.data.lens)
    bpy.ops.render.render(write_still=True)
