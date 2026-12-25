# SPDX-License-Identifier: GPL-3.0-only
bl_info = {'name': 'NE Lens • Shot Compare', 'author': 'Neue Episteme', 'version': (0, 8, 0), 'blender': (4, 3, 0), 'location': 'View3D > Sidebar > NE Lens', 'category': 'Camera'}

import bpy, json
from . import optics, batch, studio, stage, pupil
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

from pathlib import Path
LIB=json.loads(Path(__file__).with_name("lenses.json").read_text(encoding="utf8"))

def label(item):
    return "{name} {mm} mm {unit}{stop:g}".format(**item)

OPTIONS=[("CUSTOM","Custom mm","Manual focal length",0)]
for key,item in LIB.items():
    i,f=key[1:].split('_')
    OPTIONS.append((key,label(item),item['evidence']+" reference",10000*(int(i)+1)+int(f)))

def selection(scene,k):
    return LIB.get(getattr(scene,'ne_id_'+k))

def corners(obj):
    o=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    return [o.matrix_world @ Vector(v) for v in o.bound_box]

def measure(scene,cam,pts):
    p=[world_to_camera_view(scene,cam,v) for v in pts]
    if min(v.z for v in p)<=cam.data.clip_start or max(v.z for v in p)>=cam.data.clip_end:
        return dict(status="DEPTH")
    l,r=min(v.x for v in p),max(v.x for v in p)
    b,t=min(v.y for v in p),max(v.y for v in p)
    margin=min(l,b,1-r,1-t)
    return dict(height=t-b,center=[(l+r)/2,(b+t)/2],margin=margin,
                status="OUT" if margin < 0 else "EDGE" if margin<.05 else "OK")

def build(ctx,obj,profiles=None,mode=None):
    s=ctx.scene
    mode=mode or s.ne_mode
    if not s.camera or s.camera.data.type!='PERSP' or not obj or obj.type!='MESH':
        raise ValueError("Select a mesh and set a perspective camera")
    if s.render.use_border:
        raise ValueError("Disable render region first")
    src=s.camera.evaluated_get(ctx.evaluated_depsgraph_get())
    pts=corners(obj)
    center=sum(pts,Vector())/8
    rot=src.matrix_world.to_quaternion()
    back=rot @ Vector((0,0,1))
    offsets=[(v-center).dot(back) for v in pts]
    group=bpy.data.collections.new("NE • "+obj.name)
    s.collection.children.link(group)
    made=[]
    try:
        for idx,k in enumerate('abc'):
            key=profiles[idx] if profiles else getattr(s,'ne_id_'+k)
            item=LIB.get(key)
            mm=item['mm'] if item else getattr(s,'ne_'+k)
            data=bpy.data.cameras.new("NE %g mm"%mm)
            cam=bpy.data.objects.new(data.name,data)
            group.objects.link(cam)
            made.append(cam)
            for attr in ('sensor_width','sensor_height','sensor_fit','clip_start','clip_end'):
                setattr(data,attr,getattr(src.data,attr))
            width = gate_width(s)
            if width is not None:
                data.sensor_fit = 'HORIZONTAL'
                data.sensor_width = width
            data.lens=mm
            cam.name=k.upper()+" • "+(label(item) if item else "%g mm"%mm)
            cam["ne_profile"]=key
            cam["ne_mode"]=mode
            cam.rotation_mode='QUATERNION'
            cam.rotation_quaternion=rot
            lo=max(offsets)+data.clip_start+1e-5
            hi=min(offsets)+data.clip_end-1e-4
            def place(d):
                cam.location=center+back*d
                ctx.view_layer.update()
                return measure(s,cam,pts).get('height',0)
            if mode=='FIXED':
                cam.location=src.matrix_world.translation
                data.shift_x=src.data.shift_x
                data.shift_y=src.data.shift_y
                hi=(cam.location-center).dot(back)
                if hi<=0: raise ValueError("Subject behind camera")
            else:
                goal=s.ne_fill/100
                if lo>=hi or place(lo)<goal:
                    raise ValueError("Check subject height and clipping range")
                for _ in range(32):
                    mid=(lo+hi)/2
                    if place(mid)>goal: lo=mid
                    else: hi=mid
                if abs(place(hi)-goal)>.0001:
                    raise ValueError("Cannot match height within clipping range")
            data.dof.use_dof=s.ne_iris!='OFF'
            data.dof.aperture_fstop=item['stop'] if item and s.ne_iris=='PROXY' else s.ne_fstop
            if obj == s.ne_stage_head:
                face = obj.matrix_world @ Vector((0,-.086, .067))
                hi = max(data.clip_start,(cam.location-face).dot(back))
            data.dof.focus_distance=hi
            shape = s.ne_shape_a if profiles else getattr(s,'ne_shape_'+k)
            data.dof.aperture_blades, data.dof.aperture_ratio = optics.LOOKS[shape][1:3]
            cam['ne_shape'] = shape
            ctx.view_layer.update()
            framing=measure(s,cam,pts)
            cam['ne_box']=framing.get('height',-1.)
            cam['ne_status']=framing['status']
            cam['ne_iris_mode']=s.ne_iris
            cam["ne_target"]=obj
            cam["ne_frame"]=s.frame_current
        return made
    except Exception:
        for cam in made:
            data=cam.data
            bpy.data.objects.remove(cam,do_unlink=True)
            bpy.data.cameras.remove(data)
        bpy.data.collections.remove(group)
        raise

