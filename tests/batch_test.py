from pathlib import Path
import tempfile,json
import runpy,os,bpy
s=runpy.run_path('tests/pawn_scene.py')['s']
from ne_lens import batch
s.ne_destination=tempfile.mkdtemp(prefix='ne-qa-')
s.render.use_file_extension=False
s.ne_samples=int(os.getenv('NE_TEST_SAMPLES','12'))
s.render.resolution_y=350
s.ne_finish='CLEAR'
state=lambda: (s.camera.name, s.render.filepath, s.frame_current, s.render.resolution_x,
               len(bpy.data.cameras),len(bpy.data.collections),len(bpy.data.scenes),s.ne_id_a)
start=state()
assert bpy.ops.ne.batch(frames=False)=={'FINISHED'}
dest=Path(s.ne_last_folder)
print('OUTPUT',dest)
assert len(list(dest.glob('*.png')))==13
assert len(json.loads((dest/'complete.json').read_text())['shots'])==12
assert start==state()
print('SHOOTOUT PASS')
s.ne_id_a='CUSTOM'
s.ne_a=24
s.ne_fill=65
start=state()
assert bpy.ops.ne.batch(paired=True)=={'FINISHED'}
paired=Path(s.ne_last_folder)
assert paired!=dest and len(list(paired.glob('*.png')))==7
manifest=json.loads((paired/'complete.json').read_text())
shots=manifest['shots']
assert manifest['mode']=='PAIRED' and not manifest['credit']
assert [r['focal_mm'] for r in shots]==[24,50,85]*2
assert [r['mode'] for r in shots]==['FIXED']*3+['MATCH']*3
assert len({tuple(r['position']) for r in shots[:3]})==1
assert shots[0]['box_fraction']<shots[1]['box_fraction']<shots[2]['box_fraction']
assert all(abs(r['box_fraction']-.65)<.0001 for r in shots[3:])
assert len({tuple(r['position']) for r in shots[3:]})==3
assert start==state()
print('PAIRED PASS')
