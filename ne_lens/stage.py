# SPDX-License-Identifier: GPL-3.0-only
"""Standalone portrait stage. Asset attribution in stage_assets/CREDITS.md."""
from pathlib import Path
import math
import bpy
import bmesh
import numpy as np
from mathutils import Vector

ASSETS = Path(__file__).with_name('stage_assets')
CREDIT = 'Infinite, 3D Head Scan by Lee Perry-Smith • CC BY 3.0 • via three.js'


def material(name, color, rough=.42, metal=0, emission=0):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    b = m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emission:
        if hasattr(m.cycles,"emission_sampling"): m.cycles.emission_sampling="NONE"
        b.inputs['Emission Color'].default_value = (*color, 1)
        b.inputs['Emission Strength'].default_value = emission
    return m


def mesh(name, verts, faces):
    m = bpy.data.meshes.new(name)
    m.from_pydata(verts, [], faces)
    m.update()
    return m


def portrait():
    # Fixed buffer layout of the bundled glTF. Import only mesh and UVs.
    raw = (ASSETS/'LeePerrySmith.glb').read_bytes()
    start = int.from_bytes(raw[12:16], 'little') + 28
    tri = np.frombuffer(raw,'<u2',53052,start).reshape(-1,3)
    p = np.frombuffer(raw,'<f4',9279*3,start+106104).reshape(-1,3)
    uv = np.frombuffer(raw,'<f4',9279*2,start+328800).reshape(-1,2).copy()
    uv[:,1] = 1-uv[:,1]
    m = mesh('Infinite • Lee Perry-Smith',(p[:,[0,2,1]]*[.043,-.043,.043]).tolist(),tri.tolist())
    m.uv_layers.new().data.foreach_set('uv',uv[tri.ravel()].ravel())
    m.polygons.foreach_set('use_smooth',np.ones(len(tri),bool))
    skin = material('Portrait • skin',(.6,.4,.3),.42)
    tree = skin.node_tree
    bs = tree.nodes.get('Principled BSDF')
    # Skin: meter-scale subsurface transport and a restrained surface lobe.
    bs.inputs['Subsurface Weight'].default_value=.19
    bs.inputs['Subsurface Scale'].default_value=.00135
    bs.inputs['Subsurface Radius'].default_value=(1.,.44,.24)
    bs.inputs['Specular IOR Level'].default_value=.28
    micro=tree.nodes.new('ShaderNodeTexNoise')
    micro.location=(-840,-610)
    micro.inputs['Scale'].default_value=235
    micro.inputs['Detail'].default_value=2.
    rough=tree.nodes.new('ShaderNodeMapRange')
    rough.location=(-380,-600)
    rough.inputs['To Min'].default_value=.38
    rough.inputs['To Max'].default_value=.58
    tree.links.new(micro.outputs['Fac'],rough.inputs['Value'])
    tree.links.new(rough.outputs['Result'],bs.inputs['Roughness'])
    normal = tree.nodes.new('ShaderNodeNormalMap')
    normal.location=(-390,-220)
    normal.inputs['Strength'].default_value=.68
    tree.links.new(normal.outputs[0],bs.inputs['Normal'])
    for filename,is_normal in [('Map-COL.jpg',False),('Infinite-Level_02_Tangent_SmoothUV.jpg',True)]:
        tex = tree.nodes.new('ShaderNodeTexImage')
        tex.location=(-820,-220 if is_normal else 200)
        tex.image=bpy.data.images.load(str(ASSETS/filename),check_existing=False)
        if is_normal:
            tex.image.colorspace_settings.name='Non-Color'
        tex.image.pack()
        tree.links.new(tex.outputs['Color'],normal.inputs['Color'] if is_normal else bs.inputs['Base Color'])
    m.materials.append(skin)
    return m


def chart_mesh(white,black):
    verts,faces=[],[]
    def poly(points,y=-.0002):
        i=len(verts)
        verts.extend((x,y,z) for x,z in points)
        faces.append(tuple(range(i,len(verts))))
    poly([(-.145,-.143),(.145,-.143),(.145,.143),(-.145,.143)],0)
    def ray(i):
        t=i*math.pi/48
        return (.096*math.cos(t),.027+.096*math.sin(t))
    for i in range(0,96,2):
        poly([(0,.027),ray(i),ray(i+1)])
    for i,count in enumerate((4,8,12,16,24)):
        for j in range(count):
            x=-.13+i*.054+j*.048/count
            w=.024/count
            poly([(x,-.124),(x+w,-.124),(x+w,-.088),(x,-.088)])
    for x in (-.122,.122):
        poly([(x-.009,-.058),(x+.008,-.058),(x+.014,.119),(x-.003,.119)])
    m=mesh('Relative focus chart',verts,faces)
    m.materials.append(white)
    m.materials.append(black)
    for f in list(m.polygons)[1:]:
        f.material_index=1
    return m


