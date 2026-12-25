"""Background acceptance on the installed ZIP with isolated user scripts."""
from pathlib import Path
import bpy,sys,os,json,tempfile,types
assert bpy.app.background and not bpy.data.filepath
archive=Path(sys.argv[-1]).resolve()
assert archive.is_file() and os.environ.get('BLENDER_USER_SCRIPTS')
assert bpy.ops.preferences.addon_install(filepath=str(archive))=={'FINISHED'}
assert bpy.ops.preferences.addon_enable(module='ne_lens')=={'FINISHED'}
import ne_lens as ne
assert Path(ne.__file__).resolve().is_relative_to(Path(os.environ['BLENDER_USER_SCRIPTS']).resolve())
assert ne.bl_info['version']==(1,0,0)
ctx=bpy.context
s=ctx.scene
ne.studio.load_previews()
icons=bpy.types.UILayout.bl_rna.functions['label'].parameters['icon'].enum_items
class Layout:
    """Validate draw branches and property bindings, without pretending to test pixels."""
    def __init__(self):
        self.ops=[]
    def prop(self,obj,key,**kw):
        assert key in obj.bl_rna.properties,key
    def box(self,**kw): return self
    row=box
    grid_flow=box
    def label(self,**kw):
        if kw.get('icon'): assert kw['icon'] in icons,kw
    template_icon=label
    def operator(self,name,**kw):
        self.label(**kw)
        section,op=name.split('.')
        rna=getattr(getattr(bpy.ops,section),op).get_rna_type()
        self.ops.append(name)
        class Check:
            def __setattr__(self,key,value):
                assert key in rna.properties,(name,key)
        return Check()
def draw(cls):
    p=types.SimpleNamespace(layout=Layout())
    cls.draw(p,ctx)
    return p.layout.ops
assert draw(ne.NE_PT_browser).count('ne.find_lens')==6
s.ne_page=11
assert draw(ne.NE_PT_browser).count('ne.find_lens')==6
s.ne_query='helios'
assert s.ne_page==1 and draw(ne.NE_PT_browser).count('ne.find_lens')==1
s.ne_query=''
s.ne_gallery='LIST'
assert draw(ne.NE_PT_browser).count('ne.find_lens')==12
s.ne_gallery='LAST'
assert draw(ne.NE_PT_browser).count('ne.find_lens')==0
for cls in (ne.NE_PT_lens,ne.stage.NE_PT_stage,ne.batch.NE_PT_batch,ne.optics.NE_PT_finish):
    draw(cls)
obj=ctx.active_object
s.ne_mode='MATCH'
s.ne_iris='PROXY'
s.ne_id_a='CUSTOM'
s.ne_gate='CUSTOM'
s.ne_finish='CUSTOM'
draw(ne.optics.NE_PT_finish)
for wh,fit in [((720,1280),'VERTICAL'),((1920,1080),'HORIZONTAL'),((360,360),'AUTO')]:
    s.render.resolution_x,s.render.resolution_y=wh
    s.ne_gate='SOURCE'
    s.camera.data.sensor_fit=fit
    obj.rotation_euler.z=.33
    ctx.view_layer.update()
    assert bpy.ops.ne.compare_lenses()=={'FINISHED'}
    assert all(abs(c['ne_box']-.65)<.0001 for c in ne.variants(s))
draw(ne.NE_PT_lens)
s.camera.data.clip_end=.4
before=(len(bpy.data.cameras),len(bpy.data.collections))
try:
    ne.build(ctx,obj)
except ValueError: pass
else: raise AssertionError('Unreachable height accepted')
assert before==(len(bpy.data.cameras),len(bpy.data.collections))
s.camera.data.clip_end=1000
s.frame_end=4
s.frame_set(2,subframe=.25)
original=s.camera
s.timeline_markers.new("first",frame=1).camera=original
s.timeline_markers.new('camera',frame=3).camera=ne.variants(s)[0]
ne.audit(s,ne.variants(s),obj)
assert s.camera==original and s.frame_current==2 and s.frame_subframe==.25
assert bpy.ops.ne.create_stage()=={'FINISHED'}
draw(ne.stage.NE_PT_stage)
assert bpy.ops.ne.breathe()=={'FINISHED'}
assert bpy.ops.preferences.addon_disable(module='ne_lens')=={'FINISHED'}
assert not hasattr(bpy.types.Scene,'ne_mode')
assert bpy.ops.preferences.addon_enable(module='ne_lens')=={'FINISHED'}
assert bpy.ops.preferences.addon_disable(module='ne_lens')=={'FINISHED'}
print('INSTALLED ZIP PASS',bpy.app.version_string)