def audit(s,cams,obj):
    start,sub=s.frame_current,s.frame_subframe
    rows=[]
    try:
        for f in range(s.frame_start,s.frame_end+1):
            s.frame_set(f)
            pts=corners(obj)
            for cam in cams:
                c=cam.evaluated_get(bpy.context.evaluated_depsgraph_get())
                rows.append(dict(frame=f,camera=cam.name,mm=c.data.lens,
                                 sensor_width_mm=c.data.sensor_width, sensor_fit=c.data.sensor_fit,
                                 profile=cam.get('ne_profile'),mode=cam.get('ne_mode'),
                                 iris_shape=cam.get('ne_shape','CLEAR'),
                                 f_number=c.data.dof.aperture_fstop if c.data.dof.use_dof else None,
                                 focus_bu=c.data.dof.focus_distance,
                                 **measure(s,c,pts)))
    finally:
        s.frame_set(start,subframe=sub)
    return rows

class NE_OT_find(bpy.types.Operator):
    bl_idname="ne.find_lens"
    bl_label="Search lens references"
    bl_property="choice"
    bl_options={'UNDO'}
    slot:bpy.props.EnumProperty(items=[(k,k.upper(),"") for k in "abc"])
    choice:bpy.props.EnumProperty(items=OPTIONS)
    def invoke(self,ctx,event):
        ctx.window_manager.invoke_search_popup(self)
        return {'RUNNING_MODAL'}
    def execute(self,ctx):
        setattr(ctx.scene,'ne_id_'+self.slot,self.choice)
        return {'FINISHED'}

class NE_OT_compare(bpy.types.Operator):
    bl_idname="ne.compare_lenses"
    bl_label="Create comparison"
    bl_options={'REGISTER','UNDO'}
    def execute(self,ctx):
        try: cams=build(ctx,ctx.active_object)
        except ValueError as e:
            self.report({'ERROR'},str(e))
            return {'CANCELLED'}
        ctx.scene.ne_group=cams[0].users_collection[0]
        ctx.scene.ne_source=ctx.scene.camera
        ctx.scene.ne_result=""
        return {'FINISHED'}

class NE_OT_switch(bpy.types.Operator):
    bl_idname="ne.switch_lens"
    bl_label="Switch camera"
    bl_options={'UNDO'}
    camera_name:bpy.props.StringProperty()
    def execute(self,ctx):
        cam=ctx.scene.objects.get(self.camera_name)
        if not cam or cam.type!='CAMERA': return {'CANCELLED'}
        ctx.scene.camera=cam
        if ctx.space_data and ctx.space_data.type=='VIEW_3D':
            ctx.space_data.camera=cam
            ctx.space_data.region_3d.view_perspective='CAMERA'
        return {'FINISHED'}

def variants(s):
    return [c for c in s.ne_group.objects if c.type=='CAMERA' and c.get('ne_target') and c.name in s.objects] if s.ne_group else []

class NE_OT_audit(bpy.types.Operator):
    bl_idname="ne.audit_lenses"
    bl_label="Check frame range"
    def execute(self,ctx):
        s=ctx.scene
        cams=variants(s)
        if not cams: return {'CANCELLED'}
        obj=cams[0]['ne_target']
        if obj.name not in s.objects or s.render.use_border:
            self.report({'ERROR'},"Missing subject or render border enabled")
            return {'CANCELLED'}
        rows=audit(s,cams,obj)
        report=bpy.data.texts.new("NE Shot Report.json")
        report.write(json.dumps(dict(schema=2,target=obj.name,
            profiles={c.name:LIB.get(c.get('ne_profile')) for c in cams},
            iris_mode={c.name:c.get('ne_iris_mode') for c in cams},rows=rows),indent=2))
        summary=[]
        for c in cams:
            a=[r for r in rows if r['camera']==c.name]
            bad=[r for r in a if r['status'] in ('OUT','DEPTH')]
            edge=sum(r['status']=='EDGE' for r in a)
            summary.append("%g mm • %d clipped • %d near edge"%(c.data.lens,len(bad),edge))
            if bad: summary.append("First clip at frame %d"%bad[0]['frame'])
        s.ne_result="\n".join(summary+[report.name])
        return {'FINISHED'}

