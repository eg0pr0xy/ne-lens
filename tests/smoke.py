import os,sys,bpy
sys.path.insert(0,os.getcwd())
import ne_lens as ne
ne.register()
s=bpy.context.scene
o=bpy.data.objects["Cube"]
s.frame_end=49
s.frame_set(1)
o.keyframe_insert('location')
o.location.x=5
o.keyframe_insert('location',frame=49)
s.frame_set(1)
orig=s.camera
s.ne_mode='MATCH'
assert bpy.ops.ne.compare_lenses()=={'FINISHED'}
cams=ne.variants(s)
assert len(cams)==3 and s.camera==orig
rows=ne.audit(s,cams,o)
print(rows[:3])
assert len(rows)==147 and all(abs(r["height"]-.65)<.0001 for r in rows[:3])
assert rows[-1]['status']=='OUT' and s.frame_current==1
bpy.ops.ne.audit_lenses()
print(s.ne_result)
assert len(ne.LIB)==66
s.ne_mode='FIXED'
s.ne_iris='PROXY'
for i in range(0,66,3):
    for k,key in zip('abc',list(ne.LIB)[i:i+3]): setattr(s,'ne_id_'+k,key)
    for cam in ne.build(bpy.context,o):
        item=ne.LIB[cam['ne_profile']]
        assert (cam.location-orig.location).length<1e-5
        assert cam.data.lens==item['mm'] and abs(cam.data.dof.aperture_fstop-item['stop'])<1e-5
s.ne_id_a='CUSTOM'
s.ne_a=31
assert ne.build(bpy.context,o)[0].data.lens==31
assert orig.data.lens==50
assert bpy.ops.ne.find_lens(slot="b",choice="L6_58")=={"FINISHED"} and s.ne_id_b=="L6_58"
assert len(ne.matches(s)) == 66
for i, count in enumerate([16,13,15,6,6,5,5]):
    s.ne_family = f'L{i}'
    assert len(ne.matches(s)) == count
s.ne_query = "58 helios"
assert [key for key, _ in ne.matches(s)] == ["L6_58"]
s.ne_family = "L3"
assert ne.matches(s) == []
s.ne_mode = "MATCH"
for gate, width in [('25',25),('36',36),('CUSTOM',28.5)]:
    s.ne_gate = gate
    s.ne_width = 28.5
    for cam in ne.build(bpy.context,o):
        assert cam.data.sensor_width == width
        assert cam.data.sensor_fit == 'HORIZONTAL'
        assert abs(ne.measure(s,cam,ne.corners(o))['height']-.65)<.0001
assert orig.data.sensor_fit == "AUTO"
ne.unregister()
print("PASS")
