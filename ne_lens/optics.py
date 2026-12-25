# SPDX-License-Identifier: GPL-3.0-only
"""Creative starting points, independent of the equipment catalog."""
import bpy
import numpy as np
from pathlib import Path
from tempfile import TemporaryDirectory

# Label, blades, aperture ratio, radial coefficient, lateral CA, edge EV, glow
LOOKS = {
    'CLEAR': ('Clear', 0, 1., 0., 0., 0., 0.),
    'AMBER': ('Vintage • Amber', 6, 1., .055, .004, 1.65, .26),
    'OVAL': ('Vintage • Oval', 8, 1.65, .025, .003, 1.15, .16),
    'TRI': ('Vintage • Triangle', 3, 1., -.045, .006, 2.1, .10),
    'SPIN': ('Helios study • Tangential', 8, 1., .01, .001, 1.1, .06),
    'FIELD': ('Petzval study • Soft edge', 10, 1., -.015, .001, 1.45, .05),
    'BLUE': ('Anamorphic • Blue streak', 8, 1.8, .012, .001, .6, .04),
}
OPTIONS = [(k, v[0], 'Creative preset', i) for i,(k,v) in enumerate(LOOKS.items())]


def blur(a, radius, axis):
    pad = [(0, 0)] * 2
    pad[axis] = (radius+1, radius)
    sums = np.cumsum(np.pad(a, pad, mode='edge'), axis=axis, dtype=np.float64)
    size = 2*radius+1
    return ((sums.take(range(size, sums.shape[axis]), axis=axis) -
             sums.take(range(a.shape[axis]), axis=axis)) / size).astype(np.float32)


def develop(rgba, radial, fringe, falloff, glow):
    """Inverse radial map in pixel coordinates. Input is opaque linear RGBA."""
    if not np.all(rgba[:,:,3] >= .99999):
        raise ValueError('Use an opaque render. Transparent plates are unsupported.')
    if not any((radial, fringe, falloff, glow)):
        return rgba.copy()
    h,w,_ = rgba.shape
    out = np.empty_like(rgba)
    out[:,:,3] = 1
    cx,cy = (w-1)/2, (h-1)/2
    x = np.arange(w, dtype=np.float32)[None,:]-cx
    # Keep samples inside the plate for positive radial displacement.
    scale = 1 + max(0, radial+abs(fringe))
    for start in range(0,h,96):
        y = np.arange(start,min(start+96,h),dtype=np.float32)[:,None]-cy
        r2 = (x*x+y*y)/max(1,cx*cx+cy*cy)
        exposure = np.exp2(-falloff*r2*r2)
        for channel,offset in enumerate((fringe,0,-fringe)):
            factor = (1+(radial+offset)*r2)/scale
            u = np.clip(cx+x*factor,0,w-1)
            v = np.clip(cy+y*factor,0,h-1)
            i,j = u.astype(np.int32),v.astype(np.int32)
            ii,jj = np.minimum(i+1,w-1),np.minimum(j+1,h-1)
            dx,dy = u-i,v-j
            a = rgba[:,:,channel]
            sample = ((1-dy)*((1-dx)*a[j,i]+dx*a[j,ii]) +
                      dy*((1-dx)*a[jj,i]+dx*a[jj,ii]))
            out[start:start+96,:,channel] = sample*exposure
    if glow:
        light = np.maximum(0,out[:,:,:3] @ np.array([.2126,.7152,.0722],np.float32)-.65)
        for radius in (max(1,round(w*.012)),max(1,round(w*.006))):
            light = blur(blur(light,radius,0),radius,1)
        for c, tint in enumerate((1.,.58,.30)):
            out[:,:,c] += glow*tint*light
    return out


def render_pixels(scene):
    result = bpy.data.images.get('Render Result')
    if result is None:
        raise ValueError('Render a still with F12 first')
    fmt = scene.render.image_settings
    if fmt.file_format not in {'PNG','JPEG','OPEN_EXR','TIFF'}:
        raise ValueError('Set output format to PNG, JPEG, TIFF or OpenEXR first')
    original = (fmt.file_format, fmt.color_mode, fmt.color_depth, fmt.exr_codec)
    try:
        fmt.file_format,fmt.color_mode,fmt.color_depth = 'OPEN_EXR','RGBA','32'
        fmt.exr_codec = "ZIP"
        with TemporaryDirectory() as folder:
            filename = str(Path(folder)/'still.exr')
            result.save_render(filename,scene=scene)
            image = bpy.data.images.load(filename,check_existing=False)
            try:
                w,h = image.size
                if not w*h or w*h > 10000000:
                    raise ValueError('Use a still up to 10 megapixels')
                pixels = np.empty(w*h*4,dtype=np.float32)
                image.pixels.foreach_get(pixels)
                return pixels.reshape(h,w,4)
            finally:
                bpy.data.images.remove(image)
    finally:
        fmt.file_format, fmt.color_mode, fmt.color_depth, fmt.exr_codec = original


