# SPDX-License-Identifier: GPL-3.0-only
"""Isolated output directories, frame processing and twelve-camera proofs."""
import json
import re
import tempfile
from pathlib import Path
import bpy
import bpy.utils.previews
import numpy as np
from . import optics

DEFAULT = 'L2_12 L3_18 L4_24 L0_29 L5_35 L6_37 L0_47 L3_50 L6_58 L1_75 L6_85 L0_125'
icons = None


def folder(s, prefix):
    if not s.ne_destination:
        raise ValueError('Choose an output folder')
    parent = Path(bpy.path.abspath(s.ne_destination)).resolve(strict=True)
    target = Path(tempfile.mkdtemp(prefix=prefix+'-',dir=parent))
    s.ne_last_folder = str(target)
    return target


def read(path):
    img = bpy.data.images.load(str(path),check_existing=False)
    try:
        w,h = img.size
        if not w*h or w*h>10000000:
            raise ValueError('Unreadable frame or larger than 10 MP')
        data = np.empty(w*h*4,np.float32)
        img.pixels.foreach_get(data)
        return data.reshape(h,w,4)
    finally:
        bpy.data.images.remove(img)


def write(scene,path,data):
    h,w,_ = data.shape
    img = bpy.data.images.new('NE transfer',width=w,height=h,float_buffer=True,alpha=True)
    try:
        img.pixels.foreach_set(np.ascontiguousarray(data).ravel())
        img.update()
        fmt = scene.render.image_settings
        fmt.file_format = 'OPEN_EXR' if path.suffix=='.exr' else 'PNG'
        fmt.color_mode = 'RGBA'
        fmt.color_depth = '16' if path.suffix=='.exr' else '8'
        img.save_render(str(path),scene=scene)
    finally:
        bpy.data.images.remove(img)


def sequence(s):
    if not s.ne_input:
        raise ValueError('Choose a numbered frame folder')
    files = []
    for path in Path(bpy.path.abspath(s.ne_input)).iterdir():
        match = re.fullmatch(r'(.*?)([0-9]+)\.(exr|png)',path.name,re.I)
        if path.is_file() and match:
            files.append((int(match[2]),path,match[1],match[3].lower()))
    files.sort()
    if not files or len({f[2:] for f in files})!=1:
        raise ValueError('Choose one numbered PNG or EXR sequence')
    if any(f[0]!=i+files[0][0] for i,f in enumerate(files)):
        raise ValueError('Frame gap or duplicate number')
    dest = folder(s,'sequence')
    scene = bpy.data.scenes.new('NE sequence output')
    try:
        for i,(_,path,_,_) in enumerate(files):
            data = read(path)
            if i and shape!=data.shape:
                raise ValueError('Frame dimensions changed')
            shape = data.shape
            result,settings = optics.process(s,data)
            write(scene,dest/(path.stem+'.exr'),result)
        (dest/'complete.json').write_text(json.dumps(dict(
            frames=len(files),first=files[0][1].name,last=files[-1][1].name,
            finish=s.ne_finish,strength=s.ne_amount,parameters=settings),indent=2))
    finally:
        bpy.data.scenes.remove(scene)
    return dest


# Five-column glyphs for sheet captions. No external fonts or imaging packages.
FONT = dict(zip('ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.-/', [
    '7e0909097e','7f49494936','3e41414122','7f4141221c','7f49494941','7f09090901',
    '3e41495132','7f0808087f','00417f4100','2040413f01','7f08142241','7f40404040',
    '7f020c027f','7f0408107f','3e4141413e','7f09090906','3e4151215e','7f09192946',
    '2649494932','01017f0101','3f4040403f','1f2040201f','7f2018207f','6314081463',
    '0304780403','6151494543','3e5149453e','00427f4000','4261514946','2141454b31',
    '1814127f10','2745454539','3c4a494930','0171090503','3649494936','064949291e',
    '0060600000','0808080808','2010080402']))


def caption(a,x,y,text,color,scale=1):
    for char in text.upper():
        for i,bits in enumerate(bytes.fromhex(FONT.get(char,'0000000000'))):
            for j in range(7):
                if bits & (1<<j):
                    u,v=x+i*scale,y+j*scale
                    a[v:v+scale,u:u+scale,:3]=color
        x+=6*scale


