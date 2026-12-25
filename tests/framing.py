"""Generate the six framing proofs and the optional bundled thumbnail atlas."""
import bpy, math, os, runpy
from pathlib import Path
ctx=runpy.run_path('tests/pawn_scene.py')
s,ne,o,mat=(ctx[k] for k in ('s','ne','o','mat'))
for obj in list(s.objects):
    if obj.type=='MESH' and obj!=o and obj.scale.z < .01:
        bpy.data.objects.remove(obj,do_unlink=True)
gold=mat('Brass',(1,.43,.045))
blue=mat('Blue',(.012,.18,.45))
for x,y,size,m in [(-1.28,-1.15,.62,blue),(1.72,2.1,1.35,gold),(-2.3,3,1.6,gold)]:
    piece=bpy.data.objects.new('Depth reference',o.data.copy())
    s.collection.objects.link(piece)
    piece.data.materials[0]=m
    piece.location=(x,y,0)
    piece.scale=(size,)*3
bpy.ops.mesh.primitive_torus_add(major_radius=1.48,minor_radius=.12,location=(0,5,1.55),rotation=(math.pi/2,0,0))
bpy.context.object.data.materials.append(gold)
s.camera.location=(0,-8.5,.915)
s.ne_gate='36'
s.ne_iris='OFF'
s.render.resolution_x=560
s.render.resolution_y=350
s.cycles.samples=64
s.ne_fill=65
bpy.context.view_layer.objects.active=o
bpy.context.view_layer.update()
dest=Path(os.environ['NE_FRAMES'])
dest.mkdir(parents=True,exist_ok=True)
original=s.camera
def render(cam,path):
    s.camera=cam
    s.render.filepath=str(path)
    bpy.ops.render.render(write_still=True)
    s.camera=original
for mode in ('FIXED','MATCH'):
    s.ne_mode=mode
    for cam in ne.build(bpy.context,o,['L4_24','L3_50','L6_85']):
        mm=int(cam.data.lens)
        print('PROOF',mode,mm,cam.data.dof.focus_distance,ne.measure(s,cam,ne.corners(o)))
        render(cam,dest/f'{mode}{mm}.png')
if os.getenv('NE_THUMBS'):
    s.ne_mode='FIXED'
    s.cycles.samples=12
    s.render.resolution_x=144
    s.render.resolution_y=90
    unique={p['mm']:k for k,p in ne.LIB.items()}
    for mm,key in unique.items():
        render(ne.build(bpy.context,o,[key]*3)[0],dest/f'{mm}.png')