def field_filter(src, swirl, softness, streak):
    """Approximate off-axis spread on linear RGB. No Z pass is inferred."""
    h, w = src.shape[:2]
    out = src.copy()
    if swirl or softness:
        cx, cy = (w-1)/2, (h-1)/2
        x = np.arange(w, dtype=np.float32)[None, :]
        X = (x-cx)/max(1, float(np.hypot(cx, cy)))
        for start in range(0, h, 48):
            y = np.arange(start, min(start+48, h), dtype=np.float32)[:, None]
            Y = (y-cy)/max(1, float(np.hypot(cx, cy)))
            r2 = X*X+Y*Y
            accum = np.zeros((len(y), w, 3), np.float32)
            for n in range(24):
                angle = n*2.39996323
                radius = np.sqrt((n+.5)/24)*min(h,w)*.027
                a,b = np.cos(angle)*radius, np.sin(angle)*radius
                u = x + r2*(softness*a - swirl*Y*a)
                v = y + r2*(softness*b + swirl*X*a)
                if swirl:
                    u += r2*swirl*.21*X*b
                    v += r2*swirl*.21*Y*b
                u = np.clip(u,0,w-1)
                v = np.clip(v,0,h-1)
                i,j = u.astype(np.int32),v.astype(np.int32)
                ii,jj = np.minimum(i+1,w-1),np.minimum(j+1,h-1)
                dx,dy = (u-i)[...,None],(v-j)[...,None]
                accum += ((1-dy)*((1-dx)*src[j,i,:3]+dx*src[j,ii,:3]) +
                          dy*((1-dx)*src[jj,i,:3]+dx*src[jj,ii,:3]))
            out[start:start+48,:,:3] = accum/24
    if streak:
        peak = src[:,:,:3].max(axis=2)
        light = np.maximum(0,peak - np.maximum(.82,blur(peak,max(2,h//45),0)*1.45))
        line = sum(blur(light,max(1,round(w*r)),1) for r in (.025,.08,.19))
        line = blur(line,max(1,h//650),0)
        for c, tint in enumerate((.18,.54,1.)):
            out[:,:,c] += line*streak*tint
    return out


def process(s, pixels):
    key = s.ne_finish
    if key == 'CUSTOM':
        values = (s.ne_radial,s.ne_fringe,s.ne_edge,s.ne_glow,
                  s.ne_swirl,s.ne_soft,s.ne_streak)
    else:
        values = LOOKS[key][3:] + {
            'SPIN': (1.,0.,0.), 'FIELD': (0.,.85,0.), 'BLUE': (0.,0.,.9)
        }.get(key,(0.,0.,0.))
    params = [v*s.ne_amount for v in values]
    result = develop(pixels,*params[:4])
    if any(params[4:]):
        result = field_filter(result,*params[4:])
    return result, values


class NE_OT_develop(bpy.types.Operator):
    bl_idname = 'ne.develop'
    bl_label = 'Develop last render'
    bl_description = 'Process the last F12 result into a new unsaved image'

    def execute(self,ctx):
        s = ctx.scene
        key = s.ne_finish
        try:
            rgba, settings = process(s,render_pixels(s))
        except (ValueError,RuntimeError,MemoryError,OSError) as exc:
            self.report({'ERROR'},str(exc))
            return {'CANCELLED'}
        h,w,_ = rgba.shape
        image = bpy.data.images.new('NE • '+key,width=w,height=h,float_buffer=True,alpha=True)
        image.pixels.foreach_set(rgba.ravel())
        image.update()
        image['ne_settings'] = list(settings)
        image['ne_amount'] = s.ne_amount
        for area in ctx.screen.areas if ctx.screen else []:
            if area.type == 'IMAGE_EDITOR':
                area.spaces.active.image = image
        s.ne_output = image.name
        self.report({'INFO'},'Save from Image Editor: '+image.name)
        return {'FINISHED'}


class NE_PT_finish(bpy.types.Panel):
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'NE Lens'
    bl_label='Lens DNA • Still finish'
    bl_order=5
    bl_options={'DEFAULT_CLOSED'}

    def draw(self,ctx):
        col,s = self.layout,ctx.scene
        col.label(text='Creative • opaque F12 stills')
        col.prop(s,'ne_finish',text='')
        if s.ne_finish == 'CUSTOM':
            for key in ('radial','fringe','edge','glow','swirl','soft','streak'):
                col.prop(s,'ne_'+key)
        col.prop(s,'ne_amount',slider=True)
        col.operator('ne.develop')
        if s.ne_output:
            col.label(text=s.ne_output)
            col.label(text='Image Editor → Save As')


def register():
    S = bpy.types.Scene
    for k in 'abc':
        setattr(S,'ne_shape_'+k,bpy.props.EnumProperty(name='Iris',items=OPTIONS))
    S.ne_finish = bpy.props.EnumProperty(items=OPTIONS+[('CUSTOM','Custom','',10)])
    S.ne_amount = bpy.props.FloatProperty(name='Strength',default=1,min=0,max=1)
    S.ne_radial = bpy.props.FloatProperty(name='Distortion',min=-.15,max=.15,precision=3)
    S.ne_fringe = bpy.props.FloatProperty(name='RGB separation',min=0,max=.015,precision=4)
    S.ne_edge = bpy.props.FloatProperty(name='Corner loss (EV)',min=0,max=4)
    S.ne_glow = bpy.props.FloatProperty(name='Warm glow',min=0,max=1)
    for key, name in [('swirl','Tangential spread'),('soft','Edge softness'),('streak','Blue streak')]:
        setattr(S,'ne_'+key,bpy.props.FloatProperty(name=name,min=0,max=1))
    S.ne_output = bpy.props.StringProperty(options={'SKIP_SAVE'})
    for cls in (NE_OT_develop,NE_PT_finish):
        bpy.utils.register_class(cls)


def unregister():
    for cls in (NE_PT_finish,NE_OT_develop):
        bpy.utils.unregister_class(cls)
    for k in ('shape_a','shape_b','shape_c','finish','amount','radial','fringe','edge','glow','swirl','soft','streak','output'):
        delattr(bpy.types.Scene,'ne_'+k)
