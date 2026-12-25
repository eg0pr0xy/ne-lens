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
