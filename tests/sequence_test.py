import os,sys,bpy,json,tempfile
from pathlib import Path
import numpy as np
sys.path.insert(0,os.getcwd())
import ne_lens as ne
from ne_lens import batch,optics
ne.register()
s=bpy.context.scene
s.ne_destination=tempfile.mkdtemp(prefix='ne-seq-')
assert bpy.ops.ne.queue(key='EMPTY')=={'FINISHED'} and not s.ne_queue
assert bpy.ops.ne.queue(key='DEFAULT')=={'FINISHED'} and len(s.ne_queue.split())==12
plate=np.zeros((101,151,4),np.float32)
plate[:,:,3]=1
plate[50,140,:3]=10
for key in ('SPIN','FIELD','BLUE'):
    s.ne_finish=key
    result,_=optics.process(s,plate)
    assert np.isfinite(result).all() and not np.array_equal(plate,result)
    if key=='BLUE': assert result[50,130,2]>result[50,130,0]
    s.ne_amount=0
    assert np.array_equal(optics.process(s,plate)[0],plate)
    s.ne_amount=1
with tempfile.TemporaryDirectory() as work:
    s.ne_input=work
    for i in [3,5]:
        batch.write(s,Path(work)/f'frame{i}.exr',plate)
    try: batch.sequence(s)
    except ValueError as exc: assert 'gap' in str(exc)
    else: raise AssertionError('gap accepted')
    batch.write(s,Path(work)/'frame4.exr',plate)
    d=batch.sequence(s)
    assert len(list(d.glob('*.exr')))==3
    assert np.array_equal(batch.read(d/'frame3.exr'),batch.read(d/'frame5.exr'))
if '--' in sys.argv:
    s.ne_input=sys.argv[-1]
    s.ne_finish='CUSTOM'
    s.ne_swirl=.75
    s.ne_streak=.55
    s.ne_edge=1.2
    assert bpy.ops.ne.batch(frames=True)=={'FINISHED'}
    dest=Path(s.ne_last_folder)
    print('OUTPUT',dest)
    assert len(list(dest.glob('*.exr')))==24
    assert json.loads((dest/'complete.json').read_text())['frames']==24
ne.unregister()
print('SEQUENCE PASS')