def sheet(tiles,records,mode,credit=False):
    h,w,_=tiles[0][0].shape
    g=12
    paired=mode=='PAIRED'
    rows,cols=(2,3) if paired else (3,4)
    a=np.full((64+rows*(h+64),cols*(w+g)+g,4),.011,np.float32)
    a[:,:,3]=1
    title={'FIXED':'FIXED CAMERA','MATCH':'MATCH BOX HEIGHT','PAIRED':'01 FIXED    /    02 DOLLY'}
    caption(a,14,20,'NE LENS   /   '+title[mode],.94,3)
    for n,(data,item) in enumerate(tiles):
        x,y=g+(n%cols)*(w+g),64+(n//cols)*(h+64)
        a[y:y+h,x:x+w]=data[::-1]
        caption(a,x,y+h+9,f"{n+1:02}  /  {item['mm']} MM",[1,.52,.12],2)
        rec=records[n]
        box=rec['box_fraction']
        size=f"BOX {100*box:.0f} PCT" if box>=0 else 'CLIP'
        caption(a,x+172,y+h+12,f"{size}  /  {rec['focus']:.2f} BU",.82)
        caption(a,x,y+h+34,item['name']+'  '+item['unit']+str(item['stop']),.8)
    if credit:
        caption(a,12,len(a)-14,'INFINITE 3D HEAD SCAN / LEE PERRY-SMITH / CC BY 3.0 / VIA THREE.JS',.62)
    return a[::-1]


def shootout(ctx,paired=False,stage=False):
    from .camera import build
    from .catalog import LIB
    s=ctx.scene
    keys=[getattr(s,'ne_id_'+k) for k in 'abc']*2 if paired else s.ne_queue.split()
    if (not paired and (len(set(keys))!=12 or len(keys)!=12)) or not all(k in LIB or (paired and k=='CUSTOM') for k in keys):
        raise ValueError('Pick 12 unique lenses in the browser or reset the set')
    subject=s.ne_stage_head if stage else ctx.active_object
    if not s.camera or not subject or subject.type!='MESH':
        raise ValueError('Select a mesh and set a perspective camera')
    r=s.render
    ratio=r.resolution_y/r.resolution_x
    if not .25<=ratio<=2.5 or r.use_multiview or r.pixel_aspect_x!=r.pixel_aspect_y:
        raise ValueError('Use square pixels and a single view between 4:1 and 2:5')
    dest=folder(s,'shootout')
    tiles,records=[],[]
    mode='PAIRED' if paired else s.ne_mode
    for start in range(0,len(keys),3):
        current=('FIXED' if start==0 else 'MATCH') if paired else mode
        cams=build(ctx,subject,keys[start:start+3],mode=current)
        group=cams[0].users_collection[0]
        tmp=None
        try:
            tmp=s.copy()
            tmp.animation_data_clear()
            tmp.timeline_markers.clear()
            render=tmp.render
            render.use_compositing=False
            render.use_sequencer=False
            render.use_stamp=False
            render.use_file_extension=True
            render.film_transparent=False
            render.resolution_percentage=100
            render.resolution_x=384
            render.resolution_y=round(384*ratio)
            render.image_settings.file_format='OPEN_EXR'
            render.image_settings.color_depth='32'
            render.image_settings.color_mode='RGBA'
            if render.engine=='CYCLES':
                tmp.cycles.samples=s.ne_samples
                tmp.cycles.use_denoising=False
            for cam in cams:
                key=cam['ne_profile']
                tmp.camera=cam
                with tempfile.TemporaryDirectory() as work:
                    path=Path(work)/'frame.exr'
                    render.filepath=str(path)
                    bpy.ops.render.render(scene=tmp.name,write_still=True)
                    data=read(path)
                pixels,settings=optics.process(s,data)
                png=dest/((f'{current}-{len(tiles)+1}-' if paired else '')+key+'.png')
                write(tmp,png,pixels)
                render.image_settings.file_format='OPEN_EXR'
                render.image_settings.color_depth='32'
                item=LIB.get(key) or dict(name='Custom',mm=round(cam.data.lens,3),unit='',stop='')
                tiles.append((pixels,item))
                records.append(dict(key=key,mode=current,lens=item,file=png.name,
                    focal_mm=cam.data.lens,sensor_width_mm=cam.data.sensor_width,
                    box_fraction=cam['ne_box'],clip=cam['ne_status'],
                    position=list(cam.location),focus=cam.data.dof.focus_distance,
                    aperture=cam.data.dof.aperture_fstop if cam.data.dof.use_dof else None))
            if len(tiles)==len(keys):
                write(tmp,dest/'Contact.png',sheet(tiles,records,mode,s.get('ne_credits')))
        finally:
            if tmp:
                bpy.data.scenes.remove(tmp)
            for cam in cams:
                data=cam.data
                bpy.data.objects.remove(cam,do_unlink=True)
                bpy.data.cameras.remove(data)
            bpy.data.collections.remove(group)
    (dest/'complete.json').write_text(json.dumps(dict(frame=s.frame_current,mode=mode,credit=s.get('ne_credits',''),
        finish=s.ne_finish,strength=s.ne_amount,parameters=settings,shots=records),indent=2))
    if not bpy.app.background and not paired:
        s.ne_page=1
        icons.clear()
        for key in keys:
            icons.load(key,str(dest/(key+'.png')),'IMAGE')
    return dest


class NE_OT_queue(bpy.types.Operator):
    bl_idname='ne.queue'
    bl_label='Toggle lens in shootout'
    bl_options={'UNDO'}
    key:bpy.props.StringProperty()

    def execute(self,ctx):
        s=ctx.scene
        items=s.ne_queue.split()
        if self.key=='DEFAULT':
            items=DEFAULT.split()
        elif self.key=='EMPTY':
            items=[]
        elif self.key in items:
            items.remove(self.key)
        elif len(items)<12:
            items.append(self.key)
        else:
            self.report({'WARNING'},'Remove a lens first')
            return {'CANCELLED'}
        s.ne_queue=' '.join(items)
        return {'FINISHED'}


class NE_OT_batch(bpy.types.Operator):
    bl_idname='ne.batch'
    bl_label='Process images'
    paired:bpy.props.BoolProperty(default=False)
    frames:bpy.props.BoolProperty(default=False)

    def execute(self,ctx):
        try:
            path=sequence(ctx.scene) if self.frames else shootout(ctx,paired=self.paired)
        except (ValueError,RuntimeError,MemoryError,OSError) as exc:
            self.report({'ERROR'},str(exc))
            return {'CANCELLED'}
        self.report({'INFO'},str(path))
        return {'FINISHED'}


class NE_PT_batch(bpy.types.Panel):
    bl_space_type='VIEW_3D'
    bl_region_type='UI'
    bl_category='NE Lens'
    bl_label='Shootout & Sequences'
    bl_order=4
    bl_options={'DEFAULT_CLOSED'}

    def draw(self,ctx):
        from .catalog import LIB
        s,col=ctx.scene,self.layout
        col.prop(s,'ne_destination')
        col.prop(s,'ne_finish',text='Finish')
        col.prop(s,'ne_samples')
        col.label(text='Shared iris shape from slot A')
        box=col.box()
        box.prop(s,'ne_fill',slider=True)
        box.operator('ne.batch',text='A / B / C • Fixed + Dolly').paired=True
        box=col.box()
        box.label(text=f'{len(s.ne_queue.split())}/12 • select in Lens Browser')
        row=box.row()
        row.operator('ne.queue',text='Reset').key='DEFAULT'
        row.operator('ne.queue',text='Clear').key='EMPTY'
        for key in s.ne_queue.split():
            if key in LIB:
                item=LIB[key]
                box.operator('ne.queue',text=f"{item['mm']} mm  {item['name']}",icon='X').key=key
        from . import studio
        studio.kits(box,s)
        box.prop(s,'ne_mode',text='')
        box.operator('ne.batch',text='Render 12 + contact sheet').frames=False
        box=col.box()
        box.prop(s,'ne_input')
        box.operator('ne.batch',text='Develop sequence to EXR').frames=True
        if s.ne_last_folder:
            col.operator('wm.path_open',text='Open last folder').filepath=s.ne_last_folder


def register():
    global icons
    if not bpy.app.background:
        icons=bpy.utils.previews.new()
    S=bpy.types.Scene
    S.ne_destination=bpy.props.StringProperty(name='Output',subtype='DIR_PATH')
    S.ne_input=bpy.props.StringProperty(name='Frames',subtype='DIR_PATH')
    S.ne_last_folder=bpy.props.StringProperty(options={'SKIP_SAVE'})
    S.ne_queue=bpy.props.StringProperty(default=DEFAULT)
    S.ne_samples=bpy.props.IntProperty(name='Cycles samples',default=8,min=1,max=256)
    for cls in (NE_OT_queue,NE_OT_batch,NE_PT_batch):
        bpy.utils.register_class(cls)


def unregister():
    global icons
    if icons is not None:
        bpy.utils.previews.remove(icons)
        icons=None
    for cls in (NE_PT_batch,NE_OT_batch,NE_OT_queue):
        bpy.utils.unregister_class(cls)
    for key in ('destination','input','last_folder','queue','samples'):
        delattr(bpy.types.Scene,'ne_'+key)