def create(ctx):
    s=bpy.data.scenes.new('NE LENS • Portrait stage')
    s['ne_credits']=CREDIT
    s['ne_stage']=True
    s.world=bpy.data.worlds.new('Stage night')
    s.world.color=(.013,.018,.036)
    s.render.engine='CYCLES'
    s.cycles.samples=48
    s.cycles.max_bounces=5
    s.cycles.diffuse_bounces=1
    s.cycles.sample_clamp_indirect=2
    s.cycles.use_denoising=False
    s.render.resolution_x,s.render.resolution_y=1280,720
    s.render.resolution_percentage=100
    s.render.fps=24
    s.frame_start,s.frame_end=1,72
    s.unit_settings.system='METRIC'
    s.ne_gate='36'
    s.ne_iris='COMMON'
    s.ne_fstop=1.8
    s.ne_id_a,s.ne_id_b,s.ne_id_c='L4_24','L3_50','L6_85'
    def add(name,data,pos):
        obj=bpy.data.objects.new(name,data)
        s.collection.objects.link(obj)
        obj.location=pos
        return obj
    def shape(name,pos,size,mat,sphere=False):
        bm=bmesh.new()
        if sphere:
            bmesh.ops.create_uvsphere(bm,u_segments=48,v_segments=24,radius=1)
            for f in bm.faces:
                f.smooth=True
        else:
            bmesh.ops.create_cube(bm,size=1)
        m=bpy.data.meshes.new(name)
        bm.to_mesh(m)
        bm.free()
        m.materials.append(mat)
        obj=add(name,m,pos)
        obj.scale=size
        return obj
    def lamp(name,pos,target,color,power,size):
        d=bpy.data.lights.new(name,'AREA')
        d.color=color
        d.energy=power
        d.size=size
        ob=add(name,d,pos)
        ob.rotation_euler=(Vector(target)-ob.location).to_track_quat('-Z','Y').to_euler()
    slate=material('Slate',(.012,.021,.032),.35,.24)
    brass=material('Brass',(.72,.36,.09),.18,1)
    chrome=material('Chrome',(.65,.69,.76),.075,1)
    glass=material('Optical glass',(.89,.97,1),.04)
    glass.node_tree.nodes['Principled BSDF'].inputs['Transmission Weight'].default_value=1
    linen=material('Woven cloth',(.18,.024,.016),.8)
    tree=linen.node_tree
    tex=tree.nodes.new('ShaderNodeTexNoise')
    tex.inputs['Scale'].default_value=170
    bump=tree.nodes.new('ShaderNodeBump')
    bump.inputs['Distance'].default_value=.0008
    tree.links.new(tex.outputs['Fac'],bump.inputs['Height'])
    tree.links.new(bump.outputs['Normal'],tree.nodes['Principled BSDF'].inputs['Normal'])
    amber=material('Tungsten',(1,.24,.046),emission=14)
    cyan=material('Neon',(.025,.55,1),emission=7)
    bust=add('Portrait • Lee Perry-Smith',portrait(),(0,0,1.42))
    bust['credit']=CREDIT
    bust.rotation_euler.z=-.12
    shape('Table',(0,0,1.214),(3,2,.06),slate)
    shape('Plinth',(0,0,1.25),(.4,.25,.016),brass)
    for x,y,m,name in [(-.174,-.36,chrome,'Chrome'),(-.092,-.36,glass,'Glass'),(.176,-.36,linen,'Cloth')]:
        shape(name,(x,y,1.347),(.039,)*3,m,True)
        shape('Pedestal',(x,y,1.276),(.064,.064,.064),slate)
    add('Focus chart • 48 line pairs',chart_mesh(material('White',(.75,)*3),material('Black',(.004,)*3)),(.387,.65,1.451))
    shape('Wall',(0,3.8,1.5),(9,.1,5),slate)
    for i,y in enumerate((.32,1.1,2.1,3.4)):
        for side in (-1,1):
            x=side*(.42+.18*i)
            shape('Portal',(x,y,1.56),(.06,.12,3),slate)
            shape('Light strip',(x-side*.032,y-.067,1.54),(.009,.009,.68),cyan if side<0 else amber)
        shape('Beam',(0,y,1.93),(.9+.36*i,.1,.08),slate)
    for i in range(13):
        for j in range(2):
            x=(i-6)*.207
            if abs(x)<.41: continue
            shape('Practical',(x,2.62,1.35+.37*j+.045*math.sin(i*1.6)),(.008,)*3,amber if i%3 else cyan,True)
    lamp('Softbox',(-.48,-.52,1.93),(0,0,1.45),(1,.75,.55),7,.43)
    lamp('Rim',(.36,.34,1.81),(0,0,1.44),(.26,.64,1),8,.32)
    lamp('Fill',(.55,-.56,1.46),(0,0,1.45),(.62,.78,1),1.65,.52)
    lamp('Chart',(.55,.18,1.71),(.414,.65,1.45),(1,.89,.73),1.5,.3)
    data=bpy.data.cameras.new('50 mm • focus pull')
    c=add('NE • Rack focus',data,(0,-1.21,1.438))
    c.rotation_euler.x=math.pi/2
    data.sensor_fit='HORIZONTAL'
    data.sensor_width=36
    data.lens=50
    data.clip_start=.01
    data.dof.use_dof=True
    data.dof.aperture_fstop=1.8
    data.dof.aperture_blades=8
    s.camera=c
    s.ne_stage_camera=c
    s.ne_stage_head=bust
    for frame,dist,label in [(1,.85,'Foreground'),(10,.85,''),(26,1.124,'Portrait'),(44,1.124,''),(62,1.86,'Chart'),(72,1.86,'')]:
        data.dof.focus_distance=dist
        data.dof.keyframe_insert(data_path='focus_distance',frame=frame)
        if label:
            s.timeline_markers.new(label,frame=frame)
    data.dof.focus_distance=1.124
    ctx.window.scene=s
    s.frame_set(32)
    ctx.view_layer.objects.active=bust
    bust.select_set(True)
    ctx.view_layer.update()
    if ctx.space_data and ctx.space_data.type=='VIEW_3D':
        ctx.space_data.camera=c
        ctx.space_data.region_3d.view_perspective='CAMERA'
    return s