FAMILIES = ["ARRI Signature", "ARRI / ZEISS Master", "ARRI / ZEISS Ultra",
            "RED Pro", "Canon K35", "ZEISS Super Speed", "Soviet vintage"]
GATES = [('SOURCE', 'Use source camera', 'Preserve sensor fit and dimensions'),
         ('36', '36 mm width', 'Horizontal fit'),
         ('25', '25 mm width', 'Horizontal fit'),
         ('CUSTOM', 'Custom width', 'Horizontal fit'),
         ('27.99','ARRI ALEXA 35 • 27.99 mm','4.6K open gate width'),
         ('36.70','ARRI ALEXA Mini LF • 36.70 mm','4.5K open gate width'),
         ('27.03','RED KOMODO 6K • 27.03 mm','Sensor width'),
         ('40.96','RED V-RAPTOR 8K VV • 40.96 mm','Sensor width')]


def matches(scene):
    terms = scene.ne_query.casefold().split()
    return sorted(((key, item) for key, item in LIB.items()
                   if (scene.ne_family == 'ALL' or key.split('_')[0] == scene.ne_family)
                   and (scene.ne_shelf=='ALL' or
                        (scene.ne_shelf=='FAV' and key in scene.ne_stars.split()) or
                        (scene.ne_shelf=='OLD' and key.startswith(('L4_', 'L5_', 'L6_'))) or
                        (scene.ne_shelf=='MOD' and key.startswith(('L0_', 'L1_', 'L2_', 'L3_'))))
                   and all(t in label(item).casefold() for t in terms)),
                  key=lambda pair: pair[1]['mm'])


def gate_width(scene):
    if scene.ne_gate == 'SOURCE':
        return None
    if scene.ne_gate == 'CUSTOM':
        return scene.ne_width
    return float(scene.ne_gate)


class NE_PT_browser(bpy.types.Panel):
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'NE Lens'
    bl_label = 'Lens Browser'
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, ctx):
        s = ctx.scene
        layout = self.layout
        layout.prop(s,'ne_shelf',text='')
        layout.prop(s, 'ne_family', text='')
        layout.prop(s, 'ne_query', text='', icon='VIEWZOOM')
        layout.prop(s, 'ne_slot', expand=True)
        results = matches(s)
        layout.label(text=f'{len(results)} matches • choose a lens')
        studio.cards(layout,s,results)
        for key, item in results:
            row = layout.row(align=True)
            op=row.operator('ne.library',text='',icon='SOLO_ON' if key in s.ne_stars.split() else 'SOLO_OFF')
            op.action,op.key='FAVORITE',key
            queued=key in s.ne_queue.split()
            row.operator('ne.queue',text='',icon='CHECKBOX_HLT' if queued else 'CHECKBOX_DEHLT').key=key
            selected = getattr(s, 'ne_id_' + s.ne_slot) == key
            row.operator_context = 'EXEC_DEFAULT'
            op = row.operator('ne.find_lens', text=label(item), depress=selected)
            op.slot = s.ne_slot
            op.choice = key
            row.operator('wm.url_open', text='', icon='URL').url = item['source']


class NE_PT_lens(bpy.types.Panel):
    bl_space_type='VIEW_3D'
    bl_region_type='UI'
    bl_category="NE Lens"
    bl_label="NE LENS    /    08     Shot Compare"
    def draw(self,ctx):
        s=ctx.scene
        col=self.layout
        mode=col.box()
        mode.prop(s,'ne_mode',text='')
        if s.ne_mode=='MATCH':
            mode.label(text='Camera moves • box size held')
            mode.prop(s,'ne_fill',slider=True)
        else:
            mode.label(text='Camera stays • framing changes')
        col.label(text="Select a mesh as subject")
        for k in 'abc':
            box=col.box()
            row=box.row(align=True)
            row.prop(s,'ne_id_'+k,text=k.upper())
            row.operator('ne.find_lens',text='',icon='VIEWZOOM').slot=k
            item=selection(s,k)
            if item:
                row.operator('wm.url_open',text='',icon='URL').url=item['source']
                box.label(text=label(item))
            else: box.prop(s,'ne_'+k,text='mm')
            if s.ne_iris != 'OFF': box.prop(s,'ne_shape_'+k)
        col.prop(s,'ne_gate',text='Gate')
        if s.ne_gate == 'CUSTOM':
            col.prop(s,'ne_width')
        col.prop(s,'ne_iris',text='')
        if s.ne_iris!='OFF': col.prop(s,'ne_fstop')
        if s.ne_iris=='PROXY': col.label(text="T as f is approximate",icon='INFO')
        col.operator("ne.compare_lenses")
        cams=variants(s)
        if cams:
            col.label(text=cams[0]['ne_target'].name+' / '+cams[0].get('ne_mode',''))
            col.label(text='At creation • box / focus in BU')
            for c in cams:
                h=c.get('ne_box',-1)
                if h>=0:
                    col.label(text=f"{c.name[0]}    {h:.0%}    /    {c.data.dof.focus_distance:.2f} BU    {c.get('ne_status','')}")
                else:
                    col.label(text=c.name[0]+'    Check clipping')
            if len(cams)>=2:
                target=cams[1] if s.camera==cams[0] else cams[0]
                col.operator('ne.switch_lens',text='A / B    •    Switch to '+target.name[0]).camera_name=target.name
            for c in [s.ne_source]+cams:
                if c:
                    op=col.operator('ne.switch_lens',text=c.name,depress=s.camera==c)
                    op.camera_name=c.name
            col.label(text="Frames %d – %d"%(s.frame_start,s.frame_end))
            col.operator("ne.audit_lenses")
            for line in s.ne_result.splitlines(): col.label(text=line)

