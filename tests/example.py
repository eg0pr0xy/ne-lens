import os,sys,bpy,math
if not bpy.app.background or bpy.data.filepath: raise RuntimeError("Run on factory startup in background only")
sys.path.insert(0,os.getcwd())
import ne_lens as ne
ne.register()
s=bpy.context.scene
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete()
s.render.engine='CYCLES'
s.cycles.samples=32
s.cycles.use_denoising=False
s.render.resolution_x=560
s.render.resolution_y=480
s.render.resolution_percentage=100
s.world.color=(.09,.11,.15)
def mat(name,color):
    m=bpy.data.materials.new(name)
    m.diffuse_color=(*color,1)
    return m
red=mat('Rust',(.7,.057,.018))
cream=mat('Stone',(.68,.53,.31))
dark=mat('Slate',(.025,.065,.09))
def block(x,y,z,a,b,c,m):
    bpy.ops.mesh.primitive_cube_add(location=(x,y,z))
    o=bpy.context.object
    o.scale=(a,b,c)
    o.data.materials.append(m)
block(0,1,-.1,18,18,.1,dark)
for y in [3,6,9]:
    for x in range(-10,11,2):
        block(x+1,y,2,.22,.35,2,cream)
    block(0,y,4.2,15,.35,.2,cream)
for x in range(-7,8):
    block(x,2,.002,.013,12,.002,cream)
for y in range(-6,13):block(0,y,.003,12,.013,.002,cream)
for x,y,z,p in [(-3,-2,5,850),(2,2,4,1250),(-2,7,3,750)]:
    bpy.ops.object.light_add(type='AREA',location=(x,y,z))
    l=bpy.context.object
    l.data.energy=p
    l.data.size=3
    l.rotation_euler=((__import__('mathutils').Vector((0,y+.5,1)))-l.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add(location=(0,-6,1),rotation=(math.pi/2,0,0))
s.camera=bpy.context.object
profile=[(.01,0),(.46,0),(.46,.13),(.36,.19),(.36,.24),(.29,.27),(.18,.67),(.17,.95),(.29,1.02),(.29,1.09),(.15,1.14)]+[(.36*math.cos(i*.1),1.47+.36*math.sin(i*.1)) for i in range(-11,16)]
vs=[(r*math.cos(i*math.pi/32),r*math.sin(i*math.pi/32),z) for r,z in profile for i in range(64)]
fs=[(j*64+i,j*64+(i+1)%64,j*64+(i+1)%64+64,j*64+i+64) for j in range(len(profile)-1) for i in range(64)]
mesh=bpy.data.meshes.new("Pawn")
mesh.from_pydata(vs,[],fs)
o=bpy.data.objects.new('Pawn',mesh)
s.collection.objects.link(o)
o.data.materials.append(red)
bpy.context.view_layer.objects.active=o
bpy.context.view_layer.update()
s.frame_end=49
o.keyframe_insert('location',frame=1)
o.location=(2,-1,0)
o.keyframe_insert('location',frame=49)
s.frame_set(1)
s.ne_iris="PROXY"
bpy.ops.ne.compare_lenses()
bpy.ops.ne.audit_lenses()
print(s.ne_result)
for cam in ne.variants(s):
    s.camera=cam
    s.render.filepath=os.path.abspath('docs/lens%d.png'%cam.data.lens)
    bpy.ops.render.render(write_still=True)
