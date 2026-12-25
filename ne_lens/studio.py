# SPDX-License-Identifier: GPL-3.0-only
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import bpy
import bpy.utils.previews

previews = None
cache = None


def load_previews():
    global previews, cache
    from . import LIB
    cache = TemporaryDirectory(prefix='ne-lens-')
    previews = bpy.utils.previews.new()
    with ZipFile(Path(__file__).with_name('framing.zip')) as archive:
        for mm in sorted({item['mm'] for item in LIB.values()}):
            path = Path(cache.name)/f'{mm}.png'
            path.write_bytes(archive.read(path.name))
            previews.load(str(mm), str(path), 'IMAGE')


class NE_Kit(bpy.types.PropertyGroup):
    keys: bpy.props.StringProperty()


class NE_OT_library(bpy.types.Operator):
    bl_idname = 'ne.library'
    bl_label = 'Edit scene lens collection'
    bl_options = {'UNDO'}
    action: bpy.props.EnumProperty(items=[(a,a,'') for a in ('FAVORITE','SAVE','LOAD','REMOVE')])
    key: bpy.props.StringProperty()

    def execute(self,ctx):
        from . import LIB
        s = ctx.scene
        if self.action == 'FAVORITE':
            fav = set(s.ne_stars.split())
            if self.key not in LIB:
                return {'CANCELLED'}
            fav.symmetric_difference_update([self.key])
            s.ne_stars = ' '.join(sorted(fav))
        elif self.action == 'SAVE':
            name = s.ne_kit_name.strip()
            keys = s.ne_queue.split()
            if not name or name in s.ne_kits or len(keys)!=12 or len(set(keys))!=12 or not set(keys)<=LIB.keys():
                self.report({'WARNING'},'Pick 12 lenses and enter a new name')
                return {'CANCELLED'}
            kit = s.ne_kits.add()
            kit.name,kit.keys = name,s.ne_queue
            s.ne_kit_name = ''
        elif self.key in s.ne_kits:
            if self.action == 'LOAD':
                s.ne_queue = s.ne_kits[self.key].keys
            else:
                s.ne_kits.remove(s.ne_kits.find(self.key))
        else:
            return {'CANCELLED'}
        return {'FINISHED'}


def kits(col,s):
    row = col.row(align=True)
    row.prop(s,'ne_kit_name',text='')
    row.operator('ne.library',text='Save set').action='SAVE'
    for kit in s.ne_kits:
        row=col.row(align=True)
        op=row.operator('ne.library',text=kit.name)
        op.action,op.key='LOAD',kit.name
        op=row.operator('ne.library',text='',icon='X')
        op.action,op.key='REMOVE',kit.name


def cards(layout,s,results):
    from . import batch
    layout.prop(s,'ne_gallery',text='')
    if s.ne_gallery == 'LIST':
        return
    live = s.ne_gallery == 'LAST'
    source = batch.icons if live else previews
    data = [(k,it) for k,it in results if source and (k if live else str(it['mm'])) in source]
    if not data:
        layout.label(text='No previews in this selection')
        return
    layout.label(text='Last shootout' if live else 'Reference • fixed / 36 mm gate')
    page=min(s.ne_page, (len(data)-1)//6+1)
    if len(data)>6:
        layout.prop(s,'ne_page',text=f'Page {page} of {(len(data)+5)//6}')
    grid=layout.grid_flow(columns=2,even_columns=True)
    for key,item in data[(page-1)*6:page*6]:
        card=grid.box()
        icon=source[key if live else str(item['mm'])]
        card.template_icon(icon_value=icon.icon_id,scale=5)
        card.label(text=item['name'])
        card.operator_context='EXEC_DEFAULT'
        op=card.operator('ne.find_lens',text=f"{item['mm']} mm  {item['unit']}{item['stop']:g}",
                         depress=getattr(s,'ne_id_'+s.ne_slot)==key)
        op.choice,op.slot=key,s.ne_slot


def register():
    bpy.utils.register_class(NE_Kit)
    bpy.utils.register_class(NE_OT_library)
    S=bpy.types.Scene
    S.ne_stars=bpy.props.StringProperty()
    S.ne_kit_name=bpy.props.StringProperty(name='Kit name',maxlen=48)
    S.ne_kits=bpy.props.CollectionProperty(type=NE_Kit)
    S.ne_page=bpy.props.IntProperty(default=1,min=1,max=11)
    S.ne_gallery=bpy.props.EnumProperty(items=[('REF','Framing previews',''),('LAST','Last shootout',''),('LIST','List only','')])
    S.ne_shelf=bpy.props.EnumProperty(items=[('ALL','All references',''),('FAV','Favorites',''),
        ('MOD','Modern collection',''),('OLD','Vintage collection','')])
    if not bpy.app.background:
        load_previews()


def unregister():
    global previews,cache
    if previews is not None:
        bpy.utils.previews.remove(previews)
        previews=None
    if cache:
        cache.cleanup()
        cache=None
    for attr in ('stars','kit_name','kits','page','gallery','shelf'):
        delattr(bpy.types.Scene,'ne_'+attr)
    bpy.utils.unregister_class(NE_OT_library)
    bpy.utils.unregister_class(NE_Kit)