classes=(pupil.NE_OT_breathe,pupil.NE_OT_pupil,stage.NE_OT_stage,stage.NE_OT_stage_focus,stage.NE_OT_stage_proof,stage.NE_PT_stage,NE_OT_find,NE_OT_compare,NE_OT_switch,NE_OT_audit,NE_PT_lens,NE_PT_browser)
def register():
    optics.register()
    batch.register()
    studio.register()
    for cls in classes: bpy.utils.register_class(cls)
    S=bpy.types.Scene
    for k,n in zip('abc',(24,50,85)):
        setattr(S,'ne_'+k,bpy.props.FloatProperty(name="mm",default=n,min=1,max=1000,precision=1))
    for k,key in zip('abc',('L0_25','L3_50','L6_85')):
        setattr(S,'ne_id_'+k,bpy.props.EnumProperty(name="Lens",items=OPTIONS,default=key))
    S.ne_breath=bpy.props.FloatProperty(name='Near change %',min=-12,max=12,default=4)
    S.ne_cat_eye=bpy.props.BoolProperty(name='Off-axis pupil clipping',default=True)
    S.ne_study_finish=bpy.props.FloatProperty(name='Creative finish',min=0,max=1,default=1)
    S.ne_study_samples=bpy.props.IntProperty(name='Study samples',default=32,min=1,max=512)
    S.ne_stage_head=bpy.props.PointerProperty(type=bpy.types.Object)
    S.ne_stage_camera=bpy.props.PointerProperty(type=bpy.types.Object)
    S.ne_gate = bpy.props.EnumProperty(items=GATES)
    S.ne_width = bpy.props.FloatProperty(name='Width (mm)', default=36, min=1, max=100)
    S.ne_family = bpy.props.EnumProperty(items=[('ALL','All families','')] +
        [(f'L{i}', name, '') for i, name in enumerate(FAMILIES)])
    S.ne_query = bpy.props.StringProperty(name='Filter lenses')
    S.ne_slot = bpy.props.EnumProperty(items=[(k, k.upper(), '') for k in 'abc'])
    S.ne_mode=bpy.props.EnumProperty(name='Position',default='FIXED',items=[
        ('MATCH','Dolly • match box height','Dolly along optical axis and recenter'),
        ('FIXED','Locked • compare focal lengths','Keep source position, orientation and shift')])
    S.ne_iris=bpy.props.EnumProperty(name='Depth of field',items=[
        ('OFF','DOF off','Geometric comparison'),
        ('COMMON','Shared f-number','Creative setting, unrestricted'),
        ('PROXY','Wide open (approx.)','Use listed number, custom uses fallback')])
    S.ne_fstop=bpy.props.FloatProperty(name='Shared / fallback f',default=2.8,min=.1,max=64)
    S.ne_fill=bpy.props.FloatProperty(name="Frame height %",default=65,min=1,max=99)
    S.ne_group=bpy.props.PointerProperty(type=bpy.types.Collection)
    S.ne_source=bpy.props.PointerProperty(type=bpy.types.Object)
    S.ne_result=bpy.props.StringProperty()
def unregister():
    studio.unregister()
    batch.unregister()
    optics.unregister()
    for k in ('breath','cat_eye','study_finish','study_samples','stage_head','stage_camera','gate','width','family','query','slot','id_a','id_b','id_c','mode','iris','fstop','a','b','c','fill','group','source','result'): delattr(bpy.types.Scene,'ne_'+k)
    for cls in reversed(classes): bpy.utils.unregister_class(cls)
