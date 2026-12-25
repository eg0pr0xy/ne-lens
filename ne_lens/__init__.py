# SPDX-License-Identifier: GPL-3.0-only
bl_info = {'name': 'NE Lens • Shot Compare', 'author': 'Neue Episteme', 'version': (1, 0, 0), 'warning': '1.0.0-rc.1 • Release candidate', 'blender': (4, 3, 0), 'location': 'View3D > Sidebar > NE Lens', 'category': 'Camera'}

import bpy, json
from . import optics, batch, studio, stage, pupil
from .catalog import LIB, OPTIONS, FAMILIES, GATES, label, selection, matches, gate_width
from .camera import corners, measure, build, audit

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
        layout.label(text=f'Assign to {s.ne_slot.upper()}   /   {len(s.ne_queue.split())} of 12 queued')
        studio.cards(layout,s,results)


class NE_PT_lens(bpy.types.Panel):
    bl_space_type='VIEW_3D'
    bl_region_type='UI'
    bl_category="NE Lens"
    bl_label="Shot Compare"
    bl_order=1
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
        active=ctx.active_object
        valid=bool(active and active.type=='MESH' and s.camera and s.camera.data.type=='PERSP' and not s.render.use_border)
        if not active or active.type!='MESH':
            col.label(text='Select a mesh',icon='INFO')
        elif not s.camera or s.camera.data.type!='PERSP':
            col.label(text='Set a perspective camera',icon='INFO')
        elif s.render.use_border:
            col.label(text='Disable render border',icon='INFO')
        else:
            col.label(text=active.name,icon='MESH_DATA')
        for k in 'abc':
            box=col.box()
            row=box.row(align=True)
            row.prop(s,'ne_id_'+k,text=k.upper())
            row.operator('ne.find_lens',text='',icon='VIEWZOOM').slot=k
            item=selection(s,k)
            if item:
                row.operator('wm.url_open',text='',icon='URL').url=item['source']

            else: box.prop(s,'ne_'+k,text='mm')
            if s.ne_iris != 'OFF': box.prop(s,'ne_shape_'+k)
        col.prop(s,'ne_gate',text='Gate')
        if s.ne_gate == 'CUSTOM':
            col.prop(s,'ne_width')
        col.prop(s,'ne_iris',text='')
        if s.ne_iris!='OFF': col.prop(s,'ne_fstop')
        if s.ne_iris=='PROXY': col.label(text="T as f is approximate",icon='INFO')
        action=col.row()
        action.enabled=valid
        action.operator('ne.compare_lenses',text='Create A / B / C',icon='CAMERA_DATA')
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
    S.ne_family = bpy.props.EnumProperty(update=studio.reset_page,items=[('ALL','All families','')] +
        [(f'L{i}', name, '') for i, name in enumerate(FAMILIES)])
    S.ne_query = bpy.props.StringProperty(name='Filter lenses',update=studio.reset_page)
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