class NE_OT_stage(bpy.types.Operator):
    bl_idname='ne.create_stage'
    bl_label='Create portrait stage'
    bl_options={'REGISTER','UNDO'}

    @classmethod
    def poll(cls,ctx):
        return ctx.window is not None and ctx.mode=='OBJECT'

    def execute(self,ctx):
        create(ctx)
        return {'FINISHED'}


class NE_OT_stage_focus(bpy.types.Operator):
    bl_idname='ne.stage_focus'
    bl_label='View stage focus mark'
    mark:bpy.props.IntProperty(default=32)

    def execute(self,ctx):
        s=ctx.scene
        camera=s.ne_stage_camera
        if not camera or camera.name not in s.objects:
            self.report({'WARNING'},'Stage camera missing')
            return {'CANCELLED'}
        s.camera=camera
        s.frame_set(self.mark)
        if ctx.space_data and ctx.space_data.type=='VIEW_3D':
            ctx.space_data.camera=camera
            ctx.space_data.region_3d.view_perspective='CAMERA'
        return {'FINISHED'}


class NE_PT_stage(bpy.types.Panel):
    bl_space_type='VIEW_3D'
    bl_region_type='UI'
    bl_category='NE Lens'
    bl_label='Portrait stage'
    bl_order=3
    bl_options={'DEFAULT_CLOSED'}

    def draw(self,ctx):
        col=self.layout
        s=ctx.scene
        if not s.get('ne_stage'):
            col.operator('ne.create_stage',icon='SCENE_DATA')
            col.label(text='Creates a separate scene')
        else:
            col.label(text='50 mm  /  f1.8  /  24 fps')
            row=col.row(align=True)
            for name,frame in [('Near',1),('Face',32),('Chart',72)]:
                row.operator('ne.stage_focus',text=name).mark=frame
            col.label(text='Play frames 1–72 for rack focus')
            col.prop(s,'ne_destination')
            col.prop(s,'ne_samples')
            col.operator('ne.stage_proof',text='Render locked + dolly sheet')
            box=col.box()
            box.label(text='50 mm  /  f2  /  creative studies')
            box.prop(s,'ne_cat_eye')
            box.prop(s,'ne_study_finish',slider=True)
            box.prop(s,'ne_study_samples')
            box.operator('ne.pupil')
            box=col.box()
            box.label(text='Breathing  /  0.85 to 1.86 m')
            box.prop(s,'ne_breath')
            box.operator('ne.breathe')
            box.label(text='Face restores the original camera')
            col.label(text='Use scene selector to return')
        col.label(text='Scan by Lee Perry-Smith')
        col.operator('wm.url_open',text='CC BY 3.0',icon='URL').url='https://creativecommons.org/licenses/by/3.0/'


class NE_OT_stage_proof(bpy.types.Operator):
    bl_idname='ne.stage_proof'
    bl_label='Render stage comparison'
    bl_description='Render A/B/C twice at the current stage frame, using the stage camera'

    def execute(self,ctx):
        from . import batch
        s=ctx.scene
        if not s.ne_stage_camera or not s.ne_stage_head or any(
                obj.name not in s.objects for obj in (s.ne_stage_camera,s.ne_stage_head)):
            self.report({'ERROR'},'Stage camera or portrait missing')
            return {'CANCELLED'}
        if any(getattr(s,'ne_id_'+k)=='CUSTOM' for k in 'abc'):
            self.report({'ERROR'},'Use three catalog lenses for this sheet')
            return {'CANCELLED'}
        old=s.camera
        try:
            s.camera=s.ne_stage_camera
            path=batch.shootout(ctx,paired=True,stage=True)
            self.report({'INFO'},str(path))
        except (RuntimeError,ValueError,MemoryError,OSError) as exc:
            self.report({'ERROR'},str(exc))
            return {'CANCELLED'}
        finally:
            s.camera=old
        return {'FINISHED'}
