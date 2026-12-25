"""Small reproducible CPU benchmark. Invoke in a new factory-startup process."""
from pathlib import Path
import bpy,sys,os,time,json,statistics
import numpy as np
sys.path.insert(0,os.getcwd())
import ne_lens as ne
assert bpy.app.background and not bpy.data.filepath
ne.register()
s=bpy.context.scene
o=bpy.context.active_object
def measure(name,run,n=5):
    run()
    elapsed=[]
    for _ in range(n):
        start=time.perf_counter()
        run()
        elapsed.append(round(1000*(time.perf_counter()-start),3))
    print("BENCH",name,statistics.median(elapsed),elapsed,flush=True)
def compare():
    cams=ne.build(bpy.context,o)
    g=cams[0].users_collection[0]
    for c in cams:
        data=c.data
        bpy.data.objects.remove(c,do_unlink=True)
        bpy.data.cameras.remove(data)
    bpy.data.collections.remove(g)
for mode in ('FIXED','MATCH'):
    s.ne_mode=mode
    measure(mode,compare)
s.frame_end=49
cams=ne.build(bpy.context,o)
measure('audit147',lambda:ne.audit(s,cams,o),3)
plate=np.random.default_rng(42).random((360,640,4),dtype=np.float32)
plate[:,:,3]=1
for key in ('CLEAR','AMBER','SPIN'):
    s.ne_finish=key
    measure(key,lambda:ne.optics.process(s,plate),3)
ne.unregister()
